import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
CONFIG_PATH = ROOT / "pipeline" / "config.yaml"
UTM = 32639

spec = importlib.util.spec_from_file_location("access", ROOT / "pipeline" / "03_access.py")
access = importlib.util.module_from_spec(spec)
spec.loader.exec_module(access)

COMPONENTS = {
    "transport_score": "Nəqliyyat",
    "education_score": "Təhsil",
    "daily_score": "Gündəlik ehtiyac",
    "green_score": "Yaşıllıq (park)",
    "noise_score": "Səs-küy",
}
SUBSCORES = {
    "metro_score": "Metro", "bus_stop_score": "Avtobus", "school_score": "Məktəb", "kindergarten_score": "Bağça",
    "market_score": "Market", "pharmacy_score": "Aptek", "clinic_score": "Poliklinika",
}
SAMPLES = ["28 May m/st", "Nəriman Nərimanov m/st", "Əhmədli m/st", "Binəqədi qəs.", "Mərdəkan qəs.", "Masazır qəs."]


def time_score(t: pd.Series, tau: float) -> pd.Series:
    t = pd.Series(t, dtype=float)
    return (100 * np.exp(-t.clip(lower=0) / tau)).fillna(0.0)


def count_score(n: pd.Series, k: float) -> pd.Series:
    n = pd.Series(n, dtype=float).fillna(0).clip(lower=0)
    return 100 * (1 - np.exp(-n / k))


def mixed_score(df: pd.DataFrame, c: str, sc: dict) -> pd.Series:
    t = time_score(df[f"{c}_min"], sc["decay_tau_min"][c])
    k = sc["count"]["k"].get(c)
    if k is None:
        return t
    n = count_score(df[f"{c}_n{sc['count']['window_min']}"], k)
    mx = sc["mix"]
    return (t * mx["time"] + n * mx["count"]) / (mx["time"] + mx["count"])


def proximity_score(d, tau_m: float) -> pd.Series:
    d = pd.Series(d, dtype=float)
    return (100 * (1 - np.exp(-d.clip(lower=0) / tau_m))).fillna(100.0)


def landuse_share(grid_utm: gpd.GeoDataFrame, path: Path, values: list[str]) -> np.ndarray:
    lu = gpd.read_parquet(path)
    lu = lu[lu["landuse"].isin(values) & lu.geom_type.isin(["Polygon", "MultiPolygon"])].to_crs(UTM)
    if lu.empty:
        return np.zeros(len(grid_utm))
    u = lu.geometry.union_all()
    return (grid_utm.geometry.intersection(u).area / grid_utm.area).clip(0, 1).to_numpy()


def cell_counts(b: gpd.GeoDataFrame, ids: pd.Series) -> np.ndarray:
    pts = b.to_crs(UTM).geometry.representative_point().to_crs(4326)
    cells = pd.Series([h3.latlng_to_cell(p.y, p.x, 9) for p in pts], dtype=object)
    return cells.value_counts().reindex(ids, fill_value=0).to_numpy()


def residential_mask(grid: gpd.GeoDataFrame, cfg: dict) -> pd.DataFrame:
    b = gpd.read_parquet(RAW / "building.parquet")
    ex = cfg["exclude"]
    nb_osm = cell_counts(b, grid["h3_id"])
    extra_path = RAW / "overture" / "buildings_extra.parquet"
    if extra_path.exists():
        e = gpd.read_parquet(extra_path, columns=["geometry"])
        cells = pd.Series([h3.latlng_to_cell(y, x, 9) for x, y in zip(e.geometry.x, e.geometry.y)], dtype=object)
        nb_ov = cells.value_counts().reindex(grid["h3_id"], fill_value=0).to_numpy()
    else:
        nb_ov = np.zeros(len(grid), dtype=int)
    nb = nb_osm + nb_ov
    nres = cell_counts(b[b["building"].isin(ex["residential_buildings"])], grid["h3_id"])
    gu = grid[["h3_id", "geometry"]].to_crs(UTM)
    res_share = landuse_share(gu, RAW / "residential.parquet", cfg["landuse"])
    non_share = landuse_share(gu, RAW / "landuse_nonres.parquet", ex["landuse"])

    m = pd.DataFrame({"h3_id": grid["h3_id"], "n_buildings": nb, "n_buildings_osm": nb_osm, "n_buildings_overture": nb_ov,
                      "n_res_buildings": nres,
                      "residential_landuse_share": res_share.round(3), "nonres_landuse_share": non_share.round(3)})
    m["residential_landuse"] = m["residential_landuse_share"] >= cfg["min_landuse_share"]
    m["base_residential"] = (m["n_buildings"] >= cfg["min_buildings"]) | m["residential_landuse"]
    m["excluded_nonres"] = (m["base_residential"] & (m["nonres_landuse_share"] >= ex["min_share"])
                            & (m["nonres_landuse_share"] > m["residential_landuse_share"]) & (m["n_res_buildings"] == 0))
    m["is_residential"] = m["base_residential"] & ~m["excluded_nonres"]
    return m


def noise_distance(grid: gpd.GeoDataFrame, cfg: dict) -> tuple[pd.DataFrame, dict[str, int]]:
    layers = {"highway": gpd.read_parquet(RAW / "road.parquet"), "railway": gpd.read_parquet(RAW / "railway.parquet")}
    centers = gpd.GeoDataFrame({"h3_id": grid["h3_id"]},
                               geometry=gpd.points_from_xy(grid.lon, grid.lat), crs=4326).to_crs(UTM)
    out, counts = pd.DataFrame(index=centers.index), {}
    for name, src in cfg["sources"].items():
        g = layers[src["tag"]]
        g = g[g[src["tag"]].isin(src["values"])]
        if cfg.get("exclude_tunnel"):
            g = g[g.get("tunnel", pd.Series(index=g.index)).ne("yes")]
        counts[name] = len(g)
        if g.empty:
            out[name] = np.nan
            continue
        j = gpd.sjoin_nearest(centers, g[["geometry"]].to_crs(UTM), distance_col="d")
        out[name] = j.groupby(level=0)["d"].min().reindex(centers.index)
    return out, counts


def noise_scores(dist: pd.DataFrame, cfg: dict) -> tuple[pd.Series, pd.Series]:
    per = pd.DataFrame({k: proximity_score(dist[k], v["tau_m"]) for k, v in cfg["sources"].items()})
    return per.min(axis=1), per.idxmin(axis=1)


def main():
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    sc = cfg["scores"]
    grid = gpd.read_parquet(OUT / "h3_grid.parquet")
    acc = pd.read_parquet(OUT / "03_access.parquet")
    df = grid[["h3_id", "region", "raion"]].merge(acc, on="h3_id")

    mask = residential_mask(grid, cfg["residential"])
    df = df.merge(mask, on="h3_id")
    nd, n_src = noise_distance(grid, sc["noise"])
    for k in sc["noise"]["sources"]:
        df[f"noise_{k}_m"] = nd[k].round(1).to_numpy()
    df["noise_dist_m"] = nd.min(axis=1).round(1).to_numpy()
    nscore, nsrc = noise_scores(nd, sc["noise"])

    out = pd.DataFrame({"h3_id": df["h3_id"], "is_residential": df["is_residential"],
                        "n_buildings": df["n_buildings"], "n_buildings_osm": df["n_buildings_osm"],
                        "n_buildings_overture": df["n_buildings_overture"], "n_res_buildings": df["n_res_buildings"],
                        "residential_landuse": df["residential_landuse"],
                        "residential_landuse_share": df["residential_landuse_share"],
                        "nonres_landuse_share": df["nonres_landuse_share"], "excluded_nonres": df["excluded_nonres"]})
    tau = sc["decay_tau_min"]
    out["metro_score"] = time_score(df["metro_min"], tau["metro"])
    out["bus_stop_score"] = time_score(df["bus_stop_min"], tau["bus_stop"])
    bf = sc["transport"]["bus_factor"]
    out["transport_score"] = np.maximum(out["metro_score"], out["bus_stop_score"] * bf)

    for group in ("education", "daily"):
        cats = sc[group]["categories"]
        for c in cats:
            out[f"{c}_score"] = mixed_score(df, c, sc)
        out[f"{group}_score"] = out[[f"{c}_score" for c in cats]].mean(axis=1)

    out["green_score"] = time_score(df["park_large_min"], tau["park"])
    noise_cols = [f"noise_{k}_m" for k in sc["noise"]["sources"]] + ["noise_dist_m"]
    for c in noise_cols:
        out[c] = df[c]
    out["noise_score"] = nscore.to_numpy()
    out["noise_source"] = nsrc.to_numpy()

    score_cols = [c for c in out.columns if c.endswith("_score")]
    out.loc[~out["is_residential"], score_cols + noise_cols] = np.nan
    out.loc[~out["is_residential"], "noise_source"] = None
    out[score_cols] = out[score_cols].round(1)
    out.to_parquet(OUT / "04_scores.parquet", index=False)
    write_doc(cfg, df, out, n_src, grid)


def dist_table(out: pd.DataFrame, cols: dict) -> list[str]:
    r = out[out["is_residential"]]
    L = ["| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c, label in cols.items():
        v = r[c]
        q = v.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
        bins = pd.cut(v, [-0.1, 20, 40, 60, 80, 100]).value_counts(sort=False, normalize=True) * 100
        L.append(f"| {label} | {v.mean():.1f} | " + " | ".join(f"{q[x]:.0f}" for x in q.index)
                 + f" | {(v == 0).mean() * 100:.1f} | {(v == 100).mean() * 100:.1f} | "
                 + " | ".join(f"{b:.0f}%" for b in bins) + " |")
    return L


def write_doc(cfg, df, out, n_src, grid):
    sc = cfg["scores"]
    res = out[out["is_residential"]]
    L = ["# 04 — Komponent balları\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append("- Giriş: `data/processed/h3_grid.parquet`, `data/processed/03_access.parquet`, `data/raw/*.parquet`")
    L.append("- Hədlər: `pipeline/config.yaml`")
    L.append("- Çıxış: `data/processed/04_scores.parquet` (`h3_id` ilə birləşir)\n")

    L.append("## 1. Yaşayış maskası\n")
    rc = cfg["residential"]
    ex = rc["exclude"]
    L.append(f"1. **Əsas şərt.** Hexagonun içində ən azı **{rc['min_buildings']} bina** varsa (binanın daxili nöqtəsinə görə; OSM binaları üstəgəl OSM-də olmayan Overture binaları, docs/11-overture.md) və ya "
             f"`landuse={'|'.join(rc['landuse'])}` poliqonları hexagon sahəsinin ən azı **{rc['min_landuse_share'] * 100:.0f}%**-ni örtürsə.")
    L.append(f"2. **İstisna.** `landuse={'|'.join(ex['landuse'])}` sahənin ≥{ex['min_share'] * 100:.0f}%-ni örtür, yaşayış landuse payından böyükdür "
             f"və hexagonda heç bir yaşayış tipli bina (`building={'|'.join(ex['residential_buildings'])}`) yoxdursa, hexagon yaşayış sayılmır.")
    L.append("\nQalan hexagonlarda bütün ballar `null` saxlanılır, yalnız `is_residential=false` yazılır. "
             "Bakıda binaların 70%-i `building=yes`-dir, ona görə istisna yalnız açıq yaşayış tag-ı olan binalarla ləğv olunur.\n")
    by_b = (out["n_buildings"] >= rc["min_buildings"])
    base = by_b | out["residential_landuse"]
    L.append("| | Hexagon | % |")
    L.append("|---|---:|---:|")
    for label, m in [("Bina şərti", by_b), ("landuse şərti", out["residential_landuse"]),
                     ("Əsas şərt (ən azı biri)", base), ("Qeyri-yaşayış landuse istisnası", out["excluded_nonres"]),
                     ("**Yaşayış**", out["is_residential"])]:
        L.append(f"| {label} | {int(m.sum()):,} | {m.mean() * 100:.1f} |")
    L.append(f"| Yaşayış deyil | {int((~out['is_residential']).sum()):,} | {(~out['is_residential']).mean() * 100:.1f} |")
    reg = df.assign(r=out["is_residential"]).groupby("region")["r"].agg(["sum", "count"])
    L.append("\nƏrazi üzrə: " + "; ".join(f"{k}: {int(v['sum']):,} / {int(v['count']):,} ({v['sum'] / v['count'] * 100:.1f}%)" for k, v in reg.iterrows()) + ".")
    L.append(f"Binalar: OSM {int(out['n_buildings_osm'].sum()):,}, Overture-dən əlavə {int(out['n_buildings_overture'].sum()):,}. "
             "OSM-də bina örtüyü zəifdir (01-data-audit), Overture (Microsoft ML Buildings) bu boşluğun bir hissəsini doldurur.\n")

    L.append("## 2. Normallaşdırma (məsafə azalması)\n")
    tau, cn, mx = sc["decay_tau_min"], sc["count"], sc["mix"]
    L.append("9-cu mərhələdən bəri plato (≤tam → 100) yoxdur, bal piyada vaxtı ilə davamlı azalır:\n")
    L.append("```\nvaxt balı = 100 × exp(−t / τ)        t: piyada dəqiqə; 60 dəqiqədən uzaq (NaN) → 0\n"
             "say balı  = 100 × (1 − exp(−n / k))   n: " + f"{cn['window_min']}" + " dəqiqədə əlçatan obyekt sayı\n"
             f"qarışıq   = vaxt × {mx['time']} + say × {mx['count']}\n```\n")
    ed, dl, nz, bf = sc["education"], sc["daily"], sc["noise"], sc["transport"]["bus_factor"]
    L.append("| Komponent | Giriş | τ | k | Qayda |")
    L.append("|---|---|---:|---:|---|")
    L.append(f"| Metro | `metro_min` | {tau['metro']} | — | vaxt balı |")
    L.append(f"| Avtobus | `bus_stop_min` | {tau['bus_stop']} | — | vaxt balı |")
    L.append(f"| **Nəqliyyat** | metro, avtobus | | | max(metro, avtobus × {bf}) |")
    for c, lbl in [("school", "Məktəb"), ("kindergarten", "Bağça"), ("market", "Market"), ("pharmacy", "Aptek"), ("clinic", "Poliklinika")]:
        k = cn["k"].get(c)
        rule = "qarışıq" if k is not None else "yalnız vaxt balı"
        L.append(f"| {lbl} | `{c}_min`" + (f", `{c}_n{cn['window_min']}`" if k is not None else "") + f" | {tau[c]} | {k if k is not None else '—'} | {rule} |")
    L.append(f"| **Təhsil** | {', '.join(ed['categories'])} | | | ortalama |")
    L.append(f"| **Gündəlik ehtiyac** | {', '.join(dl['categories'])} | | | ortalama |")
    L.append(f"| **Yaşıllıq (park)** | `park_large_min` | {tau['park']} | — | yalnız ≥{cfg['park']['min_area_ha']} ha parklar, vaxt balı |")
    for i, (k, v) in enumerate(nz["sources"].items()):
        L.append(f"| {'**Səs-küy**' if i == 0 else ''} | `noise_{k}_m` | {v['tau_m']} m | — | `{v['tag']}={' / '.join(v['values'])}` xəttinə düz məsafə, `100 × (1 − exp(−d / τ))` |")
    L.append("| | | | | səs-küy = mənbələr üzrə ən aşağı bal; `noise_source` — həmin mənbə |")
    L.append("\nNümunə: metro 5 dəq → " + f"{100 * np.exp(-5 / tau['metro']):.0f}, 12 dəq → {100 * np.exp(-12 / tau['metro']):.0f}, 30 dəq → {100 * np.exp(-30 / tau['metro']):.0f}; "
             f"market sayı 8 → {100 * (1 - np.exp(-8 / cn['k']['market'])):.0f}, 24 → {100 * (1 - np.exp(-24 / cn['k']['market'])):.0f}.\n")
    L.append("Nümunə (səs-küy): " + "; ".join(f"{k} 50 m → {100 * (1 - np.exp(-50 / v['tau_m'])):.0f}, 150 m → {100 * (1 - np.exp(-150 / v['tau_m'])):.0f}, 300 m → {100 * (1 - np.exp(-300 / v['tau_m'])):.0f}"
                                         for k, v in nz["sources"].items()) + ".\n")
    L.append("\nSəs-küy mənbələri: " + ", ".join(f"{k} {n:,} seqment" for k, n in n_src.items())
             + (", `tunnel=yes` olanlar çıxarılıb." if nz.get("exclude_tunnel") else "."))
    L.append(f"Nəqliyyat: metrosu olmayan ərazilər avtobusla ən çox {bf * 100:.0f} bal ala bilər. Əmsal `config.yaml`-da `scores.transport.bus_factor`-dadır.")
    L.append("İstilik (LST) və NDVI 5-ci mərhələdədir.\n")

    L.append("## 3. Paylanma (yalnız yaşayış hexagonları)\n")
    L.append(f"Yaşayış hexagonu: {len(res):,}. Son beş sütun hər bal aralığına düşən hexagonların faizidir.\n")
    L.extend(dist_table(out, COMPONENTS))
    L.append("\n### Alt ballar\n")
    L.extend(dist_table(out, SUBSCORES))

    g = df[["h3_id", "raion", "region"]].merge(out, on="h3_id")
    g = g[g["is_residential"]]
    L.append("\n### Rayonlar üzrə median bal (yaşayış hexagonları)\n")
    L.append("| Rayon | Hexagon | " + " | ".join(COMPONENTS.values()) + " |")
    L.append("|---|---:|" + "---:|" * len(COMPONENTS))
    for r, grp in list(g[g["raion"].notna()].groupby("raion")) + [(f"*{k} (bütün)*", v) for k, v in g.groupby("region")]:
        L.append(f"| {r} | {len(grp):,} | " + " | ".join(f"{grp[c].median():.0f}" for c in COMPONENTS) + " |")

    sp = access.sample_points(grid)
    sp = sp[sp["place"].isin(SAMPLES)].set_index("place").reindex(SAMPLES).dropna(subset=["h3_id"]).reset_index()
    s = sp.merge(out, on="h3_id").merge(df[["h3_id", "metro_min", "bus_stop_min", "park_large_min"]], on="h3_id")
    L.append("\n## 4. Nümunə ünvanlar\n")
    L.append("Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.\n")
    L.append("| Yer | Koordinat | h3_id | Yaşayış | " + " | ".join(COMPONENTS.values()) + " | İzah |")
    L.append("|---|---|---|---|" + "---:|" * len(COMPONENTS) + "---|")
    for _, r in s.iterrows():
        vals = " | ".join("—" if pd.isna(r[c]) else f"{r[c]:.0f}" for c in COMPONENTS)
        fmt = lambda v: "60+ dəq" if pd.isna(v) else f"{v:.0f} dəq"
        expl = (f"metro {fmt(r['metro_min'])}, avtobus {fmt(r['bus_stop_min'])}, park ≥0.5 ha {fmt(r['park_large_min'])}, "
                f"magistral/rels {r['noise_dist_m']:.0f} m" if r["is_residential"] else f"{int(r['n_buildings'])} bina")
        L.append(f"| {r['place']} | {r['lat']:.4f}, {r['lon']:.4f} | `{r['h3_id']}` | {'bəli' if r['is_residential'] else 'xeyr'} | {vals} | {expl} |")

    L.append("\n## 5. Məhdudiyyətlər\n")
    L.append("- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.")
    L.append("- Bal BBBike kəsiyi ilə məhdud datadan hesablanıb (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.")
    L.append("- Yaşıllıq hələlik yalnız parka məsafədir. NDVI ilə 500 m radiusda yaşıllıq faizi 5-ci mərhələdə əlavə olunacaq.")
    (DOCS / "04-scores.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

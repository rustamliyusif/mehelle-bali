import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import yaml
from scipy.spatial import cKDTree
from shapely import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changes
from gridlib import RES, cell_km2, cells_at, clusters, disk_cells, disk_sum, load_grid, polygon_share, ring_k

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
    return polygon_share(grid_utm, lu.geometry)


def cell_counts(lat, lon, ids: pd.Series) -> np.ndarray:
    return pd.Series(cells_at(lat, lon), dtype=object).value_counts().reindex(ids, fill_value=0).to_numpy()


def osm_places(types: list[str]) -> pd.DataFrame:
    import osmium

    meta = json.loads((RAW / "meta.json").read_text())
    rows = []
    if meta["source"]["kind"] == "pbf":
        for o in osmium.FileProcessor(str(RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1]), osmium.osm.NODE):
            if o.tags.get("place") in types:
                rows.append((o.tags.get("name"), o.location.lat, o.location.lon))
    return pd.DataFrame(rows, columns=["name", "lat", "lon"])


def cluster_filter(m: pd.DataFrame, grid: gpd.GeoDataFrame, cfg: dict, places: pd.DataFrame) -> pd.DataFrame:
    cc = cfg["cluster"]
    label = clusters(m.loc[m["dense"] & ~m["excluded_nonres"], "h3_id"])
    m["cluster"] = m["h3_id"].map(label)
    near = np.zeros(len(m), dtype=bool)
    if len(places):
        gc = gpd.GeoSeries(gpd.points_from_xy(grid["lon"], grid["lat"]), crs=4326).to_crs(UTM)
        gp = gpd.GeoSeries(gpd.points_from_xy(places["lon"], places["lat"]), crs=4326).to_crs(UTM)
        d, _ = cKDTree(np.c_[gp.x, gp.y]).query(np.c_[gc.x, gc.y])
        near = d <= cc["place_radius_m"]
    g = m.assign(near=near).dropna(subset=["cluster"]).groupby("cluster").agg(
        cells=("h3_id", "size"), buildings=("n_buildings", "sum"), res_buildings=("n_res_buildings", "sum"),
        landuse=("residential_landuse", "any"), near=("near", "any"))
    g["keep"] = ((g["buildings"] >= cc["min_buildings"]) | (g["landuse"] & cc["anchor_landuse"])
                 | (g["res_buildings"] >= cc["anchor_res_buildings"])
                 | (g["near"] & (g["buildings"] >= cc["place_min_buildings"])))
    m["cluster_cells"] = m["cluster"].map(g["cells"]).fillna(0).astype(int)
    m["cluster_buildings"] = m["cluster"].map(g["buildings"]).fillna(0).astype(int)
    m["excluded_isolated"] = m["cluster"].notna() & ~m["cluster"].map(g["keep"]).fillna(False).astype(bool)
    return m


def residential_mask(grid: gpd.GeoDataFrame, cfg: dict, places: pd.DataFrame | None = None) -> pd.DataFrame:
    b = gpd.read_parquet(RAW / "building.parquet", columns=["building", "geometry"])
    ex, dn = cfg["exclude"], cfg["density"]
    ids = grid["h3_id"]
    pts = b.to_crs(UTM).geometry.representative_point().to_crs(4326)
    nb_osm = cell_counts(pts.y, pts.x, ids)
    rb = b["building"].isin(ex["residential_buildings"]).to_numpy()
    nres = cell_counts(pts.y[rb], pts.x[rb], ids)
    extra_path = RAW / "overture" / "buildings_extra.parquet"
    nb_ov = np.zeros(len(grid), dtype=int)
    if extra_path.exists():
        e = gpd.read_parquet(extra_path, columns=["geometry"])
        nb_ov = cell_counts(e.geometry.y, e.geometry.x, ids)
    nb = nb_osm + nb_ov
    km2 = cell_km2(grid)
    k = ring_k(dn["area_km2"], km2)
    gu = grid[["h3_id", "geometry"]].to_crs(UTM)
    res_share = landuse_share(gu, RAW / "residential.parquet", cfg["landuse"])
    non_share = landuse_share(gu, RAW / "landuse_nonres.parquet", ex["landuse"])

    m = pd.DataFrame({"h3_id": ids, "n_buildings": nb, "n_buildings_osm": nb_osm, "n_buildings_overture": nb_ov, "n_res_buildings": nres,
                      "n_buildings_disk": disk_sum(pd.Series(nb, index=ids), ids, k).astype(int),
                      "residential_landuse_share": res_share.round(3), "nonres_landuse_share": non_share.round(3)})
    min_disk = dn["min_buildings_km2"] * disk_cells(k) * km2
    m["building_rule"] = (m["n_buildings"] >= dn["min_cell_buildings"]) & (m["n_buildings_disk"] >= round(min_disk))
    m["residential_landuse"] = m["residential_landuse_share"] >= min(1.0, cfg["min_landuse_ha"] / (km2 * 100))
    m["dense"] = m["building_rule"] | m["residential_landuse"]
    nonres = (m["nonres_landuse_share"] >= ex["min_share"]) & (m["nonres_landuse_share"] > m["residential_landuse_share"]) & (m["n_res_buildings"] == 0)
    m["excluded_nonres"] = m["dense"] & nonres
    m = cluster_filter(m, grid, cfg, osm_places(cfg["cluster"]["place_types"]) if places is None else places)
    keep = m["dense"] & ~m["excluded_nonres"] & ~m["excluded_isolated"]
    around = disk_sum(pd.Series(keep.astype(int).to_numpy(), index=ids), ids, 1)
    m["filled"] = ~keep & ~nonres & (around >= cfg["fill_neighbours"])
    m["is_residential"] = keep | m["filled"]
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


def noise_means(grid: gpd.GeoDataFrame, use: np.ndarray, cfg: dict) -> tuple[pd.Series, pd.Series]:
    layers = {"highway": gpd.read_parquet(RAW / "road.parquet"), "railway": gpd.read_parquet(RAW / "railway.parquet")}
    cells = grid.loc[use, "h3_id"]
    ll = np.array([h3.cell_to_latlng(c) for x in cells for c in h3.cell_to_children(x, cfg["sample_res"])])
    pts = gpd.GeoSeries(gpd.points_from_xy(ll[:, 1], ll[:, 0]), crs=4326).to_crs(UTM).to_numpy()
    per = {}
    for name, src in cfg["sources"].items():
        g = layers[src["tag"]]
        g = g[g[src["tag"]].isin(src["values"])]
        if cfg.get("exclude_tunnel"):
            g = g[g.get("tunnel", pd.Series(index=g.index)).ne("yes")]
        d = np.full(len(pts), np.nan)
        if len(g):
            i, dist = STRtree(g.to_crs(UTM).geometry.to_numpy()).query_nearest(pts, return_distance=True, all_matches=False)
            d[i[0]] = dist
        per[name] = proximity_score(d, src["tau_m"]).to_numpy().reshape(len(cells), -1)
    mean = pd.Series(np.min(list(per.values()), axis=0).mean(axis=1), index=cells.index).reindex(grid.index)
    source = pd.DataFrame({k: v.mean(axis=1) for k, v in per.items()}, index=cells.index).idxmin(axis=1).reindex(grid.index)
    return mean, source


def check_slope(df: pd.DataFrame, cfg: dict) -> float | None:
    if not cfg["enabled"] or "metro_dem_diff" not in df:
        return None
    d = df.loc[df["is_residential"], "metro_dem_diff"]
    share = float((d < cfg["max_diff_min"]).mean())
    print(f"yoxuş yoxlaması: metroya vaxt yaşayış hexagonlarının {100 * share:.2f}%-ində {cfg['max_diff_min']} dəqiqədən az fərqlənir (maks. {d.max():.1f})", flush=True)
    if share < cfg["min_share"]:
        raise SystemExit("iki relyef mənbəyi uyğun gəlmir: config.yaml-da slope.enabled: false edin")
    return share


def main():
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    sc = cfg["scores"]
    grid = load_grid()
    acc = pd.read_parquet(OUT / "03_access.parquet")
    df = grid[["h3_id", "region", "raion"]].merge(acc, on="h3_id")

    mask = residential_mask(grid, cfg["residential"])
    df = df.merge(mask, on="h3_id")
    check_slope(df, cfg["slope"])
    nd, n_src = noise_distance(grid, sc["noise"])
    for k in sc["noise"]["sources"]:
        df[f"noise_{k}_m"] = nd[k].round(1).to_numpy()
    df["noise_dist_m"] = nd.min(axis=1).round(1).to_numpy()
    nscore, nsrc = noise_scores(nd, sc["noise"])
    if changes.on("noise_mean"):
        nscore, nsrc = noise_means(grid, df["is_residential"].to_numpy(), sc["noise"])

    out = pd.DataFrame({"h3_id": df["h3_id"], "is_residential": df["is_residential"],
                        "n_buildings": df["n_buildings"], "n_buildings_osm": df["n_buildings_osm"],
                        "n_buildings_overture": df["n_buildings_overture"], "n_res_buildings": df["n_res_buildings"],
                        "residential_landuse": df["residential_landuse"],
                        "residential_landuse_share": df["residential_landuse_share"],
                        "nonres_landuse_share": df["nonres_landuse_share"], "building_rule": df["building_rule"],
                        "excluded_nonres": df["excluded_nonres"], "excluded_isolated": df["excluded_isolated"], "filled": df["filled"]})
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
    out.to_parquet(OUT / "04_scores.parquet", index=False, compression="zstd")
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
    ex, dn, cc = rc["exclude"], rc["density"], rc["cluster"]
    km2 = cell_km2(grid)
    k = ring_k(dn["area_km2"], km2)
    need = round(dn["min_buildings_km2"] * disk_cells(k) * km2)
    L.append(f"Hədlər sahəyə görə verilib (bina/km², ha), ona görə hexagon ölçüsündən asılı deyil. Hazırkı hexagon {km2:.4f} km²-dir (res {RES}).\n")
    L.append(f"1. **Sıxlıq.** Hexagonda ən azı {dn['min_cell_buildings']} bina var və {k}-halqalı ətrafında ({disk_cells(k)} hexagon, {disk_cells(k) * km2:.2f} km²) "
             f"ən azı **{need} bina** var ({dn['min_buildings_km2']} bina/km²). Binalar: OSM üstəgəl OSM-də olmayan Overture binaları (docs/11-overture.md).")
    L.append(f"2. **Landuse.** Və ya `landuse={'|'.join(rc['landuse'])}` hexagonun ən azı **{rc['min_landuse_ha']} ha**-nı örtür (hexagonun {min(1, rc['min_landuse_ha'] / km2 / 100) * 100:.0f}%-i).")
    L.append(f"3. **Qeyri-yaşayış istisnası.** `landuse={'|'.join(ex['landuse'])}` hexagonun ≥{ex['min_share'] * 100:.0f}%-ni örtür, yaşayış landuse payından böyükdür "
             f"və hexagonda yaşayış tipli bina (`building={'|'.join(ex['residential_buildings'])}`) yoxdursa, hexagon çıxarılır.")
    L.append(f"4. **Təcrid süzgəci.** Qonşu hexagonlar klasterlərə birləşdirilir. Klaster yalnız bu şərtlərdən biri ödənəndə qalır: ≥{cc['min_buildings']} bina; içində yaşayış landuse-u; "
             f"≥{cc['anchor_res_buildings']} yaşayış tipli bina; OSM `place` nöqtəsindən ≤{cc['place_radius_m']} m məsafədə və ≥{cc['place_min_buildings']} bina.")
    L.append(f"5. **Boşluq doldurma.** 6 qonşusundan ən azı {rc['fill_neighbours']}-i yaşayış olan hexagon (həyət, küçə) da yaşayış sayılır, qeyri-yaşayış landuse-u üstün deyilsə.")
    L.append("\nTəcrid süzgəci 40 nümunənin peyk şəkli ilə yoxlanıb (docs/13-res10.md): kiçik, təsdiqlənməmiş klasterlər ferma, yarımstansiya, həbsxana və ya Overture-in boş torpaqda səhv tapdığı binalardır. "
             "Qalan hexagonlarda bütün ballar `null` saxlanılır, yalnız `is_residential=false` yazılır.\n")
    base = out["building_rule"] | out["residential_landuse"]
    L.append("| | Hexagon | % |")
    L.append("|---|---:|---:|")
    for label, m in [("Sıxlıq şərti", out["building_rule"]), ("landuse şərti", out["residential_landuse"]),
                     ("Əsas şərt (ən azı biri)", base), ("Qeyri-yaşayış landuse istisnası", out["excluded_nonres"]),
                     ("Təcrid süzgəci ilə çıxan", out["excluded_isolated"]), ("Boşluq doldurma ilə əlavə olunan", out["filled"]),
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
    if changes.on("noise_mean"):
        L.append(f"\nSəs-küy balı hexagonun içində bərabər paylanmış {7 ** (nz['sample_res'] - RES)} nöqtədə hesablanır və ortası götürülür. `noise_*_m` sütunları mərkəzdən məsafədir.")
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
    (DOCS / "04-scores.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

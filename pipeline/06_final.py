import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from api.places import PlaceFinder
from api.store import blend_parts

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changes
from nonres import NON
from gridlib import RES, cell_km2, cells_at, disk_cells, disk_sum, load_grid, reliability_rule

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
UTM = 32639

CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
FC = CFG["final"]

spec = importlib.util.spec_from_file_location("fetch", ROOT / "pipeline" / "01_fetch_osm.py")
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)
spec = importlib.util.spec_from_file_location("sat", ROOT / "pipeline" / "05_satellite.py")
sat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sat)

COMP_COLS = {"transport": "transport_score", "education": "education_score", "daily": "daily_score",
             "green": "green_score", "noise": "noise_score", "heat": "heat_score"}
COMP_LABELS = {"transport": "Nəqliyyat", "education": "Təhsil", "daily": "Gündəlik ehtiyac",
               "green": "Yaşıllıq", "noise": "Səs-küy", "heat": "İstilik"}
NOISE_AZ = {"motorway_trunk": "magistral yol", "primary": "əsas küçə", "railway": "dəmiryolu"}
RELIABILITY_AZ = {"high": "yüksək", "medium": "orta", "low": "aşağı"}


def place_points(meta: dict) -> pd.DataFrame:
    import osmium
    from osmium.geom import WKBFactory
    from shapely import wkb

    rows = []
    types = set(FC["place_types"])
    fab = WKBFactory()

    def add(tags, lon, lat):
        t = tags.get("place")
        nm = tags.get("name:az") or tags.get("name")
        if t in types and nm:
            rows.append({"place": nm.strip(), "place_type": t, "lon": lon, "lat": lat})

    class P(osmium.SimpleHandler):
        def node(self, n):
            add(n.tags, n.location.lon, n.location.lat)

        def area(self, a):
            if a.tags.get("place") not in types:
                return
            try:
                p = wkb.loads(fab.create_multipolygon(a), hex=True).representative_point()
            except Exception:
                return
            add(a.tags, p.x, p.y)

    P().apply_file(str(fetch.PBF_DIR / meta["source"]["url"].rsplit("/", 1)[1]), locations=True, idx="flex_mem")
    return pd.DataFrame(rows)


def place_names(grid: gpd.GeoDataFrame, meta: dict) -> tuple[pd.Series, pd.Series, pd.Series]:
    if meta["source"]["kind"] != "pbf":
        empty = pd.Series(None, index=grid.index, dtype=object)
        return empty, empty, empty
    rows = place_points(meta)
    pl = gpd.GeoDataFrame(rows, geometry=gpd.points_from_xy(rows["lon"], rows["lat"]), crs=4326).to_crs(UTM)
    centers = gpd.GeoDataFrame(geometry=gpd.points_from_xy(grid.lon, grid.lat), crs=4326).to_crs(UTM)
    j = gpd.sjoin_nearest(centers, pl[["place", "geometry"]], distance_col="place_dist_m")
    j = j[~j.index.duplicated()]
    rc = CFG["reverse"]
    finder = PlaceFinder(rows["place"].tolist(), rows["place_type"].tolist(), rows["lat"].to_numpy(), rows["lon"].to_numpy(),
                         rc["neighbourhood_types"], rc["neighbourhood_radius_m"])
    hood = [(lambda f: f[0] if f else None)(finder.nearest(la, lo)) for la, lo in zip(grid.lat, grid.lon)]
    return j["place"].reindex(centers.index), j["place_dist_m"].reindex(centers.index), pd.Series(hood, index=grid.index, dtype=object)


def reliability(grid: gpd.GeoDataFrame, n_buildings: pd.Series, n_buildings_osm: pd.Series | None = None) -> pd.DataFrame:
    rc = FC["reliability"]
    cells = []
    for c in rc["poi_categories"]:
        path = RAW / "poi" / f"{c}.parquet"
        g = gpd.read_parquet(path if path.exists() else RAW / f"{c}.parquet")
        pts = g.to_crs(UTM).geometry.representative_point().to_crs(4326)
        cells += cells_at(pts.y, pts.x)
    ids, rule = grid["h3_id"], reliability_rule(cell_km2(grid))
    k, hi, md = rule["k"], rule["high"], rule["medium"]
    p_ring = disk_sum(pd.Series(cells).value_counts(), ids, k).astype(int)
    b_ring = disk_sum(pd.Series(n_buildings.to_numpy(), index=ids), ids, k).astype(int)
    b_med = b_ring
    if n_buildings_osm is not None and rc["medium"].get("buildings_source", "all") == "osm":
        b_med = disk_sum(pd.Series(n_buildings_osm.to_numpy(), index=ids), ids, k).astype(int)
    level = np.where((b_ring >= hi["min_buildings"]) & (p_ring >= hi["min_poi"]), "high",
                     np.where((b_med >= md["min_buildings"]) | (p_ring >= md["min_poi"]), "medium", "low"))
    return pd.DataFrame({"h3_id": ids, "buildings_ring": b_ring, "buildings_ring_osm": b_med, "poi_ring": p_ring, "reliability": level})


OVER_HOUR = 61
NO_METRO = "Sumqayıt"
NO_METRO_CODE = -2
NO_METRO_TEXT = "Sumqayıtda metro yoxdur, bal avtobus dayanacağına görə hesablanır"


def minutes(v: float) -> int:
    return OVER_HOUR if pd.isna(v) or v > 60 else max(1, round(v))


def fmt_min(m: int) -> str:
    return "60+ dəq" if m == OVER_HOUR else f"{m} dəq"


def facts(r) -> dict:
    ed_w = CFG["scores"]["count"]["window_min"]
    name = r.get("metro_name")
    noise = r.get("noise_source")
    return {
        "metro": NO_METRO_CODE if r["region"] == NO_METRO else minutes(r["metro_min"]) if pd.notna(r["metro_min"]) else None,
        "metro_name": name if isinstance(name, str) and name and r["region"] != NO_METRO else None,
        "bus": minutes(r["bus_stop_min"]),
        "schools": int(r[f"school_n{ed_w}"]),
        "kindergartens": int(r[f"kindergarten_n{ed_w}"]),
        "school": minutes(r["school_min"]),
        "markets": int(r[f"market_n{ed_w}"]),
        "pharmacies": int(r[f"pharmacy_n{ed_w}"]),
        "clinic": minutes(r["clinic_min"]),
        "park": minutes(r["park_large_min"]),
        "ndvi": f"{round(r['ndvi_ring'], 2) + 0.0:.2f}" if pd.notna(r["ndvi_ring"]) else None,
        "noise": noise if pd.notna(noise) else None,
        "noise_m": int(round(r[f"noise_{noise}_m"], -1)) if pd.notna(noise) else None,
        "lst": f"{r['lst_c_ring']:.1f}" if pd.notna(r["lst_c_ring"]) else None,
        "lst_est": bool(r.get("lst_filled", False)) and pd.notna(r["lst_c_ring"]),
    }


def explain(r) -> list[str]:
    f = facts(r)
    ed_w = CFG["scores"]["count"]["window_min"]
    out = []
    if f["metro"] == NO_METRO_CODE:
        out.append(NO_METRO_TEXT)
    elif f["metro"] is None:
        out.append("Metroya piyada 60 dəqiqədən çox")
    else:
        out.append(f"{f['metro_name']} metrosuna {fmt_min(f['metro'])} piyada" if f["metro_name"] else f"Metroya {fmt_min(f['metro'])} piyada")
    out.append(f"Avtobus dayanacağına {fmt_min(f['bus'])}")
    out.append(f"{ed_w} dəqiqədə {f['schools']} məktəb, {f['kindergartens']} bağça; ən yaxın məktəb {fmt_min(f['school'])}")
    out.append(f"{ed_w} dəqiqədə {f['markets']} market, {f['pharmacies']} aptek; poliklinikaya {fmt_min(f['clinic'])}")
    out.append(f"Ən yaxın böyük park (≥{CFG['park']['min_area_ha']} ha) {fmt_min(f['park'])}")
    if f["ndvi"] is not None:
        out.append(f"Ətrafın yaşıllıq indeksi (NDVI) {f['ndvi']}")
    if f["noise"] is not None:
        out.append(f"Ən yaxın səs-küy mənbəyi: {NOISE_AZ.get(f['noise'], f['noise'])}, {f['noise_m']} m")
    out.append(f"Ətrafın yay səth temperaturu {f['lst']}°C{' (təxmini)' if f['lst_est'] else ''}" if f["lst"] is not None else "Səth temperaturu: data yoxdur")
    return out


def overture_stats() -> dict:
    p = RAW / "poi" / "stats.json"
    return json.loads(p.read_text()) if p.exists() else {"enabled": False}


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    grid = load_grid()
    acc = pd.read_parquet(OUT / "03_access.parquet")
    s4 = pd.read_parquet(OUT / "04_scores.parquet")
    s5 = sat.add_scores(pd.read_parquet(OUT / "05_satellite.parquet"), sat.smooth_k(cell_km2(grid)))
    if "lst_filled" not in s5:
        s5["lst_filled"] = False

    df = grid[["h3_id", "lat", "lon", "region", "raion"]].merge(acc.drop(columns="metro_dem_diff", errors="ignore"), on="h3_id")
    df = df.merge(s4.drop(columns=["green_score"]), on="h3_id")
    df = df.merge(s5[["h3_id", "ndvi_ring", "lst_c_ring", "park_score", "ndvi_score", "green_score", "heat_score", "lst_filled"]], on="h3_id")
    df["place"], df["place_dist_m"], df["neighbourhood"] = place_names(grid, meta)
    df = df.merge(reliability(grid, s4["n_buildings"], s4.get("n_buildings_osm")), on="h3_id")

    w = pd.Series(FC["weights"], dtype=float)
    S = df[[COMP_COLS[k] for k in w.index]].to_numpy()
    avail = ~np.isnan(S)
    W = np.where(avail, w.to_numpy(), 0.0)
    wsum = W.sum(axis=1)
    mean, final, _ = blend_parts(S, W, FC.get("weakest", {"enabled": False}))
    df["nonres"] = df["is_residential"] & df["h3_id"].isin(hidden())
    df["is_residential"] &= ~df["nonres"]
    res = df["is_residential"].to_numpy()
    final = np.where(res & (wsum > 0), final, np.nan)
    df["final_score"] = np.round(final, 1)
    df["weakest_penalty"] = np.where(res & (wsum > 0), np.round(np.maximum(mean - final, 0), 1), np.nan)
    for i, k in enumerate(w.index):
        df[f"w_{k}"] = np.where(res, np.round(np.where(wsum > 0, W[:, i] / np.where(wsum > 0, wsum, 1) * 100, 0), 1), np.nan)
    df["missing_components"] = [[COMP_LABELS[k] for k, a in zip(w.index, row) if not a] if r else []
                                for row, r in zip(avail, res)]
    df["is_estimate"] = res & df["reliability"].isin(FC["reliability"]["estimate_levels"]).to_numpy()
    df["explanations"] = [explain(r) if r["is_residential"] or r["nonres"] else [] for _, r in df.iterrows()]
    df["explanation_text"] = [" · ".join(e) for e in df["explanations"]]

    osm_date = meta["source"].get("data_timestamp") or meta["fetched_at"]
    period = ", ".join(f"{a}–{b}" for a, b in sat.summers())
    ov = overture_stats()
    ov_txt = (f"; Overture Maps {ov['release']} (places CDLA-Permissive-2.0, Apache-2.0, CC0-1.0; buildings ODbL-1.0: OpenStreetMap, Microsoft)"
              if ov.get("enabled") else "")
    more = ov.get("enriched", {}).get("by_source", {})
    if more:
        ov_txt += "; opendata.az (Elm və Təhsil Nazirliyi CC0, Ekologiya və Təbii Sərvətlər Nazirliyi CC-BY)"
    if CFG["slope"]["enabled"] and "metro_dem_diff" in acc:
        ov_txt += "; relyef Copernicus DEM GLO-90"
    df["sources"] = (f"OSM ({meta['source']['name']}, {osm_date}){ov_txt}; Sentinel-2 L2A NDVI və Landsat C2 L2 LST "
                     f"({period}, Microsoft Planetary Computer); sərhəd {meta['boundary']['name']}")
    df["heat_estimated"] = res & df["lst_filled"].to_numpy() & df["heat_score"].notna().to_numpy()
    df["methods"] = ",".join(changes.active())
    df["computed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")

    cols = (["h3_id", "lat", "lon", "region", "raion", "place", "place_dist_m", "neighbourhood", "metro_name", "is_residential", "nonres", "final_score", "weakest_penalty", "is_estimate", "reliability",
             "buildings_ring", "poi_ring"] + [COMP_COLS[k] for k in w.index] + [f"w_{k}" for k in w.index]
            + ["missing_components", "explanations", "explanation_text", "heat_estimated", "methods", "sources", "computed_at"])
    df[cols].to_parquet(OUT / "06_final.parquet", index=False, compression="zstd")
    write_doc(df, w, cell_km2(grid))


def hidden() -> list[str]:
    if not changes.on("nonres_hide"):
        return []
    d = pd.read_parquet(OUT / "nonres.parquet", columns=["h3_id", "group"])
    return d.loc[d["group"].eq(NON), "h3_id"].tolist()


def write_doc(df: pd.DataFrame, w: pd.Series, km2: float):
    r = df[df["is_residential"]].copy()
    r["where"] = r["raion"].fillna("—")
    L = ["# 06 — Yekun bal və izahlar\n"]
    L.append(f"- Hesablama tarixi (UTC): {df['computed_at'].iloc[0]}")
    L.append(f"- Mənbələr: {df['sources'].iloc[0]}")
    L.append("- Çıxış: `data/processed/06_final.parquet`; çəkilər və hədlər `pipeline/config.yaml`-da\n")

    L.append("## 1. Düstur\n")
    L.append("Bal yalnız yaşayış hexagonlarına verilir (04-scores). Default çəkilər:\n")
    L.append("| Komponent | Sütun | Çəki |")
    L.append("|---|---|---:|")
    for k, v in w.items():
        src = "bu addım (aşağıda)" if k in ("green", "heat") else "`04_scores`"
        L.append(f"| {COMP_LABELS[k]} | {src}.`{COMP_COLS[k]}` | {v:.0f} |")
    wk = FC.get("weakest", {"enabled": False})
    L.append("\n```\nortalama = Σ (bal_i × çəki_i) / Σ çəki_i,   cəm yalnız bal_i null olmayan komponentlər üzrə")
    if wk.get("enabled"):
        L.append(f"zəif     = ən aşağı {wk['n']} komponentin (çəkisi > 0, null deyil) sadə ortalaması")
        L.append(f"yekun    = {1 - wk['share']:.2f} × ortalama + {wk['share']:.2f} × zəif")
    else:
        L.append("yekun    = ortalama")
    L.append("```\n")
    if wk.get("enabled"):
        L.append(f"Ən zəif komponentlər əlavəsi (`final.weakest`) bir pis komponentin balı hiss olunacaq qədər aşağı salmasını təmin edir: "
                 f"məsələn, səs-küy 0 olsa, yekun bal ən çoxu {1 - wk['share']:.2f} × ortalama + {wk['share'] / wk['n']:.2f} × (ikinci ən zəif komponent) olur, "
                 f"halbuki adi ortalamada səs-küy yalnız {w['noise'] / w.sum() * 100:.0f}% çəki daşıyır. `enabled: false` ilə söndürülür.\n")
    L.append("Bir komponent `null`-dursa (məsələn, LST yoxdur), onun çəkisi qalan komponentlərə öz çəkilərinə mütənasib paylanır. "
             "Komponent `missing_components` sütununda \"data yoxdur\" kimi göstərilir. `w_*` sütunları hər hexagonda faktiki istifadə olunan çəkiləri faizlə saxlayır. "
             "Çəkiləri istifadəçi dəyişəndə eyni düstur API və ya frontend-də tətbiq olunur.\n")
    sc, k = sat.SAT["scores"], sat.smooth_k(km2)
    gw = sc["green_weights"]
    L.append(f"**Peyk balları.** `05_satellite`-in NDVI və LST-si əvvəlcə hexagon və {k}-halqalı qonşuları üzrə ortalanır ({disk_cells(k)} hexagon, {disk_cells(k) * km2:.2f} km², təxminən {(disk_cells(k) * km2 / 3.1416) ** 0.5 * 1000:.0f} m radius). "
             "Datası olmayan qonşular hesabdan çıxarılır, öz datası olmayan hexagon isə boş qalır. Beləliklə bal bir damı yox, ətrafı göstərir.\n")
    L.append(f"- İstilik balı: LST ≤{sc['lst']['full_c']}°C → 100, ≥{sc['lst']['zero_c']}°C → 0, aralıqda xətti. Hədlərin mənbəyi: {sc['lst']['basis']}. Hədlər sabitdir.")
    L.append(f"- NDVI balı: NDVI ≤{sc['ndvi']['zero']} → 0, ≥{sc['ndvi']['full']} → 100. Yaşıllıq balı = park balı × {gw['park']} + NDVI balı × {gw['ndvi']}.\n")
    miss = r["missing_components"].map(len) > 0
    L.append(f"Ən azı bir komponenti olmayan yaşayış hexagonu: {int(miss.sum()):,} ("
             + ", ".join(f"{k}: {v:,}" for k, v in pd.Series([x for m in r['missing_components'] for x in m]).value_counts().items())
             + "). Bu hexagonlarda çatışmayan komponentin çəkisi qalan komponentlərə paylanır.\n")

    if df["nonres"].any():
        L.append(f"Bal verilməyən qeyri-yaşayış hexagonu (`nonres`): {int(df['nonres'].sum()):,}. Üsul: docs/24-nonresidential.md.\n")
    if df["heat_estimated"].any():
        L.append(f"İstiliyi təxmini olan yaşayış hexagonu (`heat_estimated`): {int(df['heat_estimated'].sum()):,}. Üsul: docs/05-satellite.md.\n")

    rc, rule = FC["reliability"], reliability_rule(km2)
    L.append("## 2. Etibarlılıq\n")
    L.append(f"Hexagon və onun {rule['k']} halqalı qonşuluğu (cəmi {rule['cells']} hexagon, {rule['area_km2']:.2f} km²) üzrə bina sayı və POI sayı "
             f"(POI: {', '.join(rc['poi_categories'])}). Hədlər `config.yaml`-da km²-ə görə verilib, burada qonşuluğun sahəsinə vurulub:\n")
    L.append(f"- **high**: ≥{rule['high']['min_buildings']} bina ({rc['high']['min_buildings_km2']}/km²) **və** ≥{rule['high']['min_poi']} POI ({rc['high']['min_poi_km2']}/km²)")
    L.append(f"- **medium**: ≥{rule['medium']['min_buildings']} bina ({rc['medium']['min_buildings_km2']}/km²) **və ya** ≥{rule['medium']['min_poi']} POI ({rc['medium']['min_poi_km2']}/km²)"
             + (" (bu şərtdə yalnız OSM binaları sayılır: Overture binaları harada insan yaşadığını göstərir, POI datasının tam olduğunu yox; "
                "çox binası olub POI-si olmayan hexagon `low` qalır)" if rc["medium"].get("buildings_source") == "osm" else ""))
    L.append("- **low**: qalanları")
    L.append("\nHəddlər res 9-dakı hədlərin (7 hexagon, 0.78 km²: 30 bina və 10 POI; 7 bina və ya 3 POI) sıxlığa çevrilmiş qarşılığıdır. "
             f"`{', '.join(rc['estimate_levels'])}` səviyyəli hexagonlarda `is_estimate=true` yazılır və bal \"təxmini\" kimi göstərilməlidir. "
             "Aşağı etibarlılıq yerin pis olduğunu yox, OSM-də az xəritələndiyini göstərir.\n")
    t = r.groupby("reliability").agg(n=("h3_id", "size"), med=("final_score", "median"))
    L.append("| Etibarlılıq | Yaşayış hexagonu | % | Yekun bal median |")
    L.append("|---|---:|---:|---:|")
    for lvl in ["high", "medium", "low"]:
        if lvl in t.index:
            L.append(f"| {lvl} ({RELIABILITY_AZ[lvl]}) | {int(t.loc[lvl, 'n']):,} | {t.loc[lvl, 'n'] / len(r) * 100:.1f} | {t.loc[lvl, 'med']:.0f} |")

    L.append("\n## 3. Paylanma və rayonlar\n")
    q = r["final_score"].quantile([0.1, 0.25, 0.5, 0.75, 0.9])
    L.append(f"Yaşayış hexagonları ({len(r):,}): orta {r['final_score'].mean():.1f}, p10 {q[0.1]:.0f}, p25 {q[0.25]:.0f}, "
             f"median {q[0.5]:.0f}, p75 {q[0.75]:.0f}, p90 {q[0.9]:.0f}.\n")
    L.append("| Rayon | Yaşayış hexagonu | Yekun bal median | p25 | p75 | Təxmini % | " + " | ".join(COMP_LABELS[k] for k in w.index) + " |")
    L.append("|---|---:|---:|---:|---:|---:|" + "---:|" * len(w))
    raions = sorted(r[r["raion"].notna()].groupby("raion"), key=lambda x: -x[1]["final_score"].median())
    for name, g in raions + [(f"*{k} (bütün)*", v) for k, v in r.groupby("region")]:
        L.append(f"| {name} | {len(g):,} | {g['final_score'].median():.0f} | {g['final_score'].quantile(0.25):.0f} | "
                 f"{g['final_score'].quantile(0.75):.0f} | {g['is_estimate'].mean() * 100:.0f} | "
                 + " | ".join(f"{g[COMP_COLS[k]].median():.0f}" for k in w.index) + " |")
    L.append("\nRayon sütunu yalnız OSM-də poliqonu tam olan 5 rayon üçün doludur (02-h3-grid). Qalanları üçün aşağıdakı cədvəllərdə "
             "hexagona ən yaxın OSM yaşayış məntəqəsi (`place` nöqtəsi) və ona məsafə göstərilir. "
             "Mərkəzdə belə nöqtələr seyrəkdir, ona görə bu ad yalnız istiqamət üçündür. Hexagonu əhatə edən məhəllə/qəsəbə `neighbourhood` sütunundadır, izahda ən yaxın metronun adı (`metro_name`) göstərilir, kartdakı dəqiq yer adı isə API-də lokal reverse geocoding ilə seçilir (07-api).\n")

    def top_table(sub: pd.DataFrame, title: str):
        L.append(f"### {title}\n")
        L.append("| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | " + " | ".join(COMP_LABELS[k] for k in w.index) + " | İzah |")
        L.append("|---:|---|---|---|---|---:|---|" + "---:|" * len(w) + "---|")
        for i, (_, x) in enumerate(sub.iterrows(), 1):
            comps = " | ".join("—" if pd.isna(x[COMP_COLS[k]]) else f"{x[COMP_COLS[k]]:.0f}" for k in w.index)
            est = " (təxmini)" if x["is_estimate"] else ""
            L.append(f"| {i} | `{x['h3_id']}` | {x['where']} | {x['region']} | {x['place'] or '—'} ({x['place_dist_m'] / 1000:.1f} km) | {x['final_score']:.1f}{est} | "
                     f"{x['reliability']} | {comps} | {'; '.join(x['explanations'])} |")
        L.append("")

    top_table(r.sort_values("final_score", ascending=False).head(10), "Ən yüksək 10 yaşayış hexagonu")
    low = r.sort_values("final_score", ascending=True).head(10)
    top_table(low, "Ən aşağı 10 yaşayış hexagonu")
    n_far = int(((low["transport_score"] == 0) & (low["daily_score"] < 5)).sum())
    L.append(f"Maska 9-cu mərhələdə gücləndirilib (04-scores, 09-validation): yaşayış landuse-u hexagonun ≥{CFG['residential']['min_landuse_ha']} ha-nı örtməli, "
             "qeyri-yaşayış landuse-u üstün olan və ya təcrid olunmuş kiçik bina klasterləri çıxarılır. "
             f"İndi ən aşağı 10 hexagonun {n_far}-də nəqliyyat 0, gündəlik ehtiyac 5-dən azdır: bunlar şəhərdən uzaq, "
             "şose kənarındakı kənd və qəsəbə hissələridir. Bal həm real uzaqlığı, həm də həmin ərazilərdə OSM-də məktəb, market və dayanacaq azlığını əks etdirir.\n")

    L.append("## 4. Qeydlər\n")
    L.append("- İzahlar hər hexagon üçün `explanations` (siyahı) və `explanation_text` sütunlarındadır. Dəqiqələr yuvarlaqlaşdırılıb, 60 dəqiqədən uzaq olanlar \"60+ dəq\" yazılır.")
    L.append("- Hər sətirdə `sources` (data mənbəyi və tarixi) və `computed_at` var. Bunlar CLAUDE.md-dəki \"hər balın yanında mənbə və tarix\" tələbi üçündür.")
    (DOCS / "06-final.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

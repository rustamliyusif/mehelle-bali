import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import UTM, cell_km2, cells_at, disk_sum, load_grid, reliability_rule  # noqa: E402

RAW = ROOT / "data" / "raw"
SRC = RAW / "enrich"
PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "enriched"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
EC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())
FOUR = ["Maştağa", "Bilgəh", "Nardaran", "Novxanı"]
CAT_AZ = {"school": "məktəb", "kindergarten": "bağça", "market": "market", "pharmacy": "aptek", "clinic": "klinika/poliklinika", "park": "park", "metro": "metro", "bus_stop": "dayanacaq"}
SRC_AZ = {"eco_ministry": "Ekologiya Nazirliyi nöqtələri", "edu_ministry": "Təhsil Nazirliyi siyahıları", "itsda": "İTSDA klinikaları", "tebib": "TƏBİB müəssisələri",
          "overture_low": "Overture 0.4–0.6", "overture_name": "Overture ≥0.6, addan tapılan"}
LAYER_AZ = {"university": "Universitet/kollec", "hospital": "Xəstəxana", "cafe": "Kafe/restoran", "gym": "İdman zalı", "bank": "Bank/ATM", "parking": "Parkinq", "playground": "Uşaq meydançası"}
FAR_AZ = {"cycleway": "Velosiped yolu", "coastline": "Dəniz sahili", "industrial": "Sənaye zonası", "oil": "Neft mədəni/quyu", "landfill": "Zibillik", "powerline": "Yüksək gərginlik xətti (≥110 kV)"}
VAR_AZ = {"rich": "Yeni POI-lər", "slope": "Yoxuşa görə piyada vaxtı", "rich_slope": "Yeni POI + yoxuş", "daily_plus": "Kafe, bank, idman (gündəlik ehtiyaca 20%)",
          "nuisance": "Mənfi amillər (səs-küy balına)", "canopy": "Ağac örtüyü (yaşıllığa 20%)", "layers_all": "Üç yeni qat birlikdə", "everything": "Hamısı birlikdə"}


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}%"


def labels() -> pd.DataFrame:
    return pd.read_csv(ROOT / "pipeline" / "enrich_labels.csv")


def label_line(d: pd.DataFrame) -> str:
    n = d["label"].value_counts()
    return f"{n.get('correct', 0)} düzgün, {n.get('wrong', 0)} səhv, {n.get('unclear', 0)} qeyri-müəyyən ({len(d)} nümunə)"


def by_place(sim: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    units = pd.read_parquet(PROC / "places.parquet")
    cells = pd.read_parquet(PROC / "place_cells.parquet")
    d = sim[sim["residential"]].merge(cells, on="h3_id")
    keep = CFG["places"]["max_low_share"]
    g = d[d["place"] >= 0].groupby("place")
    t = pd.DataFrame({"cells": g.size(), **{f"low_{k}": g[f"{k}_rel"].apply(lambda s: float((s == "low").mean())) for k in ("base", "rich", "alt")},
                      **{f"n_{k}": g[f"{k}_rel"].apply(lambda s: int((s == "low").sum())) for k in ("base", "rich", "alt")}})
    t = units[["label", "raion", "kind", "page"]].join(t, how="inner")
    for k in ("rich", "alt"):
        t[f"gain_{k}"] = (t["low_base"] > keep) & (t[f"low_{k}"] <= keep)
    r = d.groupby("raion").agg(n=("h3_id", "size"), base=("base_rel", lambda s: int((s == "low").sum())), rich=("rich_rel", lambda s: int((s == "low").sum())), alt=("alt_rel", lambda s: int((s == "low").sum())))
    r["label"] = units["label"].reindex(r.index)
    return t, r


def alt_reliability(sim: pd.DataFrame, grid: gpd.GeoDataFrame) -> np.ndarray:
    ids = grid["h3_id"]
    rule = reliability_rule(cell_km2(grid))
    cells = []
    for c in ["university", "hospital", "cafe", "gym", "bank"]:
        g = gpd.read_parquet(SRC / "layers" / "poi" / f"{c}.parquet")
        p = g.to_crs(UTM).geometry.representative_point().to_crs(4326)
        cells += cells_at(p.y, p.x)
    more = dict(zip(ids, disk_sum(pd.Series(cells).value_counts(), ids, rule["k"])))
    poi = sim["rich_poi"] + sim["h3_id"].map(more)
    return np.where((sim["rich_rel"] == "low") & (poi >= rule["medium"]["min_poi"]), "medium", sim["rich_rel"])


def raster_checks(sim: pd.DataFrame, lay: pd.DataFrame) -> dict:
    spec = importlib.util.spec_from_file_location("acc", ROOT / "pipeline" / "24_enrich_access.py")
    acc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acc)
    r = sim[sim["residential"]][["h3_id"]].merge(lay, on="h3_id")
    s = r.sample(30, random_state=17)
    g = load_grid().set_index("h3_id").loc[s["h3_id"]]
    a, b = (acc.elevation(k, g["lon"].to_numpy(), g["lat"].to_numpy()) for k in ("glo90", "srtm"))
    d = np.abs(a - b)
    out = {"dem": {"median_m": round(float(np.median(d)), 1), "max_m": round(float(d.max()), 1), "within_5m": int((d <= 5).sum())}}
    t = pd.concat([r[r["tree_chm_ring"] >= 0.05].sample(15, random_state=17), r[r["tree_chm_ring"] < 0.01].sample(15, random_state=17)])
    sat = pd.read_parquet(PROC / "06_final.parquet", columns=["h3_id"]).merge(pd.read_parquet(PROC / "05_satellite.parquet"), on="h3_id")
    ndvi = next(c for c in sat.columns if c.startswith("ndvi"))
    j = r.merge(sat[["h3_id", ndvi]], on="h3_id").dropna(subset=[ndvi, "tree_chm"])
    out["tree"] = {"agree": int(((t["tree_chm_ring"] >= 0.05) == (t["tree_wc_ring"] >= 0.01)).sum()), "wc_found": int((t["tree_wc_ring"].iloc[:15] >= 0.01).sum()),
                   "rho_ndvi": round(float(spearmanr(j["tree_chm"], j[ndvi])[0]), 2), "rho_wc": round(float(spearmanr(j["tree_chm_ring"], j["tree_wc_ring"])[0]), 2),
                   "median_ring": round(float(r["tree_chm_ring"].median()), 4), "wc_median_ring": round(float(r["tree_wc_ring"].median()), 4)}
    if r["pop_km2"].notna().any():
        nb = pd.read_parquet(PROC / "04_scores.parquet", columns=["h3_id", "n_buildings"])
        j = r.merge(nb, on="h3_id")
        km2 = cell_km2(load_grid())
        s = j.sample(30, random_state=17)
        out["pop"] = {"rho_buildings": round(float(spearmanr(j["pop_km2"], j["n_buildings"], nan_policy="omit")[0]), 2), "total": int((lay["pop_km2"].fillna(0) * km2).sum()),
                      "sample_nonzero": int((s["pop_km2"] > 0).sum()), "zero_share": round(float((j["pop_km2"].fillna(0) < 1).mean()), 3)}
    stops = gpd.read_parquet(RAW / "poi" / "bus_stop.parquet")
    stops = stops[stops["source"] == "osm"].to_crs(UTM).sample(30, random_state=17)
    lines = gpd.read_parquet(SRC / "bus_routes.parquet").to_crs(UTM)
    dist = stops.geometry.map(lambda p: lines.distance(p).min())
    out["bus"] = {"within_50m": int((dist <= 50).sum()), "median_m": round(float(dist.median())), "routes": int(lines["route"].nunique())}
    m = pd.read_csv(SRC / "official" / "metro-cixislari-uzre-koordinatlar__0.csv")
    pts = gpd.GeoSeries(gpd.points_from_xy(m.iloc[:, 3].astype(str).str.replace(r"\D", "", regex=True).astype(float) / 1e6, m.iloc[:, 2].astype(str).str.replace(r"\D", "", regex=True).astype(float) / 1e6), crs=4326).to_crs(UTM)
    ent = gpd.read_parquet(RAW / "metro_entrance.parquet").to_crs(UTM)
    dm = pts.map(lambda p: ent.distance(p).min())
    out["metro"] = {"exits": len(pts), "osm_entrances": len(ent), "within_50m": int((dm <= 50).sum()), "median_m": round(float(dm.median()))}
    return out


def write_data(sim: pd.DataFrame, lay: pd.DataFrame, log: pd.DataFrame):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "samples").mkdir(exist_ok=True)
    acc = pd.read_parquet(SRC / "access" / "layers.parquet").drop(columns=["snap_m"])
    slope = pd.read_parquet(SRC / "access" / "slope.parquet")[["h3_id", "metro_min", "bus_stop_min", "school_min", "market_min"]].rename(columns=lambda c: c if c == "h3_id" else f"{c}_slope")
    res = sim.loc[sim["residential"], ["h3_id"]]
    d = res.merge(lay, on="h3_id").merge(acc, on="h3_id").merge(slope, on="h3_id")
    add = log[log["result"] == "added"].copy()
    add["h3_id"] = cells_at(add["lat"], add["lon"])
    n = add.groupby(["h3_id", "cat"]).size().unstack(fill_value=0).add_prefix("new_").reset_index()
    d = d.merge(n, on="h3_id", how="left")
    for c in d.columns:
        if c.startswith("new_"):
            d[c] = d[c].fillna(0).astype("int16")
        elif d[c].dtype == "float64":
            d[c] = d[c].astype("float32")
    d.to_parquet(OUT / "hex_layers.parquet", index=False, compression="zstd")
    keep = [c for c in sim.columns if not c.endswith("_poi") and c != "residential"]
    sim.loc[sim["residential"], keep].to_parquet(OUT / "hex_simulation.parquet", index=False, compression="zstd")
    lab = labels()
    seen = lab.merge(log[["id", "result"]].drop_duplicates("id"), on="id", how="left")
    for k, g in seen.groupby("set"):
        g.drop(columns="set").to_csv(OUT / "samples" / f"{k}.csv", index=False)
    pd.read_csv(SRC / "geocode_errors.csv").to_csv(OUT / "samples" / "geocode_errors.csv", index=False)
    for s in ("eco_ministry", "edu_ministry"):
        a = log[(log["source"] == s) & (log["result"] == "added")]
        a.sample(min(30, len(a)), random_state=17)[["id", "cat", "name", "lat", "lon", "region"]].to_csv(OUT / "samples" / f"{s}_added.csv", index=False)
    return d


def main():
    grid = load_grid()
    sim = pd.read_parquet(SRC / "sim" / "all.parquet")
    sim["alt_rel"] = alt_reliability(sim, grid)
    lay = pd.read_parquet(SRC / "layers_all.parquet")
    log = pd.read_parquet(SRC / "poi_log.parquet")
    st = json.loads((SRC / "poi_stats.json").read_text())
    ls = json.loads((SRC / "layer_stats.json").read_text())
    meta = json.loads((RAW / "meta.json").read_text())
    fetched = json.loads((SRC / "fetch.json").read_text())
    release = json.loads((RAW / "poi" / "stats.json").read_text()).get("release")
    slopes = json.loads((SRC / "slopes.json").read_text())
    hexes = write_data(sim, lay, log)
    chk = raster_checks(sim, lay)
    places, raions = by_place(sim)
    r = sim[sim["residential"]]
    n = len(r)
    low = {k: int((r[f"{k}_rel"] == "low").sum()) for k in ("base", "rich", "alt")}
    added = {s: sum(v.get(s, 0) for v in st["added"].values()) for s in SRC_AZ}
    lab = labels()
    live = pd.read_parquet(PROC / "06_final.parquet", columns=["final_score"])["final_score"].median()

    L = ["# 17 — Əlavə data: mənbələr, boşluqlar və simulyasiya\n"]
    L.append("> Müqayisə əlavə mənbələr olmadan hesablanan bazisə görədir. Rəsmi siyahı ilə təsdiqlənən obyektlər, süzgəcdən keçmiş Overture qeydləri və yoxuş 2026-12-23 qərarı ilə bala əlavə olunub: docs/18-bal-yenilenmesi.md.\n")
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append(f"- OSM: {meta['source']['name']}, {meta['source'].get('data_timestamp') or meta['fetched_at']}; Overture {release}")
    L.append("- Çıxış: `data/enriched/hex_layers.parquet` (yeni qatlar), `hex_simulation.parquet` (simulyasiya), `samples/` (yoxlanmış nümunələr)")
    L.append("- **Bala heç nə əlavə olunmayıb.** `data/processed`, düstur, `config.yaml` və sayt dəyişməyib. Aşağıdakı bal rəqəmləri yalnız simulyasiyadır.\n")

    total = sum(added.values())
    L.append("## Qısa nəticə\n")
    gained = places[~places["page"].fillna(False).astype(bool)]
    L.append(f"- 8 mövcud kateqoriyaya **{total}** yeni obyekt tapıldı. \"Low\" hexagon {low['base']:,}-dən {low['rich']:,}-ə düşür (cəmi {low['base'] - low['rich']:,} azalma; {n:,} yaşayış hexagonu var).")
    new = log[log["result"] == "added"]
    at = pd.Series(cells_at(new["lat"], new["lon"])).map(dict(zip(sim["h3_id"], np.where(sim["residential"], sim["base_rel"], "qeyri-yaşayış")))).value_counts(normalize=True)
    L.append(f"- **Əsas nəticə:** yoxlanmış açıq mənbələr kənar qəsəbələrin boşluğunu doldurmur. Yeni obyektlərin {pct(at.get('high', 0), 0)}-i datası onsuz da yaxşı olan (\"high\") hexagonlardadır, \"low\" hexagonlara cəmi {pct(at.get('low', 0), 0)}-i düşür.")
    L.append(f"- Səhifəsi olmayan {len(gained)} yerdən kifayət qədər data qazanan: **{int(gained['gain_rich'].sum())}**. Kafe, bank, xəstəxana, universitet və idman zalı da etibarlılığa sayılsa: **{int(gained['gain_alt'].sum())}**.")
    L.append(f"- Median bal: indi {r['base'].median():.1f}, yeni POI-lərlə {r['rich'].median():.1f}, hər şey birlikdə {r['everything'].median():.1f}.\n")

    L.append("## 1. Mənbələr və lisenziyalar\n")
    L.append("| Mənbə | Lisenziya (saxlamaq, yaymaq, kommersiya) | Ayırdetmə | Tarix | Giriş | Vəziyyət |")
    L.append("|---|---|---|---|---|---|")
    pop_src = ls["raster_source"]["population"]
    ghsl_ok = fetched.get("ghsl", {}).get("ok", False)
    rows = [
        ("[OpenStreetMap](https://www.openstreetmap.org/copyright) (Geofabrik)", "ODbL: hamısına icazə, atribusiya və share-alike", "obyekt", pd.to_datetime(meta["source"].get("data_timestamp") or meta["fetched_at"], utc=True).strftime("%Y-%m-%d"), "açıq", "istifadə olundu"),
        (f"[Overture places](https://docs.overturemaps.org/attribution/)", "CDLA-Permissive-2.0, Apache-2.0, CC0: icazə var", "obyekt", str(release), "açıq", "istifadə olundu"),
        ("[Foursquare OS Places](https://huggingface.co/datasets/foursquare/fsq-os-places)", "Apache-2.0: icazə var", "obyekt", "—", "**qeydiyyat və token lazımdır**", "keçildi; 762 Foursquare qeydi Overture ilə onsuz da gəlir"),
        ("[AllThePlaces](https://www.alltheplaces.xyz/)", "CC0: icazə var", "obyekt", str(fetched.get("alltheplaces", {}).get("run_id", ""))[:10], "açıq", f"yükləndi, {st['atp']['rows']} qeyd"),
        ("[Ekologiya Nazirliyi, obyektlər və məkanlar](https://opendata.az)", "CC-BY: icazə var, atribusiya", "obyekt", "portalda 2025-08, məzmun xeyli köhnə (aşağıda)", "opendata.az", "yalnız rəsmi siyahı ilə təsdiqlənən hissəsi"),
        ("[Elm və Təhsil Nazirliyi: məktəb, bağça siyahıları](https://opendata.az)", "CC0: icazə var", "ünvan mətni", "2025-04 – 2026-12", "opendata.az", "istifadə olundu"),
        ("[TƏBİB və İTSDA tibb müəssisələri](https://opendata.az)", "CC-BY: icazə var", "ünvan mətni", "2025-04", "opendata.az", "istifadə olundu"),
        ("[AYNA: avtobus trayektoriyaları, velosiped zolaqları](https://opendata.az)", "CC0: icazə var", "xətt", "2025-11 (fayl adı), portalda 2026-12", "opendata.az", "istifadə olundu"),
        ("[Bakı Metropoliteni: metro çıxışları](https://opendata.az)", "CC-BY: icazə var", "nöqtə", "2026-12", "opendata.az", "yoxlama üçün"),
        ("BakuBus dayanacaq koordinatları (opendata.az)", "**göstərilməyib**", "nöqtə", "—", "opendata.az", "**yüklənmədi**"),
        ("Xəzər, Abşeron və Nəsimi rayonlarının məktəb, bağça, park siyahıları; idman qurğuları (opendata.az)", "**göstərilməyib**", "nöqtə", "—", "opendata.az", "**yüklənmədi**"),
        ("AYNA xəritə servisi (map.ayna.gov.az) və ondan çıxarılmış GTFS", "**dərc olunmayıb**", "nöqtə", "—", "sənədsiz API", "**yüklənmədi**"),
        ("Google Maps/Places", "saxlamaq və yaymaq qadağandır", "—", "—", "—", "istifadə olunmur"),
        ("[Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) GLO-30", "pulsuz, atribusiya ilə", "30 m", "2011–2015", "açıq", "**Bakı üçün mövcud deyil** (Azərbaycan plitələri açıqlanmayıb)"),
        ("Copernicus DEM GLO-90", "pulsuz, atribusiya ilə", "90 m", "2011–2015", "AWS", "əsas relyef"),
        ("SRTM 1″ (Mapzen/AWS)", "ictimai mülkiyyət", "30 m", "2000", "AWS", "yoxlama"),
        ("[Meta/WRI canopy height v2](https://registry.opendata.aws/dataforgood-fb-forestsv2)", "CC BY 4.0: icazə var", "~1 m (4.8 m-ə seyrəldilib)", "2019-dan sonrakı şəkillər", "AWS", "istifadə olundu"),
        ("[ESA WorldCover v200](https://esa-worldcover.org/en)", "CC BY 4.0: icazə var", "10 m", "2021", "AWS", "müqayisə üçün"),
        ("[GHSL R2023A](https://human-settlement.emergency.copernicus.eu/) (əhali, bina hündürlüyü)", "sərbəst, atribusiya ilə", "100 m", "2025 / 2018", "JRC serveri", "istifadə olundu" if ghsl_ok else "**yüklənmədi:** server \"Temporary unavailability of services\" səhifəsi qaytarır"),
        ("[WorldPop R2025A](https://www.worldpop.org/)", "CC BY 4.0: icazə var", "100 m", "2025", "açıq", "GHSL əhalisinin əvəzi" if pop_src == "WorldPop" else "ehtiyat"),
        ("[Global Wind Atlas](https://datacatalog.worldbank.org/search/dataset/0038957)", "CC BY 4.0 (Dünya Bankı kataloqu)", "**250 m**", "2008–2017 iqlimi", "açıq API", "res 9-da, kobud qat"),
    ]
    L += ["| " + " | ".join(x) + " |" for x in rows]
    L.append("\nLisenziyası göstərilməyən dəstlər üçün opendata.az-ın \"Açıq məlumat sorğusu\" forması ilə aydınlaşdırma istəmək olar. Ən dəyərlisi BakuBus dayanacaqlarıdır.\n")

    L.append("## 2. Boşluqların doldurulması\n")
    L.append("Birləşdirmə qaydası `01b_overture.py`-dəki ilə eynidir: 50 m (metro 300 m, park 100 m) və ad oxşarlığı 80. Əlavə olaraq nömrəli məktəb, bağça və poliklinika Bakıda təkrarlanmır: eyni nömrə varsa, dublikat sayılır. Hər obyektdə `source` sahəsi var, bağlanmış obyektlər çıxarılıb.\n")
    cats = [c for c in CAT_AZ if any(st["added"].get(c, {}).values())]
    L.append("| Mənbə | " + " | ".join(CAT_AZ[c] for c in cats) + " | Cəmi yeni |")
    L.append("|---|" + "---:|" * (len(cats) + 1))
    for s, name in SRC_AZ.items():
        L.append(f"| {name} | " + " | ".join(str(st["added"].get(c, {}).get(s, 0)) for c in cats) + f" | {added[s]} |")
    L.append("| **Cəmi** | " + " | ".join(f"**{sum(st['added'].get(c, {}).values())}**" for c in cats) + f" | **{total}** |")
    L.append("| Artım (indiki saya görə) | " + " | ".join(f"+{100 * sum(st['added'].get(c, {}).values()) / st['base'][c]:.1f}%" for c in cats) + " | |\n")
    cv = st["official_coverage"]
    L.append("**Rəsmi siyahı ilə əhatə** (Bakı, nömrəli müəssisələr):\n")
    L.append("| | Rəsmi siyahıda | İndi bizdə | Yeni data ilə |")
    L.append("|---|---:|---:|---:|")
    for c in ("school", "kindergarten"):
        v = cv[c]
        L.append(f"| {CAT_AZ[c].capitalize()} | {v['official_numbers']} | {v['in_base']} ({pct(v['in_base'] / v['official_numbers'], 0)}) | {v['in_enriched']} ({pct(v['in_enriched'] / v['official_numbers'], 0)}) |")
    L.append(f"\nHələ tapılmayan bağça nömrələri: {', '.join(cv['kindergarten']['missing_after'][:80])}.\n")

    L.append("### Dəqiqlik\n")
    L.append("Bunlar masaüstü yoxlamadır (ad, kateqoriya, rəsmi siyahı, başqa mənbə ilə müqayisə), yerində yoxlama deyil.\n")
    L.append("| Mənbə | Yoxlama | Nəticə |")
    L.append("|---|---|---|")
    hundred = lab[lab["set"] == "overture_low_100"]
    ge = st["geocode_error"]
    rc = st["raion_check"]
    L.append(f"| Overture 0.4–0.6, xam | 100 təsadüfi qeyd | **{label_line(hundred)}** |")
    L.append(f"| Overture 0.4–0.6, süzgəcdən sonra | 30 ayrı nümunə | {label_line(lab[lab['set'] == 'overture_low_added_30'])} |")
    L.append(f"| Overture ≥0.6, addan tapılan | 24 qeyd | {label_line(lab[lab['set'] == 'overture_name_added'])} |")
    eco_k = [v for k, v in rc.items() if k in ("eco_ministry/added", "eco_ministry/raion_mismatch")]
    eco_n, eco_ok = sum(v["n"] for v in eco_k), sum(round(v["n"] * v["match"]) for v in eco_k)
    L.append(f"| Ekologiya Nazirliyi | nömrənin rəsmi rayonu ilə nöqtənin rayonu | {eco_n} nöqtədən uyğun olan: {eco_ok}; uyğun olmayanlar əlavə edilməyib |")
    if "house" in ge:
        g = ge["house"]
        L.append(f"| Təhsil Nazirliyi, ev dəqiqliyi | koordinatı məlum {g['n']} bağça | median səhv **{g['median_m']} m**, {pct(g['within_200m'], 0)}-i 200 m içində |")
    L.append(f"| Yeni qatların Overture hissəsi | 33 nümunə (6 kateqoriya) | {label_line(lab[lab['set'] == 'layers_added_33'])} |")
    L.append(f"| Copernicus GLO-90 | 30 hexagon, SRTM ilə | median fərq {chk['dem']['median_m']} m, {chk['dem']['within_5m']}/30-u 5 m içində |")
    L.append(f"| Ağac örtüyü (Meta) | 15 ağaclı + 15 ağacsız hexagon, WorldCover ilə | {chk['tree']['agree']}/30 uyğun; WorldCover-in 15 ağaclıdan gördüyü: {chk['tree']['wc_found']}; NDVI ilə korrelyasiya {chk['tree']['rho_ndvi']} |")
    if "pop" in chk:
        L.append(f"| Əhali ({pop_src}) | 30 yaşayış hexagonu | {chk['pop']['sample_nonzero']}/30-da əhali > 0; bina sayı ilə korrelyasiya {chk['pop']['rho_buildings']} |")
    L.append(f"| AYNA trayektoriyaları | 30 OSM dayanacağı | {chk['bus']['within_50m']}/30-u marşrut xəttinə ≤50 m |")
    L.append(f"| Metro çıxışları | {chk['metro']['exits']} rəsmi çıxış | OSM girişinə ≤50 m olan: {chk['metro']['within_50m']} |")
    L.append("| Global Wind Atlas, OSM mənfi amillər | — | müstəqil açıq etalon tapılmadı, dəqiqlik **yoxlanmayıb** |\n")
    ctab = pd.crosstab(hundred["cat"], hundred["label"])
    L.append("0.4–0.6 arası kateqoriya üzrə (100 nümunə): " + "; ".join(f"{CAT_AZ[c]} {int(v.get('correct', 0))}/{int(v.sum())}" for c, v in ctab.iterrows())
             + ". Məktəb kateqoriyasında əsas problem kurslar və inkişaf mərkəzləri, klinikada stomatologiyadır. Marketlər etibarlıdır.\n")
    fr = st["eco_freshness"]
    L.append(f"**Ekologiya Nazirliyi datası niyə tam istifadə olunmadı.** Dəst {sum(v['n'] for v in fr.values()):,} uyğun nöqtə verir və koordinatları dəqiqdir (məktəblərin medianı bizimkindən {fr['school']['median_m']} m aralıdır), amma məzmunu köhnədir: "
             f"apteklərin yalnız {pct(fr['pharmacy']['within_100m'], 0)}-nin, marketlərin {pct(fr['market']['within_100m'], 0)}-nin 100 m-də indi belə obyekt var, məktəblərdə isə {pct(fr['school']['within_100m'], 0)}. Aptek və market götürülmədi. Məktəb, bağça və poliklinika yalnız nömrəsi hazırkı rəsmi siyahıda varsa əlavə edildi.\n")
    gc = st["geocode"]
    tot = {k: sum(v.get(k, 0) for v in gc.values()) for k in ("house", "street", "street_long", "place", "none")}
    L.append(f"**Ünvanların koordinata çevrilməsi** ({sum(tot.values())} ünvan, öz axtarış indeksimizlə): ev dəqiqliyi {tot['house']}, qısa küçə {tot['street']}, uzun küçə {tot['street_long']}, yalnız qəsəbə {tot['place']}, tapılmadı {tot['none']}. "
             "Yalnız ev dəqiqliyi istifadə olundu" + (f": qısa küçədə median səhv {ge['street']['median_m']} m, uzun küçədə {ge['street_long']['median_m']} m-dir" if "street" in ge and "street_long" in ge else "") + ". Səbəb indeksdəki ev nömrələrinin azlığıdır.\n")
    L.append(f"**AllThePlaces.** {st['atp']['rows']} qeyddən {st['atp']['not_in_overture']} qeyd Overture-də yoxdur, amma onların {st['atp']['kinds_not_in_overture'].get('parcel_locker', 0)} ədədi poçt avtomatıdır; market, aptek, klinika yoxdur ({st['atp']['useful']} yararlı qeyd).\n")

    L.append("## 3. Yeni qatlar (res 10)\n")
    L.append("| Qat | OSM | Overture-dən yeni | 15 dəqiqədə ən azı biri olan yaşayış hexagonu |")
    L.append("|---|---:|---:|---:|")
    for c, name in LAYER_AZ.items():
        L.append(f"| {name} | {ls[c]['osm']:,} | {ls[c].get('added', 0):,} | {pct(float((hexes[f'{c}_n15'] > 0).mean()))} |")
    L.append("\n| Qat (düz xətt məsafəsi) | Obyekt | Median məsafə | ≤300 m olan yaşayış hexagonu |")
    L.append("|---|---:|---:|---:|")
    for c, name in FAR_AZ.items():
        v = hexes[f"{c}_m"]
        L.append(f"| {name} | {ls[c]['osm']:,} | " + ("— | — |" if v.isna().all() else f"{v.median():,.0f} m | {pct(float((v <= 300).mean()))} |"))
    L.append(f"\nVelosiped: AYNA-nın rəsmi zolaqları {ls['cycleway']['ayna_km']} km, bunun {pct(ls['cycleway']['ayna_in_osm'], 0)}-i OSM-də də var; ikisi birləşdirilib. "
             f"OSM-də cəmi {ls['oil']['osm']} neft obyekti və {ls['landfill']['osm']} zibillik var. Bu, Abşeronun real vəziyyətindən qat-qat azdır, ona görə bu iki qatda \"yaxınlıqda yoxdur\" nəticəsinə inanmaq olmaz.\n")
    L.append("| Raster qat | Əhatə (yaşayış hexagonu) | p10 | Median | p90 |")
    L.append("|---|---:|---:|---:|---:|")
    for c, name, k, u in [("elevation_m", "Hündürlük", 1, "m"), ("slope_deg", "Yamac", 1, "°"), ("tree_chm_ring", "Ağac örtüyü, Meta (qonşuluqla)", 100, "%"), ("tree_wc_ring", "Ağac örtüyü, WorldCover (qonşuluqla)", 100, "%"),
                          ("pop_km2", f"Əhali sıxlığı, {pop_src or 'GHSL'}", 1, "/km²"), ("building_h_m", "Bina hündürlüyü, GHSL", 1, "m"), ("bus_routes_300m", "300 m-də AYNA marşrutu", 1, ""), ("wind_10m", "Külək, 10 m (kobud, 250 m)", 1, "m/s")]:
        v = hexes[c].dropna() * k
        L.append(f"| {name} | {pct(len(v) / len(hexes))} | " + (" | ".join(f"{v.quantile(q):,.1f} {u}".strip() for q in (0.1, 0.5, 0.9)) if len(v) else "— | — | —") + " |")
    L.append("\nKüləyin 250 m ayırdetməsi var. Dəyər res 9 hexagonunda oxunub və onun res 10 hissələrində eynidir, ona görə res 10 dəqiqliyi kimi göstərilməməlidir. GLO-90 də 90 m-dir: yamac kiçik döngələri yox, ümumi meyli göstərir.\n")
    b, s90, srtm = (pd.read_parquet(SRC / "access" / f"{x}.parquet") for x in ("base", "slope", "slope_srtm"))
    m = sim["residential"].to_numpy()
    L.append("### Yoxuşa görə piyada vaxtı (Tobler)\n")
    L.append(f"Hər küçə parçasının sürəti yamaca görə dəyişir, gediş və qayıdışın ortası götürülür, düz yolda sürət əvvəlki kimi {CFG['walk_speed_kmh']} km/saatdır. Şəbəkənin {pct(slopes['glo90']['over_5pct'])}-i 5%-dən, {pct(slopes['glo90']['over_10pct'])}-i 10%-dən dikdir.\n")
    L.append("| Hədəf | Median fərq | p90 | Maks. | >1 dəq artan hexagon | SRTM ilə median |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for c, name in [("metro", "Metro"), ("bus_stop", "Dayanacaq"), ("school", "Məktəb"), ("market", "Market")]:
        d = (s90[f"{c}_min"] - b[f"{c}_min"])[m].dropna()
        e = (srtm[f"{c}_min"] - b[f"{c}_min"])[m].dropna()
        L.append(f"| {name} | +{d.median():.1f} dəq | +{d.quantile(0.9):.1f} | +{d.max():.1f} | {pct(float((d > 1).mean()))} | +{e.median():.1f} |")

    L.append("\n## 4. Etibarlılıq: \"low\" hexagonlar\n")
    L.append("| | Low | Fərq | Yaşayış hexagonunun payı |")
    L.append("|---|---:|---:|---:|")
    for k, name in [("base", "İndi"), ("rich", "Yeni POI ilə (qayda dəyişmir)"), ("alt", "Üstəlik kafe, bank, xəstəxana, universitet, idman zalı sayılsa")]:
        L.append(f"| {name} | {low[k]:,} | {'—' if k == 'base' else format(low[k] - low['base'], '+,')} | {pct(low[k] / n)} |")
    L.append("\nÜçüncü sətir etibarlılıq qaydasını dəyişir: hədd (3.8 POI/km²) 8 kateqoriya üçün seçilib, daha çox kateqoriya sayılsa, onu asanlaşdırır. Qərar verilsə, hədd yenidən ölçülməlidir.\n")
    t = places.assign(d=places["n_base"] - places["n_rich"], da=places["n_base"] - places["n_alt"])
    L.append("Ən çox azalan yerlər (yeni POI ilə):\n")
    L.append("| Yer | Rayon | Hexagon | Low indi | Low sonra | Azalma |")
    L.append("|---|---|---:|---:|---:|---:|")
    for _, x in t.sort_values(["d", "da"], ascending=False).head(12).iterrows():
        if x["d"] > 0:
            L.append(f"| {x['label']} | {x['raion']} | {x['cells']} | {x['n_base']} | {x['n_rich']} | −{x['d']} |")
    L.append("\n| Rayon | Yaşayış | Low indi | Yeni POI | Geniş qayda |")
    L.append("|---|---:|---:|---:|---:|")
    for _, x in raions.sort_values("base", ascending=False).iterrows():
        L.append(f"| {x['label']} | {x['n']:,} | {x['base']:,} | {x['rich']:,} | {x['alt']:,} |")

    L.append(f"\n## 5. Səhifəsi olmayan {len(gained)} yer\n")
    L.append(f"Səhifə şərti: hexagonların ən çoxu {pct(CFG['places']['max_low_share'], 0)}-i \"low\" olsun. Yeni POI ilə **{int(gained['gain_rich'].sum())}** yer, geniş qayda ilə **{int(gained['gain_alt'].sum())}** yer şərti ödəyir.\n")
    L.append("| Yer | Hexagon | Low payı indi | Yeni POI | Geniş qayda | Səhifə açılardı? |")
    L.append("|---|---:|---:|---:|---:|---|")
    show = pd.concat([gained[gained["label"].map(lambda v: v.split(" (")[0] in FOUR)], gained[gained["gain_rich"] | gained["gain_alt"]]])
    for _, x in show[~show.index.duplicated()].iterrows():
        L.append(f"| {x['label']} | {x['cells']} | {pct(x['low_base'], 0)} | {pct(x['low_rich'], 0)} | {pct(x['low_alt'], 0)} | {'bəli' if x['gain_rich'] else 'yalnız geniş qayda ilə' if x['gain_alt'] else 'xeyr'} |")
    missing4 = [f for f in FOUR if not any(v.split(" (")[0] == f for v in gained["label"])]
    if missing4:
        L.append(f"\nSiyahıda olmayan: {', '.join(missing4)} (artıq səhifəsi var və ya ayrıca yer kimi ayrılmayıb).")

    L.append("\n## 6. Bal simulyasiyası\n")
    L.append(f"Bazis eyni datada dəyişdirilməmiş 04 və 06 skriptləri ilə yenidən hesablanıb: median {r['base'].median():.1f} (saytda {live:.1f}).\n")
    L.append("| Variant | Median | Fərq | Orta | ≥3 bal dəyişən hexagon | Ən böyük dəyişmə |")
    L.append("|---|---:|---:|---:|---:|---:|")
    L.append(f"| İndi | {r['base'].median():.1f} | — | {r['base'].mean():.1f} | — | — |")
    for v, name in VAR_AZ.items():
        d = r[v] - r["base"]
        L.append(f"| {name} | {r[v].median():.1f} | {r[v].median() - r['base'].median():+.1f} | {r[v].mean():.1f} | {pct(float((d.abs() >= 3).mean()))} | {d.loc[d.abs().idxmax()]:+.1f} |")
    sc = EC["simulate"]
    L.append(f"\nFormullar (yalnız simulyasiya üçün seçilib): gündəlik ehtiyac = 80% indiki + 20% kafe/bank/idman yaxınlığı; səs-küy balı = min(indiki, 100·(1−e^(−d/τ))), τ: sənaye {sc['nuisance_tau_m']['industrial']}, neft {sc['nuisance_tau_m']['oil']}, zibillik {sc['nuisance_tau_m']['landfill']}, elektrik xətti {sc['nuisance_tau_m']['powerline']} m; "
             f"yaşıllıq = 80% indiki + 20% ağac örtüyü ({pct(sc['tree_full'], 0)} örtük = 100 bal). Külək, əhali və hündürlük bala qatılmayıb.\n")
    L.append("### 20 ünvan\n")
    ad = pd.read_csv(PROC / "09_validation.csv")[["name", "h3_id"]].merge(sim, on="h3_id", how="left")
    vs = ["rich", "slope", "daily_plus", "nuisance", "canopy", "everything"]
    L.append("| Ünvan | İndi | Yeni POI | Yoxuş | Kafe/bank/idman | Mənfi amillər | Ağac | Hamısı |")
    L.append("|---|---:|" + "---:|" * len(vs))
    f = lambda x: "—" if pd.isna(x) else f"{x:.1f}"
    for _, x in ad.iterrows():
        L.append(f"| {x['name']} | {f(x['base'])} | " + " | ".join(f(x[v]) for v in vs) + " |")
    L.append(f"\n20 ünvanın medianı: indi {ad['base'].median():.1f}, yeni POI ilə {ad['rich'].median():.1f}, hamısı ilə {ad['everything'].median():.1f}.\n")

    L.append("## 7. Tövsiyə\n")
    L.append("| Data | Tövsiyə | Səbəb |")
    L.append("|---|---|---|")
    L += ["| " + " | ".join(x) + " |" for x in recommend(st, chk, r, hexes, ls, pop_src, low)]
    L.append("\n## 8. Sizdən lazım olanlar\n")
    L.append("- **Foursquare:** Hugging Face və ya Foursquare Places Portal-da pulsuz qeydiyyat və token. Verilsə, workflow sirri (`FSQ_TOKEN`) kimi əlavə olunar.")
    L.append("- **opendata.az:** BakuBus dayanacaqları və rayon siyahılarının lisenziyasını portaldan soruşmaq.")
    if not ghsl_ok:
        L.append("- **GHSL:** JRC serveri işləyəndə `data-enrich.yml`-i yenidən işə salmaq kifayətdir. Bina hündürlüyü qatı o vaxt dolacaq.")
    L.append("- **Qərar:** yuxarıdakı cədvəldən bala nə əlavə olunsun.")
    (ROOT / "docs" / "17-data.md").write_text("\n".join(L) + "\n")
    summary = {"computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "added": st["added"], "low": low, "residential": n, "pages_gained": {"rich": int(gained["gain_rich"].sum()), "alt": int(gained["gain_alt"].sum()), "of": len(gained)},
               "median": {v: round(float(r[v].median()), 1) for v in ["base", *VAR_AZ]}, "coarse_layers": {"wind_10m": {"native_m": 250, "h3_res": 9}}, "checks": chk, "raster_source": ls["raster_source"], "overture_release": release, "osm": meta["source"]["name"],
               "licenses": {"osm": "ODbL-1.0", "overture_places": "CDLA-Permissive-2.0, Apache-2.0, CC0-1.0", "opendata.az": "CC0-1.0, CC-BY", "canopy": "CC-BY-4.0", "worldcover": "CC-BY-4.0", "worldpop": "CC-BY-4.0", "wind": "CC-BY-4.0", "dem": "Copernicus DEM"}}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    print("\n".join(L))


def recommend(st, chk, r, hexes, ls, pop_src, low) -> list[tuple[str, str, str]]:
    med = lambda v: f"{r[v].median() - r['base'].median():+.1f}"
    cv = st["official_coverage"]["kindergarten"]
    out = [
        ("Rəsmi siyahı ilə təsdiqlənən məktəb, bağça, poliklinika", "**bala əlavə et**", f"rəsmi mənbədir; bağça əhatəsi {pct(cv['in_base'] / cv['official_numbers'], 0)} → {pct(cv['in_enriched'] / cv['official_numbers'], 0)}"),
        ("Overture 0.4–0.6, sərt süzgəclə; addan tapılanlar", "**bala əlavə et** (süzgəclə)", "süzgəcsiz təxminən yarısı düzgündür, süzgəclə 30-dan 26-sı; həddi sadəcə 0.4-ə endirmək olmaz"),
        ("Yoxuşa görə piyada vaxtı", "**bala əlavə et**", f"iki relyef mənbəyi eyni nəticəni verir; medianı az dəyişir ({med('slope')}), yamacdakı evlərdə isə real fərqdir"),
        ("Ağac örtüyü (Meta)", "**ayrıca qat**", f"Bakıda çox azdır (median {100 * chk['tree']['median_ring']:.1f}%), NDVI ilə qismən eyni şeyi ölçür; bala qatılsa, medianı {med('canopy')} dəyişir"),
        ("Kafe/restoran, bank/ATM, idman zalı", "**ayrıca qat**", "faydalıdır, amma \"gündəlik ehtiyac\"ın mənasını dəyişir və mərkəzi daha da üstün edir; \"Mənə uyğun yer tap\"da şərt kimi daha yaxşıdır"),
        ("Universitet, xəstəxana", "**ayrıca qat**", "hər ailəyə lazım deyil; tələbə profili üçün süzgəc ola bilər"),
        ("Dəniz sahilinə məsafə", "**ayrıca qat**", "dəqiq və başa düşüləndir, amma yaxşı və ya pis olması zövq məsələsidir"),
        ("AYNA avtobus marşrutları", "**ayrıca qat**, sonra bal üçün namizəd", "300 m-dəki marşrut sayı nəqliyyat balını yaxşılaşdıra bilər; əvvəl intervallar lazımdır"),
        ("Sənaye zonası, elektrik xətti", "**ayrıca qat**", f"OSM-də kifayət qədər xəritələnib; bala qatılsa, medianı {med('nuisance')} dəyişir, amma \"sənaye\" poliqonları anbar və ofisləri də əhatə edir"),
        ("Neft mədəni, zibillik", "**istifadə etmə**", f"OSM-də cəmi {ls['oil']['osm']} və {ls['landfill']['osm']} obyekt var; boşluq təmizlik kimi görünərdi"),
        (f"Əhali sıxlığı ({pop_src or 'yoxdur'})", "**ayrıca qat**" if pop_src else "**hələ yox**", "bal üçün yox, etibarlılıq və B2B hesabat üçün faydalıdır; model nəticəsidir" if pop_src else "mənbə yüklənmədi"),
        ("Bina hündürlüyü (GHSL)", "**ayrıca qat**" if ls["raster_source"]["height"] else "**hələ yox**", "100 m-lik model, tək binanı göstərmir" if ls["raster_source"]["height"] else "JRC serveri işləmir"),
        ("Külək", "**istifadə etmə** (bal), kobud fon məlumatı kimi olar", "250 m ayırdetmə məhəllə daxilində fərq göstərmir"),
        ("Parkinq, uşaq meydançası, velosiped yolu", "**istifadə etmə** (hələlik)", f"OSM əhatəsi natamamdır (meydança {ls['playground']['osm']}); olmaması \"yoxdur\" demək deyil"),
        ("AllThePlaces", "**istifadə etmə**", "bizim kateqoriyalar üçün yeni obyekt vermir"),
        ("Ekologiya Nazirliyinin aptek və marketləri", "**istifadə etmə**", f"köhnədir: apteklərin yalnız {pct(st['eco_freshness']['pharmacy']['within_100m'], 0)}-i indiki obyektə uyğundur"),
    ]
    return out


if __name__ == "__main__":
    main()

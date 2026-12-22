import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gridlib import RES, cell_km2, load_grid, reliability_rule

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
FC = CFG["final"]
LABELS = {"school": "Məktəb", "kindergarten": "Bağça", "market": "Market", "pharmacy": "Aptek", "clinic": "Poliklinika / xəstəxana",
          "park": "Park / bağ", "metro": "Metro", "bus_stop": "Avtobus dayanacağı"}
COMPS = {"transport_score": "Nəqliyyat", "education_score": "Təhsil", "daily_score": "Gündəlik", "green_score": "Yaşıllıq",
         "noise_score": "Səs-küy", "heat_score": "İstilik"}
ACCESS = {"transport_score": ["metro_min", "bus_stop_min"], "education_score": ["school_min", "kindergarten_min"],
          "daily_score": ["market_min", "pharmacy_min", "clinic_min"], "green_score": ["park_large_min"]}
CENTRAL = ["28 May", "Nəriman Nərimanov", "Gənclik", "Nizami"]
CENTRAL_RADIUS_K = 4 if RES <= 9 else 11
NEAR_K = 3 if RES <= 9 else 8
SAMPLES = ["Lökbatan", "Güzdək", "Mehdiabad", "Masazır", "Savalan"]


def fmt(v, nd=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:,.{nd}f}"


def signed(v, nd=1):
    return "—" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:+.{nd}f}"


def dist(r: pd.DataFrame) -> dict:
    v = r["final_score"].dropna()
    return {"n": len(v), "median": v.median(), "p10": v.quantile(0.1), "p90": v.quantile(0.9), "max": v.max(),
            "n95": int((v >= FC["targets"]["top_score"]).sum())}


def sample_cells(name: str):
    s = pd.read_parquet(OUT / "search_index.parquet")
    r = s[(s["kind"] == "place") & s["label"].str.startswith(name, na=False)]
    if r.empty:
        r = s[s["label"].str.startswith(name, na=False)]
    if r.empty:
        return None
    x = r.iloc[0]
    return x["label"], float(x["lat"]), float(x["lon"])


def main():
    prev = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("MB_PREV_DIR") or Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "prev")
    stats_p = RAW / "poi" / "stats.json"
    st = json.loads(stats_p.read_text()) if stats_p.exists() else {"enabled": False}
    if not st.get("enabled"):
        print("Overture disabled, no report")
        return
    if not (prev / "06_final.parquet").exists():
        print(f"no previous results in {prev}")
        return
    o6, n6 = pd.read_parquet(prev / "06_final.parquet"), pd.read_parquet(OUT / "06_final.parquet")
    o4 = pd.read_parquet(prev / "04_scores.parquet") if (prev / "04_scores.parquet").exists() else None
    n4 = pd.read_parquet(OUT / "04_scores.parquet")
    o3 = pd.read_parquet(prev / "03_access.parquet") if (prev / "03_access.parquet").exists() else None
    n3 = pd.read_parquet(OUT / "03_access.parquet")
    if h3.get_resolution(o6["h3_id"].iloc[0]) != RES:
        print("previous run has another H3 resolution: docs/11-overture.md kept, see docs/13-res10.md")
        return
    grid = load_grid()
    rule = reliability_rule(cell_km2(grid))
    grid = grid[["h3_id", "lat", "lon", "region", "raion"]]
    prev_has_overture = o6["sources"].astype(str).str.contains("Overture").any()

    L = ["# 11 — Overture Maps ilə OSM boşluqlarının doldurulması\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append(f"- Overture release: **{st['release']}** (yüklənib {st['fetched_at']}), `s3://overturemaps-us-west-2/release/{st['release']}/`, "
             "rəsmi `overturemaps` CLI ilə yalnız Bakı+Abşeron bbox-u, sonra DuckDB ilə lazımi sütunlar")
    L.append("- Lisenziyalar: places — CDLA-Permissive 2.0; Foursquare qeydləri Apache 2.0, AllThePlaces qeydləri CC0 1.0; buildings — ODbL 1.0 (mənbələr: OpenStreetMap, Microsoft ML Buildings). "
             "Atribusiya: © Overture Maps Foundation, © OpenStreetMap contributors")
    L.append(f"- \"Əvvəl\": əvvəlki pipeline nəticəsi (`data/processed`, {o6['computed_at'].iloc[0]}), yalnız OSM. \"Sonra\": bu işləmə, OSM + Overture")
    L.append("- Kod: `pipeline/01b_overture.py`, xəritələmə və hədlər `pipeline/config.yaml` → `overture`\n")

    L.append("## 1. POI (places)\n")
    oc = CFG["overture"]
    dd = oc["dedup"]
    L.append(f"Overture kateqoriyası (`taxonomy.primary`, yoxdursa `basic_category`) `config.yaml`-dakı cədvəl ilə bizim kateqoriyalara xəritələnir. "
             f"Yalnız `confidence ≥ {oc['min_confidence']}` və bağlı olmayan (`operating_status`) obyektlər götürülür. "
             "Sonra ad süzgəci (`overture.name_filters`) səhv kateqoriyaları atır: tədris mərkəzləri məktəb, laboratoriyalar poliklinika sayılmır. "
             f"Dublikat qaydası: eyni kateqoriyada OSM obyektinə (nöqtə və ya poliqon) məsafə ≤{dd['radius_m']} m "
             f"(metro {dd['radius_m_by_category'].get('metro', dd['radius_m'])} m, park {dd['radius_m_by_category'].get('park', dd['radius_m'])} m) "
             f"və ad oxşarlığı `rapidfuzz.token_set_ratio ≥ {dd['name_score']}`. Adlar kiril → latın transliterasiyası, "
             "ə/ı/ö/ü/ğ/ş/ç sadələşdirməsi və ümumi sözlərin (məktəb, aptek, market, metro...) çıxarılması ilə normallaşdırılır. "
             "Nömrələr fərqlidirsə (məs. 132 və 245 nömrəli məktəb) obyektlər fərqli sayılır. Adlardan biri boşdursa, yalnız məsafə yetir. "
             "OSM üstündür: Overture yalnız OSM-də olmayanı əlavə edir. Overture daxilindəki dublikatlar da eyni qayda ilə birləşdirilir (yüksək confidence qalır).\n")
    L.append("| Kateqoriya | OSM | Overture (confidence ≥ həd) | Ad süzgəci atdı | Qalan | OSM ilə dublikat | Overture daxili dublikat | Əlavə olundu |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    tot = {k: 0 for k in ["osm", "overture_mapped", "name_filtered", "overture", "dup_osm", "dup_overture", "added"]}
    for c, s in st["places"].items():
        for k in tot:
            tot[k] += s[k]
        L.append(f"| {LABELS.get(c, c)} | {s['osm']:,} | {s['overture_mapped']:,} | {s['name_filtered']:,} | {s['overture']:,} | {s['dup_osm']:,} | {s['dup_overture']:,} | **{s['added']:,}** |")
    L.append(f"| **Cəmi** | {tot['osm']:,} | {tot['overture_mapped']:,} | {tot['name_filtered']:,} | {tot['overture']:,} | {tot['dup_osm']:,} | {tot['dup_overture']:,} | **{tot['added']:,}** |\n")
    L.append("Hər obyektin `source` sahəsi var (`osm` / `overture`): `data/raw/poi/*.parquet`.\n")

    b = st["buildings"]
    L.append("## 2. Binalar\n")
    L.append(f"Overture buildings sərhəd daxilində: {b['overture_total']:,}. Onlardan {b['overture_from_osm']:,}-i OSM-in özündəndir və götürülmür. "
             f"Qalan {b['non_osm']:,} binadan {b['too_small']:,}-i {oc['buildings']['min_area_m2']} m²-dən kiçikdir, "
             f"{b['inside_osm_building']:,}-nin daxili nöqtəsi OSM binasının içindədir. "
             f"Nəticədə **{b['added']:,}** bina əlavə olunub (" + ", ".join(f"{k}: {v:,}" for k, v in b["added_by_dataset"].items()) + f"). OSM binaları: {b['osm_buildings']:,}.\n")
    L.append("Bina sayı (OSM + əlavə) yaşayış maskasında (sıxlıq şərti) və etibarlılıqda (hexagon və qonşularında bina sayı) istifadə olunur. "
             "Bina tipi Overture-də demək olar ki yoxdur, ona görə qeyri-yaşayış istisnası əvvəlki kimi OSM landuse və bina tag-larına əsaslanır.\n")

    L.append("## 3. Yaşayış və etibarlılıq: əvvəl / sonra\n")
    m = grid.merge(o6[["h3_id", "is_residential", "reliability", "final_score"] + list(COMPS)], on="h3_id", how="left") \
        .merge(n6[["h3_id", "is_residential", "reliability", "final_score"] + list(COMPS)], on="h3_id", suffixes=("_o", "_n"))
    m["is_residential_o"] = m["is_residential_o"].fillna(False).astype(bool)
    m["low_o"] = m["is_residential_o"] & m["reliability_o"].eq("low")
    m["low_n"] = m["is_residential_n"] & m["reliability_n"].eq("low")
    L.append("| Ərazi | Yaşayış əvvəl | Yaşayış sonra | Fərq | Low əvvəl | Low sonra | Fərq | Yaşayış median əvvəl | sonra |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")

    def row(label, g):
        ro, rn = g["is_residential_o"].sum(), g["is_residential_n"].sum()
        lo, ln = g["low_o"].sum(), g["low_n"].sum()
        mo = g.loc[g["is_residential_o"], "final_score_o"].median()
        mn = g.loc[g["is_residential_n"], "final_score_n"].median()
        L.append(f"| {label} | {ro:,} | {rn:,} | {rn - ro:+,} | {lo:,} | {ln:,} | {ln - lo:+,} | {fmt(mo)} | {fmt(mn)} |")

    for r, g in m[m["raion"].notna()].groupby("raion"):
        row(r, g)
    for r, g in m.groupby("region"):
        row(f"*{r} (bütün)*", g)
    row("**Cəmi**", m)
    rc = FC["reliability"]
    nb = n6.set_index("h3_id")
    alt_low = int((nb["is_residential"] & ~((nb["buildings_ring"] >= rule["medium"]["min_buildings"]) | (nb["poi_ring"] >= rule["medium"]["min_poi"]))).sum())
    if rc["medium"].get("buildings_source") == "osm":
        L.append(f"\n**Etibarlılıq qaydası.** `high`: hexagon və {rule['k']}-halqalı qonşuluğunda ≥{rule['high']['min_buildings']} bina (OSM + Overture) və ≥{rule['high']['min_poi']} POI. "
                 f"`medium`: ≥{rule['medium']['min_poi']} POI və ya ≥{rule['medium']['min_buildings']} **OSM** binası. "
                 "Overture binaları sıxlığı göstərir (yaşayış maskası və `high` həddi), amma tək başına `medium` vermir: "
                 "yüzlərlə binası olub ətrafında POI-si olmayan hexagon çox güman ki POI datasında boşluqdur, ona görə `low` qalır. "
                 f"Overture binaları da `medium` şərtində sayılsaydı (`buildings_source: all`), `low` sayı {alt_low:,} olardı.\n")

    L.append("\n## 4. Balların paylanması\n")
    tg = FC["targets"]
    L.append(f"Hədəflər (`config.yaml` → `final.targets`, `high` etibarlılıq): median {tg['median_min']}–{tg['median_max']}, p90 ≤ {tg['p90_max']}, "
             f"≥{tg['top_score']} bal ən çox {tg['top_max_pct']}%. Əvvəlki kalibrləmədə high üçün median ~48, p90 ~64 idi.\n")
    L.append("| Etibarlılıq | Hexagon əvvəl | sonra | Median əvvəl | sonra | p10 əvvəl | sonra | p90 əvvəl | sonra | ≥95 əvvəl | sonra |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for lvl in ["high", "medium", "low", "hamısı"]:
        go = o6[o6["is_residential"] & ((o6["reliability"] == lvl) if lvl != "hamısı" else True)]
        gn = n6[n6["is_residential"] & ((n6["reliability"] == lvl) if lvl != "hamısı" else True)]
        a, c = dist(go), dist(gn)
        L.append(f"| {lvl} | {a['n']:,} | {c['n']:,} | {fmt(a['median'])} | {fmt(c['median'])} | {fmt(a['p10'])} | {fmt(c['p10'])} | "
                 f"{fmt(a['p90'])} | {fmt(c['p90'])} | {a['n95']} | {c['n95']} |")
    hb = o6[["h3_id", "reliability", "final_score", "is_residential"]].merge(n6[["h3_id", "reliability", "final_score", "is_residential"]], on="h3_id", suffixes=("_o", "_n"))
    hb = hb[hb["is_residential_o"] & hb["is_residential_n"] & (hb["reliability_o"] == "high") & (hb["reliability_n"] == "high")]
    L.append(f"| high (hər ikisində) | {len(hb):,} | {len(hb):,} | {fmt(hb['final_score_o'].median())} | {fmt(hb['final_score_n'].median())} | "
             f"{fmt(hb['final_score_o'].quantile(0.1))} | {fmt(hb['final_score_n'].quantile(0.1))} | {fmt(hb['final_score_o'].quantile(0.9))} | "
             f"{fmt(hb['final_score_n'].quantile(0.9))} | {int((hb['final_score_o'] >= tg['top_score']).sum())} | {int((hb['final_score_n'] >= tg['top_score']).sum())} |")
    L.append("\n`high` qrupunun tərkibi dəyişir: Overture binaları ilə bəzi kənar hexagonlar `high`-a keçir və onların balı aşağıdır. "
             "Ona görə müqayisə üçün \"hər ikisində high\" sətri də verilib: orada dəyişmə yalnız yeni POI-lərdəndir.")
    hi = dist(n6[n6["is_residential"] & (n6["reliability"] == "high")])
    ok = tg["median_min"] <= hi["median"] <= tg["median_max"] and hi["p90"] <= tg["p90_max"] and hi["n95"] <= tg["top_max_pct"] / 100 * max(hi["n"], 1)
    L.append("\n" + ("Hədəflər ödənir, kalibrləmə dəyişdirilməyib." if ok else
                     "⚠️ Hədəflərdən biri ödənmir. Kalibrləmə bu işləmədə dəyişdirilməyib; səbəb və qərar ayrıca müzakirə olunmalıdır.") + "\n")

    L.append("## 5. Mərkəzi ərazilər\n")
    metro = gpd.read_parquet(RAW / "metro.parquet")
    cells = {}
    for name in CENTRAL:
        r = metro[metro["name"] == name]
        if r.empty:
            continue
        p = r.geometry.iloc[0].representative_point()
        for c in h3.grid_disk(h3.latlng_to_cell(p.y, p.x, RES), CENTRAL_RADIUS_K):
            cells.setdefault(c, name)
    cm = m[m["h3_id"].isin(cells) & m["is_residential_o"] & m["is_residential_n"]].copy()
    cm["station"] = cm["h3_id"].map(cells)
    cm["delta"] = cm["final_score_n"] - cm["final_score_o"]
    L.append(f"{', '.join(CENTRAL)} metro stansiyalarının ətrafında (H3 k={CENTRAL_RADIUS_K}, ~1 km) hər iki versiyada yaşayış olan {len(cm):,} hexagon. "
             f"Bal dəyişməsi: median {signed(cm['delta'].median(), 2)}, |Δ| maks. {fmt(cm['delta'].abs().max())}.\n")
    big = cm[cm["delta"].abs() > 5].sort_values("delta", key=np.abs, ascending=False)
    if big.empty:
        L.append("5 baldan çox dəyişən hexagon yoxdur.\n")
    else:
        L.append(f"5 baldan çox dəyişən hexagonlar ({len(big)}):\n")
        L.append("| h3_id | Stansiya | Əvvəl | Sonra | Δ | Səbəb |")
        L.append("|---|---|---:|---:|---:|---|")
        a3 = (o3.set_index("h3_id") if o3 is not None else None, n3.set_index("h3_id"))
        for _, r in big.iterrows():
            reasons = []
            for comp, lab in COMPS.items():
                d = r[f"{comp}_n"] - r[f"{comp}_o"]
                if pd.notna(d) and abs(d) >= 3:
                    detail = []
                    if a3[0] is not None:
                        for col in ACCESS.get(comp, []):
                            vo, vn = a3[0].at[r["h3_id"], col], a3[1].at[r["h3_id"], col]
                            if pd.notna(vo) and pd.notna(vn) and abs(vn - vo) >= 0.5:
                                detail.append(f"{col.replace('_min', '')} {vo:.1f}→{vn:.1f} dəq")
                    reasons.append(f"{lab} {d:+.0f}" + (f" ({', '.join(detail)})" if detail else ""))
            if r["reliability_o"] != r["reliability_n"]:
                reasons.append(f"etibarlılıq {r['reliability_o']}→{r['reliability_n']}")
            L.append(f"| `{r['h3_id']}` | {r['station']} | {fmt(r['final_score_o'])} | {fmt(r['final_score_n'])} | {signed(r['delta'])} | {'; '.join(reasons) or 'zəif komponent payı dəyişib'} |")
        L.append("\nSəbəb sütunu komponent fərqlərindən avtomatik qurulur: Overture-dən gələn yeni POI ən yaxın obyektə vaxtı qısaldır və ya 15 dəqiqədəki sayı artırır.\n")

    L.append("## 6. Rayon medianları (yaşayış hexagonları)\n")
    L.append("3-cü bölmənin son iki sütununa baxın. Medianın düşməsi əsasən yeni yaşayış hexagonlarındandır: Overture binaları kənar qəsəbələri maskaya əlavə edir və orada əlçatanlıq zəifdir. "
             "Hər iki versiyada yaşayış olan hexagonlarda dəyişmə aşağıdadır.\n")
    both = m[m["is_residential_o"] & m["is_residential_n"]].copy()
    both["delta"] = both["final_score_n"] - both["final_score_o"]
    L.append("| Ərazi | Ortaq yaşayış hexagonu | Median Δ | p90 \\|Δ\\| | \\|Δ\\| > 5 |")
    L.append("|---|---:|---:|---:|---:|")
    for r, g in list(both[both["raion"].notna()].groupby("raion")) + [(f"*{k} (bütün)*", v) for k, v in both.groupby("region")]:
        L.append(f"| {r} | {len(g):,} | {signed(g['delta'].median(), 2)} | {fmt(g['delta'].abs().quantile(0.9))} | {int((g['delta'].abs() > 5).sum()):,} |")

    L.append("\n## 7. Nümunə ünvanlar\n")
    L.append(f"Yer adı `search_index`-dən (OSM `place`). \"Nöqtə\": yer nöqtəsinin düşdüyü hexagon. \"~1 km\": nöqtə ətrafında (k={NEAR_K}) yaşayış hexagonlarının medianı.\n")
    L.append("| Yer | h3_id | Nöqtə əvvəl | Nöqtə sonra | Etibarlılıq əvvəl → sonra | ~1 km yaşayış hexagonu əvvəl / sonra | ~1 km median əvvəl | sonra |")
    L.append("|---|---|---:|---:|---|---:|---:|---:|")
    mi = m.set_index("h3_id")
    for name in SAMPLES:
        sc = sample_cells(name)
        if sc is None:
            L.append(f"| {name} | — | — | — | — | — | — | — |")
            continue
        label, lat, lon = sc
        c = h3.latlng_to_cell(lat, lon, RES)
        ring = [x for x in h3.grid_disk(c, NEAR_K) if x in mi.index]
        g = mi.loc[ring]
        po = mi.at[c, "final_score_o"] if c in mi.index and mi.at[c, "is_residential_o"] else np.nan
        pn = mi.at[c, "final_score_n"] if c in mi.index and mi.at[c, "is_residential_n"] else np.nan
        rel = f"{mi.at[c, 'reliability_o'] if c in mi.index and mi.at[c, 'is_residential_o'] else '—'} → {mi.at[c, 'reliability_n'] if c in mi.index and mi.at[c, 'is_residential_n'] else '—'}"
        L.append(f"| {label} | `{c}` | {fmt(po)} | {fmt(pn)} | {rel} | {int(g['is_residential_o'].sum())} / {int(g['is_residential_n'].sum())} | "
                 f"{fmt(g.loc[g['is_residential_o'], 'final_score_o'].median())} | {fmt(g.loc[g['is_residential_n'], 'final_score_n'].median())} |")
    L.append("\n\"—\": hexagon həmin versiyada yaşayış sayılmır, bal verilmir.\n")

    text = "\n".join(L) + "\n"
    summary = [f"### Overture ({st['release']})", "",
               f"- POI: {tot['overture']:,} namizəd, {tot['dup_osm'] + tot['dup_overture']:,} dublikat birləşdi, **{tot['added']:,} əlavə olundu**",
               f"- Binalar: {b['overture_total']:,} Overture, **{b['added']:,} əlavə olundu** (OSM {b['osm_buildings']:,})",
               f"- Yaşayış hexagonu: {int(m['is_residential_o'].sum()):,} → {int(m['is_residential_n'].sum()):,}; low: {int(m['low_o'].sum()):,} → {int(m['low_n'].sum()):,}",
               f"- High median / p90 / ≥95: {fmt(hi['median'])} / {fmt(hi['p90'])} / {hi['n95']}", ""]
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("\n".join(summary) + "\n")
    if prev_has_overture and (DOCS / "11-overture.md").exists() and os.environ.get("MB_OVERTURE_REPORT") != "1":
        print("previous run already had Overture: docs/11-overture.md kept")
        print("\n".join(summary))
        return
    (DOCS / "11-overture.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()

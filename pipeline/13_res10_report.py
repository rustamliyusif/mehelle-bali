import json
import os
import sys
from datetime import datetime, timezone
from importlib import import_module
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
from api.store import COMPONENTS, LEVELS, Store  # noqa: E402
from gridlib import CFG, PARENT_RES, RES, disk_cells, ring_k  # noqa: E402
from measure_api import measure  # noqa: E402

V = import_module("09_validation")
SAT = import_module("05_satellite")
OUT = ROOT / "data" / "processed"
DOC = ROOT / "docs" / "13-res10.md"
ASSETS = ROOT / "docs" / "13-res10"
FILES = ["h3_grid.parquet", "03_access.parquet", "04_scores.parquet", "05_satellite.parquet", "06_final.parquet",
         "search_index.parquet", "reverse_index.parquet", "regions.geojson"]
STEPS = ["02_h3_grid", "03_access", "04_scores", "05_satellite", "06_final", "07_search_index", "08_reverse_index", "09_validation", "pytest"]
SHOTS = [("28may", "28 May"), ("nerimanov", "Nərimanov metro"), ("xirdalan", "Xırdalan")]
BIG = 5
FOCUS = ["Gənclik", "28 May", "Nərimanov metro", "Bakmil", "Neftçilər"]
BBBIKE = (49.48, 40.20, 50.39, 40.67)
COMP = {k: c for k, (c, _) in COMPONENTS.items()}


def num(v, nd=1, sign=False) -> str:
    return "—" if v is None or pd.isna(v) else f"{v:{'+' if sign else ''},.{nd}f}"


def residential(store: Store) -> pd.DataFrame:
    d = store.df[store.residential]
    return d[["h3_id", "lat", "lon", "region", "raion", "place", "reliability", "final_score", *COMP.values()]].set_index("h3_id")


def compare(o: pd.DataFrame, n: pd.DataFrame) -> pd.DataFrame:
    parent = n.index.map(lambda c: h3.cell_to_parent(c, PARENT_RES))
    g = n.groupby(parent)
    a = g[["final_score", *COMP.values()]].mean().add_suffix("_n")
    a["kids"], a["lo"], a["hi"] = g.size(), g["final_score"].min(), g["final_score"].max()
    m = o.join(a, how="inner")
    m["delta"] = m["final_score_n"] - m["final_score"]
    m["center"] = n["final_score"].reindex([h3.cell_to_center_child(c, RES) for c in m.index]).to_numpy()
    w = CFG["final"]["weights"]
    contrib = pd.DataFrame({k: (m[f"{c}_n"] - m[c]) * w[k] for k, c in COMP.items()}).fillna(0)
    same = contrib.mul(np.sign(m["delta"]), axis=0)
    m["driver"] = same.idxmax(axis=1)
    m["cause"] = np.select([(m["center"] - m["final_score"]).abs() <= BIG, m["center"].isna()], ["inside", "edge"], "changed")
    return m


def mean_scores(store: Store) -> dict:
    r = store.df[store.residential]
    return {lvl: r.loc[r["reliability"] == lvl, "final_score"] for lvl in reversed(LEVELS)} | {"hamısı": r["final_score"]}


def scale(v: pd.Series, key: str) -> pd.Series:
    sc = CFG["satellite"]["scores"][key]
    return SAT.lin(v, sc["zero"], sc["full"]) if key == "ndvi" else SAT.lin(v, sc["zero_c"], sc["full_c"])


def satellite_section(prev: Path, so: Store, sn: Store, vo: pd.DataFrame, vn: pd.DataFrame) -> list[str]:
    a = pd.read_parquet(prev / "05_satellite.parquet").set_index("h3_id")
    b = pd.read_parquet(OUT / "05_satellite.parquet")
    raw, ring = SAT.add_scores(b, 0).set_index("h3_id"), SAT.add_scores(b).set_index("h3_id")
    b = b.set_index("h3_id")
    parent = b.index.map(lambda c: h3.cell_to_parent(c, PARENT_RES))
    res = b["is_residential"]
    L = ["Ortalama 05-in cache-indən sonra, 06-da hesablanır (`satellite.scores.smooth_km2`), peyk datası yenidən oxunmur. "
         "Pəncərə hexagon və 6 qonşusudur (~res 9 hexagonunun sahəsi), datası olmayan qonşular çıxarılır, öz datası olmayan hexagon boş qalır. "
         "Balların köhnə res 9 balları ilə müqayisəsi (yaşayış hexagonu ↔ yaşayış valideyni):\n"]
    L.append("| Bal | Versiya | Korrelyasiya | Median Δ | Orta \\|Δ\\| | \\|Δ\\| > 20 | Res 9 hexagonu daxilində std (median) |")
    L.append("|---|---|---:|---:|---:|---:|---:|")
    for label, key, col, rcol in (("İstilik", "lst", "lst_c_mean", "lst_c_ring"), ("NDVI", "ndvi", "ndvi_mean", "ndvi_ring")):
        old = scale(a[col], key).where(a["is_residential"])
        op = old.reindex(parent).to_numpy()
        for name, v in (("tək hexagon", b[col]), ("ortalanmış", ring[rcol])):
            x = scale(v, key).where(res & b[col].notna())
            d = (x - op).dropna()
            L.append(f"| {label} | {name} | {x.corr(pd.Series(op, index=x.index)):.3f} | {num(d.median(), 2, True)} | {num(d.abs().mean())} | "
                     f"{(d.abs() > 20).mean() * 100:.1f}% | {num(x.groupby(parent).std().median())} |")
    lst = CFG["satellite"]["scores"]["lst"]
    L.append(f"\nHədlər ({lst['full_c']}–{lst['zero_c']} °C) dəyişdirilməyib. NDVI-yə də eyni ortalama tətbiq olunub: tək hexagonda onun köhnə baldan fərqi istilikdən də böyük idi, "
             "çünki bir damın və ya meydanın NDVI-si məhəllənin yaşıllığı kimi göstərilirdi.\n")

    names = list(COMPONENTS)
    keep = sn.S
    order = [h3.int_to_str(int(c)) for c in sn.ids]
    finals = {}
    try:
        for ver, heat, green in (("raw", raw, raw), ("heat", ring, raw)):
            sn.S = keep.copy()
            sn.S[:, names.index("heat")] = heat["heat_score"].reindex(order).to_numpy()
            sn.S[:, names.index("green")] = green["green_score"].reindex(order).to_numpy()
            finals[ver] = sn.final_scores(np.arange(len(order)), sn.default_weights)[0]
    finally:
        sn.S = keep
    L.append("| Ünvan | İstilik: res 9 | res 10 | res 10 ortalanmış | Yaşıllıq: res 9 | res 10 | res 10 ortalanmış | Yekun: res 9 | res 10 | yalnız istilik ortalanmış | istilik + NDVI ortalanmış |")
    L.append("|---|" + "---:|" * 10)
    for (_, x), (_, y) in zip(vo.iterrows(), vn.iterrows()):
        if x["name"] not in FOCUS:
            continue
        c, i = y["h3_id"], sn.row(y["h3_id"])
        L.append(f"| {x['name']} | {num(x['heat'], 0)} | {num(raw.at[c, 'heat_score'], 0)} | **{num(ring.at[c, 'heat_score'], 0)}** | {num(x['green'], 0)} | {num(raw.at[c, 'green_score'], 0)} | "
                 f"**{num(ring.at[c, 'green_score'], 0)}** | {num(x['final'])} | {num(finals['raw'][i])} | {num(finals['heat'][i])} | **{num(y['final'])}** |")
    return L


def gap_section(prev: Path) -> list[str]:
    share = []
    for p in (prev, OUT):
        d = pd.read_parquet(p / "05_satellite.parquet", columns=["is_residential", "lst_c_mean"])
        share.append(d.loc[d["is_residential"], "lst_c_mean"].isna().mean() * 100)
    g = json.loads((ASSETS / "lst-gap.json").read_text())
    return [f"LST-si olmayan yaşayış hexagonları: res 9-da {share[0]:.1f}%, res {RES}-da {share[1]:.1f}% (Xırdalan, Hökməli, Binəqədinin qərbi). Orada istilik komponenti çıxarılır.\n", *g["text"]]


def rss() -> dict:
    p = Path(os.environ.get("RUNNER_TEMP", "/nonexistent")) / "rss.md"
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in p.read_text().splitlines()] if p.exists() else []
    return {r[0]: r[1:3] for r in rows if len(r) == 3}


def main():
    prev = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "prev"
    if not all((prev / f).exists() for f in FILES):
        print(f"previous results are incomplete in {prev}, no report")
        return
    if h3.get_resolution(pd.read_parquet(prev / "06_final.parquet", columns=["h3_id"])["h3_id"].iloc[0]) != PARENT_RES or RES == PARENT_RES:
        print("previous run is not res 9: docs/13-res10.md kept")
        return
    base = json.loads((ASSETS / "baseline.json").read_text())
    ram_old, ram_new = measure(str(prev)), measure(str(OUT))
    so, sn = Store(data_dir=prev), Store()
    o, n = residential(so), residential(sn)
    vo, vn = V.validate(so), V.validate(sn)
    oo, on = V.order_check(vo), V.order_check(vn)
    m = compare(o, n)
    local = not os.environ.get("GITHUB_ACTIONS")
    if local:
        x0, y0, x1, y1 = BBBIKE
        m = m[m["lon"].between(x0, x1) & m["lat"].between(y0, y1)]
    big = m[m["delta"].abs() > BIG]
    src = str(sn.sources)
    sc = pd.read_parquet(OUT / "04_scores.parquet", columns=["excluded_isolated", "excluded_nonres", "filled"])
    km2 = {9: h3.average_hexagon_area(9), RES: float(h3.cell_area(n.index[len(n) // 2]))}
    km2[9] = float(np.mean([h3.cell_area(c) for c in o.index[:: max(1, len(o) // 500)]]))
    km2[RES] = float(np.mean([h3.cell_area(c) for c in n.index[:: max(1, len(n) // 500)]]))
    cfg = CFG["residential"]

    L = [f"# 13 — H3 res {PARENT_RES} → res {RES}\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}; skript: `pipeline/13_res10_report.py`")
    L.append(f"- Mənbə (sonra): {src}")
    L.append(f"- Əvvəl: res 9 nəticəsi ({so.computed_at}). Sonra: res {RES} ({sn.computed_at}). Hər iki sütunda \"yaşayış\" yalnız bal verilən hexagonlardır.")
    if local:
        L.append("- ⚠️ **Lokal işləmə.** Bu rəqəmlər BBBike OSM kəsiyi ilə alınıb (sərhədin ~50%-i): kəsikdən kənarda POI və yollar yoxdur, ona görə 3-cü bölmə yalnız kəsiyin içini müqayisə edir. Tam data ilə hesabatı workflow yenidən yazır.")

    L.append("\n## 1. Ümumi\n")
    L.append(f"| Göstərici | Res 9 | Res {RES} |")
    L.append("|---|---:|---:|")
    L.append(f"| Hexagon sahəsi, km² | {km2[9]:.4f} | {km2[RES]:.4f} |")
    L.append(f"| Hexagon | {len(so.ids):,} | {len(sn.ids):,} |")
    L.append(f"| Yaşayış hexagonu | {len(o):,} | {len(n):,} |")
    L.append(f"| Yaşayış sahəsi, km² | {len(o) * km2[9]:,.0f} | {len(n) * km2[RES]:,.0f} |")
    do, dn = mean_scores(so), mean_scores(sn)
    for lvl in do:
        L.append(f"| {lvl}: pay / median / p90 | {len(do[lvl]) / len(o) * 100:.1f}% / {num(do[lvl].median())} / {num(do[lvl].quantile(.9))} | "
                 f"{len(dn[lvl]) / len(n) * 100:.1f}% / {num(dn[lvl].median())} / {num(dn[lvl].quantile(.9))} |")
    t = CFG["final"]["targets"]
    hi = dn["high"]
    ok = t["median_min"] <= hi.median() <= t["median_max"] and hi.quantile(.9) <= t["p90_max"] and (hi >= t["top_score"]).mean() * 100 < t["top_max_pct"]
    L.append(f"\nPaylanma hədəfləri (`final.targets`, high): **{'ödənir' if ok else 'ödənmir'}**. Çəkilər, τ, k və zəif komponent payı dəyişdirilməyib.")

    L.append("\n## 2. Yaşayış maskası\n")
    L.append("**Yoxlama.** Res 9-da yaşayış qonşusu olmayan hexagonlardan 20-si peyk şəklində baxılıb: yalnız 3-ü yaşayışdır (kənd kənarı, bağ evləri, seyrək evlər), "
             "17-si ferma, həbsxana, yolkənarı sənaye və ya Overture-in çılpaq torpaqda səhv tapdığı binalardır. "
             "Res 10-da təsdiqlənməmiş kiçik klasterlərdən daha 20-si baxılıb: 3-ü yaşayışdır (villalar, bağlar, kurort kottecləri), 17-si yarımstansiya, ferma, həbsxana, liman və neft mədənidir. "
             f"Süzgəc buna görə bina sayı (≥{cfg['cluster']['min_buildings']}), yaşayış landuse-u, yaşayış tipli bina və OSM `place` yaxınlığına əsaslanır (qaydalar: docs/04-scores.md).\n")
    par_n = set(n.index.map(lambda c: h3.cell_to_parent(c, PARENT_RES)))
    kept = sum(c in par_n for c in o.index)
    L.append(f"- Res 10-da təcrid süzgəci ilə çıxan hexagon: {int(sc['excluded_isolated'].sum()):,}; qeyri-yaşayış landuse ilə çıxan: {int(sc['excluded_nonres'].sum()):,}; boşluq doldurma ilə əlavə olunan: {int(sc['filled'].sum()):,}")
    L.append(f"- Köhnə {len(o):,} res 9 yaşayış hexagonundan {kept:,}-i qalır, {len(o) - kept:,}-i çıxır; {len(par_n - set(o.index)):,} yeni res 9 valideyn əlavə olunur")
    L.append(f"- Hədlər sahəyə görədir: sıxlıq {cfg['density']['min_buildings_km2']} bina/km² ({disk_cells(ring_k(cfg['density']['area_km2'], km2[RES]))} hexagonluq pəncərə ≈ bir res 9 hexagonu), landuse ≥{cfg['min_landuse_ha']} ha, "
             f"etibarlılıq {CFG['final']['reliability']['area_km2']} km²-lik qonşuluqda bina/km² və POI/km²\n")
    places = pd.read_parquet(OUT / "search_index.parquet")
    places = places[places["kind"] == "place"]
    L.append("Kiçik məntəqələr (nöqtədən ~1 km-də yaşayış hexagonu):\n")
    L.append("| Məntəqə | Res 9 | Res 10 |")
    L.append("|---|---:|---:|")
    for name in ["Çeyildağ", "Çilov", "Qobustan", "Səngəçal", "Ələt", "Güzdək"]:
        r = places[places["label"].str.startswith(name, na=False)]
        if r.empty:
            continue
        r = r.iloc[0]
        cnt = [sum(c in idx for c in h3.grid_disk(h3.latlng_to_cell(r["lat"], r["lon"], res), k)) for idx, res, k in ((set(o.index), 9, 3), (set(n.index), RES, 8))]
        L.append(f"| {r['label']} | {cnt[0]} | {cnt[1]} |")

    L.append(f"\n## 3. Res {RES} → res 9 aqreqatı, köhnə ballarla\n")
    L.append(f"Valideyn balı yaşayış övladlarının ortalamasıdır. Hər iki versiyada yaşayış olan {len(m):,} res 9 hexagonu:\n")
    L.append(f"- korrelyasiya {m['final_score'].corr(m['final_score_n']):.3f}, Δ median {num(m['delta'].median(), 2, True)}, p5/p95 {num(m['delta'].quantile(.05), 1, True)} / {num(m['delta'].quantile(.95), 1, True)}")
    L.append(f"- |Δ| > {BIG}: **{len(big):,}** hexagon ({len(big) / len(m) * 100:.1f}%)\n")
    cc = big["cause"].value_counts()
    L.append("| Səbəb | Hexagon |")
    L.append("|---|---:|")
    L.append(f"| Mərkəz övladının balı köhnə baldan ≤{BIG} fərqlidir. Köhnə bal bir nöqtəyə (mərkəzə) aid idi, yenisi hexagonun içindəki fərqi görür | {int(cc.get('inside', 0)):,} |")
    L.append(f"| Mərkəz övladı yaşayış deyil: köhnə bal evsiz nöqtədən ölçülürdü, yenisi evlərin olduğu hissədən | {int(cc.get('edge', 0)):,} |")
    L.append(f"| Mərkəz övladının öz balı >{BIG} dəyişib (kiçik hexagonda peyk ortalaması, OSM/Overture yenilənməsi) | {int(cc.get('changed', 0)):,} |")
    dv = big["driver"].value_counts()
    L.append("\nDəyişməni ən çox çəkən komponent (çəki ilə): " + ", ".join(f"{COMPONENTS[k][1]} {v:,}" for k, v in dv.items()) + ".\n")
    L.append("Ən böyük 15 dəyişmə:\n")
    L.append("| h3_id (res 9) | Ərazi | Əvvəl | Sonra | Δ | Övlad (min–maks) | Mərkəz övladı | Əsas komponent |")
    L.append("|---|---|---:|---:|---:|---|---:|---|")
    for h, r in big.sort_values("delta", key=np.abs, ascending=False).head(15).iterrows():
        c = COMP[r["driver"]]
        L.append(f"| `{h}` | {r['place'] or r['region']} | {num(r['final_score'])} | {num(r['final_score_n'])} | {num(r['delta'], 1, True)} | {int(r['kids'])} ({num(r['lo'], 0)}–{num(r['hi'], 0)}) | "
                 f"{num(r['center'])} | {COMPONENTS[r['driver']][1]} {num(r[c], 0)}→{num(r[c + '_n'], 0)} |")

    L.append("\n## 4. 20 validasiya ünvanı\n")
    L.append("| Ünvan | Gözlənilən | Res 9 | Res 10 | Δ | Halqa əvvəl | sonra | Etibarlılıq |")
    L.append("|---|---|---:|---:|---:|---:|---:|---|")
    for (_, a), (_, b) in zip(vo.iterrows(), vn.iterrows()):
        L.append(f"| {a['name']} | {a['expected']} | {num(a['final'])} | {num(b['final'])} | {num(b['final'] - a['final'], 1, True)} | {num(a['ring'])} | {num(b['ring'])} | {a['reliability']} → {b['reliability']} |")
    moved = [(a, b) for (_, a), (_, b) in zip(vo.iterrows(), vn.iterrows()) if abs(b["final"] - a["final"]) > BIG]
    if moved:
        L.append(f"\n|Δ| > {BIG} olan {len(moved)} ünvan. Ünvan bir hexagonla təmsil olunur; hexagon kiçildiyi üçün mərkəzi nöqtəyə yaxınlaşır və komponentlər yerdəyişir:\n")
        L.append("| Ünvan | Mərkəzin nöqtədən məsafəsi, m (əvvəl → sonra) | Komponentlər (əvvəl → sonra, fərq ≥5) |")
        L.append("|---|---|---|")
        for a, b in moved:
            far = [h3.great_circle_distance((r["lat"], r["lon"]), h3.cell_to_latlng(r["h3_id"]), unit="m") for r in (a, b)]
            parts = [f"{COMPONENTS[k][1]} {num(a[k], 0)}→{num(b[k], 0)}" for k in COMPONENTS if pd.notna(a[k]) and pd.notna(b[k]) and abs(b[k] - a[k]) >= 5]
            L.append(f"| {a['name']} | {far[0]:.0f} → {far[1]:.0f} | {', '.join(parts)} |")
    both = vo["final"].notna() & vn["final"].notna()
    L.append("\n| Yoxlama | Res 9 | Res 10 |")
    L.append("|---|---:|---:|")
    L.append(f"| Spearman ρ, gözlənilən qrup ↔ bal | {oo['spearman']:.2f} (p={oo['spearman_p']:.3f}) | {on['spearman']:.2f} (p={on['spearman_p']:.3f}) |")
    L.append(f"| Spearman ρ, gözlənilən qrup ↔ halqa | {oo['ring_spearman']:.2f} | {on['ring_spearman']:.2f} |")
    L.append("| Qrup medianları yüksək / orta / aşağı | " + " | ".join(" / ".join(num(x["median"][g]) for g in ("yüksək", "orta", "aşağı")) for x in (oo, on)) + " |")
    L.append(f"| Sıra düzgündür | {'✓' if oo['ordered'] else '✗'} | {'✓' if on['ordered'] else '✗'} |")
    L.append(f"\nKöhnə və yeni balın sırası: Spearman ρ = **{spearmanr(vo.loc[both, 'final'], vn.loc[both, 'final']).statistic:.2f}**.")

    L.append("\n## 5. Vaxt, RAM və fayllar\n")
    L.append(f"\"Əvvəl\" [res 9 CI işləməsidir]({base['ci_run']}); \"sonra\" {'lokal işləmədir (CI maşınından fərqli)' if local else 'bu işləmədir'}.\n")
    now = rss()
    L.append("| Addım | Maks. RSS əvvəl | sonra | Müddət əvvəl | sonra |")
    L.append("|---|---:|---:|---:|---:|")
    for s in STEPS:
        a, b = base["steps"].get(s, ["—", "—"]), now.get(s, ["—", "—"])
        cached = s == "05_satellite" and b[1].startswith("0:")
        L.append(f"| {s} | {a[0]} | {b[0]} | {a[1]} | {b[1]}{' (cache-dən)' if cached else ''} |")
    L.append("\n05-in \"əvvəl\" rəqəmi [ilk tam hesablamadandır](https://github.com/rustamliyusif/mehelle-bali/actions/runs/51120298270), sonrakı işləmələr cache-dən ~1 saniyədir. Resolution cache açarına daxildir, res 10-un ilk işləməsi peyk datasını yenidən oxuyur.\n")
    L.append("| Fayl | Əvvəl, MB | Sonra, MB |")
    L.append("|---|---:|---:|")
    size = lambda d: [(d / f).stat().st_size / 1e6 for f in FILES]
    a, b = size(prev), size(OUT)
    for f, x, y in zip(FILES, a, b):
        L.append(f"| {f} | {x:.2f} | {y:.2f} |")
    L.append(f"| **Cəmi** | {sum(a):.2f} | {sum(b):.2f} |")

    L.append("\n## 6. API yaddaşı\n")
    L.append("Ölçmə: `pipeline/measure_api.py` (uvicorn, 24 paralel müştəri, 120 sorğu: bütün Abşeron res 9 aqreqatı, şəhər res 10, `/score`, `/search`). Render limiti 512 MB, hədəf <400 MB.\n")
    L.append("| | Köhnə kod, res 9 data | Yeni kod, res 9 data | Yeni kod, res 10 data |")
    L.append("|---|---:|---:|---:|")
    ac = base["api_old_code"]
    L.append(f"| Başlanğıc RSS / pik, MB | {ac['start_rss_mb']} / {ac['start_peak_mb']} | " + " | ".join(f"{r['start']['rss_mb']} / {r['start']['peak_mb']}" for r in (ram_old, ram_new)) + " |")
    L.append(f"| Yük altında RSS / pik, MB | {ac['load_rss_mb']} / {ac['load_peak_mb']} | " + " | ".join(f"{r['load']['rss_mb']} / **{r['load']['peak_mb']}**" for r in (ram_old, ram_new)) + " |")
    L.append("| `/hexes` bütün Abşeron, zoom 9 | — | " + " | ".join(f"{r['wide']['ms']} ms, {r['wide']['gzip_kb']} KB" for r in (ram_old, ram_new)) + " |")
    L.append("| `/hexes` şəhər mərkəzi, zoom 13 | — | " + " | ".join(f"{r['city']['ms']} ms, {r['city']['gzip_kb']} KB" for r in (ram_old, ram_new)) + " |")
    L.append("\nKöhnə kodun ölçməsi lokal idi (24 paralel `/hexes`).")

    L.append("\n## 7. Peyk balları: ətraf üzrə ortalama\n")
    L.append(f"Landsat-ın termal bandı ~100 m-lik ölçmədir, res {RES} hexagonunun eni isə ~{2 * h3.average_hexagon_edge_length(RES, unit='m') * .866:.0f} m-dir: bir hexagona 1–2 müstəqil termal ölçmə düşür və bir isti dam balı 0-a endirə bilirdi.")
    L += satellite_section(prev, so, sn, vo, vn)
    L.append("\n### 7.1. LST boşluğu\n")
    L += gap_section(prev)

    L.append("\n## 8. API və köhnə linklər\n")
    L.append(f"- `/hexes?bbox=…&zoom=`: zoom < 13 və ya parametr yoxdursa res 9 aqreqatı, zoom ≥ 13 res {RES}. Cavabda `resolution` var.")
    L.append("- `/hex/{res 9 id}`: yaşayış övladlarının ortalaması (`aggregated_from`); `/hex/{res 10 id}` res 9 datada valideyni qaytarır.")
    L.append("- `/yer` linkləri koordinatla işləyir. Nöqtənin kiçik hexagonu yaşayış deyilsə (küçə, həyət), ≤200 m-dəki ən yaxın yaşayış hexagonunun balı verilir və cavabda `snap_m` ilə bildirilir.")

    L.append("\n## 9. Screenshot-lar\n")
    L.append("Sol: res 9 (canlı data). Sağ: res 10 (lokal işləmə, BBBike OSM kəsiyi; bu üç nöqtə kəsiyin içindədir). © OpenStreetMap contributors.\n")
    for key, label in SHOTS:
        L.append(f"**{label}**\n\n| Əvvəl | Sonra |\n|---|---|\n| ![{label}, res 9](13-res10/{key}-before.png) | ![{label}, res 10](13-res10/{key}-after.png) |\n")
    DOC.write_text("\n".join(L).rstrip() + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

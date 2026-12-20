import itertools
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import h3
import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from api.store import COMPONENTS, Store  # noqa: E402

OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"

GROUPS = {"yüksək": (70, 101), "orta": (45, 70), "aşağı": (0, 45)}
GROUP_ORDER = ["aşağı", "orta", "yüksək"]

ADDRESSES = [
    ("28 May", "28 May", "metro", "yüksək", "mərkəz, iki xəttin qovşağı, sıx xidmət"),
    ("Fəvvarələr meydanı", "Fəvvarələr meydanı", "poi", "yüksək", "tarixi mərkəz, metro və xidmət yaxın"),
    ("Gənclik", "Gənclik", "metro", "yüksək", "mərkəzə yaxın, metro, Gənclik parkı"),
    ("Nərimanov metro", "Nəriman Nərimanov metro", "metro", "yüksək", "sıx yaşayış, metro, Gənclik Mall"),
    ("Elmlər Akademiyası", "Elmlər Akademiyası", "metro", "yüksək", "Yasamal, metro, universitetlər"),
    ("İnşaatçılar", "İnşaatçılar", "metro", "yüksək", "Yasamal, metro, sıx məhəllə"),
    ("Memar Əcəmi", "Memar Əcəmi", "metro", "yüksək", "Nəsimi/Binəqədi sərhədi, iki xətt, bazar"),
    ("Nizami metro", "Nizami metro", "metro", "yüksək", "mərkəz, metro"),
    ("8-ci km", "8-ci km Bazarı", "poi", "orta", "sıx, amma magistral və sənaye yaxın"),
    ("Əhmədli", "Əhmədli", "metro", "orta", "metro var, yaşıllıq az, yay isti"),
    ("Həzi Aslanov", "Həzi Aslanov", "metro", "orta", "xəttin sonu, yeni massivlər"),
    ("Neftçilər", "Neftçilər", "metro", "orta", "metro var, sənaye zonasına yaxın"),
    ("Qara Qarayev", "Qara Qarayev", "metro", "orta", "metro, sıx sovet massivi, magistral"),
    ("Koroğlu", "Koroğlu", "metro", "orta", "metro, böyük qovşaq və magistral"),
    ("Bakmil", "Bakmil", "metro", "orta", "metro, amma depo və sənaye ətrafı"),
    ("Binəqədi qəsəbəsi", "Binəqədi qəsəbəsi", "place", "aşağı", "metrosuz qəsəbə, infrastruktur zəif"),
    ("Sulutəpə", "Sulutəpə", "place", "aşağı", "metrosuz, dağınıq fərdi evlər"),
    ("Biləcəri", "Biləcəri", "place", "aşağı", "metrosuz, dəmiryolu qovşağı"),
    ("Masazır", "Masazır", "place", "aşağı", "Abşeron, metrosuz, yeni tikililər"),
    ("Xırdalan", "Xırdalan", "place", "orta", "şəhər, xidmət var, metro yoxdur"),
]


def group_of(v: float) -> str | None:
    if v is None or np.isnan(v):
        return None
    for g, (lo, hi) in GROUPS.items():
        if lo <= v < hi:
            return g
    return None


def nearest_residential(store: Store, h3_id: str, max_k: int = 3) -> tuple[str | None, int]:
    for k in range(max_k + 1):
        ring = [c for c in h3.grid_ring(h3_id, k) if store.row(c) is not None and store.residential[store.row(c)]]
        if ring:
            best = min(ring, key=lambda c: h3.great_circle_distance(h3.cell_to_latlng(c), h3.cell_to_latlng(h3_id)))
            return best, k
    return None, -1


def ring_mean(store: Store, h3_id: str, w: dict) -> float:
    rows = [store.row(c) for c in h3.grid_disk(h3_id, 1)]
    rows = np.array([r for r in rows if r is not None and store.residential[r]])
    if len(rows) == 0:
        return float("nan")
    f, _ = store.final_scores(rows, w)
    return float(np.nanmean(f))


def explain_mismatch(expected: str, actual: str, comps: dict, expl: list[str]) -> str:
    if expected == actual:
        return ""
    up = GROUP_ORDER.index(actual) > GROUP_ORDER.index(expected)
    avail = {k: v for k, v in comps.items() if v is not None and not np.isnan(v)}
    ranked = sorted(avail.items(), key=lambda kv: kv[1], reverse=up)
    drivers = [f"{COMPONENTS[k][1]} {v:.0f}" for k, v in ranked[:3]]
    missing = [COMPONENTS[k][1] for k, v in comps.items() if v is None or np.isnan(v)]
    s = ("yuxarı çəkən: " if up else "aşağı çəkən: ") + ", ".join(drivers)
    if missing:
        s += f"; data yoxdur: {', '.join(missing)}"
    return s


def validate(store: Store) -> pd.DataFrame:
    w = store.default_weights
    rows = []
    for name, query, kind, expected, why in ADDRESSES:
        hits = store.search(query, 5)
        hit = next((h for h in hits if h["kind"] == kind), hits[0] if hits else None)
        rec = {"name": name, "query": query, "expected": expected, "why": why}
        if hit is None:
            rows.append({**rec, "found": False})
            continue
        h0 = store.cell(hit["lat"], hit["lon"])
        hid, k = (h0, 0) if store.row(h0) is not None and store.residential[store.row(h0)] else nearest_residential(store, h0)
        rec.update(found=True, match_label=hit["label"], match_kind=hit["kind"], top_is_expected=hits[0]["kind"] == kind,
                   lat=hit["lat"], lon=hit["lon"], h3_id=hid, shift_k=k)
        if hid is None:
            rows.append(rec)
            continue
        i = store.row(hid)
        f, _ = store.final_scores(np.array([i]), w)
        r = store.df.iloc[i]
        comps = {c: (None if pd.isna(r[col]) else float(r[col])) for c, (col, _) in COMPONENTS.items()}
        rec.update(final=round(float(f[0]), 1), ring=round(ring_mean(store, hid, w), 1), reliability=r["reliability"],
                   raion=r["raion"], region=r["region"], **{c: comps[c] for c in COMPONENTS},
                   explanation=r["explanation_text"])
        rec["actual"] = group_of(rec["final"])
        rec["ring_group"] = group_of(rec["ring"])
        rec["match"] = rec["actual"] == expected
        rec["reason"] = explain_mismatch(expected, rec["actual"], comps, list(r["explanations"]))
        rows.append(rec)
    return pd.DataFrame(rows)


def units(store: Store) -> dict[str, np.ndarray]:
    df = store.df
    res = store.residential
    out = {}
    for name, idx in df[res & df["raion"].notna()].groupby("raion").groups.items():
        out[name] = np.array([df.index.get_loc(i) for i in idx])
    return out


def settlements(store: Store, min_hex: int = 20) -> dict[str, np.ndarray]:
    df = store.df[store.residential]
    sizes = df.groupby("place").size()
    keep = sizes[sizes >= min_hex].index
    return {p: np.array([store.df.index.get_loc(i) for i in df[df["place"] == p].index]) for p in keep}


def ranking(store: Store, groups: dict[str, np.ndarray], w: dict) -> pd.Series:
    med = {g: float(np.nanmedian(store.final_scores(rows, w)[0])) for g, rows in groups.items()}
    return pd.Series(med).sort_values(ascending=False)


def sensitivity(store: Store, groups: dict[str, np.ndarray], delta: float = 10) -> tuple[pd.Series, pd.DataFrame]:
    base_w = store.default_weights
    base = ranking(store, groups, base_w)
    base_pos = pd.Series(range(1, len(base) + 1), index=base.index)
    rows = []
    for k, sign in itertools.product(COMPONENTS, (+1, -1)):
        w = dict(base_w)
        w[k] = max(0.0, w[k] + sign * delta)
        r = ranking(store, groups, w)
        pos = pd.Series(range(1, len(r) + 1), index=r.index).reindex(base_pos.index)
        shift = (pos - base_pos).abs()
        tau = kendalltau(base_pos, pos).statistic
        rho = spearmanr(base_pos, pos).statistic
        rows.append({"component": k, "delta": sign * delta, "weight": w[k], "kendall_tau": tau, "spearman": rho,
                     "changed": int((shift > 0).sum()), "max_shift": int(shift.max()),
                     "score_shift": float((r.reindex(base.index) - base).abs().max()),
                     "top": r.index[0], "order": " > ".join(r.index[:5]) if len(r) <= 6 else None})
    return base, pd.DataFrame(rows)


def bus_whatif(store: Store, val: pd.DataFrame, factors=(0.8, 0.6, 0.5, 0.0)) -> pd.DataFrame:
    sc = pd.read_parquet(OUT / "04_scores.parquet", columns=["h3_id", "metro_score", "bus_stop_score"]).set_index("h3_id")
    sc = sc.reindex(store.df["h3_id"])
    ti = list(COMPONENTS).index("transport")
    store.S = store.S.copy()
    orig = store.S[:, ti].copy()
    rows = []
    ok = val[val["h3_id"].notna()]
    idx = np.array([store.row(h) for h in ok["h3_id"]])
    res = store.residential
    try:
        for bf in factors:
            t = np.maximum(sc["metro_score"].to_numpy(), sc["bus_stop_score"].to_numpy() * bf)
            store.S[:, ti] = np.where(res, t, np.nan)
            f, _ = store.final_scores(idx, store.default_weights)
            groups = [group_of(x) for x in f]
            allf, _ = store.final_scores(np.flatnonzero(res), store.default_weights)
            rows.append({"bus_factor": bf, "match": int(sum(g == e for g, e in zip(groups, ok["expected"]))),
                         "median_all": float(np.nanmedian(allf)),
                         **{n: round(float(x), 1) for n, x in zip(ok["name"], f)}})
    finally:
        store.S[:, ti] = orig
    return pd.DataFrame(rows)


def md_table(df: pd.DataFrame, cols: list[tuple[str, str]]) -> list[str]:
    L = ["| " + " | ".join(h for _, h in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c, _ in cols:
            v = r.get(c)
            if isinstance(v, float):
                cells.append("—" if np.isnan(v) else f"{v:.0f}" if c in COMPONENTS else f"{v:.1f}")
            elif isinstance(v, (bool, np.bool_)):
                cells.append("✓" if v else "✗")
            else:
                cells.append("—" if v is None else str(v))
        L.append("| " + " | ".join(cells) + " |")
    return L


HAND_HEAD = "## 8. Nəticələr və bilinən məhdudiyyətlər\n"


def write_doc(store, val, base_r, sens_r, base_s, sens_s, whatif, n_settl):
    sc = pd.read_parquet(OUT / "04_scores.parquet")
    res = store.df[store.residential]
    rc = yaml_cfg()["residential"]
    ok = val[val["final"].notna()]
    ordinal = ok["expected"].map(GROUP_ORDER.index)
    rho = spearmanr(ordinal, ok["final"]).statistic
    L = ["# 09 — Validasiya\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append("- Skript: `pipeline/09_validation.py`; çıxışlar `data/processed/09_validation.csv`, `09_validation.json`, `09_bus_whatif.csv`")
    L.append(f"- Data: `06_final.parquet` ({len(store.df):,} hexagon, {int(store.residential.sum()):,} yaşayış), default çəkilər "
             + ", ".join(f"{COMPONENTS[k][1]} {v:.0f}" for k, v in store.default_weights.items()) + "\n")

    L.append("## 1. Yaşayış maskası\n")
    ex = rc["exclude"]
    L.append(f"Maskaya iki dəyişiklik edildi (04-scores, `config.yaml` → `residential`):\n")
    L.append(f"1. `landuse={'|'.join(ex['landuse'])}` poliqonları (OSM-dən yeni `landuse_nonres` kateqoriyası, "
             f"{len(gpd_read('landuse_nonres')):,} obyekt) hexagonun ≥{ex['min_share'] * 100:.0f}%-ni örtür, yaşayış landuse payından böyükdür "
             "və hexagonda yaşayış tipli bina yoxdursa, hexagon yaşayış sayılmır.")
    L.append(f"2. `landuse=residential` şərti üçün kəsişmə kifayət deyil, poliqon hexagonun ≥{rc['min_landuse_share'] * 100:.0f}%-ni örtməlidir. "
             "Əvvəlki ən aşağı 10 siyahısında hexagonlar yaşayış poliqonunun kənarına toxunduğu üçün maskaya düşürdü (06-final).\n")
    L.append("| | Hexagon |")
    L.append("|---|---:|")
    L.append("| Əvvəlki maska (8-ci mərhələ) | 7,638 |")
    base = int(((sc["n_buildings"] >= rc["min_buildings"]) | sc["residential_landuse"]).sum())
    L.append(f"| `landuse=residential` yalnız kənarı ilə toxunan (<{rc['min_landuse_share'] * 100:.0f}%), binası 5-dən az | {7638 - base:,} |")
    L.append(f"| Qeyri-yaşayış landuse istisnası ilə çıxan | {int(sc['excluded_nonres'].sum()):,} |")
    L.append(f"| **Yeni maska** | {int(sc['is_residential'].sum()):,} |")
    L.append("")
    low = res.nsmallest(10, "final_score")
    L.append("Yeni ən aşağı 10 yaşayış hexagonu:\n")
    L.append("| # | h3_id | Ərazi | Ən yaxın məntəqə | Yekun | Nəqliyyat | Təhsil | Gündəlik | Yaşayış landuse % | Qeyri-yaşayış % | Bina |")
    L.append("|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|")
    scx = sc.set_index("h3_id")
    for i, (_, r) in enumerate(low.iterrows(), 1):
        x = scx.loc[r["h3_id"]]
        L.append(f"| {i} | `{r['h3_id']}` | {r['region']} | {r['place']} ({r['place_dist_m'] / 1000:.1f} km) | {r['final_score']:.1f} | "
                 f"{r['transport_score']:.0f} | {r['education_score']:.0f} | {r['daily_score']:.0f} | "
                 f"{x['residential_landuse_share'] * 100:.0f} | {x['nonres_landuse_share'] * 100:.0f} | {int(x['n_buildings'])} |")
    L.append("")

    L.append("## 2. Axtarış sıralaması\n")
    L.append("Metro stansiyaları indeksə ayrıca `metro` növü kimi əlavə edildi (əvvəl yalnız girişlər POI kimi vardı). "
             "Sıralama: `uyğunluq + bonus + 4 × prioritet − min(0.4 × km, 12)`; prioritet rayon 6, metro 5, məkan 4, küçə 3, POI 2, ünvan 1; "
             "km Fəvvarələr meydanına məsafədir (07-api). Testlər: `api/tests/test_api.py::test_search_ranking`.\n")
    L.append("| Sorğu | 1-ci nəticə | 2-ci | 3-cü |")
    L.append("|---|---|---|---|")
    for q in ["Gənclik", "28 May", "Nərimanov", "Əhmədli", "Xırdalan", "Binəqədi qəsəbəsi"]:
        hits = store.search(q, 3)
        cells = [f"{h['label']} ({h['kind']}{'/' + h['subtype'] if h['kind'] == 'place' else ''}, {h['center_km']:.0f} km)" for h in hits]
        L.append(f"| {q} | " + " | ".join(cells + ["—"] * (3 - len(cells))) + " |")
    L.append("")

    L.append("## 3. 20 tanınmış ünvan\n")
    L.append("Qruplar: **yüksək** ≥70, **orta** 45–70, **aşağı** <45. Gözlənilən qrup ünvanın ümumi təsvirinə görə öncədən yazılıb "
             "(sütun \"Niyə\"), sonra bal hesablanıb. Nöqtə axtarışın ilk uyğun nəticəsidir (metro stansiyası və ya OSM `place` nöqtəsi). "
             "Nöqtə yaşayış hexagonuna düşmürsə, ən yaxın yaşayış hexagonu götürülür (`k`). \"Halqa\" hexagon və 6 qonşusunun ortalamasıdır.\n")
    t = val.copy()
    t["grp"] = t["actual"].fillna("—")
    t["ok"] = t["match"].map({True: "✓", False: "✗"})
    L.extend(md_table(t, [("name", "Ünvan"), ("match_label", "Tapılan"), ("why", "Niyə"), ("expected", "Gözlənilən"),
                          ("final", "Bal"), ("ring", "Halqa"), ("grp", "Real"), ("ok", "Uyğun"), ("shift_k", "k"),
                          ("transport", "Nəql."), ("education", "Təhs."), ("daily", "Gündəlik"), ("green", "Yaşıl."),
                          ("noise", "Səs"), ("heat", "İstilik"), ("reliability", "Etib.")]))
    L.append(f"\nUyğunluq: **{int(val['match'].sum())}/{len(val)}** (halqa ortalaması ilə {int((val['ring_group'] == val['expected']).sum())}/{len(val)}). "
             f"Gözlənilən qrupun sırası ilə bal arasında Spearman ρ = {rho:.2f}.\n")
    mm = val[~val["match"].astype(bool)]
    L.append("Uyğunsuzluqlar (avtomatik, ən güclü 3 komponent):\n")
    for _, r in mm.iterrows():
        L.append(f"- **{r['name']}** ({r['expected']} → {r['actual']}, {r['final']:.1f}): {r['reason']}")
    L.append("")

    L.append("## 4. Avtobus əmsalı üzrə what-if\n")
    L.append("`transport = max(metro, avtobus × bus_factor)`. Hazırkı dəyər 0.8-dir (4-cü mərhələdə təsdiqlənib). Cədvəl yalnız təhlildir, config dəyişməyib.\n")
    names = [c for c in whatif.columns if c not in ("bus_factor", "match", "median_all")]
    pick = ["Binəqədi qəsəbəsi", "Biləcəri", "Xırdalan", "Sulutəpə", "Masazır", "8-ci km"]
    L.append("| bus_factor | Uyğunluq | Yaşayış median | " + " | ".join(pick) + " |")
    L.append("|---:|---:|---:|" + "---:|" * len(pick))
    for _, r in whatif.iterrows():
        L.append(f"| {r['bus_factor']} | {int(r['match'])}/{len(val)} | {r['median_all']:.1f} | " + " | ".join(f"{r[n]:.1f}" for n in pick) + " |")
    L.append("")

    L.append("## 5. Həssaslıq testi (çəki ±10)\n")
    L.append("Hər komponentin çəkisi ayrıca +10 və −10 dəyişdirilir (0-dan aşağı düşmür), qalanları default qalır. "
             "Vahidin balı onun yaşayış hexagonlarının median yekun balıdır.\n")
    L.append("### 5.1. Rayonlar (OSM-də poliqonu tam olan 5 rayon)\n")
    L.append("Baza sıralama: " + " > ".join(f"{k} ({v:.1f})" for k, v in base_r.items()) + "\n")
    L.extend(sens_table(sens_r, with_order=True))
    L.append(f"\n### 5.2. Məhəllələr (ən yaxın OSM `place` üzrə, ≥20 yaşayış hexagonu olan {n_settl} vahid)\n")
    L.extend(sens_table(sens_s, with_order=False))
    L.append("")

    L.append("## 6. Sanity testləri\n")
    L.append("`api/tests/test_sanity.py` (pytest):\n")
    L.append("- `time_score` piyada vaxtı artdıqca azalır və ya sabit qalır; metro yaxınlaşdıqca `transport = max(metro, avtobus × 0.8)` azalmır (sintetik və real 03/04 datası üzrə);")
    L.append("- null komponent yekun balı 0-a çəkmir: yekun bal yalnız mövcud komponentlərin çəkili ortalamasıdır, mövcud komponentlərin min–max aralığındadır və null-u 0 saymaqdan yüksəkdir; istilik çəkisi 100 olsa belə, LST-siz hexagonların balı dəyişmir;")
    L.append("- 06-dakı bütün komponent və yekun ballar, həmçinin 25 təsadüfi çəki dəsti ilə hesablanan ballar 0–100 aralığındadır, effektiv çəkilərin cəmi 100%-dir;")
    L.append("- yaşayış olmayan hexagonun balı yoxdur, hər yaşayış hexagonunun balı var.\n")
    L.append("## 7. Frontend düzəlişləri\n")
    L.append("- Xəritə etiketləri: hər simvol qatında `text-field = coalesce(name:az, name)` (OpenFreeMap stili default `name:en`-ə üstünlük verirdi).")
    L.append("- Rəng: hexagon dolğusu, kartdakı bal nişanı, komponent zolaqları, axtarış nişanları və leqenda eyni `scoreColor()` funksiyasından gəlir (`web/src/lib/colors.ts`); hexagonların rəngi JS-də hesablanıb feature-a `color` kimi yazılır.")
    L.append("- Çəkisi 0 olan komponent kartda `opacity: 0.4` ilə göstərilir.")
    L.append("- Screenshot-lar yeniləndi: `docs/08-frontend/01-desktop-card-weights.png`, `02-mobile-bottom-sheet.png`.\n")
    out = DOCS / "09-validation.md"
    prev = out.read_text().split(HAND_HEAD, 1)[1].strip() if out.exists() and HAND_HEAD in out.read_text() else ""
    L.append(HAND_HEAD)
    L.append(prev or "<!-- FINDINGS -->")
    out.write_text("\n".join(L) + "\n")


def sens_table(sens: pd.DataFrame, with_order: bool) -> list[str]:
    head = "| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi |" + (" Sıralama |" if with_order else "")
    L = [head, "|---|---:|---:|---:|---:|---:|---:|" + ("---|" if with_order else "")]
    for _, r in sens.iterrows():
        row = (f"| {COMPONENTS[r['component']][1]} | {r['delta']:+.0f} | {r['weight']:.0f} | {r['kendall_tau']:.2f} | {r['changed']} | "
               f"{r['max_shift']} | {r['score_shift']:.1f} |")
        if with_order:
            row += f" {r['order']} |"
        L.append(row)
    return L


def yaml_cfg():
    import yaml
    from api.store import CONFIG_PATH
    return yaml.safe_load(CONFIG_PATH.read_text())


def gpd_read(name):
    import geopandas as gpd
    return gpd.read_parquet(ROOT / "data" / "raw" / f"{name}.parquet")


def main():
    store = Store()
    val = validate(store)
    val.drop(columns=["explanation"], errors="ignore").to_csv(OUT / "09_validation.csv", index=False)
    rg = units(store)
    base_r, sens_r = sensitivity(store, rg)
    st = settlements(store)
    base_s, sens_s = sensitivity(store, st)
    whatif = bus_whatif(store, val)
    whatif.to_csv(OUT / "09_bus_whatif.csv", index=False)
    print(whatif.T.to_string())
    summary = {
        "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "n": int(len(val)), "match": int(val["match"].sum()),
        "ring_match": int((val["ring_group"] == val["expected"]).sum()),
        "raions": base_r.round(1).to_dict(),
        "raion_sensitivity": sens_r.to_dict("records"),
        "settlements_n": len(st),
        "settlement_sensitivity": sens_s.drop(columns=["order"]).to_dict("records"),
    }
    write_doc(store, val, base_r, sens_r, base_s, sens_s, whatif, len(st))
    (OUT / "09_validation.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, default=float))
    print(val[["name", "match_label", "match_kind", "expected", "final", "ring", "actual", "match", "reason"]].to_string())
    print(base_r)
    print(sens_r.to_string())
    print(len(st))
    print(sens_s.drop(columns=["order"]).to_string())


if __name__ == "__main__":
    main()

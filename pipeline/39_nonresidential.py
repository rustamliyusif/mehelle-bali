import json
import os
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
import changes  # noqa: E402
from gridlib import UTM, cells_at, polygons  # noqa: E402
from nonres import GROUPS, NON, UNSURE, manual, run, sources  # noqa: E402

OUT = ROOT / "data" / "processed"
SITE = "https://mehelle-bali.vercel.app"
SEED = 20261224
CHECK = (ROOT / "pipeline" / "nonres_check.md").read_text()


def patches(e: pd.DataFrame, a: gpd.GeoDataFrame) -> list[dict]:
    d = e[e["group"] == NON].set_index("h3_id")
    left, out = set(d.index), []
    lots = a[a["kind"].notna() & a["name"].notna()]
    tree = shapely.STRtree(lots.geometry.to_numpy())
    while left:
        stack, comp = [left.pop()], []
        while stack:
            c = stack.pop()
            comp.append(c)
            near = left & set(h3.grid_disk(c, 1))
            left -= near
            stack += near
        out.append(comp)
    rows = []
    for comp in sorted(out, key=lambda c: (-len(c), min(c)))[:30]:
        g = shapely.union_all(gpd.GeoSeries(polygons(np.array(comp)), crs=4326).to_crs(UTM).to_numpy())
        hit = tree.query(g, predicate="intersects")
        size = pd.Series(shapely.area(shapely.intersection(lots.geometry.to_numpy()[hit], g)), index=lots["name"].to_numpy()[hit]).groupby(level=0).sum().sort_values(ascending=False)
        m = d.loc[comp]
        mid = m.iloc[((m["lat"] - m["lat"].mean()) ** 2 + (m["lon"] - m["lon"].mean()) ** 2).to_numpy().argmin()]
        rows.append({"n": len(comp), "kind": ", ".join(m["kind"].value_counts().index[:2]), "names": "; ".join(size[size > 5000].index[:3]) or "adsız", "place": m["place"].mode().get(0, "?"), "lat": mid["lat"], "lon": mid["lon"], "score": m["final_score"].median()})
    return rows


def link(r) -> str:
    return f"[peyk]({SITE}/?lat={r['lat']:.5f}&lon={r['lon']:.5f}&z=17&base=sat)"


def pages(path: Path) -> dict:
    return {u["slug"]: u for u in json.loads(path.read_text())["items"]}


def report(e: pd.DataFrame, a: gpd.GeoDataFrame, prev: Path, meta: str) -> str:
    n = e["group"].value_counts()
    L = ["# 24 — Qeyri-yaşayış hexagonları", "", f"Gizlətmə: {'aktiv' if changes.on('nonres_hide') else 'sönülü'}. Mənbə: {meta}. Skriptlər: `pipeline/nonres.py`, `pipeline/39_nonresidential.py`.", "", CHECK,
         "## Qruplar", "", "Bal sütunları gizlətmədən əvvəlki baldır.", "", "| Qrup | Hexagon | Pay | Median bal | Etibarlılığı aşağı |", "|---|---:|---:|---:|---:|"]
    for g in GROUPS:
        m = e[e["group"] == g]
        L.append(f"| {g} | {len(m):,} | {len(m) / len(e):.1%} | {m['final_score'].median():.1f} | {(m['reliability'] == 'low').mean():.0%} |")
    auto = e.assign(why=np.where(e["manual"], "əl ilə düzəliş", e["why"]))
    L += ["", "| Qrup | Səbəb | Hexagon |", "|---|---|---:|"]
    L += [f"| {g} | {w} | {c:,} |" for (g, w), c in auto.groupby(["group", "why"]).size().sort_values(ascending=False).items()]
    t = pd.crosstab(e["kind"], e["group"]).reindex(columns=GROUPS, fill_value=0).sort_values(NON, ascending=False)
    L += ["", "## Növlər üzrə", "", "Hexagonda ən çox yer tutan obyekt növü.", "", "| Növ | Qeyri-yaşayış | Qeyri-müəyyən | Yaşayış |", "|---|---:|---:|---:|"]
    L += [f"| {k} | {r[NON]:,} | {r[UNSURE]:,} | {r['yaşayış']:,} |" for k, r in t.iterrows()]

    own = manual().merge(e[["h3_id", "auto_group", "place", "lat", "lon"]], on="h3_id", how="left")
    L += ["", "## Əl ilə düzəlişlər", "", "Fayl: `pipeline/nonres_manual.csv`. Avtomatik qrupdan üstündür.", "", "| Hexagon | Yer | Avtomatik | Əl ilə | Səbəb | Tarix | Peyk |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['h3_id']} | {r['place']} | {r['auto_group']} | {r['group']} | {r['reason']} | {r['date']} | {link(r) if pd.notna(r['lat']) else '—'} |" for r in own.to_dict("records")]

    val = pd.read_csv(prev / "09_validation.csv").merge(e[["h3_id", "group"]], on="h3_id", how="left")
    gone = val[val["group"].eq(NON)]
    L += ["", "## 20 nəzarət ünvanı", "", f"Gizlənən: {', '.join(gone['name']) or 'yoxdur'}. Qruplar: {', '.join(f'{k} {v}' for k, v in val['group'].fillna('balsız').value_counts().items())}.",
          "", "| Ünvan | Qrup |", "|---|---|", *[f"| {r.name_} | {r.group} |" for r in val.rename(columns={"name": "name_"}).itertuples()]]

    idx = pd.read_parquet(OUT / "search_index.parquet", columns=["label", "kind", "lat", "lon"])
    idx = idx[pd.Series(cells_at(idx["lat"], idx["lon"]), index=idx.index).isin(e.loc[e["group"] == NON, "h3_id"])]
    named = idx[idx["kind"].isin(["place", "metro"])]
    L += ["", "## Axtarışda gizlənən yerə düşən nəticələr", "", f"Yaşayış yeri və metro adları: {', '.join(sorted(set(named['label']))) or 'yoxdur'}. OSM-də bu adların nöqtəsi parkın, məktəbin və ya qəbiristanlığın içindədir. "
          f"Ünvan: {idx['kind'].eq('address').sum()}, küçə: {idx['kind'].eq('street').sum()}, obyekt: {idx['kind'].eq('poi').sum()}."]

    kept = e.loc[e["group"] != NON, "final_score"]
    p, q = pages(prev / "mehelle.json"), pages(ROOT / "web" / "server-data" / "mehelle.json")
    both = sorted((s for s in q if s in p), key=lambda s: -abs(q[s]["score"] - p[s]["score"]))
    L += ["", "## Təsir", "", "| Göstərici | Əvvəl | Sonra |", "|---|---:|---:|", f"| Bal alan hexagon | {len(e):,} | {len(kept):,} |", f"| Median bal | {e['final_score'].median():.1f} | {kept.median():.1f} |",
          f"| Orta bal | {e['final_score'].mean():.2f} | {kept.mean():.2f} |", f"| Məhəllə səhifəsi | {len(p)} | {len(q)} |", "",
          f"İtən səhifə: {', '.join(p[s]['label'] for s in p if s not in q) or 'yoxdur'}. Yeni səhifə: {', '.join(q[s]['label'] for s in q if s not in p) or 'yoxdur'}. Orta balı 1 və daha çox dəyişən: {sum(abs(q[s]['score'] - p[s]['score']) >= 1 for s in both)}.", "",
          "Orta balı ən çox dəyişən 15 səhifə:", "", "| Səhifə | Hexagon | Orta bal | Fərq |", "|---|---:|---:|---:|"]
    L += [f"| {q[s]['label']} | {p[s]['cells']} → {q[s]['cells']} | {p[s]['score']} → {q[s]['score']} | {q[s]['score'] - p[s]['score']:+.1f} |" for s in both[:15]]
    L += ["", "## Ən böyük 30 qeyri-yaşayış ərazisi", "", "Yan-yana hexagonlar bir ərazi sayılır.", "", "| # | Hexagon | Növ | Obyektlər | Yer | Median bal | Peyk |", "|---:|---:|---|---|---|---:|---|"]
    L += [f"| {i} | {r['n']} | {r['kind']} | {r['names'].replace('|', '/')} | {r['place']} | {r['score']:.1f} | {link(r)} |" for i, r in enumerate(patches(e, a), 1)]
    s = e[e["group"] == NON].sort_values("h3_id").sample(30, random_state=SEED)
    L += ["", "## Təsadüfi 30 qeyri-yaşayış hexagonu", "", "| # | Hexagon | Yer | Növ | Bal | Peyk |", "|---:|---|---|---|---:|---|"]
    L += [f"| {i} | {r['h3_id']} | {r['place']} | {r['kind'] or '—'} | {r['final_score']:.1f} | {link(r)} |" for i, r in enumerate(s.to_dict("records"), 1)]
    assert n.sum() == len(e)
    return "\n".join(L) + "\n"


def main() -> None:
    prev = Path(sys.argv[1])
    e, a = run()
    f = pd.read_parquet(prev / "06_final.parquet", columns=["h3_id", "final_score", "reliability"])
    ll = pd.read_parquet(OUT / "06_final.parquet", columns=["h3_id", "lat", "lon", "computed_at"])
    e = e.merge(f, on="h3_id", how="left").merge(ll, on="h3_id")
    e["place"] = e["place"].fillna("?")
    pbf, *extra = sources()
    text = report(e, a, prev, f"OSM ({pbf.name}, {pd.Timestamp(os.path.getmtime(pbf), unit='s'):%Y-%m-%d}{', kənar ərazilər Overpass API' if extra else ''}) və Overture binaları; bal {ll['computed_at'].iloc[0][:10]}")
    (ROOT / "docs" / "24-nonresidential.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()

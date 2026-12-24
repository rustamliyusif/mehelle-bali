import json
import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
from api.store import COMPONENTS, Store, blend_parts  # noqa: E402
from gridlib import CFG, UTM, load_grid  # noqa: E402
from train import LINES, stations  # noqa: E402

fetch = import_module("01_fetch_osm")
OUT = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
CITY = "Sumqayıt"
FAR_M = 3000
ALLOWED = (3200, 0.5)
BIG = 5
TRAIN = {"metro kimi (τ metro, əmsal 1.0)": 1.0, "avtobus kimi (τ metro, əmsal 0.8)": 0.8}
POINTS = [
    ("Şəhər mərkəzi, 14-cü məhəllə", 40.59364, 49.67626),
    ("Dənizkənarı bulvar, Sahil City Park", 40.59306, 49.68267),
    ("1-ci mikrorayon", 40.58731, 49.67972),
    ("9-cu mikrorayon", 40.57281, 49.68360),
    ("18-ci mikrorayon", 40.55755, 49.69967),
    ("Sumqayıt Dövlət Universiteti", 40.57402, 49.67639),
    ("Corat", 40.57104, 49.71037),
    ("Hacı Zeynalabdin", 40.62289, 49.55912),
    ("Kimyaçılar qəsəbəsi, sənaye zonasının yanı", 40.60603, 49.64037),
    ("Yeni Sumqayıt qəsəbəsi, stansiya tərəf", 40.56003, 49.62717),
]


def table(head: list[str], rows: list[list]) -> None:
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print(flush=True)


def outside_m(d: pd.DataFrame) -> np.ndarray:
    city = gpd.GeoSeries([fetch.sumqayit().geometry["label"]], crs=4326).to_crs(UTM).iloc[0]
    return gpd.GeoSeries(gpd.points_from_xy(d["lon"], d["lat"]), crs=4326).to_crs(UTM).distance(city).to_numpy()


def regions(d: pd.DataFrame) -> None:
    print("## Region üzrə\n")
    r = d[d["is_residential"]]
    level = lambda g, k: f"{100 * g['reliability'].eq(k).mean():.1f}"
    rows = [[k, len(d[d["region"].eq(k)]), len(g), int(d[d["region"].eq(k)]["nonres"].sum()), level(g, "low"), level(g, "medium"), level(g, "high"), f"{g['final_score'].median():.1f}",
             f"{g['final_score'].mean():.1f}", f"{g['final_score'].quantile(.1):.1f} / {g['final_score'].quantile(.9):.1f}", f"{g['final_score'].max():.1f}", f"{100 * g['heat_score'].isna().mean():.1f}"]
            for k, g in r.groupby("region")]
    table(["Region", "Hexagon", "Yaşayış", "Gizlədilən", "low %", "medium %", "high %", "Median", "Orta", "p10 / p90", "Maks.", "İstilik yox %"], rows)
    cols = [f"{k}_score" for k in COMPONENTS]
    table(["Region", *cols], [[k, *(f"{v:.1f}" for v in g[cols].median())] for k, g in r.groupby("region")])


def changed(old: pd.DataFrame, new: pd.DataFrame) -> None:
    print("## Köhnə hexagonlar\n")
    o, n = old.set_index("h3_id"), new.set_index("h3_id")
    print(f"- Köhnə {len(o):,}, yeni {len(n):,}, itən H3 ID {len(o.index.difference(n.index))}, əlavə {len(n.index.difference(o.index)):,}, dublikat {int(new['h3_id'].duplicated().sum())}")
    ids = o.index.intersection(n.index)
    o, n = o.loc[ids], n.loc[ids]
    dist = pd.Series(outside_m(n), index=ids)
    d = n["final_score"] - o["final_score"]
    moved = d.abs().gt(0.049) & o["is_residential"] & n["is_residential"]
    flip = o["is_residential"].ne(n["is_residential"])
    rel = o["reliability"].ne(n["reliability"]) & o["is_residential"] & n["is_residential"]
    cols = [f"{k}_score" for k in COMPONENTS]
    comp = pd.DataFrame({c: (n[c].fillna(-1) - o[c].fillna(-1)).abs().gt(0.049) for c in cols})
    print(f"- Region etiketi dəyişən: {int(o['region'].ne(n['region']).sum()):,}, yaşayış {int((o['region'].ne(n['region']) & o['is_residential']).sum()):,}")
    rows = []
    for name, m in [("Balı dəyişən", moved), ("Yaşayış statusu dəyişən", flip), ("Etibarlılığı dəyişən", rel)]:
        far = m & dist.gt(FAR_M)
        rows.append([name, int(m.sum()), f"{d[m].abs().max():.1f}" if m.any() else "—", f"{dist[m].max():.0f}" if m.any() else "—", int(far.sum())])
    table(["Göstərici", "Say", "Maks. |fərq|", "Sumqayıta ən uzaq, m", f"{FAR_M} m-dən uzaq"], rows)
    res = o["is_residential"] & n["is_residential"]
    table(["Komponent", "Dəyişən", "Maks. fərq", "3 km-dən uzaq"], [[c, int((comp[c] & res).sum()), f"{(n[c] - o[c])[res].abs().max():.1f}", int((comp[c] & res & dist.gt(FAR_M)).sum())] for c in cols])
    top = d[moved].abs().sort_values(ascending=False).head(12).index.union((moved | flip | rel)[(moved | flip | rel) & dist.gt(FAR_M)].index[:20])
    table(["H3", "Yer", "Region", "Əvvəl", "İndi", "Məsafə, m", "Komponent", "Status", "Etibarlılıq"],
          [[i, n.at[i, "place"], n.at[i, "region"], o.at[i, "final_score"], n.at[i, "final_score"], round(dist[i]),
            ", ".join(f"{c[:-6]} {o.at[i, c]:.1f}→{n.at[i, c]:.1f}" for c in cols if comp.at[i, c]), f"{o.at[i, 'is_residential']}→{n.at[i, 'is_residential']}", f"{o.at[i, 'reliability']}→{n.at[i, 'reliability']}"] for i in top])


def causes(prev: Path) -> None:
    print("## 5 baldan çox dəyişənlər\n")
    names = ["h3_id", "region", "is_residential", "place", "final_score", *(f"{k}_score" for k in COMPONENTS)]
    o, n = (pd.read_parquet(p / "06_final.parquet", columns=names).set_index("h3_id") for p in (prev, OUT))
    n = n.loc[o.index]
    both = o["is_residential"] & n["is_residential"]
    d = (n["final_score"] - o["final_score"])[both]
    big = d[d.abs().gt(BIG)]
    dist = pd.Series(outside_m(pd.read_parquet(OUT / "h3_grid.parquet").set_index("h3_id").loc[big.index]), index=big.index)
    print(f"- |fərq| > {BIG}: {len(big)} ({int(big.gt(0).sum())} artıb, {int(big.lt(0).sum())} azalıb), ən uzağı Sumqayıtdan {dist.max():.0f} m")
    print(f"- Region: {n.loc[big.index, 'region'].value_counts().to_dict()}\n")
    cols = ["bus_stop_min", "school_min", "kindergarten_min", "market_min", "pharmacy_min", "clinic_min", "school_n15", "market_n15"]
    a, b = (pd.read_parquet(p / "03_access.parquet").set_index("h3_id") for p in (prev, OUT))
    cols = [c for c in cols if c in a]
    top = big.abs().sort_values(ascending=False).index[:5]
    table(["H3", "Bal", *cols], [[i, f"{o.at[i, 'final_score']}→{n.at[i, 'final_score']}", *(f"{a.at[i, c]:.0f}→{b.at[i, c]:.0f}" for c in cols)] for i in top])
    units, cells = pd.read_parquet(OUT / "places.parquet"), pd.read_parquet(OUT / "place_cells.parquet").set_index("h3_id")["place"]
    m = o.index[o["region"].ne(n["region"]) & o["is_residential"]]
    who = cells.reindex(m).map(units["label"]).fillna("səhifəsi olmayan yer, ən yaxını " + n.loc[m, "place"])
    print("## Regionu dəyişən yaşayış hexagonları\n")
    table(["Əvvəlki region", "Yer", "Say"], [[*k, v] for k, v in pd.Series(1, index=m).groupby([o.loc[m, "region"], who]).sum().sort_values(ascending=False).items()])


def heat(d: pd.DataFrame) -> None:
    print("## İstiliksiz bal\n")
    w = np.array([CFG["final"]["weights"][k] for k in COMPONENTS], float)
    j = list(COMPONENTS).index("heat")
    rows = []
    for r, g in d[d["is_residential"] & d["heat_score"].notna()].groupby("region"):
        S = g[[f"{k}_score" for k in COMPONENTS]].to_numpy(float, copy=True)
        S[:, j] = np.nan
        x = np.round(blend_parts(S, np.where(np.isnan(S), 0, w), CFG["final"]["weakest"])[1], 1) - g["final_score"].to_numpy()
        rows.append([r, len(g), f"{np.median(x):+.1f}", f"{np.median(np.abs(x)):.1f}", f"{x.min():+.1f} / {x.max():+.1f}", f"{100 * np.mean(np.abs(x) > BIG):.1f}"])
    table(["Region", "İstiliyi olan yaşayış hexagonu", "Fərqin medianı (istiliksiz − indiki)", "|Fərq| medianı", "Min / maks.", f"|fərq| > {BIG}, %"], rows)


def stops() -> None:
    print("## Hacı Zeynalabdində dayanacaq\n")
    units, cells = pd.read_parquet(OUT / "places.parquet"), pd.read_parquet(OUT / "place_cells.parquet")
    own = set(cells.loc[cells["place"].isin(units.index[units["label"].isin(CFG["places"]["bus_gap"])]), "h3_id"])
    grid = load_grid()
    area = grid[grid["h3_id"].isin(own)].to_crs(UTM).union_all()
    for name, path in [("OSM", RAW / "bus_stop.parquet"), ("OSM + Overture (birləşmiş)", RAW / "poi" / "bus_stop.parquet"), ("Overture xam", RAW / "overture" / "places.parquet")]:
        if not path.exists():
            continue
        g = gpd.read_parquet(path)
        g = g[g["cat"].eq("bus_stop")] if "cat" in g else g
        m = g.to_crs(UTM).distance(area)
        print(f"- {name}: ərazidə {int(m.eq(0).sum())}, 500 m-də {int(m.le(500).sum())}, ən yaxını {m.min():.0f} m")
    print(flush=True)


def verdict(old: pd.DataFrame, new: pd.DataFrame) -> bool:
    print("## Dayanma şərtləri\n")
    r = new[new["is_residential"]]
    low = 100 * r.loc[r["region"].eq(CITY), "reliability"].eq("low").mean()
    o, n = old.set_index("h3_id"), new.set_index("h3_id")
    n = n.loc[o.index]
    gap = (n["final_score"] - o["final_score"]).abs()
    m = gap.gt(0.049) & o["is_residential"] & n["is_residential"]
    dist = pd.Series(outside_m(n), index=n.index)
    far = m & dist.gt(FAR_M)
    bad = far & ~(dist.le(ALLOWED[0]) & gap.le(ALLOWED[1] + 1e-9))
    single = new["h3_id"].is_unique and new["region"].notna().all()
    print(f"- low {low:.1f}%; 3 km-dən uzaqda dəyişən {int(far.sum())}, icazədən kənar {int(bad.sum())}; hər hexagon bir regionda: {single}\n", flush=True)
    return low <= 50 and not bad.any() and single


def validation(prev: Path) -> None:
    print("## 20 validasiya ünvanı\n")
    m = pd.read_csv(prev / "09_validation.csv").merge(pd.read_csv(OUT / "09_validation.csv"), on="name", how="outer", suffixes=("_o", "_n"))
    gap = (m["final_o"] - m["final_n"]).abs()
    print(f"- {len(m)} ünvan, balı dəyişən {int((gap > 0.049).sum() + (m['final_o'].isna() != m['final_n'].isna()).sum())}, maks. fərq {gap.max():.1f}")
    for r in m[gap > 0.049].itertuples():
        print(f"- {r.name}: {r.final_o} → {r.final_n}")
    print(flush=True)


def points(store: Store, d: pd.DataFrame) -> None:
    print("## 10 nöqtə\n")
    x = d.set_index("h3_id")
    lay = pd.read_parquet(OUT / "14_layers.parquet").set_index("h3_id")
    rows = []
    for name, lat, lon in POINTS:
        cell, snap = store.pick(lat, lon)
        r = x.loc[cell]
        comps = " / ".join("—" if pd.isna(r[f"{k}_score"]) else f"{r[f'{k}_score']:.0f}" for k in COMPONENTS)
        rows.append([name, f"{lat}, {lon}", r["region"], r["final_score"], comps, r["reliability"], snap, round(lay.at[cell, "industrial_m"]), "; ".join(r["explanations"])])
    table(["Nöqtə", "Koordinat", "Region", "Bal", " / ".join(COMPONENTS), "Etibarlılıq", "Snap, m", "Sənaye, m", "İzah"], rows)


def samples(d: pd.DataFrame) -> None:
    print("## Sənaye zonası nümunələri\n")
    x = d[d["region"].eq(CITY)].merge(pd.read_parquet(OUT / "14_layers.parquet", columns=["h3_id", "industrial_m"]), on="h3_id")
    x = x.merge(pd.read_parquet(OUT / "nonres.parquet", columns=["h3_id", "nonres", "kind", "group", "why"]), on="h3_id", suffixes=("", "_zone"))
    inside = x[x["industrial_m"].le(0)]
    show = inside[inside["is_residential"]]
    hide = x[x["group"].eq("qeyri-yaşayış")]
    print(f"- Sənaye zonasının içində yaşayış sayılan {len(show)}, Sumqayıtda gizlədilən {len(hide)} hexagon")
    print(f"- Gizlədilənlərin növü: {hide['kind'].value_counts().to_dict()}\n")
    pick = pd.concat([show.sample(min(12, len(show)), random_state=40), hide.sample(min(8, len(hide)), random_state=40)])
    table(["H3", "Koordinat", "Göstərilir", "Qrup", "Növ", "Qeyri-yaşayış payı", "Bal", "Səbəb"],
          [[r.h3_id, f"{r.lat:.5f},{r.lon:.5f}", r.is_residential, r.group, r.kind, f"{r.nonres_zone:.2f}", r.final_score, r.why] for r in pick.itertuples()])


def pages() -> None:
    f = json.loads((ROOT / "web" / "server-data" / "mehelle.json").read_text())
    print("## Səhifələr\n")
    print(f"- Bakı ortası {f['city']['score']}, Sumqayıt ortası {f.get('sumqayit', {}).get('score')}, səhifə {len(f['items'])}\n")
    own = [u for u in f["items"] if u["raion"] == "sumqayit" or u["slug"] == "sumqayit"]
    table(["Slug", "Ad", "Bal", "Min–maks.", "Avtobus", "Sənaye"], [[u["slug"], u["label"], u["score"], f"{u['min']}–{u['max']}", u.get("bus"), u.get("industry")] for u in own])


def train(d: pd.DataFrame, meta: dict) -> None:
    print("## Qatar simulyasiyası (tətbiq edilmir)\n")
    walk = import_module("24_enrich_access")
    grid = load_grid()
    s = stations(RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1])
    print(f"- {', '.join(LINES)} marşrutları, {s['name'].nunique()} stansiya: {', '.join(sorted(s['name'].unique()))}\n")
    net = walk.walk_net(meta, fetch.coverage(gpd.read_file(RAW / "boundary.gpkg").to_crs(4326)))
    key = CFG["slope"]["dem"]
    A = walk.slope_matrix(net, key)[0]
    t = walk.Table(net, grid)
    xy = gpd.GeoSeries(gpd.points_from_xy(s["lon"], s["lat"]), crs=4326).to_crs(UTM)
    _, i = t.tree.query(np.c_[xy.x, xy.y])
    m = dijkstra(A, directed=False, indices=np.unique(net["snap"][i]), min_only=True, limit=60)[t.nodes][t.back] + t.snap_m / walk.access.M_PER_MIN
    x = d.set_index("h3_id").loc[grid["h3_id"]].reset_index()
    x["train"] = np.where(np.isfinite(m), m, np.nan)
    x = x[x["is_residential"]].reset_index(drop=True)
    w = np.array([CFG["final"]["weights"][k] for k in COMPONENTS], float)
    S = x[[f"{k}_score" for k in COMPONENTS]].to_numpy(float)
    j = list(COMPONENTS).index("transport")

    def final(v: np.ndarray) -> np.ndarray:
        return np.round(blend_parts(v, np.where(np.isnan(v), 0, w), CFG["final"]["weakest"])[1], 1)

    base = final(S)
    print(f"- Yoxlama: hazırkı balın təkrarı ilə maks. fərq {np.nanmax(np.abs(base - x['final_score'])):.2f}\n")
    rows = []
    for name, f in TRAIN.items():
        T = S.copy()
        T[:, j] = np.fmax(S[:, j], f * 100 * np.exp(-x["train"].to_numpy() / CFG["scores"]["decay_tau_min"]["metro"]))
        x["new"] = final(T)
        for r, g in x.groupby("region"):
            up = g["new"] - g["final_score"]
            rows.append([name, r, len(g), int(g["train"].le(15).sum()), int(up.gt(0.05).sum()), f"{100 * up.gt(0.05).mean():.1f}", f"{g['final_score'].median():.1f} → {g['new'].median():.1f}", f"{up[up > 0.05].mean():.1f}", f"{up.max():.1f}"])
    table(["Ssenari", "Region", "Yaşayış", "Stansiyaya ≤15 dəq", "Balı artan", "%", "Median", "Artanlarda orta artım", "Maks. artım"], rows)


def main():
    prev = Path(sys.argv[1])
    meta = json.loads((RAW / "meta.json").read_text())
    new, old = pd.read_parquet(OUT / "06_final.parquet"), pd.read_parquet(prev / "06_final.parquet")
    regions(new)
    changed(old, new)
    causes(prev)
    validation(prev)
    if CITY in set(new["region"]):
        points(Store(), new)
        samples(new)
        heat(new)
        stops()
        pages()
        train(new, meta)
        if not verdict(old, new):
            raise SystemExit("Dayanma şərti pozulub")


if __name__ == "__main__":
    main()

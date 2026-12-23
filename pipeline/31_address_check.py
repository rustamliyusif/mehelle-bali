import json
import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
from api.store import blend  # noqa: E402
from gridlib import CFG, cells_at, load_grid  # noqa: E402

W = import_module("24_enrich_access")
A = W.access
UTM = 32639
NAMES = ["Gənclik", "Koroğlu", "Xırdalan"]
KEYS = ["transport", "education", "daily", "green", "noise", "heat"]
ENTRANCE_M = 400


def xy_of(lat, lon):
    p = gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(UTM).iloc[0]
    return p.x, p.y


def final(S: dict) -> float:
    w = np.array([[CFG["final"]["weights"][k] for k in KEYS]], dtype=float)
    s = np.array([[S[k] for k in KEYS]], dtype=float)
    return float(blend(s, np.where(np.isnan(s), 0, w), CFG["final"]["weakest"])[0])


def transport(metro: float, bus: float) -> float:
    sc = CFG["scores"]
    f = lambda t, k: 0.0 if not np.isfinite(t) else 100 * np.exp(-t / sc["decay_tau_min"][k])
    return max(f(metro, "metro"), f(bus, "bus_stop") * sc["transport"]["bus_factor"])


def main():
    meta = json.loads((A.RAW / "meta.json").read_text())
    grid = load_grid()
    net = W.walk_net(meta, gpd.read_file(A.RAW / "boundary.gpkg").to_crs(4326).union_all())
    M, _ = W.slope_matrix(net, CFG["slope"]["dem"])
    tree = cKDTree(net["xy"])
    allp = gpd.GeoSeries(gpd.points_from_xy(net["lon"], net["lat"]), crs=4326).to_crs(UTM)
    full = cKDTree(np.c_[allp.x, allp.y])
    val = pd.read_csv(ROOT / "data/processed/09_validation.csv").set_index("name")
    fin = pd.read_parquet(ROOT / "data/processed/06_final.parquet").set_index("h3_id")
    acc = pd.read_parquet(ROOT / "data/processed/03_access.parquet").set_index("h3_id")
    s04, s05 = (pd.read_parquet(ROOT / f"data/processed/{x}.parquet").set_index("h3_id") for x in ("04_scores", "05_satellite"))
    print("OSM:", meta["source"]["name"], meta["source"].get("data_timestamp"))

    cats = {}
    for c in A.CATS:
        g, _ = A.objects_for(c)
        objs, snaps = A.source_nodes(g, net["xy"], tree)
        cats[c] = (g, {o: sorted(int(net["snap"][i]) for i in ns) for o, ns in objs.items() if snaps[o] <= A.MAX_POI_SNAP_M}, snaps)

    for name in NAMES:
        v = val.loc[name]
        h = v.h3_id if isinstance(v.h3_id, str) else cells_at([v.lat], [v.lon])[0]
        c, a = fin.loc[h], acc.loc[h]
        px, hx = xy_of(v.lat, v.lon), xy_of(c.lat, c.lon)
        d, i = tree.query(hx)
        node = int(net["snap"][i])
        dist = dijkstra(M, directed=False, indices=node, limit=60) + d / A.M_PER_MIN
        print(f"\n# {name}: nöqtə {v.lat:.6f},{v.lon:.6f} ({v.match_kind}) hexagon {h} mərkəz {c.lat:.6f},{c.lon:.6f} aralıq {np.hypot(px[0]-hx[0], px[1]-hx[1]):.0f} m, şəbəkəyə {d:.1f} m, yekun {c.final_score}, etibarlılıq {c.reliability}")
        S = {k: float(c[f'{k}_score']) if pd.notna(c[f"{k}_score"]) else np.nan for k in KEYS}
        print("komponentlər", S, "yenidən", round(final(S), 1))
        wt = CFG["final"]["weights"]
        on = [k for k in KEYS if not np.isnan(S[k])]
        total = sum(wt[k] for k in on)
        print("çəkili pay", {k: round(S[k] * wt[k] / total, 1) for k in on}, "çəkili orta", round(sum(S[k] * wt[k] for k in on) / total, 1), "ən zəif iki cəriməsi ilə", round(final(S), 1))
        if np.isnan(S["heat"]):
            print("istilik fərziyyəsi 30/50/70 →", [round(final(S | {"heat": x}), 1) for x in (30.0, 50.0, 70.0)])
        print("istilik/yaşıllıq/səs-küy", {k: x for t in (s04, s05) for k, x in t.loc[h].items() if any(q in k for q in ("noise", "ndvi", "lst", "green", "heat", "park"))})
        ring = [x for x in h3.grid_disk(h, 3) if x in fin.index and fin.is_residential[x]]
        f3 = fin.final_score[ring]
        print(f"3 halqa (~{len(ring)} hexagon): orta {f3.mean():.1f}, min {f3.min()}, maks {f3.max()}")
        for cat, (g, objs, snaps) in cats.items():
            t = {o: min(dist[n] for n in ns) for o, ns in objs.items()}
            best = sorted(t, key=t.get)[:3]
            stored = a[f"{cat}_min"]
            line = []
            for o in best:
                x = g[g["obj"] == o]
                m = x.distance(Point(hx)).min()
                r = x.iloc[0]
                line.append(f"{r.get('name') or '(adsız)'} [{o}, {r.get('source') or 'osm'}] {t[o]:.1f} dəq, düz xətt {m:.0f} m")
            fly = g.distance(Point(hx)).nsmallest(3)
            print(f"{cat}: saxlanan {stored} | " + " ; ".join(line) + " | düz xətlə: " + "; ".join(f"{g.loc[j, 'obj']} {q:.0f} m" for j, q in fly.items()))

    print("\n# Metro girişləri")
    ent = gpd.read_parquet(A.RAW / "metro_entrance.parquet").to_crs(UTM)
    if "construction" in ent:
        ent = ent[ent["construction"].isna()]
    g, objs, snaps = cats["metro"]
    st = g.drop_duplicates("obj").set_index("obj")
    pos = np.c_[ent.geometry.centroid.x, ent.geometry.centroid.y]
    near_any, _ = full.query(pos)
    near_snap, si = tree.query(pos)
    ds = np.array([[p.distance(q) for q in st.geometry.centroid] for p in ent.geometry])
    own = ds.argmin(axis=1)
    ok = ds.min(axis=1) <= ENTRANCE_M
    print(f"giriş {len(ent)}, stansiyaya ≤{ENTRANCE_M} m {int(ok.sum())}; piyada şəbəkəsinin nöqtəsidir (<1 m) {int((near_any < 1).sum())}, ≤10 m {int((near_any <= 10).sum())}, >25 m {int((near_any > 25).sum())}")
    centers = gpd.GeoSeries(gpd.points_from_xy(grid.lon, grid.lat), crs=4326).to_crs(UTM)
    hd, hi = tree.query(np.c_[centers.x, centers.y])
    hn = net["snap"][hi]
    now = dijkstra(M, directed=False, indices=sorted({n for ns in objs.values() for n in ns}), min_only=True, limit=60)[hn] + hd / A.M_PER_MIN
    alt_src = {}
    rows = []
    for k, o in enumerate(st.index):
        mine = np.nonzero(ok & (own == k))[0]
        nodes = sorted({int(net["snap"][si[j]]) for j in mine if near_snap[j] <= 100})
        alt_src[o] = nodes or objs.get(o, [])
        cell = cells_at([st.to_crs(4326).geometry.iloc[k].y], [st.to_crs(4326).geometry.iloc[k].x])[0]
        r = {"stansiya": o, "id": st["id"].iloc[k], "giriş": len(mine), "stansiya→şəbəkə m": round(snaps[o], 1)}
        if objs.get(o) and nodes:
            t = dijkstra(M, directed=False, indices=objs[o][0], limit=60)[nodes]
            r |= {"stansiya node→girişlər dəq": f"{t.min():.1f}–{t.max():.1f}"}
        r["hex"] = cell
        rows.append(r)
    alt = dijkstra(M, directed=False, indices=sorted({n for ns in alt_src.values() for n in ns}), min_only=True, limit=60)[hn] + hd / A.M_PER_MIN
    idx = pd.Series(np.arange(len(grid)), index=grid["h3_id"])
    for r in rows:
        if r["hex"] in idx:
            q = idx[r["hex"]]
            r |= {"indi dəq": round(now[q], 1), "girişlə dəq": round(alt[q], 1)}
    print(pd.DataFrame(rows).to_csv(index=False, sep="|"))

    res = fin["is_residential"].reindex(grid["h3_id"]).fillna(False).to_numpy()
    both = res & np.isfinite(now) & np.isfinite(alt)
    diff = (now - alt)[both]
    print(f"yaşayış hexagonları (60 dəq içində, {both.sum()}): girişlə ≥2 dəq yaxın {int((diff >= 2).sum())}, ≥5 dəq {int((diff >= 5).sum())}, uzaq ≥2 {int((diff <= -2).sum())}")
    F, delta = fin.reindex(grid["h3_id"]), []
    T0 = np.array([transport(m, b) for m, b in zip(now[res], acc["bus_stop_min"].reindex(grid["h3_id"])[res].fillna(np.inf))])
    T1 = np.array([transport(m, b) for m, b in zip(alt[res], acc["bus_stop_min"].reindex(grid["h3_id"])[res].fillna(np.inf))])
    s = F.loc[res, [f"{k}_score" for k in KEYS]].to_numpy(float)
    w = np.tile([float(CFG["final"]["weights"][k]) for k in KEYS], (len(s), 1))
    w[np.isnan(s)] = 0
    s1 = s.copy()
    s1[:, 0] = s[:, 0] + T1 - T0
    delta = blend(s1, w, CFG["final"]["weakest"]) - blend(s, w, CFG["final"]["weakest"])
    print(f"fərziyyə, bal dəyişməyib: girişlərlə yekun bal >1 artan {int((delta > 1).sum())}, >5 artan {int((delta > 5).sum())}, >1 azalan {int((delta < -1).sum())}; maks {delta.max():.1f}")
    pos_res = pd.Series(np.arange(res.sum()), index=grid["h3_id"][res])
    for name in list(val.index):
        h = val.loc[name, "h3_id"]
        if h in pos_res:
            q = pos_res[h]
            if abs(delta[q]) >= 0.1:
                print(f"  {name}: metro {now[idx[h]]:.1f} → {alt[idx[h]]:.1f} dəq, nəqliyyat {s[q,0]:.1f} → {s1[q,0]:.1f}, yekun {fin.final_score[h]} → {fin.final_score[h] + delta[q]:.1f}")

    print("\n# Koroğlu marşrutu")
    o = "Koroğlu"
    v = val.loc[o]
    d, i = tree.query(xy_of(fin.lat[v.h3_id], fin.lon[v.h3_id]))
    a, b = int(net["snap"][i]), objs[o][0]
    D, P = dijkstra(W.NET.get("flat", net["A"]), directed=False, indices=a, return_predecessors=True)
    path = [b]
    while path[-1] != a:
        path.append(int(P[path[-1]]))
    path = path[::-1]
    print(f"hexagon node {net['lat'][a]:.6f},{net['lon'][a]:.6f}; stansiya node {net['lat'][b]:.6f},{net['lon'][b]:.6f}; {D[b] * A.M_PER_MIN:.0f} m, {len(path)} nöqtə")
    print(" ".join(f"{net['lat'][n]:.5f},{net['lon'][n]:.5f}" for n in path[:: max(1, len(path) // 40)]))
    import osmium

    keys = {(round(net["lat"][n], 6), round(net["lon"][n], 6)) for n in path}
    box = [min(net["lat"][path]) - .002, max(net["lat"][path]) + .002, min(net["lon"][path]) - .002, max(net["lon"][path]) + .002]

    class H(osmium.SimpleHandler):
        def way(self, w):
            if "highway" not in w.tags:
                return
            try:
                p = [(round(n.lat, 6), round(n.lon, 6)) for n in w.nodes]
            except osmium.InvalidLocationError:
                return
            if any(box[0] <= x <= box[1] and box[2] <= y <= box[3] for x, y in p):
                hit = sum(x in keys for x in p)
                if hit > 1 or w.tags["highway"] in ("steps", "corridor") or w.tags.get("tunnel"):
                    print(w.id, "marşrutda" if hit > 1 else "yaxında", hit, {k: x for k, x in dict(w.tags).items() if k in ("highway", "name", "tunnel", "bridge", "layer", "foot", "access", "level", "indoor")})

    H().apply_file(str(A.RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1]), locations=True, idx="flex_mem")


if __name__ == "__main__":
    main()

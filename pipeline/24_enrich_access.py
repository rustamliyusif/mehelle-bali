import gzip
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import yaml
from rasterio.merge import merge
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import UTM, load_grid  # noqa: E402

RAW = ROOT / "data" / "raw"
SRC = RAW / "enrich"
EC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())
spec = importlib.util.spec_from_file_location("access", ROOT / "pipeline" / "03_access.py")
access = importlib.util.module_from_spec(spec)
spec.loader.exec_module(access)
NET = {}


def walk_net(meta: dict, study) -> dict:
    import osmium

    _, rules = access.walk_rules()
    x0, y0, x1, y1 = study.bounds
    b = access.GRAPH_BUFFER_DEG
    x0, y0, x1, y1 = x0 - b, y0 - b, x1 + b, y1 + b
    ids, lons, lats, starts = [], [], [], []

    class H(osmium.SimpleHandler):
        def way(self, w):
            if not access.walkable(w.tags, rules):
                return
            try:
                pts = [(n.ref, n.lon, n.lat) for n in w.nodes]
            except osmium.InvalidLocationError:
                return
            if len(pts) < 2 or not any(x0 <= lo <= x1 and y0 <= la <= y1 for _, lo, la in pts):
                return
            starts.append(len(ids))
            for r, lo, la in pts:
                ids.append(r)
                lons.append(lo)
                lats.append(la)

    H().apply_file(str(RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1]), locations=True, idx="flex_mem")
    lon, lat = np.array(lons), np.array(lats)
    seg = np.ones(len(ids), dtype=bool)
    seg[np.array(starts[1:] + [len(ids)]) - 1] = False
    i0 = np.nonzero(seg)[0]
    uniq, inv = np.unique(np.array(ids, dtype=np.int64), return_inverse=True)
    n = len(uniq)
    nlon, nlat = np.zeros(n), np.zeros(n)
    nlon[inv], nlat[inv] = lon, lat
    p1, p2 = np.radians(lat[i0]), np.radians(lat[i0 + 1])
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon[i0 + 1] - lon[i0]) / 2) ** 2
    length = 2 * access.EARTH_R * np.arcsin(np.sqrt(np.clip(h, 0, 1)))
    u, v = inv[i0].astype(np.int32), inv[i0 + 1].astype(np.int32)
    A, _ = access.csr_from_edges(u, v, length, n)
    _, comp = connected_components(A, directed=False)
    big = comp == np.bincount(comp).argmax()
    remap = np.cumsum(big) - 1
    ok = big[u] & big[v]
    u, v, length = remap[u[ok]].astype(np.int32), remap[v[ok]].astype(np.int32), length[ok]
    nlon, nlat, n = nlon[big], nlat[big], int(big.sum())
    A, _ = access.csr_from_edges(u, v, length, n)
    loop = u == v
    self_loop = np.bincount(u[loop], minlength=n) > 0
    m = np.bincount(np.r_[u[~loop], v[~loop]], minlength=n)
    snap = np.nonzero(self_loop | ~((np.diff(A.indptr) == 2) & (m == 2)))[0].astype(np.int32)
    pts = gpd.GeoSeries(gpd.points_from_xy(nlon[snap], nlat[snap]), crs=4326).to_crs(UTM)
    return {"A": A, "u": u, "v": v, "length": length, "lon": nlon, "lat": nlat, "snap": snap, "xy": np.c_[pts.x, pts.y]}


def elevation(kind: str, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    names = [f"{t[:3]}{t[7:11]}" for t in EC["dem"]["tiles"]]
    if kind == "srtm":
        for t in names:
            p = SRC / "dem" / f"{t}.hgt"
            if not p.exists():
                p.write_bytes(gzip.decompress((SRC / "dem" / f"{t}.hgt.gz").read_bytes()))
    files = [str(SRC / "dem" / (f"glo90_{t}.tif" if kind == "glo90" else f"{t}.hgt")) for t in names]
    a, t = merge(files, nodata=0)
    a = a[0].astype("float64")
    a[a < -100] = 0
    if kind == "srtm":
        a = gaussian_filter(a, EC["dem"]["srtm_sigma_px"])
    return map_coordinates(a, [(lat - t.f) / t.e - 0.5, (lon - t.c) / t.a - 0.5], order=1, mode="nearest")


def tobler(s: np.ndarray) -> np.ndarray:
    return np.exp(-3.5 * np.abs(s + 0.05)) / np.exp(-3.5 * 0.05)


def slope_matrix(net: dict, kind: str) -> tuple[csr_matrix, np.ndarray]:
    z = elevation(kind, net["lon"], net["lat"])
    keep = net["length"] > 0.5
    s = np.zeros(len(keep))
    s[keep] = (z[net["v"][keep]] - z[net["u"][keep]]) / net["length"][keep]
    s = np.clip(s, -EC["dem"]["max_slope"], EC["dem"]["max_slope"])
    factor = (1 / tobler(s) + 1 / tobler(-s)) / 2
    A, _ = access.csr_from_edges(net["u"], net["v"], net["length"] * factor, len(z))
    return A, np.abs(s)


def count_part(args) -> dict:
    key, sources, limits = args
    A, nodes = NET[key], NET["nodes"]
    out = {t: np.zeros(len(nodes), dtype=np.int32) for t in limits}
    for src in sources:
        d = dijkstra(A, directed=False, indices=src, min_only=True, limit=max(limits))[nodes]
        for t in limits:
            out[t] += d <= t
    return out


class Table:
    def __init__(self, net: dict, grid: gpd.GeoDataFrame):
        self.net, self.grid = net, grid
        self.tree = cKDTree(net["xy"])
        c = gpd.GeoSeries(gpd.points_from_xy(grid["lon"], grid["lat"]), crs=4326).to_crs(UTM)
        d, i = self.tree.query(np.c_[c.x, c.y])
        self.snap_m = d
        self.nodes, self.back = np.unique(net["snap"][i], return_inverse=True)
        NET["nodes"] = self.nodes
        self.objs = {}

    def sources(self, view: Path, cat: str) -> dict:
        key = (str(view), cat)
        if key not in self.objs:
            access.RAW = view
            gdf, _ = access.objects_for(cat)
            objs, snaps = access.source_nodes(gdf, self.net["xy"], self.tree)
            self.objs[key] = {o: sorted(int(self.net["snap"][i]) for i in ns) for o, ns in objs.items() if snaps[o] <= access.MAX_POI_SNAP_M}
        return self.objs[key]

    def column(self, key: str, view: Path, cat: str, limits: list[int], pool) -> pd.DataFrame:
        objs = self.sources(view, cat)
        res, start = {}, self.snap_m / access.M_PER_MIN
        if not objs:
            return pd.DataFrame({f"{cat}_min": np.full(len(self.grid), np.nan), **{f"{cat}_n{t}": 0 for t in limits}})
        every = sorted({i for v in objs.values() for i in v})
        d, _, src = dijkstra(NET[key], directed=False, indices=every, min_only=True, limit=access.NEAREST_LIMIT_MIN, return_predecessors=True)
        dh = d[self.nodes][self.back]
        near = np.where(np.isfinite(dh), dh + start, np.nan)
        if cat == "metro":
            owner = {}
            for o, ns in sorted(objs.items()):
                for n in ns:
                    owner[n] = f"{owner[n]} / {o}" if n in owner and o not in owner[n] else owner.get(n, o)
            res["metro_name"] = [owner.get(int(x)) if np.isfinite(v) and x >= 0 else None for x, v in zip(src[self.nodes][self.back], near)]
        res[f"{cat}_min"] = np.round(near, 1)
        if limits:
            items = list(objs.values())
            parts = list(pool.map(count_part, [(key, items[i::16], limits) for i in range(16)]))
            for t in limits:
                res[f"{cat}_n{t}"] = sum(p[t] for p in parts)[self.back]
        return pd.DataFrame(res)

    def frame(self, key: str, views: dict[str, Path], limits, pool) -> pd.DataFrame:
        t0 = time.time()
        head = pd.DataFrame({"h3_id": self.grid["h3_id"], "snap_m": self.snap_m.round(1)})
        out = pd.concat([head] + [self.column(key, v, c, limits, pool).set_axis(head.index) for c, v in views.items()], axis=1)
        print(f"  {key}: {len(views)} kateqoriya, {time.time() - t0:.0f} s", flush=True)
        return out


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    grid = load_grid()
    net = walk_net(meta, gpd.read_file(RAW / "boundary.gpkg").to_crs(4326).union_all())
    NET["flat"] = net["A"]
    slopes = {}
    for kind in ("glo90", "srtm"):
        NET[kind], s = slope_matrix(net, kind)
        w = net["length"]
        slopes[kind] = {"mean_pct": round(100 * float((s * w).sum() / w.sum()), 2), "over_5pct": round(float(w[s > 0.05].sum() / w.sum()), 4), "over_10pct": round(float(w[s > 0.10].sum() / w.sum()), 4)}
    print(json.dumps(slopes), flush=True)
    t = Table(net, grid)
    out = SRC / "access"
    out.mkdir(exist_ok=True)
    base = {c: RAW for c in access.CATS}
    rich = {c: SRC / "rich" for c in access.CATS}
    layer = {c: SRC / "layers" for c in EC["layers"]["access"]}
    limits = access.THRESHOLDS
    with ProcessPoolExecutor(max(1, os.cpu_count() or 1), mp_context=get_context("fork")) as pool:
        t.frame("flat", base, limits, pool).to_parquet(out / "base.parquet", index=False)
        t.frame("flat", rich, limits, pool).to_parquet(out / "rich.parquet", index=False)
        t.frame("glo90", base, limits, pool).to_parquet(out / "slope.parquet", index=False)
        t.frame("glo90", rich, limits, pool).to_parquet(out / "rich_slope.parquet", index=False)
        t.frame("srtm", {c: RAW for c in ["metro", "bus_stop", "school", "market"]}, [], pool).to_parquet(out / "slope_srtm.parquet", index=False)
        t.frame("flat", layer, [15], pool).to_parquet(out / "layers.parquet", index=False)
    (SRC / "slopes.json").write_text(json.dumps(slopes))


if __name__ == "__main__":
    main()

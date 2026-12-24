import importlib.util
import json
import sys
from pathlib import Path

import duckdb
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import rasterio
import rasterio.features
import rasterio.windows
import shapely
import yaml
from rasterio.enums import Resampling

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import UTM, cell_km2, load_grid, ring_k, ring_mean  # noqa: E402

RAW = ROOT / "data" / "raw"
SRC = RAW / "enrich"
OUT = ROOT / "data" / "enriched"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
EC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())
LC = EC["layers"]


def load(name: str, alias: str):
    spec = importlib.util.spec_from_file_location(alias, ROOT / "pipeline" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ov = load("01b_overture", "ov")


def area() -> shapely.Geometry:
    b = gpd.read_file(RAW / "boundary.gpkg").to_crs(UTM)
    cover = gpd.read_file(RAW / "coverage.gpkg").to_crs(UTM).union_all()
    return gpd.GeoSeries([b.union_all().buffer(LC["buffer_m"]).union(cover)], crs=UTM).to_crs(4326).iloc[0]


def kilovolts(v) -> float:
    nums = [float(x) / 1000 for x in str(v).replace(",", ";").split(";") if x.strip().isdigit()] if isinstance(v, str) else []
    return max(nums) if nums else np.nan


def osm_layers(names=None) -> dict[str, gpd.GeoDataFrame]:
    fetch = load("01_fetch_osm", "fetch")
    fetch.CATEGORIES = {k: v for k, v in LC["osm"].items() if names is None or k in names}
    fetch.LINE_CATS = set(LC["lines"])
    meta = json.loads((RAW / "meta.json").read_text())
    got = fetch.parse_pbf(RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1])
    clip = area()
    out = {}
    for k, g in got.items():
        if len(g):
            g = fetch.clean(g[g.intersects(clip)])
        if k == "powerline" and len(g):
            kv = g.get("voltage", pd.Series(index=g.index, dtype=object)).map(kilovolts)
            g = g[kv.isna() | (kv >= LC["min_kv"])]
        if k == "parking" and len(g) and "access" in g:
            g = g[~g["access"].isin(["private", "no"])]
        if k == "university" and len(g):
            ov.OC["name_filters"] = LC["overture"]["name_filters"]
            g = g[[ov.name_ok(k, n) for n in g["name"]]]
        out[k] = g.reset_index(drop=True)
    return out


def overture_layers(clip) -> gpd.GeoDataFrame:
    oc = LC["overture"]
    df = duckdb.connect().execute("""select id, names.primary as name, confidence, coalesce(taxonomy.primary, basic_category) as category,
        sources[1].dataset as dataset, ST_AsWKB(geometry) as wkb from read_parquet(?)
        where confidence >= ? and coalesce(operating_status, 'open') not in (select unnest(?)) order by confidence desc, id""",
        [str(SRC / "overture_places.parquet"), oc["min_confidence"], CFG["overture"]["exclude_status"]]).df()
    df["cat"] = None
    for k, vals in oc["categories"].items():
        exact = {v for v in vals if not v.startswith("*")}
        ends = tuple(v[1:] for v in vals if v.startswith("*"))
        hit = df["category"].isin(exact) | (df["category"].fillna("").str.endswith(ends) if ends else False)
        df.loc[hit & df["cat"].isna(), "cat"] = k
    df = df[df["cat"].notna()]
    ov.OC["name_filters"] = oc["name_filters"]
    df = df[[ov.name_ok(c, n) for c, n in zip(df["cat"], df["name"])]]
    g = gpd.GeoDataFrame(df.drop(columns="wkb"), geometry=shapely.from_wkb(df["wkb"].map(bytes).to_numpy()), crs=4326)
    return g[g.within(clip)].reset_index(drop=True)


def combine(osm: gpd.GeoDataFrame, add: gpd.GeoDataFrame) -> tuple[gpd.GeoDataFrame, dict]:
    r = CFG["overture"]["dedup"]["radius_m"]
    base = osm.assign(source="osm")[[c for c in ["element", "id", "name", "source", "geometry"] if c in osm or c == "source"]]
    geoms = list(base.to_crs(UTM).geometry) if len(base) else []
    names = [ov.norm_name(x) for x in base.get("name", pd.Series(index=base.index, dtype=object))]
    tree = shapely.STRtree(geoms) if geoms else None
    kept, kg, kn, dup = [], [], [], 0
    for i, (p, name) in enumerate(zip(add.to_crs(UTM).geometry, add["name"])):
        nn = ov.norm_name(name)
        near = tree.query(p, predicate="dwithin", distance=r) if tree is not None else []
        if any(ov.same_name(nn, names[j]) for j in near) or any(q.distance(p) <= r and ov.same_name(nn, m) for q, m in zip(kg, kn)):
            dup += 1
            continue
        kept.append(i)
        kg.append(p)
        kn.append(nn)
    a = add.iloc[kept]
    extra = gpd.GeoDataFrame({"element": "overture", "id": a["id"].to_numpy(), "name": a["name"].to_numpy(), "source": "overture"}, geometry=a.geometry.to_numpy(), crs=4326)
    g = gpd.GeoDataFrame(pd.concat([base, extra], ignore_index=True), geometry="geometry", crs=4326)
    g["id"] = g["id"].astype(str)
    return g, {"osm": len(base), "overture": len(add), "duplicates": dup, "added": len(a)}


class Zones:
    def __init__(self, grid: gpd.GeoDataFrame):
        self.grid, self.n = grid, len(grid)
        self.crs = {}

    def shapes(self, crs):
        key = str(crs)
        if key not in self.crs:
            self.crs[key] = self.grid.geometry.to_crs(crs)
        return self.crs[key]

    def mean(self, files: list[Path], value, factor: int = 1, resampling=Resampling.nearest) -> tuple[np.ndarray, np.ndarray]:
        total, count = np.zeros(self.n), np.zeros(self.n)
        for f in files:
            with rasterio.open(f) as src:
                g = self.shapes(src.crs)
                b = g.bounds
                x0, y0, x1, y1 = src.bounds
                hit = np.flatnonzero((b["maxx"] > x0) & (b["minx"] < x1) & (b["maxy"] > y0) & (b["miny"] < y1))
                if not len(hit):
                    continue
                s = b.iloc[hit]
                w = rasterio.windows.from_bounds(max(s["minx"].min(), x0), max(s["miny"].min(), y0), min(s["maxx"].max(), x1), min(s["maxy"].max(), y1), src.transform)
                c0, r0 = max(0, int(w.col_off)), max(0, int(w.row_off))
                c1, r1 = min(src.width, int(np.ceil(w.col_off + w.width))), min(src.height, int(np.ceil(w.row_off + w.height)))
                w = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
                shape = (int(w.height) * factor, int(w.width) * factor)
                a = src.read(1, window=w, out_shape=shape, resampling=resampling, masked=True)
                t = src.window_transform(w) * rasterio.Affine.scale(1 / factor)
                z = rasterio.features.rasterize(zip(g.iloc[hit], hit + 1), out_shape=shape, transform=t, dtype="int32")
                v, ok = value(a)
                ok = ok & (z > 0)
                total += np.bincount(z[ok] - 1, weights=v[ok], minlength=self.n)
                count += np.bincount(z[ok] - 1, minlength=self.n)
        return np.where(count > 0, total / np.maximum(count, 1), np.nan), count


def plain(a):
    ok = ~np.ma.getmaskarray(a) & np.isfinite(a.data)
    return a.data.astype("float64"), ok


def at_least(m):
    return lambda a: ((a.data >= m).astype("float64"), ~np.ma.getmaskarray(a) & (a.data != 255))


def is_class(k):
    return lambda a: ((a.data == k).astype("float64"), a.data > 0)


def positive(a):
    return a.data.astype("float64"), ~np.ma.getmaskarray(a) & np.isfinite(a.data) & (a.data > 0)


def pop_density(files: list[Path], z: Zones) -> np.ndarray:
    with rasterio.open(files[0]) as src:
        dx, dy = src.res
    lat = np.radians(z.grid["lat"].to_numpy())
    km2 = dx * 111.32 * np.cos(lat) * dy * 110.95
    v, _ = z.mean(files, lambda a: (np.where(a.data > 0, a.data, 0).astype("float64"), np.isfinite(a.data) & (a.data > -1)), factor=8)
    return v / km2


def slope_raster(files: list[Path], dest: Path) -> Path:
    from rasterio.merge import merge

    a, t = merge([str(f) for f in files], nodata=0)
    a = a[0].astype("float64")
    a[a < -100] = 0
    lat = t.f + t.e * (np.arange(a.shape[0]) + 0.5)
    gy = np.gradient(a, axis=0) / (abs(t.e) * 110_950)
    gx = np.gradient(a, axis=1) / (t.a * 111_320 * np.cos(np.radians(lat))[:, None])
    s = np.degrees(np.arctan(np.hypot(gx, gy))).astype("float32")
    with rasterio.open(dest, "w", driver="GTiff", height=s.shape[0], width=s.shape[1], count=1, dtype="float32", crs=4326, transform=t) as out:
        out.write(s, 1)
    return dest


def distances(grid: gpd.GeoDataFrame, layers: dict, names=None) -> pd.DataFrame:
    pts = gpd.GeoSeries(gpd.points_from_xy(grid["lon"], grid["lat"]), crs=4326).to_crs(UTM).to_numpy()
    out = {}
    for k in names or LC["distance"]:
        g = layers[k]
        if not len(g):
            out[f"{k}_m"] = np.full(len(grid), np.nan)
            continue
        geoms = shapely.get_parts(g.to_crs(UTM).geometry.to_numpy())
        i, d = shapely.STRtree(geoms).query_nearest(pts, return_distance=True, all_matches=False)
        v = np.full(len(grid), np.nan)
        v[i[0]] = d
        out[f"{k}_m"] = np.round(v)
    return pd.DataFrame(out)


def wind(grid: gpd.GeoDataFrame) -> np.ndarray:
    p = SRC / "wind" / "ws10.tif"
    if not p.exists():
        return np.full(len(grid), np.nan)
    parent = grid["h3_id"].map(lambda c: h3.cell_to_parent(c, 9))
    ids = parent.unique()
    pts = [h3.cell_to_latlng(c)[::-1] for c in ids]
    with rasterio.open(p) as src:
        v = np.array([x[0] for x in src.sample(pts)], dtype="float64")
    return parent.map(dict(zip(ids, np.round(v, 2)))).to_numpy()


def bus_routes(grid: gpd.GeoDataFrame, lines: gpd.GeoDataFrame, radius: float = 300) -> np.ndarray:
    pts = gpd.GeoSeries(gpd.points_from_xy(grid["lon"], grid["lat"]), crs=4326).to_crs(UTM).to_numpy()
    geoms = lines.to_crs(UTM).geometry.to_numpy()
    i, j = shapely.STRtree(pts).query(geoms, predicate="dwithin", distance=radius)
    d = pd.DataFrame({"cell": j, "route": lines["route"].to_numpy()[i]}).drop_duplicates()
    return d.groupby("cell").size().reindex(range(len(grid)), fill_value=0).to_numpy()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    grid = load_grid()
    print("osm qatları ...", flush=True)
    layers = osm_layers()
    extra = overture_layers(area())
    stats, merged = {}, {}
    for k in LC["osm"]:
        if k in LC["access"]:
            merged[k], stats[k] = combine(layers[k], extra[extra["cat"] == k].reset_index(drop=True))
        else:
            stats[k] = {"osm": len(layers[k])}
    (SRC / "layers" / "poi").mkdir(parents=True, exist_ok=True)
    for k, g in merged.items():
        g.to_parquet(SRC / "layers" / "poi" / f"{k}.parquet")
    print(json.dumps(stats), flush=True)

    lanes = SRC / "official" / "velosiped-zolaqlarinin-cografi-koordinatlari__0.parquet"
    if lanes.exists():
        ayna = gpd.read_parquet(lanes)
        ayna = ayna[ayna.geom_type == "LineString"].to_crs(UTM)
        near = layers["cycleway"].to_crs(UTM).union_all().buffer(30)
        stats["cycleway"] |= {"ayna_km": round(ayna.length.sum() / 1000, 1), "osm_km": round(layers["cycleway"].to_crs(UTM).length.sum() / 1000, 1),
                              "ayna_in_osm": round(float(ayna.intersection(near).length.sum() / ayna.length.sum()), 3)}
        layers["cycleway"] = pd.concat([layers["cycleway"][["geometry"]], ayna.to_crs(4326)[["geometry"]]], ignore_index=True)
    out = grid[["h3_id"]].join(distances(grid, layers))
    z = Zones(grid)
    k = ring_k(CFG["satellite"]["scores"]["smooth_km2"], cell_km2(grid))
    print("rasterlər ...", flush=True)
    dem = [SRC / "dem" / f"glo90_{t[:3]}{t[7:11]}.tif" for t in EC["dem"]["tiles"]]
    out["elevation_m"] = z.mean(dem, plain, 8, Resampling.bilinear)[0].round(1)
    out["slope_deg"] = z.mean([slope_raster(dem, SRC / "dem" / "slope90.tif")], plain, 8, Resampling.bilinear)[0].round(2)
    chm = sorted((SRC / "canopy").glob("*.tif"))
    out["tree_chm"] = z.mean(chm, at_least(EC["canopy"]["tree_m"]))[0].round(4)
    wc = sorted((SRC / "worldcover").glob("*.tif"))
    out["tree_wc"] = z.mean(wc, is_class(10))[0].round(4)
    for c in ["tree_chm", "tree_wc"]:
        out[f"{c}_ring"] = ring_mean(out[c], grid["h3_id"].tolist(), k).round(4)
    out["wind_10m"] = wind(grid)
    pop, height = (sorted((SRC / "ghsl").glob("pop_*.tif")) or sorted((SRC / "worldpop").glob("*.tif"))), sorted((SRC / "ghsl").glob("height_*.tif"))
    source = {"population": "GHSL" if pop and "ghsl" in str(pop[0]) else "WorldPop" if pop else None, "height": "GHSL" if height else None}
    out["pop_km2"] = pop_density(pop, z).round() if pop else np.nan
    out["building_h_m"] = z.mean(height, positive, 8)[0].round(1) if height else np.nan
    routes = SRC / "bus_routes.parquet"
    out["bus_routes_300m"] = bus_routes(grid, gpd.read_parquet(routes)) if routes.exists() else np.nan
    out.to_parquet(SRC / "layers_all.parquet", index=False)
    (SRC / "layer_stats.json").write_text(json.dumps(stats | {"raster_source": source}, ensure_ascii=False, indent=1))
    print(out.describe().T.to_string())


if __name__ == "__main__":
    main()

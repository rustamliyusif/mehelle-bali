import math
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
import yaml

ROOT = Path(__file__).resolve().parents[1]
UTM = 32639
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
RES = int(CFG["h3_resolution"])
PARENT_RES = 9


def cells_at(lat, lon, res: int = RES) -> list[str]:
    return [h3.latlng_to_cell(a, o, res) for a, o in zip(lat, lon)]


def polygons(cells) -> np.ndarray:
    rings, idx = [], []
    for i, c in enumerate(cells):
        b = h3.cell_to_boundary(c)
        rings += [(o, a) for a, o in b]
        rings.append((b[0][1], b[0][0]))
        idx += [i] * (len(b) + 1)
    return shapely.polygons(shapely.linearrings(np.array(rings), indices=np.array(idx)))


def load_grid(path: Path | None = None) -> gpd.GeoDataFrame:
    df = pd.read_parquet(path or ROOT / "data" / "processed" / "h3_grid.parquet", columns=["h3_id", "lat", "lon", "region", "raion"])
    return gpd.GeoDataFrame(df, geometry=polygons(df["h3_id"]), crs=4326)


def cell_km2(grid: gpd.GeoDataFrame) -> float:
    return float(grid.geometry.iloc[:: max(1, len(grid) // 2000)].to_crs(UTM).area.mean() / 1e6)


def disk_cells(k: int) -> int:
    return 1 + 3 * k * (k + 1)


def ring_k(area_km2: float, km2: float) -> int:
    return min(range(12), key=lambda k: abs(math.log(disk_cells(k) * km2 / area_km2)))


def disk_sum(values: pd.Series, ids, k: int) -> np.ndarray:
    v = values[values != 0]
    pos = {c: i for i, c in enumerate(ids)}
    out = np.zeros(len(pos))
    for c, n in zip(v.index, v.to_numpy()):
        for x in h3.grid_disk(c, k):
            i = pos.get(x)
            if i is not None:
                out[i] += n
    return out


def ring_mean(values, ids, k: int) -> np.ndarray:
    v = np.asarray(values, dtype=float)
    pos = {c: i for i, c in enumerate(ids)}
    out = np.full(len(v), np.nan)
    for i, c in enumerate(ids):
        if np.isnan(v[i]):
            continue
        near = [v[pos[x]] for x in h3.grid_disk(c, k) if x in pos]
        good = [x for x in near if x == x]
        out[i] = sum(good) / len(good)
    return out


def polygon_share(grid_utm: gpd.GeoDataFrame, polys: gpd.GeoSeries) -> np.ndarray:
    share = np.zeros(len(grid_utm))
    if not len(polys):
        return share
    cells = grid_utm.geometry.to_numpy()
    area = shapely.area(cells)
    tree = shapely.STRtree(cells)
    for p in shapely.get_parts(polys.union_all()):
        if p.geom_type != "Polygon":
            continue
        shapely.prepare(p)
        q = tree.query(p, predicate="intersects")
        full = shapely.contains_properly(p, cells[q])
        share[q[full]] = 1.0
        part = q[~full]
        share[part] += shapely.area(shapely.intersection(cells[part], p)) / area[part]
    return share.clip(0, 1)


def clusters(cells) -> pd.Series:
    todo, label, n = set(cells), {}, 0
    while todo:
        stack = [todo.pop()]
        n += 1
        while stack:
            c = stack.pop()
            label[c] = n
            for x in h3.grid_ring(c, 1):
                if x in todo:
                    todo.discard(x)
                    stack.append(x)
    return pd.Series(label, dtype="int64")


def reliability_rule(km2: float) -> dict:
    rc = CFG["final"]["reliability"]
    k = ring_k(rc["area_km2"], km2)
    area = disk_cells(k) * km2
    need = {lvl: {"min_buildings": max(1, round(rc[lvl]["min_buildings_km2"] * area)), "min_poi": max(1, round(rc[lvl]["min_poi_km2"] * area))}
            for lvl in ("high", "medium")}
    return {"k": k, "cells": disk_cells(k), "area_km2": area, **need}


def city_label(label: str) -> str:
    return next((v for k, v in CFG["places"]["city_labels"].items() if label.startswith(k)), label)

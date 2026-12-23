import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import odc.stac
import pandas as pd
import planetary_computer as pc
from odc.geo.geobox import GeoBox
from rasterio.features import rasterize

METHOD = "ndvi-emissivity-v1"
PLANCK = {"LC08": (774.8853, 1321.0789), "LC09": (799.0284, 1329.2405)}
PATHS = ("166", "167")
BANDS = ["lwir11", "trad", "atran", "urad", "drad", "emis", "qa_pixel", "red", "nir08"]
EAST_M = 440000
EMIS_RANGE = (0.88, 0.995)
FOLDS, FOLD_PX = 4, 66
ROWS = 128


def read_day(sat: str, items: list, geobox: GeoBox) -> tuple[str, list[np.ndarray]]:
    d = odc.stac.load([pc.sign(i) for i in items], bands=BANDS, geobox=geobox, resampling="nearest", groupby="solar_day", chunks=None).isel(time=0)

    def band(k, scale, nodata=-9999):
        v = d[k].values
        return np.where(v == nodata, np.nan, v.astype("float32") * scale)

    empty = (d.qa_pixel.values & 1) > 0
    red, nir = band("red", 2.75e-5, 0) - 0.2, band("nir08", 2.75e-5, 0) - 0.2
    layers = [band("lwir11", 0.00341802, 0) + 149 - 273.15, (band("trad", 0.001) - band("urad", 0.001)) / band("atran", 1e-4), band("drad", 0.001),
              band("emis", 1e-4), (nir - red) / (nir + red), red]
    return sat, [np.where(empty, np.nan, x).astype("float32") for x in layers]


def median(stack) -> np.ndarray:
    a = np.sort(np.stack(stack), axis=0)
    n = (~np.isnan(a)).sum(axis=0)
    pick = lambda i: np.take_along_axis(a, np.maximum(i, 0)[None], axis=0)[0]
    return np.where(n > 0, (pick((n - 1) // 2) + pick(n // 2)) / 2, np.nan).astype("float32")


def layer_median(days: list, k: int) -> np.ndarray:
    return np.concatenate([median([d[k][r:r + ROWS] for _, d in days]) for r in range(0, len(days[0][1][k]), ROWS)])


def surface_c(days: list, emis: np.ndarray) -> np.ndarray:
    def rows(r):
        e, out = emis[r:r + ROWS], []
        for sat, d in days:
            k1, k2 = PLANCK[sat]
            out.append((k2 / np.log(k1 / ((d[1][r:r + ROWS] - (1 - e) * d[2][r:r + ROWS]) / e) + 1) - 273.15).astype("float32"))
        return median(out)

    return np.concatenate([rows(r) for r in range(0, len(emis), ROWS)])


def frame(gu: gpd.GeoDataFrame, need: np.ndarray) -> GeoBox:
    c = gu.geometry[need].centroid
    y0, y1 = np.floor(c.y.min() / 1000) * 1000 - 1000, np.ceil(c.y.max() / 1000) * 1000 + 1000
    return GeoBox.from_bbox((np.floor(c.x.min() / 1000) * 1000 - 1000, y0, EAST_M, y1), crs="EPSG:32639", resolution=30)


@np.errstate(all="ignore")
def compute(grid: gpd.GeoDataFrame, need: np.ndarray, homes: np.ndarray, items: list) -> tuple[pd.DataFrame, dict]:
    t0 = time.time()
    gu = grid.to_crs(32639)
    gb = frame(gu, need)
    days: dict = {}
    for i in items:
        if i.properties["landsat:wrs_path"] in PATHS:
            days.setdefault((i.datetime.date(), i.id[:4]), []).append(i)
    print(f"LST boşluğu: {gb.shape} piksel, {len(days)} tarix", flush=True)
    with ThreadPoolExecutor(4) as ex:
        loaded = list(ex.map(lambda kv: read_day(kv[0][1], kv[1], gb), days.items()))
    official, emis, nd, red = (layer_median(loaded, k) for k in (0, 3, 4, 5))
    for _, d in loaded:
        d[3:] = [None] * 3
    ok = np.isfinite(emis) & np.isfinite(nd) & np.isfinite(red)
    x = np.stack([np.ones_like(nd), nd, nd ** 2, red, red ** 2], -1)
    fit = lambda m: np.linalg.lstsq(x[m], emis[m], rcond=None)[0]
    fold = (np.arange(gb.shape[1]) // FOLD_PX % FOLDS)[None, :] * np.ones((gb.shape[0], 1), int)
    checked = np.full(nd.shape, np.nan)
    for k in range(FOLDS):
        checked[fold == k] = np.clip(x[fold == k] @ fit(ok & (fold != k)), *EMIS_RANGE)
    cv = surface_c(loaded, checked)
    full = surface_c(loaded, np.clip(x @ fit(ok), *EMIS_RANGE))
    both = np.isfinite(official) & np.isfinite(cv)
    bias = float(np.nanmedian((cv - official)[both]))
    lab = rasterize(((q, i + 1) for i, q in enumerate(gu.geometry)), out_shape=gb.shape, transform=gb.transform, fill=0, dtype="int32")

    def mean(a):
        m = (lab > 0) & np.isfinite(a)
        n = np.bincount(lab[m], minlength=len(grid) + 1)
        return (np.bincount(lab[m], weights=a[m], minlength=len(grid) + 1) / np.where(n, n, np.nan))[1:]

    out = pd.DataFrame({"h3_id": grid["h3_id"].to_numpy(), "fill": np.round(mean(full - bias), 2), "cv": np.round(mean(cv - bias), 2), "official": np.round(mean(official), 2)})
    d = (out["cv"] - out["official"])[homes].dropna().abs()
    info = {"method": METHOD, "dates": len(days), "bias_c": round(bias, 3), "check_cells": len(d), "mae_c": round(float(d.mean()), 2), "p95_c": round(float(d.quantile(0.95)), 2),
            "seconds": round(time.time() - t0)}
    print(json.dumps(info), flush=True)
    return out, info


def neighbour_pairs(ids) -> tuple[np.ndarray, np.ndarray]:
    pos = {c: i for i, c in enumerate(ids)}
    pairs = [(i, j) for c, i in pos.items() for n in h3.grid_disk(c, 1) if (j := pos.get(n)) is not None and i < j]
    return tuple(np.array(pairs, dtype=int).reshape(-1, 2).T)


def edge(ids, gap: np.ndarray) -> np.ndarray:
    pos = {c: i for i, c in enumerate(ids)}
    out = np.zeros(len(pos), dtype=bool)
    for i in np.flatnonzero(gap):
        for n in h3.grid_disk(ids[i], 1):
            if n in pos:
                out[pos[n]] = True
    return out & ~gap


def border_check(ids, lst: np.ndarray, filled: np.ndarray, homes: np.ndarray) -> dict:
    a, b = neighbour_pairs(np.asarray(ids)[homes])
    v, f = lst[homes], filled[homes]
    ok = ~np.isnan(v[a]) & ~np.isnan(v[b])
    a, b = a[ok], b[ok]
    d, cross = v[a] - v[b], f[a] != f[b]
    signed = np.where(f[a], d, -d)[cross]
    mean = lambda x: round(float(x.mean()), 2) if len(x) else None
    return {"border_pairs": int(cross.sum()), "border_c": mean(np.abs(d[cross])), "usual_c": mean(np.abs(d[~f[a] & ~f[b]])), "filled_c": mean(np.abs(d[f[a] & f[b]])), "signed_c": mean(signed),
            "signed_median_c": round(float(np.median(signed)), 2) if len(signed) else None}


def cached(path: Path, key: str, build) -> tuple[pd.DataFrame, dict]:
    meta = path.with_suffix(".json")
    if path.exists() and meta.exists():
        info = json.loads(meta.read_text())
        if info.get("key") == f"{key}-{METHOD}":
            print(f"LST boşluğu cache-dən ({key})", flush=True)
            return pd.read_parquet(path), info
    df, info = build()
    info["key"] = f"{key}-{METHOD}"
    df.to_parquet(path, index=False)
    meta.write_text(json.dumps(info, indent=2))
    return df, info

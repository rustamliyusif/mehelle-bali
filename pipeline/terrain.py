import gzip
from pathlib import Path

import numpy as np
import yaml
from rasterio.merge import merge
from scipy.ndimage import gaussian_filter, map_coordinates

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "raw" / "enrich" / "dem"
DC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())["dem"]


def elevation(kind: str, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    names = [f"{t[:3]}{t[7:11]}" for t in DC["tiles"]]
    if kind == "srtm":
        for t in names:
            p = DIR / f"{t}.hgt"
            if not p.exists():
                p.write_bytes(gzip.decompress((DIR / f"{t}.hgt.gz").read_bytes()))
    a, t = merge([str(DIR / (f"glo90_{x}.tif" if kind == "glo90" else f"{x}.hgt")) for x in names], nodata=0)
    a = a[0].astype("float64")
    a[a < -100] = 0
    if kind == "srtm":
        a = gaussian_filter(a, DC["srtm_sigma_px"])
    return map_coordinates(a, [(lat - t.f) / t.e - 0.5, (lon - t.c) / t.a - 0.5], order=1, mode="nearest")


def tobler(s: np.ndarray) -> np.ndarray:
    return np.exp(-3.5 * np.abs(s + 0.05)) / np.exp(-3.5 * 0.05)


def slopes(kind: str, lon, lat, u, v, length) -> np.ndarray:
    z = elevation(kind, lon, lat)
    keep = length > 0.5
    s = np.zeros(len(keep))
    s[keep] = (z[v[keep]] - z[u[keep]]) / length[keep]
    return np.clip(s, -DC["max_slope"], DC["max_slope"])


def both_ways(s: np.ndarray) -> np.ndarray:
    return (1 / tobler(s) + 1 / tobler(-s)) / 2

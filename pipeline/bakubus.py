import csv
import io
import json
import os
import re
import shutil
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import yaml
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
TMP = ROOT / "data" / "tmp" / "bakubus"
FILE = TMP / "stops.csv"
UTM = 32639
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
BC = CFG["bakubus"]
API = "https://admin.opendata.az/api/3/action/package_show"
UA = {"User-Agent": "open-data-audit/1.0"}
PUBLISHED = ("docs", "data/processed", "data/enriched", "web/public/data", "web/server-data")
NUMBER = re.compile(r"-?\d+\.\d{4,}")


class BakubusError(SystemExit):
    def __init__(self, text: str):
        super().__init__(f"::error title=BakuBus dayanacaqları::{text}. Pipeline dayandırıldı, canlıdakı ballar dəyişmir")


def enabled() -> bool:
    env = os.environ.get("MB_BAKUBUS", "").strip()
    return env == "1" if env else bool(CFG.get("bakubus_stops"))


def download() -> bytes:
    try:
        r = requests.get(API, params={"id": BC["dataset"]}, headers=UA, timeout=(20, 60))
        r.raise_for_status()
        url = next(x["url"] for x in r.json()["result"]["resources"] if (x.get("format") or "").upper() == "CSV")
        f = requests.get(url, headers=UA, timeout=(20, 120))
        f.raise_for_status()
    except Exception as e:
        raise BakubusError(f"fayl opendata.az-dan yüklənmədi ({type(e).__name__})") from None
    if "html" in f.headers.get("content-type", ""):
        raise BakubusError("opendata.az fayl əvəzinə səhifə qaytardı")
    return f.content


def table(body: bytes) -> pd.DataFrame:
    try:
        rows = list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))
        head = [x.strip().upper() for x in rows[0]]
        at = [head.index(k) for k in ("ID", "AD", "TIP", "LATITUDE", "LONGITUDE")]
        d = pd.DataFrame([[r[i].strip() for i in at] for r in rows[1:] if len(r) == len(head)], columns=["id", "name", "type", "lat", "lon"])
    except Exception as e:
        raise BakubusError(f"faylın quruluşu dəyişib ({type(e).__name__})") from None
    d["lat"], d["lon"] = (pd.to_numeric(d[k], errors="coerce") for k in ("lat", "lon"))
    return d


def fetch() -> None:
    if not enabled():
        print("bakubus_stops: false, fayl yüklənmir")
        return
    body = download()
    n = int(table(body)["lat"].notna().sum())
    if n < BC["min_rows"]:
        raise BakubusError(f"faylda cəmi {n} koordinat var, ən azı {BC['min_rows']} gözlənilir")
    TMP.mkdir(parents=True, exist_ok=True)
    FILE.write_bytes(body)
    print(f"BakuBus: {n} dayanacaq yükləndi")


def first_of(xy: np.ndarray, radius: float) -> np.ndarray:
    keep = np.ones(len(xy), dtype=bool)
    for i, near in enumerate(cKDTree(xy).query_ball_point(xy, radius) if len(xy) else []):
        if keep[i]:
            keep[[j for j in near if j > i]] = False
    return keep


def new_stops(d: pd.DataFrame, have: gpd.GeoSeries, area) -> tuple[gpd.GeoSeries, dict]:
    stats = {"rows": len(d)}

    def cut(name: str, ok) -> None:
        nonlocal d
        stats[name] = int((~np.asarray(ok)).sum())
        d = d[np.asarray(ok)]

    cut("proposed", ~d["type"].isin(BC["exclude_types"]))
    cut("bad_coordinates", d["lat"].notna() & d["lon"].notna())
    cut("same_id", ~d["id"].duplicated())
    p = gpd.GeoSeries.from_xy(d["lon"], d["lat"], crs=4326, index=d.index)
    cut("outside", p.within(area))
    p = p.loc[d.index].to_crs(UTM)
    cut("repeated", first_of(np.c_[p.x, p.y], BC["repeat_m"]))
    p = p.loc[d.index]
    old = have.to_crs(UTM).representative_point()
    cut("known", cKDTree(np.c_[old.x, old.y]).query(np.c_[p.x, p.y])[0] > BC["same_m"] if len(old) and len(p) else np.ones(len(p), dtype=bool))
    stats["new"] = len(d)
    return p.loc[d.index].reset_index(drop=True), stats


def merge() -> dict | None:
    if not enabled():
        print("bakubus_stops: false, dayanacaqlar dəyişmir")
        return None
    if not FILE.exists():
        raise BakubusError("yüklənmiş fayl yoxdur")
    path = RAW / "poi" / "bus_stop.parquet"
    base = drop(gpd.read_parquet(path))
    area = gpd.read_file(RAW / "coverage.gpkg").to_crs(4326).union_all()
    pts, stats = new_stops(table(FILE.read_bytes()), base.geometry, area)
    add = gpd.GeoDataFrame({"element": "bakubus", "id": range(len(pts)), "source": "bakubus"}, geometry=pts.to_crs(base.crs))
    add["id"] = add["id"].astype(base["id"].dtype)
    pd.concat([base, add], ignore_index=True).to_parquet(path)
    print("BakuBus:", json.dumps(stats))
    return stats


def drop(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    return g[g["source"].ne("bakubus")].reset_index(drop=True) if "source" in g else g


def pairs(values: np.ndarray) -> set[tuple[int, int]]:
    v = np.round(np.asarray(values, dtype=float) * 1e5).astype(np.int64)
    return set(map(tuple, v.tolist()))


def coordinates(path: Path) -> np.ndarray:
    if path.suffix == ".parquet":
        import pyarrow.parquet as pq

        names = pq.read_schema(path).names
        if {"lat", "lon"} <= set(names):
            return pd.read_parquet(path, columns=["lat", "lon"]).dropna().to_numpy(float)
        if "geometry" in names:
            p = gpd.read_parquet(path).to_crs(4326).representative_point()
            return np.c_[p.y, p.x]
        return np.empty((0, 2))
    n = np.array(NUMBER.findall(path.read_text("utf-8", errors="ignore")), dtype=float)
    return np.r_[np.c_[n[:-1], n[1:]], np.c_[n[1:], n[:-1]]] if len(n) > 1 else np.empty((0, 2))


def leaks(d: pd.DataFrame, root: Path) -> dict[str, int]:
    secret = pairs(d[["lat", "lon"]].dropna().to_numpy())
    found = {}
    for top in PUBLISHED:
        for p in sorted((root / top).rglob("*")):
            if p.suffix in (".json", ".geojson", ".md", ".csv", ".parquet", ".txt"):
                n = len(secret & pairs(coordinates(p)))
                if n > BC["leak_tolerance"]:
                    found[str(p.relative_to(root))] = n
    return found


def check() -> None:
    if not FILE.exists():
        print("BakuBus faylı yoxdur, yoxlanacaq heç nə yoxdur")
        return
    found = leaks(table(FILE.read_bytes()), ROOT)
    if found:
        raise BakubusError("koordinatlar yayımlanan fayllara düşüb: " + ", ".join(f"{k} ({v})" for k, v in found.items()))
    print("BakuBus koordinatları yayımlanan fayllarda yoxdur")


def clean() -> None:
    shutil.rmtree(TMP, ignore_errors=True)
    path = RAW / "poi" / "bus_stop.parquet"
    if path.exists():
        g = gpd.read_parquet(path)
        if len(drop(g)) < len(g):
            drop(g).to_parquet(path)
    print("BakuBus faylı silindi")


if __name__ == "__main__":
    {"fetch": fetch, "merge": merge, "check": check, "clean": clean}[sys.argv[1]]()

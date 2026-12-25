import calendar
import hashlib
import json
import os
import resource
import sys
import threading
import time
import warnings
from datetime import date, datetime, timezone
from pathlib import Path

import changes
import dask
import geopandas as gpd
import h3
import lst_fill
import numpy as np
import odc.stac
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
import shapely
import yaml
from odc.geo.geobox import GeoBox
from rasterio.features import rasterize
from shapely.geometry import box, shape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gridlib import RES, cell_km2, load_grid, ring_k, ring_mean

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
SATDIR = INTERIM / "satellite"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
UTM = 32639
METHOD = "tiles-v2"
CITY = "Sumqayıt"

CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
SAT = CFG["satellite"]
TILE_M = SAT["tile_m"]
CHUNK = SAT["chunk"]
THREADS = int(os.environ.get("MB_DASK_THREADS", SAT["dask_threads"]))
MEM_LIMIT = float(os.environ.get("MB_MEM_LIMIT_GB", SAT["mem_limit_gb"])) * 1024 ** 3
SCL_DROP = [0, 1, 3, 8, 9, 10]
QA_DROP_BITS = [0, 1, 3, 4]


def summers(today: date | None = None) -> list[tuple[str, str]]:
    today = today or date.today()
    m0, m1 = SAT["months"]
    end_day = calendar.monthrange(today.year, m1)[1]
    last = today.year if today >= date(today.year, m1, end_day) else today.year - 1
    return [(f"{y}-{m0:02d}-01", f"{y}-{m1:02d}-{calendar.monthrange(y, m1)[1]}")
            for y in range(last - SAT["n_summers"] + 1, last + 1)]


def rss() -> int:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) * 1024
    return 0


def peak_rss() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def gb(v: float) -> str:
    return f"{v / 1024 ** 3:.2f} GB"


def watchdog():
    def run():
        while True:
            cur = rss()
            if cur > MEM_LIMIT:
                print(f"memory limit exceeded: {gb(cur)} > {gb(MEM_LIMIT)}", file=sys.stderr, flush=True)
                os._exit(137)
            time.sleep(1)
    threading.Thread(target=run, daemon=True).start()


def city_cells(grid: gpd.GeoDataFrame) -> np.ndarray:
    b = gpd.read_file(RAW / "boundary.gpkg").to_crs(4326).set_index("area").geometry
    return shapely.contains_xy(b[CITY], grid["lon"], grid["lat"]) if CITY in b.index else np.zeros(len(grid), dtype=bool)


def borders(city: bool = False) -> gpd.GeoDataFrame:
    b = gpd.read_file(RAW / "boundary.gpkg").to_crs(4326)
    return b[b["area"].eq(CITY) == city]


def raster_key() -> str:
    boundary = borders()
    cfg = {k: v for k, v in SAT.items() if k != "scores"}
    h = hashlib.sha256(METHOD.encode())
    h.update(b"".join(g.wkb for g in boundary.geometry.normalize()))
    h.update(json.dumps({"summers": summers(), "sat": cfg}, sort_keys=True).encode())
    return h.hexdigest()[:20]


def cache_key(grid: gpd.GeoDataFrame, city: bool = False) -> str:
    boundary = borders(city)
    cfg = {k: v for k, v in SAT.items() if k != "scores"}
    h = hashlib.sha256()
    h.update(METHOD.encode())
    h.update(b"".join(g.wkb for g in boundary.geometry.normalize()))
    h.update("|".join(sorted(grid["h3_id"])).encode())
    h.update(json.dumps({"res": RES, "summers": summers(), "sat": cfg}, sort_keys=True).encode())
    return h.hexdigest()[:20]


def search(collection: str, bbox, query: dict):
    cat = pystac_client.Client.open(SAT["stac_url"])
    items = []
    for a, b in summers():
        items += list(cat.search(collections=[collection], bbox=bbox, datetime=f"{a}/{b}", query=query).items())
    return items


def tiles(gu: gpd.GeoDataFrame, res: float):
    x0, y0, x1, y1 = gu.total_bounds
    x0, y0 = np.floor(x0 / TILE_M) * TILE_M, np.floor(y0 / TILE_M) * TILE_M
    sidx = gu.sindex
    out = []
    for x in np.arange(x0, x1, TILE_M):
        for y in np.arange(y0, y1, TILE_M):
            t = box(x, y, x + TILE_M, y + TILE_M)
            if len(sidx.query(t, predicate="intersects")):
                out.append((int(x), int(y), t))
    return out


def pick_dates(items, tile_ll, n: int):
    by_day = {}
    for it in items:
        if shape(it.geometry).intersects(tile_ll):
            by_day.setdefault(it.datetime.date(), []).append(it)
    ranked = sorted(by_day.items(), key=lambda kv: (np.mean([i.properties.get("eo:cloud_cover", 100) for i in kv[1]]), kv[0]))
    return [i for _, its in ranked[:n] for i in its]


def write_tif(path: Path, arr: np.ndarray, transform) -> None:
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                       dtype="float32", crs=f"EPSG:{UTM}", transform=transform, nodata=np.nan,
                       compress="deflate", tiled=True, blockxsize=256, blockysize=256) as dst:
        dst.write(arr.astype("float32"), 1)


def nanmedian(stack: np.ndarray) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmedian(stack, axis=0).astype("float32")


def ndvi_tile(items, geobox) -> tuple[np.ndarray, int]:
    ds = odc.stac.load([pc.sign(i) for i in items], bands=["B04", "B08", "SCL"], geobox=geobox,
                       groupby="solar_day", chunks={"x": CHUNK, "y": CHUNK}, resampling="nearest")
    ok = ~ds.SCL.isin(SCL_DROP) if SAT["ndvi"]["pixel_mask"] else ds.SCL >= 0
    red = (ds.B04.where((ds.B04 > 0) & ok).astype("float32") - 1000).clip(min=0)
    nir = (ds.B08.where((ds.B08 > 0) & ok).astype("float32") - 1000).clip(min=0)
    den = nir + red
    ndvi = ((nir - red) / den.where(den > 0)).astype("float32")
    with np.errstate(divide="ignore", invalid="ignore"), dask.config.set(scheduler="threads", num_workers=THREADS):
        stack = ndvi.compute().values
    return nanmedian(stack), int(ds.sizes["time"])


def lst_tile(items, geobox, asset: str, scale: float, offset: float) -> tuple[np.ndarray, int]:
    ds = odc.stac.load([pc.sign(i) for i in items], bands=[asset, "qa_pixel"], geobox=geobox,
                       groupby="solar_day", chunks={"x": CHUNK, "y": CHUNK}, resampling="nearest")
    qa = ds.qa_pixel
    bad = sum(((qa >> b) & 1) for b in (QA_DROP_BITS if SAT["lst"]["pixel_mask"] else [0])) > 0
    raw = ds[asset]
    c = (raw.where((raw > 0) & ~bad).astype("float32") * scale + offset - 273.15).astype("float32")
    with np.errstate(divide="ignore", invalid="ignore"), dask.config.set(scheduler="threads", num_workers=THREADS):
        stack = c.compute().values
    return nanmedian(stack), int(ds.sizes["time"])


def composite(kind: str, root: Path, gu: gpd.GeoDataFrame, items, res: float, n: int, fn):
    tdir = root / kind
    tdir.mkdir(parents=True, exist_ok=True)
    ts = tiles(gu, res)
    used, dates = set(), []
    for k, (x, y, t) in enumerate(ts, 1):
        path = tdir / f"{x}_{y}.tif"
        tile_ll = gpd.GeoSeries([t], crs=UTM).to_crs(4326).iloc[0]
        sel = pick_dates(items, tile_ll, n)
        used.update(i.id for i in sel)
        if path.exists():
            continue
        geobox = GeoBox.from_bbox((x, y, x + TILE_M, y + TILE_M), crs=f"EPSG:{UTM}", resolution=res)
        if sel:
            arr, nd = fn(sel, geobox)
        else:
            arr, nd = np.full(geobox.shape, np.nan, "float32"), 0
        dates.append(nd)
        write_tif(path, arr, geobox.transform)
        print(f"{kind} tile {k}/{len(ts)} ({x},{y}) dates={nd} rss={gb(rss())} peak={gb(peak_rss())}", flush=True)
    return ts, [i for i in items if i.id in used], dates


def hex_means(gu: gpd.GeoDataFrame, kind: str, root: Path, ts):
    n = len(gu) + 1
    s, c = np.zeros(n), np.zeros(n, dtype="int64")
    sidx = gu.sindex
    for x, y, t in ts:
        with rasterio.open(root / kind / f"{x}_{y}.tif") as src:
            arr, tr = src.read(1), src.transform
        idx = sidx.query(t, predicate="intersects")
        labels = rasterize(((gu.geometry.iloc[i], i + 1) for i in idx), out_shape=arr.shape,
                           transform=tr, fill=0, dtype="int32", all_touched=False)
        ok = np.isfinite(arr) & (labels > 0)
        s += np.bincount(labels[ok], weights=arr[ok], minlength=n)
        c += np.bincount(labels[ok], minlength=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = s / c
    return mean[1:], c[1:]


def compute_hex(grid: gpd.GeoDataFrame, name: str):
    gu = grid.to_crs(UTM)
    b = grid.total_bounds
    bbox = [float(b[0]) - 0.01, float(b[1]) - 0.01, float(b[2]) + 0.01, float(b[3]) + 0.01]
    nc, lc = SAT["ndvi"], SAT["lst"]

    print("NDVI composite ...", flush=True)
    s2 = search(nc["collection"], bbox, {"eo:cloud_cover": {"lt": nc["max_cloud"]}})
    ts, s2_used, s2_dates = composite("ndvi", SATDIR / name, gu, s2, nc["resolution_m"], nc["max_scenes"], ndvi_tile)
    baselines = sorted({i.properties.get("s2:processing_baseline", "00.00") for i in s2_used})
    if any(x < "04.00" for x in baselines):
        raise SystemExit(f"mixed processing baselines: {baselines}")
    ndvi_mean, ndvi_px = hex_means(gu, "ndvi", SATDIR / name, ts)
    nm = {"items": len(s2_used), "candidates": len(s2), "tiles_proc": len(ts),
          "dates_max": max(s2_dates, default=0), "dates_min": min(s2_dates, default=0),
          "tiles": sorted({i.properties.get("s2:mgrs_tile") for i in s2_used}), "baselines": baselines,
          "first": str(min(i.datetime for i in s2_used).date()), "last": str(max(i.datetime for i in s2_used).date())}

    print("LST composite ...", flush=True)
    ls = search(lc["collection"], bbox, {"eo:cloud_cover": {"lt": lc["max_cloud"]}, "platform": {"in": lc["platforms"]}})
    band = ls[0].assets[lc["asset"]].extra_fields["raster:bands"][0]
    scale, offset = band["scale"], band["offset"]
    ts_l, ls_used, ls_dates = composite("lst", SATDIR / name, gu, ls, lc["resolution_m"], lc["max_scenes"],
                                        lambda it, g: lst_tile(it, g, lc["asset"], scale, offset))
    lst_mean, lst_px = hex_means(gu, "lst", SATDIR / name, ts_l)
    lm = {"items": len(ls_used), "candidates": len(ls), "tiles_proc": len(ts_l),
          "dates_max": max(ls_dates, default=0), "dates_min": min(ls_dates, default=0),
          "paths": sorted({f"{i.properties.get('landsat:wrs_path')}/{i.properties.get('landsat:wrs_row')}" for i in ls_used}),
          "platforms": sorted({i.properties.get("platform") for i in ls_used}), "scale": scale, "offset": offset,
          "first": str(min(i.datetime for i in ls_used).date()), "last": str(max(i.datetime for i in ls_used).date())}

    hexdf = pd.DataFrame({"h3_id": grid["h3_id"], "ndvi_mean": np.round(ndvi_mean, 3), "ndvi_px": ndvi_px,
                          "lst_c_mean": np.round(lst_mean, 2), "lst_px": lst_px})
    return hexdf, nm, lm


def lin(v: pd.Series, zero: float, full: float) -> pd.Series:
    return ((v - zero) / (full - zero)).clip(0, 1) * 100


def smooth_k(km2: float) -> int:
    return ring_k(SAT["scores"]["smooth_km2"], km2)


def add_scores(df: pd.DataFrame, k: int | None = None) -> pd.DataFrame:
    sc, res = SAT["scores"], df["is_residential"]
    if k is None:
        k = smooth_k(cell_km2(load_grid()))
    out = df.copy()
    out["ndvi_ring"] = np.round(ring_mean(df["ndvi_mean"], df["h3_id"], k), 3)
    out["lst_c_ring"] = np.round(ring_mean(df["lst_c_mean"], df["h3_id"], k), 2)
    out["ndvi_score"] = lin(out["ndvi_ring"], sc["ndvi"]["zero"], sc["ndvi"]["full"]).where(res).round(1)
    gw = sc["green_weights"]
    out["green_score"] = ((out["park_score"] * gw["park"] + out["ndvi_score"] * gw["ndvi"]) / sum(gw.values())).where(res).round(1)
    out["heat_score"] = lin(out["lst_c_ring"], sc["lst"]["zero_c"], sc["lst"]["full_c"]).where(res).round(1)
    return out


def layers(grid: gpd.GeoDataFrame, name: str, key: str, force: bool):
    hex_path, hex_meta = SATDIR / f"{name}.parquet", SATDIR / f"{name}.json"
    cached = None if force or not hex_meta.exists() else json.loads(hex_meta.read_text())
    if cached and cached.get("key") == key and hex_path.exists():
        print(f"satellite cache hit ({name} {key}), computed {cached['computed_at']}", flush=True)
        return pd.read_parquet(hex_path), cached["ndvi"], cached["lst"]
    for kind in ("ndvi", "lst"):
        d = SATDIR / name / kind
        if d.exists() and (force or (cached or {}).get("raster_key") != raster_key()):
            for f in d.glob("*.tif"):
                f.unlink()
    SATDIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    hexdf, ndvi_meta, lst_meta = compute_hex(grid, name)
    hexdf.to_parquet(hex_path, index=False)
    hex_meta.write_text(json.dumps({"key": key, "raster_key": raster_key(), "resolution": RES, "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                    "seconds": round(time.time() - t0), "peak_rss_gb": round(peak_rss() / 1024 ** 3, 2),
                                    "ndvi": ndvi_meta, "lst": lst_meta}, indent=2))
    return hexdf, ndvi_meta, lst_meta


def main():
    grid = load_grid()
    new = city_cells(grid)
    base, city = grid[~new].reset_index(drop=True), grid[new].reset_index(drop=True)
    if "--cache-key" in sys.argv:
        print(cache_key(base))
        return
    if "--city-key" in sys.argv:
        print(cache_key(city, True) if len(city) else "yox")
        return
    watchdog()
    scores = pd.read_parquet(OUT / "04_scores.parquet")
    force = os.environ.get("MB_FORCE_SATELLITE") == "1" or "--force" in sys.argv
    key = cache_key(base)
    hexdf, ndvi_meta, lst_meta = layers(base, "hex", key, force)
    parts = [hexdf]
    if len(city):
        parts.append(layers(city, "city", cache_key(city, True), force)[0])
    print(f"peak rss {gb(peak_rss())}", flush=True)
    marks = scores[["h3_id", "is_residential", "green_score"]].rename(columns={"green_score": "park_score"})
    outs = [p.merge(marks, on="h3_id") for p in parts]
    info = None
    for o in outs:
        o["lst_filled"] = False
    if changes.on("heat_fill"):
        outs[0], info = fill_lst(base, outs[0], key)
    out = pd.concat(outs, ignore_index=True)
    more = None
    if len(city):
        c = outs[1]
        print(f"{CITY}: {len(c)} yeni hexagon, LST yoxdur {int(c['lst_c_mean'].isna().sum())}, yaşayış {int((c['lst_c_mean'].isna() & c['is_residential']).sum())}; NDVI yoxdur {int(c['ndvi_mean'].isna().sum())}", flush=True)
        if changes.on("heat_fill"):
            out, more = fill_city(grid, out, set(city["h3_id"]), cache_key(city, True))
    out.to_parquet(OUT / "05_satellite.parquet", index=False, compression="zstd")
    write_doc(grid, out, ndvi_meta, lst_meta, info, more)


def fill_build(grid: gpd.GeoDataFrame, need: np.ndarray, homes: np.ndarray, bounds):
    lc, b = SAT["lst"], bounds
    bbox = [float(b[0]) - 0.01, float(b[1]) - 0.01, float(b[2]) + 0.01, float(b[3]) + 0.01]
    items = search(lc["collection"], bbox, {"eo:cloud_cover": {"lt": lc["max_cloud"]}, "platform": {"in": lc["platforms"]}})
    return lst_fill.compute(grid, need, homes, items)


def fill_city(grid: gpd.GeoDataFrame, out: pd.DataFrame, own: set[str], key: str) -> tuple[pd.DataFrame, dict]:
    area = grid[grid["h3_id"].isin({n for c in own for n in h3.grid_disk(c, 1)})].reset_index(drop=True)
    o = out.set_index("h3_id")
    part = o.loc[area["h3_id"]]
    homes = part["is_residential"].to_numpy(bool)
    gap = part["lst_c_mean"].isna().to_numpy()
    f, info = lst_fill.cached(SATDIR / "city.fill.parquet", key, lambda: fill_build(area, homes & gap, homes, grid.total_bounds))
    v = f.set_index("h3_id")["fill"].reindex(area["h3_id"]).to_numpy()
    side = lst_fill.edge(area["h3_id"].to_numpy(), gap & ~np.isnan(v)) & ~np.isnan(v) & ~part["lst_filled"].to_numpy(bool)
    done = (gap & ~np.isnan(v)) | side
    ids = area["h3_id"][done]
    o.loc[ids, "lst_c_mean"] = v[done]
    o.loc[ids, "lst_filled"] = True
    out = o.reset_index()[out.columns]
    info = {**info, "cells": int(done.sum()), "homes": int((done & homes).sum()), "edge": int(side.sum()), "edge_homes": int((side & homes).sum())}
    info["empty_homes"] = int((out["lst_c_mean"].isna() & out["is_residential"]).sum())
    part = out.set_index("h3_id").loc[area["h3_id"]]
    info["check"] = lst_fill.border_check(area["h3_id"].to_numpy(), part["lst_c_mean"].to_numpy(), part["lst_filled"].to_numpy(bool), homes)
    print(f"{CITY} LST doldurulub: " + json.dumps(info), flush=True)
    return out, info


def fill_lst(grid: gpd.GeoDataFrame, out: pd.DataFrame, key: str) -> tuple[pd.DataFrame, dict]:
    gap = out["lst_c_mean"].isna().to_numpy()
    homes = out.set_index("h3_id")["is_residential"].reindex(grid["h3_id"]).to_numpy()
    need = homes & pd.Series(gap, index=out["h3_id"]).reindex(grid["h3_id"]).to_numpy()

    SATDIR.mkdir(parents=True, exist_ok=True)
    f, info = lst_fill.cached(SATDIR / "hex.fill.parquet", key, lambda: fill_build(grid, need, homes, grid.total_bounds))
    v = f.set_index("h3_id")["fill"].reindex(out["h3_id"]).to_numpy()
    side = lst_fill.edge(out["h3_id"].to_numpy(), gap & ~np.isnan(v))
    out["lst_filled"] = (gap | side) & ~np.isnan(v)
    homes = out["is_residential"].to_numpy()
    info = {**info, "edge": int((side & out["lst_filled"]).sum()), "edge_homes": int((side & homes & out["lst_filled"]).sum())}
    out["lst_c_mean"] = np.where(out["lst_filled"], v, out["lst_c_mean"])
    print(f"LST doldurulub: {int(out['lst_filled'].sum())} hexagon, yaşayış {int((out['lst_filled'] & homes).sum())}, ondan kənar zolaq {info['edge']}, yaşayış {info['edge_homes']}", flush=True)
    info["check"] = lst_fill.border_check(out["h3_id"].to_numpy(), out["lst_c_mean"].to_numpy(), out["lst_filled"].to_numpy(), homes)
    print("LST sərhədi: " + json.dumps(info["check"]), flush=True)
    return out, info


def write_doc(grid, out, nm, lm, fill=None, city=None):
    sc = SAT["scores"]
    L = ["# 05 — Peyk qatları: NDVI və LST\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append(f"- Mənbə: Microsoft Planetary Computer STAC API (`{SAT['stac_url']}`), `pystac-client` + `planetary-computer` (anonim SAS token), yükləmə `odc-stac`")
    L.append(f"- Dövr: son {SAT['n_summers']} yay, " + ", ".join(f"{a} – {b}" for a, b in summers()) + f"; səhnə buludluluğu Sentinel-2 üçün <{SAT['ndvi']['max_cloud']}%, Landsat üçün <{SAT['lst']['max_cloud']}%, "
             f"hər kafel üçün ən təmiz {SAT['ndvi']['max_scenes']} (Sentinel-2) və ən çox {SAT['lst']['max_scenes']} (Landsat) tarix")
    L.append(f"- Emal: {TILE_M // 1000}×{TILE_M // 1000} km kafellər (EPSG:32639), hər kafel ayrıca yüklənir, median hesablanır və diskə yazılır "
             f"(`data/interim/satellite/{{ndvi,lst}}/*.tif`), sonra hexagon cəmləri kafellər üzrə birləşdirilir. Dask: {THREADS} thread, chunk {CHUNK}")
    L.append(f"- Hexagon nəticəsi (res {RES}) `data/interim/satellite/hex.parquet`-da cache olunur, H3 resolution cache açarına daxildir. Sərhəd, grid, yay mövsümləri və peyk konfiqurasiyası dəyişməyibsə, yenidən hesablanmır")
    L.append("- Çıxış: `data/processed/05_satellite.parquet`\n")

    L.append("## 1. Metod\n")
    L.append(f"**NDVI (Sentinel-2 L2A, {SAT['ndvi']['resolution_m']} m).** {nm['candidates']} namizəd səhnədən {nm['items']}-i istifadə olunub ({nm['first']} – {nm['last']}), MGRS kafelləri {', '.join(nm['tiles'])}. "
             f"Yalnız B04, B08 və SCL bantları oxunur. Eyni günün səhnələri `groupby=solar_day` ilə birləşdirilib, hər emal kafelində {nm['dates_min']}–{nm['dates_max']} tarix var. "
             f"Processing baseline {', '.join(nm['baselines'])} olduğu üçün DN-dən 1000 ofseti çıxılıb. `DN=0` nodata sayılıb. "
             f"SCL ilə piksel maskası: {', '.join(map(str, SCL_DROP))} sinifləri (nodata, saturasiya, bulud kölgəsi, bulud, sirr) atılır. "
             "Sonra `NDVI = (B08 − B04) / (B08 + B04)` hesablanıb (məxrəc 0 olanda NaN) və hər piksel üçün tarixlər üzrə median götürülüb.\n")
    L.append(f"**LST (Landsat Collection 2 Level-2 `ST_B10`, {SAT['lst']['resolution_m']} m).** {lm['candidates']} namizəddən {lm['items']} səhnə ({lm['first']} – {lm['last']}), "
             f"{', '.join(lm['platforms'])}, WRS {', '.join(lm['paths'])}, hər emal kafelində {lm['dates_min']}–{lm['dates_max']} tarix. "
             + (f"`QA_PIXEL` ilə piksel maskası: fill, genişləndirilmiş bulud, bulud və bulud kölgəsi bitləri ({', '.join(map(str, QA_DROP_BITS))}) atılır. "
                if SAT["lst"]["pixel_mask"] else "Piksel səviyyəsində bulud maskası tətbiq olunmur: istilik balının sabit hədləri bu metodla kalibrasiya olunub, maska LST medianını təxminən +0.1 °C dəyişir. ") +
             f"Planetary Computer-də bu bant `{SAT['lst']['asset']}` adlanır. Çevirmə: `K = DN × {lm['scale']} + {lm['offset']}`, `°C = K − 273.15`, `DN=0` nodata. "
             "Tarixlər üzrə median götürülüb. Bu, havanın deyil, **səth** temperaturudur, günortaya yaxın çəkiliş vaxtında (təxminən 11:00 yerli vaxt) ölçülür.\n")
    L.append("**Hexagonlara aqreqasiya.** Hexagon poliqonları raster şəbəkəsinə rasterizasiya olunub: mərkəzi hexagonun içində olan piksellər o hexagona aid sayılır. "
             "Hər hexagon üçün etibarlı piksellərin ortalaması götürülüb (`ndvi_px`, `lst_px`: piksel sayı).\n")
    L.append("**Ballar** burada hesablanmır. `05_satellite.parquet` hexagonun öz NDVI və LST ortalamasını saxlayır, qonşuluq ortalaması və ballar cache-dən sonra, 06-da qurulur (06-final, \"Peyk balları\").\n")

    r = out[out["is_residential"]]
    L.append("## 2. Paylanma\n")
    L.append("| Göstərici | Hexagonlar | Orta | p10 | p25 | Median | p75 | p90 |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for label, v in [("NDVI", out["ndvi_mean"]), ("NDVI", r["ndvi_mean"]), ("LST, °C", out["lst_c_mean"]), ("LST, °C", r["lst_c_mean"])]:
        scope = "yaşayış" if v.index.equals(r.index) else "hamısı"
        q = v.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
        nd = 3 if label == "NDVI" else 1
        L.append(f"| {label} | {scope} | {v.mean():.{nd}f} | " + " | ".join(f"{x:.{nd}f}" for x in q) + " |")
    L.append(f"\nNDVI-si olmayan hexagon: {int(out['ndvi_mean'].isna().sum())}, LST-si olmayan: {int(out['lst_c_mean'].isna().sum())}. "
             f"Bir hexagona orta hesabla {out['ndvi_px'].mean():.0f} NDVI pikseli və {out['lst_px'].mean():.0f} LST pikseli düşür.\n")
    if fill:
        n = out["lst_filled"]
        L.append(f"**LST boşluğunun doldurulması.** Şəhərin qərbində ASTER GED emissivliyi boşdur, USGS orada `ST_B10` hesablamır. {int(n.sum()):,} hexagonda (yaşayış: {int((n & out['is_residential']).sum()):,}) "
                 f"temperatur eyni Landsat səhnələrinin termal radiansından (`ST_TRAD`, `ST_ATRAN`, `ST_URAD`, `ST_DRAD`) hesablanıb ({fill['dates']} tarixin medianı). Emissivlik NDVI və qırmızı bantdan təxmin edilir: "
                 "reqressiya rəsmi emissivliyin olduğu piksellərdə qurulur. "
                 f"Yoxlama: rəsmi LST-si olan {fill['check_cells']:,} yaşayış hexagonunda (qurulmada iştirak etməyən zolaqlarla) orta fərq {fill['mae_c']} °C, 95%-də {fill['p95_c']} °C-dən azdır; {fill['bias_c']} °C sistematik fərq çıxılıb. "
                 f"Boşluğa bitişik bir halqada ({fill['edge']:,} hexagon, yaşayış {fill['edge_homes']:,}) rəsmi dəyər də etibarsızdır (docs/23-heat-check.md), ona görə o zolaq da eyni üsulla hesablanır. "
                 f"Sərhəddə qonşu yaşayış hexagonlarının fərqi {fill['check']['border_c']} °C (işarəli {fill['check']['signed_c']:+} °C), rəsmi datanın içində {fill['check']['usual_c']} °C-dir. "
                 "Belə hexagonlar `lst_filled=true` ilə işarələnir və saytda istilik \"təxmini\" yazılır.\n")
    if city:
        L.append(f"**{CITY}.** Eyni üsul ayrıca hesablanıb: {city['cells']:,} hexagon (yaşayış {city['homes']:,}), ondan boşluğun kənar halqası {city['edge']:,} (yaşayış {city['edge_homes']:,}). "
                 f"Rəsmi LST-si olan {city['check_cells']:,} yaşayış hexagonunda orta fərq {city['mae_c']} °C, 95%-də {city['p95_c']} °C-dən azdır. Sənaye zonası üzrə yoxlama: docs/26-sumqayit.md.\n")
    miss = out[out["lst_c_mean"].isna()]
    if len(miss) and not fill:
        mg = grid.loc[grid["h3_id"].isin(miss["h3_id"])]
        L.append(f"**LST boşluğu.** {len(miss):,} hexagonda (onlardan {int(miss['is_residential'].sum()):,}-i yaşayış hexagonudur) LST yoxdur. "
                 f"Bunlar kəsiyin qərb hissəsindədir (uzunluq {mg['lon'].min():.2f}–{mg['lon'].max():.2f}): Masazır, Xırdalan və Binəqədinin qərbi. "
                 "Səbəb çəkiliş zolağı deyil: 166/032 və 167/032 path/row-larının hər ikisi ərazini tam örtür, optik bandlar və termal radians (`ST_TRAD`) doludur. "
                 "Boş olan yalnız ASTER GED-dən götürülən emissivlikdir (`ST_EMIS`), USGS onsuz `ST_B10` hesablamır. Ona görə qonşu səhnə boşluğu doldurmur; mümkün həll docs/13-res10.md-də ölçülüb, tətbiq edilməyib. "
                 "Bu hexagonlarda `heat_score` `null` saxlanılır. Yekun balda istilik komponenti bu hexagonlar üçün çəkilərdən çıxarılmalıdır.\n")

    g = grid[["h3_id", "region", "raion"]].merge(out, on="h3_id")
    L.append("## 3. Rayonlar üzrə NDVI və LST\n")
    L.append("Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.\n")
    L.append("| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    groups = list(g[g["raion"].notna()].groupby("raion")) + [(f"*{k} (bütün)*", v) for k, v in g.groupby("region")]
    for name, grp in groups:
        rr = grp[grp["is_residential"]]
        L.append(f"| {name} | {len(grp):,} | {len(rr):,} | {grp['ndvi_mean'].mean():.3f} | {rr['ndvi_mean'].mean():.3f} | "
                 f"{grp['lst_c_mean'].mean():.1f} | {rr['lst_c_mean'].mean():.1f} | {rr['lst_c_mean'].quantile(0.9):.1f} |")

    L.append("\n## 4. Məhdudiyyətlər\n")
    L.append("- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.")
    L.append("- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.")
    L.append(f"- **Termal dəqiqlik.** Landsat-ın termal bandı 100 m-lik ölçmədir, `ST_B10` məhsulu onu 30 m-ə yenidən nümunələyir. Res {RES} hexagonuna orta hesabla {out['lst_px'].mean():.0f} belə piksel düşür, amma bunlar cəmi 1–2 müstəqil termal ölçmədir. "
             "Ona görə tək hexagonun LST-si bir isti damı tuta bilər. İstilik balı 06-da hexagon və qonşularının ortalamasından hesablanır.")
    (DOCS / "05-satellite.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

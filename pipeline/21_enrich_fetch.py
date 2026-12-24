import gzip
import io
import json
import math
import os
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = RAW / "enrich"
EC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())
UA = {"User-Agent": "open-data-audit/1.0"}
LOG = {}


def get(url: str, dest: Path, tries: int = 4, refresh: bool = False) -> Path:
    have = dest.exists() and dest.stat().st_size > 0
    if have and not refresh:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for i in range(tries):
        try:
            with requests.get(url, headers=UA, timeout=(20, 120), stream=True) as r:
                r.raise_for_status()
                if "text/html" in r.headers.get("content-type", ""):
                    raise OSError("HTML cavab, fayl yoxdur")
                with tmp.open("wb") as f:
                    for part in r.iter_content(1 << 20):
                        f.write(part)
            tmp.rename(dest)
            return dest
        except Exception as e:
            if i == tries - 1:
                if have:
                    print(f"  əvvəlki fayl qalır {dest.name}: {str(e)[:120]}", flush=True)
                    return dest
                raise
            print(f"  təkrar {url}: {type(e).__name__} {str(e)[:120]}", flush=True)
            time.sleep(5 * (i + 1))


def bounds() -> tuple[float, float, float, float]:
    return tuple(gpd.read_file(RAW / "coverage.gpkg").to_crs(4326).total_bounds)


def opendata():
    oc = EC["opendata"]
    out = {}
    for slug in oc["datasets"]:
        r = requests.get(f"{oc['api']}/package_show", params={"id": slug}, headers=UA, timeout=60)
        r.raise_for_status()
        p = r.json()["result"]
        info = {"title": p["title"], "org": (p.get("organization") or {}).get("title"), "license": p.get("license_id"), "modified": p.get("metadata_modified"), "files": []}
        out[slug] = info
        if p.get("license_id") not in oc["allowed_licenses"]:
            for old in (OUT / "opendata").glob(f"{slug}__*"):
                old.unlink()
            info["skipped"] = "lisenziya icazə vermir və ya göstərilməyib"
            continue
        for i, x in enumerate(p["resources"]):
            ext = (x.get("format") or "bin").lower()
            try:
                f = get(x["url"], OUT / "opendata" / f"{slug}__{i}.{ext}", tries=2, refresh=os.environ.get("MB_ENRICH_REFRESH") == "1")
            except Exception as e:
                info["files"].append({"url": x["url"], "error": str(e)[:200]})
                continue
            info["files"].append({"file": f.name, "url": x["url"], "bytes": f.stat().st_size, "modified": x.get("last_modified") or x.get("created")})
    return out


def alltheplaces():
    dest = OUT / "atp.geojsonl"
    meta = OUT / "atp.json"
    run = requests.get(EC["alltheplaces"]["latest"], headers=UA, timeout=60).json()
    if dest.exists() and meta.exists() and json.loads(meta.read_text())["run_id"] == run["run_id"]:
        return json.loads(meta.read_text())
    z = get(run["output_url"], OUT / "atp.zip")
    x0, y0, x1, y1 = bounds()
    n, spiders = 0, {}
    with zipfile.ZipFile(z) as zf, dest.open("w") as out:
        for name in zf.namelist():
            if not name.endswith(".geojson"):
                continue
            with zf.open(name) as f:
                for line in io.TextIOWrapper(f, "utf-8", errors="ignore"):
                    if '"coordinates"' not in line:
                        continue
                    try:
                        o = json.loads(line.strip().rstrip(","))
                        c = o["geometry"]["coordinates"]
                        if o["geometry"]["type"] != "Point" or not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1):
                            continue
                    except Exception:
                        continue
                    n += 1
                    s = name.rsplit("/", 1)[-1].removesuffix(".geojson")
                    spiders[s] = spiders.get(s, 0) + 1
                    o["properties"]["spider"] = s
                    out.write(json.dumps(o, ensure_ascii=False) + "\n")
    z.unlink()
    info = {"run_id": run["run_id"], "rows_bbox": n, "spiders": spiders}
    meta.write_text(json.dumps(info, ensure_ascii=False))
    return info


def overture():
    dest = OUT / "overture_places.parquet"
    meta = json.loads((RAW / "overture" / "meta.json").read_text())
    release = meta["release"] + (f"|{meta['area']}" if "area" in meta else "")
    mark = OUT / "overture_places.release"
    if not dest.exists() or not mark.exists() or mark.read_text() != release:
        import subprocess
        dest.unlink(missing_ok=True)
        b = ",".join(f"{v:.6f}" for v in bounds())
        subprocess.run([str(Path(sys.executable).with_name("overturemaps")), "download", f"--bbox={b}", "-f", "geoparquet", "--type=place", "-r", meta["release"], "-o", str(dest)], check=True, timeout=900, stderr=subprocess.DEVNULL)
        mark.write_text(release)
    return {"release": meta["release"], "bytes": dest.stat().st_size}


def dem():
    d = EC["dem"]
    done = [get(d["primary"].format(t=t), OUT / "dem" / f"glo90_{t[:3]}{t[7:11]}.tif").name for t in d["tiles"]]
    for t in d["tiles"]:
        name = f"{t[:3]}{t[7:11]}"
        gz = get(d["check"].format(d=t[:3], t=name), OUT / "dem" / f"{name}.hgt.gz")
        (OUT / "dem" / f"{name}.hgt").write_bytes(gzip.decompress(gz.read_bytes()))
        done.append(f"{name}.hgt")
    return {"files": done}


def worldcover():
    return {"files": [get(EC["worldcover"]["url"].format(t=t), OUT / "worldcover" / f"{t}.tif").name for t in EC["worldcover"]["tiles"]]}


def quadkeys(z: int) -> list[str]:
    x0, y0, x1, y1 = bounds()

    def tile(lon, lat):
        n = 2**z
        return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)

    (a, b), (c, d) = tile(x0, y1), tile(x1, y0)
    return ["".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(z - 1, -1, -1)) for x in range(a, c + 1) for y in range(b, d + 1)]


def canopy():
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling

    c = EC["canopy"]
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")

    def one(q):
        dest = OUT / "canopy" / f"{q}.tif"
        if dest.exists():
            return q
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            src = rasterio.open("/vsicurl/" + c["url"].format(q=q))
        except rasterio.errors.RasterioIOError:
            return None
        with src:
            h, w = src.height // c["decimate"], src.width // c["decimate"]
            a = src.read(1, out_shape=(h, w), resampling=Resampling.average)
            nod = src.nodata
            t = src.transform * src.transform.scale(src.width / w, src.height / h)
            with rasterio.open(dest, "w", driver="GTiff", height=h, width=w, count=1, dtype="uint8", crs=src.crs, transform=t, nodata=255, compress="deflate", tiled=True) as out:
                b = np.clip(np.rint(a), 0, 254).astype("uint8")
                if nod is not None:
                    b[a == nod] = 255
                out.write(b, 1)
        return q

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, quadkeys(c["zoom"])))
    return {"tiles": [q for q in res if q], "missing": sum(q is None for q in res)}


def ghsl():
    g = EC["ghsl"]
    out = {}
    for k, path in g["layers"].items():
        for t in g["tiles"]:
            f = get(f"{g['base']}/{path.format(t=t)}", OUT / "ghsl" / f"{k}_{t}.zip")
            with zipfile.ZipFile(f) as z:
                n = next(x for x in z.namelist() if x.endswith(".tif"))
                (OUT / "ghsl" / f"{k}_{t}.tif").write_bytes(z.read(n))
            out.setdefault(k, []).append(n)
    return out


def worldpop():
    return {"files": [get(EC["worldpop"]["url"], OUT / "worldpop" / "pop.tif").name]}


def wind():
    w = EC["wind"]
    return {"files": [get(w["url"].format(h=h), OUT / "wind" / f"ws{h}.tif").name for h in w["heights"]]}


JOBS = {"opendata": opendata, "alltheplaces": alltheplaces, "overture": overture, "dem": dem, "worldcover": worldcover, "canopy": canopy, "ghsl": ghsl, "worldpop": worldpop, "wind": wind}


def run(name: str) -> tuple[str, dict]:
    t0 = time.time()
    try:
        r = {"ok": True, **JOBS[name]()}
    except Exception as e:
        r = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:300]}"}
    r["seconds"] = round(time.time() - t0)
    r["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(name, json.dumps(r, ensure_ascii=False)[:1500], flush=True)
    return name, r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or os.environ.get("MB_ENRICH_JOBS", "").split() or list(JOBS)
    p = OUT / "fetch.json"
    log = json.loads(p.read_text()) if p.exists() else {}
    with ThreadPoolExecutor(len(names)) as ex:
        log.update(dict(ex.map(run, names)))
    p.write_text(json.dumps(log, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

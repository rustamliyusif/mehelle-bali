import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import shapely
import yaml
from overturemaps.core import get_latest_release
from rapidfuzz import fuzz

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OV = RAW / "overture"
POI = RAW / "poi"
DOCS = ROOT / "docs"
UTM = 32639
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
OC = CFG["overture"]
CATS = list(OC["categories"])
RETRY_S = (5, 15, 30, 60)
OLD_AREA = "48.8698,39.6773,50.6203,40.6569"

CYR = {"а": "a", "б": "b", "в": "v", "г": "q", "ғ": "ğ", "д": "d", "е": "e", "ә": "ə", "ж": "j", "з": "z", "и": "i",
       "ы": "ı", "ј": "y", "к": "k", "ҝ": "g", "л": "l", "м": "m", "н": "n", "о": "o", "ө": "ö", "п": "p", "р": "r",
       "с": "s", "т": "t", "у": "u", "ү": "ü", "ф": "f", "х": "x", "һ": "h", "ч": "ç", "ҹ": "c", "ш": "ş", "й": "y",
       "ц": "ts", "щ": "şç", "ю": "yu", "я": "ya", "ё": "yo", "э": "e", "ь": "", "ъ": ""}
FOLD = str.maketrans({"ə": "e", "ı": "i", "ö": "o", "ü": "u", "ğ": "g", "ş": "s", "ç": "c", "x": "h", "q": "g", "w": "v"})


def fold(s: str) -> str:
    s = "".join(CYR.get(ch, ch) for ch in s.lower())
    s = s.translate(FOLD)
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch))


GENERIC = {fold(w) for w in OC["generic_words"]}


def norm_name(s) -> tuple[str, frozenset]:
    if not isinstance(s, str) or not s.strip():
        return "", frozenset()
    t = re.sub(r"[^\w\s]", " ", fold(s))
    toks = t.split()
    nums = frozenset(x for x in toks if x.isdigit())
    words = [x for x in toks if x not in GENERIC and not x.isdigit()]
    return " ".join(words), nums


def same_name(a, b) -> bool:
    (wa, na), (wb, nb) = a, b
    if na and nb and not (na & nb):
        return False
    if not wa or not wb:
        return True
    return fuzz.token_set_ratio(wa, wb) >= OC["dedup"]["name_score"]


def known_release() -> str | None:
    path = ROOT / "data" / "processed" / "06_final.parquet"
    if not path.exists():
        return None
    text = next(pq.ParquetFile(path).iter_batches(batch_size=1, columns=["sources"])).column(0)[0].as_py()
    m = re.search(r"Overture[^;|]*?(\d{4}-\d{2}-\d{2}\.\d+)", text or "")
    return m.group(1) if m else None


def latest_release() -> str:
    if os.environ.get("MB_OVERTURE_RELEASE"):
        return os.environ["MB_OVERTURE_RELEASE"]
    for wait in (*RETRY_S, None):
        try:
            return get_latest_release()
        except Exception as e:
            print(f"Overture buraxılış siyahısı alınmadı: {e}", file=sys.stderr, flush=True)
            if wait is not None:
                time.sleep(wait)
    known = known_release()
    if known is None:
        raise RuntimeError("Overture buraxılışı tapılmadı")
    print(f"Son istifadə olunan Overture buraxılışı götürülür: {known}", file=sys.stderr, flush=True)
    return known


def cli_download(kind: str, release: str, boundary: gpd.GeoDataFrame) -> Path:
    dest = OV / f"raw_{kind}.parquet"
    for f in (dest, dest.with_name(dest.name + ".state")):
        f.unlink(missing_ok=True)
    bbox = ",".join(f"{v:.6f}" for v in boundary.total_bounds)
    cmd = [str(Path(sys.executable).with_name("overturemaps")), "download", f"--bbox={bbox}", "-f", "geoparquet",
           f"--type={kind}", "-r", release, "-o", str(dest)]
    t0 = time.time()
    subprocess.run(cmd, check=True, timeout=OC["download_timeout_s"], stderr=subprocess.DEVNULL)
    print(f"  {kind}: {dest.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.1f} s", flush=True)
    return dest


def fetch_places(release: str, boundary: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    path = cli_download("place", release, boundary)
    con = duckdb.connect()
    con.register("m", pd.DataFrame([(c, v) for c, vals in OC["categories"].items() for v in vals], columns=["cat", "value"]))
    con.register("t", pq.read_table(path, columns=["id", "names", "confidence", "basic_category", "taxonomy", "operating_status", "geometry"]))
    df = con.execute("""
        select t.id, t.names.primary as name, t.confidence, t.taxonomy.primary as category, t.basic_category,
               t.operating_status, m.cat, t.geometry
        from t join m on m.value = coalesce(t.taxonomy.primary, t.basic_category)
        where t.confidence >= ? and coalesce(t.operating_status, 'open') not in (select unnest(?))
        order by t.id
    """, [OC["min_confidence"], OC["exclude_status"]]).df()
    g = gpd.GeoDataFrame(df.drop(columns="geometry"), geometry=shapely.from_wkb(df["geometry"].map(bytes).to_numpy()), crs=4326)
    g = g[g.within(boundary.union_all())].reset_index(drop=True)
    g.attrs["bbox_total"] = pq.read_metadata(path).num_rows
    return g


def fetch_buildings(release: str, boundary: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    path = cli_download("building", release, boundary)
    poly = boundary.union_all()
    shapely.prepare(poly)
    con = duckdb.connect()
    parts, n_bbox = [], 0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=65_536, columns=["id", "sources", "subtype", "class", "geometry"]):
        n_bbox += batch.num_rows
        con.register("b", pa.Table.from_batches([batch]))
        df = con.execute("select id, sources[1].dataset as dataset, subtype, class, geometry from b").df()
        con.unregister("b")
        geom = shapely.from_wkb(df["geometry"].map(bytes).to_numpy())
        pts = shapely.point_on_surface(geom)
        inside = shapely.contains_xy(poly, shapely.get_x(pts), shapely.get_y(pts))
        if not inside.any():
            continue
        part = df.loc[inside, ["id", "dataset", "subtype", "class"]].reset_index(drop=True)
        part["area_m2"] = gpd.GeoSeries(geom[inside], crs=4326).to_crs(UTM).area.round(1).to_numpy()
        part["lon"], part["lat"] = shapely.get_x(pts[inside]), shapely.get_y(pts[inside])
        parts.append(part)
    if not parts:
        sys.exit("Overture: no buildings inside boundary")
    b = pd.concat(parts, ignore_index=True)
    g = gpd.GeoDataFrame(b.drop(columns=["lon", "lat"]), geometry=gpd.points_from_xy(b["lon"], b["lat"]), crs=4326)
    g.attrs["bbox_total"] = n_bbox
    return g


def area_key(boundary: gpd.GeoDataFrame) -> str:
    return ",".join(f"{v:.4f}" for v in boundary.total_bounds)


def filter_key() -> str:
    keys = {k: OC[k] for k in ("min_confidence", "exclude_status", "categories")}
    return hashlib.sha256(json.dumps(keys, sort_keys=True).encode()).hexdigest()[:12]


def download(release: str, boundary: gpd.GeoDataFrame) -> dict:
    OV.mkdir(parents=True, exist_ok=True)
    meta_path = OV / "meta.json"
    if meta_path.exists() and (OV / "places.parquet").exists() and (OV / "buildings.parquet").exists():
        meta = json.loads(meta_path.read_text())
        if meta.get("release") == release and meta.get("filter") == filter_key() and meta.get("area", OLD_AREA) == area_key(boundary) and os.environ.get("MB_FORCE_OVERTURE") != "1":
            print(f"Overture {release}: cached ({meta['fetched_at']})", flush=True)
            return meta
    t0 = time.time()
    print(f"Overture {release}: places ...", flush=True)
    places = fetch_places(release, boundary)
    places.to_parquet(OV / "places.parquet")
    print(f"  places: {len(places):,} mapped (bbox {places.attrs['bbox_total']:,})", flush=True)
    print(f"Overture {release}: buildings ...", flush=True)
    bld = fetch_buildings(release, boundary)
    bld.to_parquet(OV / "buildings.parquet")
    print(f"  buildings: {len(bld):,} inside boundary (bbox {bld.attrs['bbox_total']:,})", flush=True)
    meta = {"release": release, "filter": filter_key(), "area": area_key(boundary), "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "seconds": round(time.time() - t0), "places_bbox": int(places.attrs["bbox_total"]), "places_mapped": len(places),
            "buildings_bbox": int(bld.attrs["bbox_total"]), "buildings": len(bld),
            "buildings_by_dataset": {str(k): int(v) for k, v in bld["dataset"].value_counts(dropna=False).items()}}
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    for f in OV.glob("raw_*"):
        f.unlink()
    return meta


def name_ok(cat: str, name) -> bool:
    f = OC.get("name_filters", {}).get(cat)
    if not f:
        return True
    t = " " + re.sub(r"[^\w\s]", " ", fold(name)) + " " if isinstance(name, str) else " "
    t = re.sub(r"\s+", " ", t)
    if f.get("exclude") and any(" " + fold(w) in t for w in f["exclude"]):
        return False
    if f.get("require"):
        return any(fold(w) in t for w in f["require"])
    return True


def merge_places(places: gpd.GeoDataFrame) -> dict:
    POI.mkdir(parents=True, exist_ok=True)
    stats = {}
    dd = OC["dedup"]
    for cat in CATS:
        osm = gpd.read_parquet(RAW / f"{cat}.parquet")
        osm = osm.assign(source="osm")
        cand = places[places["cat"] == cat].sort_values("confidence", ascending=False).reset_index(drop=True)
        ok = cand["name"].map(lambda x: name_ok(cat, x))
        st = {"osm": len(osm), "overture_mapped": len(cand), "name_filtered": int((~ok).sum()), "overture": int(ok.sum()),
              "dup_osm": 0, "dup_overture": 0, "added": 0}
        cand = cand[ok].reset_index(drop=True)
        if cand.empty:
            osm.to_parquet(POI / f"{cat}.parquet")
            stats[cat] = st
            continue
        r = dd["radius_m_by_category"].get(cat, dd["radius_m"])
        ou = osm.to_crs(UTM)
        osm_names = [norm_name(x) for x in ou.get("name", pd.Series(index=ou.index, dtype=object))]
        cu = cand.to_crs(UTM)
        sidx = ou.sindex if len(ou) else None
        keep, kept_geoms, kept_names = [], [], []
        for i, (geom, name) in enumerate(zip(cu.geometry, cand["name"])):
            nn = norm_name(name)
            dup = False
            if sidx is not None:
                for j in sidx.query(geom.buffer(r), predicate="intersects"):
                    if ou.geometry.iloc[j].distance(geom) <= r and same_name(nn, osm_names[j]):
                        dup = True
                        break
            if dup:
                st["dup_osm"] += 1
                continue
            if any(g.distance(geom) <= r and same_name(nn, kn) for g, kn in zip(kept_geoms, kept_names)):
                st["dup_overture"] += 1
                continue
            keep.append(i)
            kept_geoms.append(geom)
            kept_names.append(nn)
        add = cand.iloc[keep]
        st["added"] = len(add)
        extra = gpd.GeoDataFrame({"element": "overture", "id": add["id"].to_numpy(), "name": add["name"].to_numpy(),
                                  "overture_category": add["category"].to_numpy(),
                                  "overture_confidence": add["confidence"].round(3).to_numpy(), "source": "overture"},
                                 geometry=add.geometry.to_numpy(), crs=4326)
        if cat == "metro":
            extra["station"] = "subway"
        merged = pd.concat([osm, extra], ignore_index=True)
        merged = gpd.GeoDataFrame(merged, geometry="geometry", crs=4326)
        for c in merged.columns:
            if c != "geometry" and merged[c].dtype == object:
                merged[c] = merged[c].map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else str(v))
        merged.to_parquet(POI / f"{cat}.parquet")
        stats[cat] = st
        print(f"  {cat}: osm {st['osm']}, overture {st['overture']}, dup osm {st['dup_osm']}, dup overture {st['dup_overture']}, added {st['added']}", flush=True)
    return stats


def merge_buildings(bld: gpd.GeoDataFrame) -> dict:
    bc = OC["buildings"]
    osm = gpd.read_parquet(RAW / "building.parquet", columns=["geometry"])
    non_osm = bld[~bld["dataset"].isin(bc["exclude_datasets"])]
    small = non_osm["area_m2"] < bc["min_area_m2"]
    cand = non_osm[~small]
    hit = gpd.sjoin(cand[["geometry"]], osm, predicate="within").index.unique()
    extra = cand.drop(index=hit)
    extra[["id", "dataset", "subtype", "class", "area_m2", "geometry"]].reset_index(drop=True).to_parquet(OV / "buildings_extra.parquet")
    st = {"overture_total": len(bld), "overture_from_osm": int(bld["dataset"].isin(bc["exclude_datasets"]).sum()),
          "non_osm": len(non_osm), "too_small": int(small.sum()), "inside_osm_building": int(len(hit)), "added": len(extra),
          "osm_buildings": len(osm), "added_by_dataset": {str(k): int(v) for k, v in extra["dataset"].value_counts().items()}}
    print(f"  buildings: osm {st['osm_buildings']:,}, overture non-osm {st['non_osm']:,}, added {st['added']:,}", flush=True)
    return st


def disabled():
    POI.mkdir(parents=True, exist_ok=True)
    for cat in CATS:
        g = gpd.read_parquet(RAW / f"{cat}.parquet").assign(source="osm")
        g.to_parquet(POI / f"{cat}.parquet")
    p = OV / "buildings_extra.parquet"
    if p.exists():
        p.unlink()
    (POI / "stats.json").write_text(json.dumps({"enabled": False}, indent=2))


def main():
    if "--release" in sys.argv:
        print(latest_release())
        return
    if "--area" in sys.argv:
        area = area_key(gpd.read_file(RAW / "coverage.gpkg").to_crs(4326))
        print("" if area == OLD_AREA else f"-{hashlib.sha256(area.encode()).hexdigest()[:8]}")
        return
    if not OC["enabled"] or os.environ.get("MB_OVERTURE") == "0":
        disabled()
        print("Overture disabled", flush=True)
        return
    boundary = gpd.read_file(RAW / "coverage.gpkg").to_crs(4326)
    release = latest_release()
    meta = download(release, boundary)
    places = gpd.read_parquet(OV / "places.parquet")
    bld = gpd.read_parquet(OV / "buildings.parquet")
    print("merging places ...", flush=True)
    pst = merge_places(places)
    print("merging buildings ...", flush=True)
    bst = merge_buildings(bld)
    stats = {"enabled": True, "release": release, "fetched_at": meta["fetched_at"], "places": pst, "buildings": bst,
             "licenses": {"places": "CDLA-Permissive-2.0, Apache-2.0, CC0-1.0", "buildings": "ODbL-1.0"},
             "min_confidence": OC["min_confidence"], "dedup": OC["dedup"]}
    (POI / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

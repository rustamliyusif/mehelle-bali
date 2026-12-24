import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import geopandas as gpd
import osmnx as ox
import pandas as pd
import requests
import yaml
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
PBF_DIR = RAW / "pbf"
GB_DIR = RAW / "geoboundaries"
CONFIG = ROOT / "pipeline" / "config.yaml"
SUMQAYIT = ROOT / "pipeline" / "sumqayit.geojson"

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
PBF_SOURCES = [
    {"name": "Geofabrik azerbaijan-latest", "url": "https://download.geofabrik.de/asia/azerbaijan-latest.osm.pbf",
     "poly": None},
    {"name": "BBBike Baku extract", "url": "https://download.bbbike.org/osm/bbbike/Baku/Baku.osm.pbf",
     "poly": "https://download.bbbike.org/osm/bbbike/Baku/Baku.poly"},
]

GB_COMMIT = "8ce2700661a28ee944350e2b329bbabb58d2ff83"
GB_BASE = f"https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/{GB_COMMIT}/releaseData/gbOpen/AZE/ADM2"
GB_FILES = {
    "geoBoundaries-AZE-ADM2.geojson": "75fae71216af7e80445118ea8ef40feb55b75b4523918c5488380f437932ffd7",
    "geoBoundaries-AZE-ADM2-metaData.json": "0b10dd8f91de218640f76ce2f3245295bdeff0f559c3fd329a9be02f869fefcb",
}
GB_AREAS = {"Baku City": "Bakı", "Absheron District": "Abşeron rayonu"}

ox.settings.use_cache = True
ox.settings.cache_folder = str(ROOT / "data" / "cache")
ox.settings.requests_timeout = 600
ox.settings.overpass_settings = "[out:json][timeout:{timeout}]{maxsize}"
ox.settings.max_query_area_size = 50_000_000_000

CATEGORIES = {
    "metro": {"railway": "station", "station": "subway"},
    "metro_entrance": {"railway": "subway_entrance"},
    "bus_stop": {"highway": "bus_stop"},
    "school": {"amenity": "school"},
    "kindergarten": {"amenity": "kindergarten"},
    "market": {"shop": ["supermarket", "convenience", "greengrocer", "grocery"]},
    "pharmacy": {"amenity": "pharmacy"},
    "clinic": {"amenity": ["clinic", "hospital", "doctors"], "healthcare": ["clinic", "hospital", "centre"]},
    "park": {"leisure": ["park", "garden"]},
    "green_area": {"landuse": ["grass", "forest", "recreation_ground", "meadow"], "natural": ["wood", "scrub"]},
    "building": {"building": True},
    "road": {"highway": ["motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
                         "residential", "living_street", "service", "motorway_link", "trunk_link",
                         "primary_link", "secondary_link", "tertiary_link", "pedestrian", "footway",
                         "path", "steps", "cycleway", "track"]},
    "railway": {"railway": ["rail", "light_rail", "subway", "tram"]},
    "residential": {"landuse": "residential"},
    "landuse_nonres": {"landuse": ["industrial", "commercial", "farmland", "cemetery", "military", "quarry", "railway"]},
}
LINE_CATS = {"road", "railway"}

AUDIT_TAGS = {
    "metro": ["name", "name:az", "name:en", "operator", "wheelchair"],
    "metro_entrance": ["name", "ref", "wheelchair"],
    "bus_stop": ["name", "name:az", "route_ref", "shelter", "bench"],
    "school": ["name", "name:az", "addr:street", "addr:housenumber", "isced:level", "operator"],
    "kindergarten": ["name", "name:az", "addr:street", "addr:housenumber", "operator", "opening_hours"],
    "market": ["name", "brand", "addr:street", "addr:housenumber", "opening_hours"],
    "pharmacy": ["name", "brand", "addr:street", "addr:housenumber", "opening_hours", "dispensing"],
    "clinic": ["name", "name:az", "addr:street", "addr:housenumber", "opening_hours", "healthcare"],
    "park": ["name", "name:az", "access", "opening_hours"],
    "green_area": ["name", "access"],
    "building": ["building:levels", "height", "addr:street", "addr:housenumber", "name", "start_date"],
    "road": ["name", "maxspeed", "lanes", "surface", "lit", "oneway", "sidewalk"],
    "railway": ["name", "usage", "electrified", "maxspeed"],
    "residential": ["name", "residential"],
    "landuse_nonres": ["name", "landuse"],
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def with_sumqayit() -> bool:
    env = os.environ.get("MB_SUMQAYIT", "").strip()
    return env == "1" if env else bool(yaml.safe_load(CONFIG.read_text())["coverage"]["sumqayit"]["enabled"])


def sumqayit() -> gpd.GeoDataFrame:
    return gpd.read_file(SUMQAYIT).to_crs(4326).set_index("part")


def region_polygons(boundary: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if "Sumqayıt" not in set(boundary["area"]):
        return boundary[["area", "geometry"]].reset_index(drop=True)
    g, city = boundary.set_index("area").geometry, sumqayit().geometry["label"]
    rest = g["Sumqayıt"].difference(city)
    shapes = {"Bakı": g["Bakı"].difference(city), "Abşeron rayonu": g["Abşeron rayonu"].union(rest).difference(city), "Sumqayıt": city}
    return gpd.GeoDataFrame({"area": list(shapes)}, geometry=list(shapes.values()), crs=4326)


def coverage(boundary: gpd.GeoDataFrame):
    full = unary_union(boundary.geometry)
    city = boundary.loc[boundary["area"].eq("Sumqayıt"), "geometry"]
    if city.empty:
        return full
    m = yaml.safe_load(CONFIG.read_text())["coverage"]["sumqayit"]["buffer_m"]
    return full.union(city.to_crs(32639).buffer(m).to_crs(4326).union_all())


def load_boundary(extended: bool | None = None) -> tuple[gpd.GeoDataFrame, dict]:
    GB_DIR.mkdir(parents=True, exist_ok=True)
    for fname, digest in GB_FILES.items():
        dest = GB_DIR / fname
        if not dest.exists() or sha256(dest) != digest:
            r = requests.get(f"{GB_BASE}/{fname}", timeout=120)
            r.raise_for_status()
            dest.write_bytes(r.content)
        if sha256(dest) != digest:
            sys.exit(f"sha256 mismatch: {fname}")
    gb_meta = json.loads((GB_DIR / "geoBoundaries-AZE-ADM2-metaData.json").read_text())
    adm2 = gpd.read_file(GB_DIR / "geoBoundaries-AZE-ADM2.geojson")
    sel = adm2[adm2["shapeName"].isin(GB_AREAS)].copy()
    if len(sel) != len(GB_AREAS):
        sys.exit("geoBoundaries: Baku/Absheron not found")
    sel["area"] = sel["shapeName"].map(GB_AREAS)
    sel = sel[["area", "shapeName", "shapeID", "geometry"]].to_crs(4326).reset_index(drop=True)
    if with_sumqayit() if extended is None else extended:
        sel = pd.concat([sel, gpd.GeoDataFrame({"area": ["Sumqayıt"], "shapeName": ["Sumqayit City"], "shapeID": [""]}, geometry=[sumqayit().geometry["added"]], crs=4326)], ignore_index=True)
    sel.to_file(RAW / "boundary.gpkg", driver="GPKG")
    gpd.GeoDataFrame(geometry=[coverage(sel)], crs=4326).to_file(RAW / "coverage.gpkg", driver="GPKG")
    info = {"name": "geoBoundaries gbOpen AZE ADM2", "commit": GB_COMMIT, "url": f"{GB_BASE}/geoBoundaries-AZE-ADM2.geojson",
            "boundaryID": gb_meta.get("boundaryID"), "boundaryYear": gb_meta.get("boundaryYear"),
            "boundarySource": gb_meta.get("boundarySource"), "license": gb_meta.get("boundaryLicense"),
            "buildDate": gb_meta.get("buildDate"), "units": sel["shapeName"].tolist()}
    return sel, info


def probe_overpass() -> str | None:
    q = "[out:json][timeout:25];node(1);out ids;"
    for url in OVERPASS_ENDPOINTS:
        try:
            r = requests.post(url, data={"data": q}, timeout=60)
            if r.status_code == 200 and "elements" in r.json():
                return url
            print(f"overpass unusable: {url} ({r.status_code})", file=sys.stderr)
        except Exception as e:
            print(f"overpass unusable: {url} ({type(e).__name__})", file=sys.stderr)
    return None


def clean(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    gdf = gdf.reset_index()
    for c in gdf.columns:
        if c == "geometry":
            continue
        if gdf[c].map(lambda v: isinstance(v, (list, dict))).any():
            gdf[c] = gdf[c].map(lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
    return gdf


def postfilter(name: str, gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    if gdf.empty:
        return gdf
    if name == "metro":
        gdf = gdf[gdf.get("station", pd.Series(index=gdf.index)).eq("subway")
                  | gdf.get("subway", pd.Series(index=gdf.index)).eq("yes")]
    if name in LINE_CATS:
        gdf = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])]
    if name == "building":
        gdf = gdf[gdf.geom_type.isin(["Polygon", "MultiPolygon"])]
    return gdf


def fetch_overpass(endpoint: str, study_area) -> dict:
    ox.settings.overpass_url = endpoint.rsplit("/", 1)[0]
    out = {}
    for name, tags in CATEGORIES.items():
        print(f"fetching {name} ...", flush=True)
        try:
            out[name] = ox.features_from_polygon(study_area, tags)
        except ox._errors.InsufficientResponseError:
            out[name] = gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs="EPSG:4326")
    return out


def download_pbf() -> tuple[dict, Path, str | None]:
    PBF_DIR.mkdir(parents=True, exist_ok=True)
    for src in PBF_SOURCES:
        dest = PBF_DIR / src["url"].rsplit("/", 1)[1]
        if os.environ.get("MB_PBF_REUSE") == "1" and src["poly"] is None and dest.exists() and dest.stat().st_size > 1 << 20:
            mtime = datetime.fromtimestamp(dest.stat().st_mtime, timezone.utc)
            print(f"reusing cached {dest.name} ({mtime:%Y-%m-%d %H:%M} UTC)", flush=True)
            return src, dest, format_datetime(mtime, usegmt=True)
        try:
            with requests.get(src["url"], stream=True, timeout=120) as r:
                r.raise_for_status()
                last_mod = r.headers.get("Last-Modified")
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            if src["poly"]:
                r = requests.get(src["poly"], timeout=60)
                r.raise_for_status()
                (PBF_DIR / src["poly"].rsplit("/", 1)[1]).write_text(r.text)
            return src, dest, last_mod
        except Exception as e:
            print(f"pbf unusable: {src['url']} ({type(e).__name__})", file=sys.stderr)
            if dest.exists():
                dest.unlink()
    sys.exit("no OSM source reachable")


def read_poly(path: Path):
    rings, cur = [], None
    for line in path.read_text().splitlines()[1:]:
        line = line.strip()
        if line == "END":
            if cur is None:
                break
            rings.append(Polygon(cur))
            cur = None
        elif cur is None:
            cur = []
        else:
            x, y = map(float, line.split())
            cur.append((x, y))
    return unary_union(rings)


def tag_match(tags, spec: dict) -> bool:
    for k, v in spec.items():
        val = tags.get(k)
        if val is None:
            continue
        if v is True or (isinstance(v, list) and val in v) or val == v:
            return True
    return False


def parse_pbf(path: Path) -> dict:
    import osmium
    from osmium.geom import WKBFactory
    from shapely import wkb

    fab = WKBFactory()
    feats = {c: [] for c in CATEGORIES}

    def cats_for(tags):
        return [c for c in CATEGORIES if tag_match(tags, CATEGORIES[c])]

    def add(cats, element, osm_id, tags, geom):
        d = {t.k: t.v for t in tags}
        d["element"], d["id"], d["geometry"] = element, osm_id, geom
        for c in cats:
            feats[c].append(d)

    class H(osmium.SimpleHandler):
        def node(self, n):
            if n.tags:
                cs = cats_for(n.tags)
                if cs:
                    add(cs, "node", n.id, n.tags, wkb.loads(fab.create_point(n), hex=True))

        def way(self, w):
            if not w.tags:
                return
            closed = w.is_closed()
            cs = [c for c in cats_for(w.tags) if c in LINE_CATS or not closed]
            if not cs:
                return
            try:
                g = wkb.loads(fab.create_linestring(w), hex=True)
            except Exception:
                return
            add(cs, "way", w.id, w.tags, g)

        def area(self, a):
            if not a.tags:
                return
            cs = [c for c in cats_for(a.tags) if c not in LINE_CATS]
            if not cs:
                return
            try:
                g = wkb.loads(fab.create_multipolygon(a), hex=True)
            except Exception:
                return
            if len(g.geoms) == 1:
                g = g.geoms[0]
            add(cs, "way" if a.from_way() else "relation", a.orig_id(), a.tags, g)

    H().apply_file(str(path), locations=True, idx="flex_mem")
    out = {}
    for c, rows in feats.items():
        if rows:
            out[c] = gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326").set_index(["element", "id"])
        else:
            out[c] = gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs="EPSG:4326")
    return out


def refresh_local(names: list[str]):
    meta = json.loads((RAW / "meta.json").read_text())
    if meta["source"]["kind"] != "pbf":
        sys.exit("--only works with a cached .pbf source")
    src = next(s for s in PBF_SOURCES if s["name"] == meta["source"]["name"])
    path = PBF_DIR / src["url"].rsplit("/", 1)[1]
    boundary, _ = load_boundary()
    study_area = coverage(boundary)
    gdfs = parse_pbf(path)
    for name in names:
        gdf = gdfs[name]
        if not gdf.empty:
            gdf = gdf[gdf.intersects(study_area)]
        gdf = clean(postfilter(name, gdf))
        gdf.to_parquet(RAW / f"{name}.parquet")
        meta["categories"][name] = {"tags": dict(CATEGORIES[name]), "count": int(len(gdf))}
        print(f"  {name}: {len(gdf)}", flush=True)
    (RAW / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--only":
        refresh_local(sys.argv[2:])
        return
    boundary, gb_info = load_boundary()
    study_area = coverage(boundary)
    area_km2 = float(boundary.to_crs(32639).area.sum() / 1e6)
    notes = []

    endpoint = None if os.environ.get("MB_OSM_SOURCE") == "pbf" else probe_overpass()
    if endpoint:
        source = {"kind": "overpass", "name": "Overpass API", "url": endpoint, "data_timestamp": None}
        gdfs = fetch_overpass(endpoint, study_area)
    else:
        print("Overpass unavailable, falling back to .pbf", file=sys.stderr)
        src, path, last_mod = download_pbf()
        source = {"kind": "pbf", "name": src["name"], "url": src["url"], "data_timestamp": last_mod}
        print(f"reading {path.name} ...", flush=True)
        gdfs = parse_pbf(path)
        if src["poly"]:
            extent = read_poly(PBF_DIR / src["poly"].rsplit("/", 1)[1])
            cov = gpd.GeoSeries([study_area.intersection(extent)], crs=4326).to_crs(32639).area.iloc[0] / 1e6
            source["coverage_pct"] = round(100 * cov / area_km2, 1)
            notes.append(f"{src['name']} kəsiyi ({', '.join(f'{v:.2f}' for v in extent.bounds)}) "
                         f"sərhəd daxilindəki ərazinin yalnız {source['coverage_pct']}%-ni əhatə edir; "
                         "qalan hissədə OSM obyektləri yoxdur")

    meta = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": source, "boundary": gb_info, "osmnx": ox.__version__, "area_km2": area_km2,
            "areas": boundary["area"].tolist(), "notes": notes, "categories": {}}

    for name, tags in CATEGORIES.items():
        gdf = gdfs[name]
        if not gdf.empty:
            gdf = gdf[gdf.intersects(study_area)]
        gdf = clean(postfilter(name, gdf))
        gdf.to_parquet(RAW / f"{name}.parquet")
        meta["categories"][name] = {"tags": dict(tags), "count": int(len(gdf))}
        print(f"  {name}: {len(gdf)}", flush=True)

    (RAW / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

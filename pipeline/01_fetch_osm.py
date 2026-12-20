import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import osmnx as ox
import pandas as pd
import requests

from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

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
PBF_DIR = RAW / "pbf"
OVERPASS = OVERPASS_ENDPOINTS[0]
ox.settings.use_cache = True
ox.settings.cache_folder = str(ROOT / "data" / "cache")
ox.settings.requests_timeout = 600
ox.settings.overpass_settings = "[out:json][timeout:{timeout}]{maxsize}"
ox.settings.max_query_area_size = 50_000_000_000

AREA_RELATIONS = {
    "Bakı": '["boundary"="administrative"]["admin_level"="4"]["name:en"="Baku"]',
    "Abşeron rayonu": '["boundary"="administrative"]["admin_level"="4"]["name:en"~"^Absheron"]',
}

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
}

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
}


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


def overpass(query: str) -> dict:
    r = requests.post(OVERPASS, data={"data": query}, timeout=900)
    r.raise_for_status()
    return r.json()


def fetch_boundaries() -> gpd.GeoDataFrame:
    rows = []
    for label, filt in AREA_RELATIONS.items():
        q = f"[out:json][timeout:300];relation{filt};out geom;"
        data = overpass(q)
        rels = [e for e in data["elements"] if e["type"] == "relation"]
        if not rels:
            print(f"boundary not found: {label}", file=sys.stderr)
            continue
        rel = rels[0]
        geom = relation_to_polygon(rel)
        rows.append({"area": label, "osm_id": rel["id"], "name": rel["tags"].get("name"),
                     "name_en": rel["tags"].get("name:en"), "geometry": geom})
    return gpd.GeoDataFrame(rows, crs="EPSG:4326")


def relation_to_polygon(rel: dict):
    from shapely.geometry import LineString
    from shapely.ops import polygonize, linemerge
    outer, inner = [], []
    for m in rel.get("members", []):
        if m["type"] != "way" or "geometry" not in m:
            continue
        line = LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
        (inner if m.get("role") == "inner" else outer).append(line)
    outer_poly = unary_union(list(polygonize(linemerge(outer))))
    if inner:
        outer_poly = outer_poly.difference(unary_union(list(polygonize(linemerge(inner)))))
    return outer_poly


def fetch_districts(study_area) -> gpd.GeoDataFrame:
    minx, miny, maxx, maxy = study_area.bounds
    q = (f"[out:json][timeout:300];"
         f'relation["boundary"="administrative"]["admin_level"="7"]({miny},{minx},{maxy},{maxx});out geom;')
    data = overpass(q)
    rows = []
    for rel in data["elements"]:
        if rel["type"] != "relation":
            continue
        try:
            geom = relation_to_polygon(rel)
        except Exception:
            continue
        if geom.is_empty:
            continue
        rows.append({"osm_id": rel["id"], "name": rel["tags"].get("name"),
                     "name_en": rel["tags"].get("name:en"), "geometry": geom})
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    gdf = gdf[gdf.geometry.representative_point().within(study_area)]
    return gdf.reset_index(drop=True)


def clean(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    gdf = gdf.reset_index()
    for c in gdf.columns:
        if c == "geometry":
            continue
        if gdf[c].map(lambda v: isinstance(v, (list, dict))).any():
            gdf[c] = gdf[c].map(lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
    return gdf


def main_overpass(endpoint: str):
    global OVERPASS
    OVERPASS = endpoint
    ox.settings.overpass_url = endpoint.rsplit("/", 1)[0]
    boundaries = fetch_boundaries()
    if boundaries.empty:
        sys.exit("no boundary")
    boundaries.to_file(RAW / "boundary.gpkg", driver="GPKG")
    study_area = unary_union(boundaries.geometry)

    districts = fetch_districts(study_area)
    districts.to_file(RAW / "districts.gpkg", driver="GPKG")

    meta = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": OVERPASS, "source_kind": "overpass", "osmnx": ox.__version__,
            "area_km2": float(boundaries.to_crs(32639).area.sum() / 1e6),
            "areas": boundaries["area"].tolist(), "districts": len(districts), "categories": {}}

    for name, tags in CATEGORIES.items():
        print(f"fetching {name} ...", flush=True)
        try:
            gdf = ox.features_from_polygon(study_area, tags)
        except ox._errors.InsufficientResponseError:
            gdf = gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs="EPSG:4326")
        if name == "metro" and not gdf.empty:
            gdf = gdf[gdf.get("station", pd.Series(index=gdf.index)).eq("subway")
                      | gdf.get("subway", pd.Series(index=gdf.index)).eq("yes")]
        if name in {"road", "railway"} and not gdf.empty:
            gdf = gdf[gdf.geom_type.isin(["LineString", "MultiLineString"])]
        if name == "building" and not gdf.empty:
            gdf = gdf[gdf.geom_type.isin(["Polygon", "MultiPolygon"])]
        gdf = clean(gdf)
        gdf.to_parquet(RAW / f"{name}.parquet")
        meta["categories"][name] = {"tags": {k: v for k, v in tags.items()}, "count": int(len(gdf))}
        print(f"  {name}: {len(gdf)}", flush=True)

    (RAW / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))


def download_pbf() -> tuple[dict, Path, str | None]:
    PBF_DIR.mkdir(parents=True, exist_ok=True)
    for src in PBF_SOURCES:
        dest = PBF_DIR / src["url"].rsplit("/", 1)[1]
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
    from shapely.geometry import Polygon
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


LINE_CATS = {"road", "railway"}


def parse_pbf(path: Path):
    import osmium
    from osmium.geom import WKBFactory
    from shapely import wkb

    fab = WKBFactory()
    feats = {c: [] for c in CATEGORIES}
    admin_areas, admin_rels = [], {}

    def cats_for(tags, allowed):
        return [c for c in allowed if tag_match(tags, CATEGORIES[c])]

    def rec(element, osm_id, tags, geom):
        d = {t.k: t.v for t in tags}
        d["element"], d["id"], d["geometry"] = element, osm_id, geom
        return d

    class H(osmium.SimpleHandler):
        def node(self, n):
            if not n.tags:
                return
            cs = cats_for(n.tags, CATEGORIES)
            if cs:
                g = wkb.loads(fab.create_point(n), hex=True)
                for c in cs:
                    feats[c].append(rec("node", n.id, n.tags, g))

        def way(self, w):
            if not w.tags:
                return
            closed = w.is_closed()
            cs = [c for c in cats_for(w.tags, CATEGORIES) if c in LINE_CATS or not closed]
            if not cs:
                return
            try:
                g = wkb.loads(fab.create_linestring(w), hex=True)
            except Exception:
                return
            for c in cs:
                feats[c].append(rec("way", w.id, w.tags, g))

        def relation(self, r):
            t = r.tags
            if t.get("boundary") == "administrative" and t.get("admin_level") in ("4", "7", "8"):
                admin_rels[r.id] = {"name": t.get("name"), "name_en": t.get("name:en"),
                                    "admin_level": t.get("admin_level")}

        def area(self, a):
            t = a.tags
            if not t:
                return
            cs = [c for c in cats_for(t, CATEGORIES) if c not in LINE_CATS]
            is_admin = t.get("boundary") == "administrative" and t.get("admin_level") in ("4", "7", "8")
            if not cs and not is_admin:
                return
            try:
                g = wkb.loads(fab.create_multipolygon(a), hex=True)
            except Exception:
                return
            if len(g.geoms) == 1:
                g = g.geoms[0]
            element = "way" if a.from_way() else "relation"
            for c in cs:
                feats[c].append(rec(element, a.orig_id(), t, g))
            if is_admin and element == "relation":
                admin_areas.append({"osm_id": a.orig_id(), "name": t.get("name"), "name_en": t.get("name:en"),
                                    "admin_level": t.get("admin_level"), "geometry": g})

    H().apply_file(str(path), locations=True, idx="flex_mem")
    gdfs = {}
    for c, rows in feats.items():
        if rows:
            gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs="EPSG:4326").set_index(["element", "id"])
        else:
            gdf = gpd.GeoDataFrame(columns=["geometry"], geometry="geometry", crs="EPSG:4326")
        gdfs[c] = gdf
    admin = gpd.GeoDataFrame(admin_areas, geometry="geometry", crs="EPSG:4326") if admin_areas else \
        gpd.GeoDataFrame(columns=["osm_id", "name", "name_en", "admin_level", "geometry"], geometry="geometry", crs="EPSG:4326")
    return gdfs, admin, admin_rels


def main_pbf():
    src, path, last_mod = download_pbf()
    print(f"reading {path.name} ...", flush=True)
    gdfs, admin, admin_rels = parse_pbf(path)

    a4 = admin[admin["admin_level"] == "4"] if not admin.empty else admin
    rows = []
    for label, pat in [("Bakı", "^Baku$"), ("Abşeron rayonu", "^Absheron")]:
        m = a4[a4["name_en"].fillna("").str.contains(pat)] if not a4.empty else a4
        if not m.empty:
            r = m.iloc[0]
            rows.append({"area": label, "osm_id": int(r.osm_id), "name": r["name"], "name_en": r.name_en,
                         "geometry": r.geometry})
    notes = []
    if rows:
        boundaries = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    else:
        poly = read_poly(PBF_DIR / src["poly"].rsplit("/", 1)[1])
        boundaries = gpd.GeoDataFrame([{"area": f"{src['name']} (kəsik çoxbucaqlısı)", "osm_id": None,
                                        "name": None, "name_en": None, "geometry": poly}], crs="EPSG:4326")
        notes.append("admin_level=4 sərhədləri .pbf-də yoxdur; ərazi kimi kəsiyin .poly çoxbucaqlısı götürülüb "
                     f"(bounds {tuple(round(v, 2) for v in poly.bounds)}), dəniz sahəsi də daxildir")
    boundaries.to_file(RAW / "boundary.gpkg", driver="GPKG")
    study_area = unary_union(boundaries.geometry)

    d = admin[admin["admin_level"].isin(["7", "8"]) & admin["name"].fillna("").str.endswith("rayonu")] \
        if not admin.empty else admin
    d = d[d.geometry.representative_point().within(study_area)].reset_index(drop=True)
    districts = d[["osm_id", "name", "name_en", "geometry"]]
    districts.to_file(RAW / "districts.gpkg", driver="GPKG")
    assembled = set(districts["osm_id"].astype(int))
    missing = sorted(v["name"] for k, v in admin_rels.items()
                     if k not in assembled and (v["name"] or "").endswith("rayonu"))
    if missing:
        notes.append("sərhədi kəsikdə yarımçıq olduğu üçün poliqonu yığılmayan rayonlar: " + ", ".join(missing))

    meta = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": f"{src['name']} — {src['url']}", "source_kind": "pbf", "data_timestamp": last_mod,
            "osmnx": ox.__version__, "area_km2": float(boundaries.to_crs(32639).area.sum() / 1e6),
            "areas": boundaries["area"].tolist(), "districts": len(districts),
            "districts_missing": missing, "notes": notes, "categories": {}}

    sa = gpd.GeoSeries([study_area], crs="EPSG:4326")
    for name, tags in CATEGORIES.items():
        gdf = gdfs[name]
        if not gdf.empty:
            gdf = gdf[gdf.intersects(sa.iloc[0])]
        if name == "metro" and not gdf.empty:
            gdf = gdf[gdf.get("station", pd.Series(index=gdf.index)).eq("subway")
                      | gdf.get("subway", pd.Series(index=gdf.index)).eq("yes")]
        if name == "building" and not gdf.empty:
            gdf = gdf[gdf.geom_type.isin(["Polygon", "MultiPolygon"])]
        gdf = clean(gdf)
        gdf.to_parquet(RAW / f"{name}.parquet")
        meta["categories"][name] = {"tags": dict(tags), "count": int(len(gdf))}
        print(f"  {name}: {len(gdf)}", flush=True)

    (RAW / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))


def main():
    endpoint = probe_overpass()
    if endpoint:
        main_overpass(endpoint)
    else:
        print("Overpass unavailable, falling back to .pbf", file=sys.stderr)
        main_pbf()


if __name__ == "__main__":
    main()

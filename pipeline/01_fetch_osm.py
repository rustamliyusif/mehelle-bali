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

OVERPASS = "https://overpass-api.de/api/interpreter"
ox.settings.overpass_url = OVERPASS.rsplit("/", 1)[0]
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


def main():
    boundaries = fetch_boundaries()
    if boundaries.empty:
        sys.exit("no boundary")
    boundaries.to_file(RAW / "boundary.gpkg", driver="GPKG")
    study_area = unary_union(boundaries.geometry)

    districts = fetch_districts(study_area)
    districts.to_file(RAW / "districts.gpkg", driver="GPKG")

    meta = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "source": OVERPASS, "osmnx": ox.__version__,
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


if __name__ == "__main__":
    main()

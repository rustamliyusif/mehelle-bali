import json
import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import shapely
from shapely.ops import polygonize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import CFG, RES, UTM, polygons  # noqa: E402

fetch = import_module("01_fetch_osm")
DEST = ROOT / "pipeline" / "sumqayit.geojson"
SC = CFG["coverage"]["sumqayit"]
RELATIONS = {3764579: "Sumqayıt", 3764533: "Abşeron rayonu"}
QUERY = ("[out:json][timeout:50];(rel(3764579);rel(3764533);way[\"natural\"=\"coastline\"](40.5,49.4,40.9,49.8);"
         "nwr[\"place\"~\"^(city|town|village|suburb|quarter|neighbourhood|hamlet)$\"](40.5,49.4,40.78,49.85););out geom;")


def line(points) -> shapely.LineString:
    return shapely.LineString([(p["lon"], p["lat"]) for p in points])


def read(path: Path):
    d = json.loads(path.read_text())
    rel, coast, places = {}, [], []
    for e in d["elements"]:
        t = e.get("tags", {})
        if e["type"] == "relation" and e["id"] in RELATIONS:
            ways = [line(m["geometry"]) for m in e["members"] if m["type"] == "way" and m.get("geometry")]
            rel[RELATIONS[e["id"]]] = shapely.union_all(list(polygonize(shapely.union_all(ways))))
        elif t.get("natural") == "coastline":
            coast.append(line(e["geometry"]))
        elif t.get("place") and (t.get("name:az") or t.get("name")):
            name = (t.get("name:az") or t["name"]).strip()
            if e["type"] == "node":
                places.append((name, shapely.Point(e["lon"], e["lat"])))
            elif e["type"] == "way" and len(e["geometry"]) > 3 and e["geometry"][0] == e["geometry"][-1]:
                places.append((name, shapely.Polygon(line(e["geometry"]))))
    return rel, shapely.union_all(coast), places, d["osm3s"]["timestamp_osm_base"]


def land_of(city, coast):
    parts = list(polygonize(shapely.union_all([city.boundary, coast.intersection(city.buffer(1e-4))])))
    west = min(parts, key=lambda p: p.representative_point().x)
    return west


def other_settlements(area, places) -> shapely.Geometry:
    cells = h3.h3shape_to_cells_experimental(h3.geo_to_h3shape(area.__geo_interface__), RES, contain="overlap")
    ll = np.array([h3.cell_to_latlng(c) for c in cells])
    pts = gpd.GeoSeries(gpd.points_from_xy(ll[:, 1], ll[:, 0]), crs=4326).to_crs(UTM).to_numpy()
    geoms = gpd.GeoSeries([g for _, g in places], crs=4326).to_crs(UTM).to_numpy()
    near = shapely.STRtree(geoms).query_nearest(pts, all_matches=False)[1]
    keep = np.array([places[i][0] in SC["not_in_city"] for i in near])
    return shapely.union_all(polygons(np.array(cells)[keep]))


def main():
    rel, coast, places, stamp = read(Path(sys.argv[1]))
    old = fetch.load_boundary(False)[0].union_all()
    gb = gpd.read_file(fetch.GB_DIR / "geoBoundaries-AZE-ADM2.geojson").set_index("shapeName").to_crs(4326).geometry[SC["geoboundaries_name"]]
    city = land_of(rel["Sumqayıt"], coast)
    added = shapely.union_all([city, gb]).difference(old)
    label = city.union(gb.difference(rel["Abşeron rayonu"])).difference(other_settlements(city, places))
    km2 = lambda g: round(float(gpd.GeoSeries([g], crs=4326).to_crs(UTM).area.iloc[0] / 1e6), 2)
    stats = {"geoboundaries_km2": km2(gb), "osm_land_km2": km2(city), "osm_with_sea_km2": km2(rel["Sumqayıt"]), "both_km2": km2(gb & city), "osm_in_old_km2": km2(city & old),
             "geoboundaries_in_osm_absheron_km2": km2(gb & rel["Abşeron rayonu"]), "added_km2": km2(added), "label_km2": km2(label), "overlap_old_km2": km2(added & old)}
    rows = [{"type": "Feature", "properties": {"part": k, "osm_date": stamp[:10], **(stats if k == "added" else {})}, "geometry": shapely.geometry.mapping(shapely.set_precision(g, 1e-7))}
            for k, g in (("added", added), ("label", label))]
    DEST.write_text(json.dumps({"type": "FeatureCollection", "license": "OpenStreetMap contributors, ODbL 1.0; geoBoundaries gbOpen AZE ADM2, CC BY-SA 3.0", "features": rows}, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()

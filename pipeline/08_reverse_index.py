import json
import math
import re
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import osmium
import pandas as pd
import yaml
from osmium.geom import WKBFactory
from shapely import wkb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
UTM = 32639
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
RC = CFG["reverse"]
PLACE_TYPES = set(CFG["final"]["place_types"])
STREET_HW = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
             "service", "pedestrian", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
             "footway"}


def label_of(tags) -> str | None:
    v = tags.get("name:az") or tags.get("name")
    return v.strip() if v and v.strip() else None


def tag_match(tags, spec: dict) -> str | None:
    for k, values in spec.items():
        v = tags.get(k)
        if v and ("*" in values or v in values):
            return f"{k}={v}"
    return None


def collect(pbf: Path):
    fab = WKBFactory()
    rows, streets = [], []

    def add(kind, subtype, label, geom):
        rows.append({"kind": kind, "subtype": subtype, "label": label, "geometry": geom})

    def address(tags, pt):
        st, hn = tags.get("addr:street"), tags.get("addr:housenumber")
        if st and hn:
            add("address", "addr", f"{st.strip()} {hn.strip()}", pt)

    def classify(tags, geom, pt):
        address(tags, pt)
        label = label_of(tags)
        if not label:
            return
        if tags.get("place") in PLACE_TYPES:
            add("place", tags.get("place"), label, pt)
            return
        poi = tag_match(tags, RC["poi_tags"])
        if poi:
            add("poi", poi, label, geom)
            return
        cx = tag_match(tags, RC["complex_tags"])
        if cx and geom.geom_type != "Point":
            add("complex", cx, label, geom)
            return
        if tags.get("building") and geom.geom_type != "Point":
            add("building", f"building={tags.get('building')}", label, geom)

    class H(osmium.SimpleHandler):
        def node(self, n):
            if not n.tags:
                return
            pt = wkb.loads(fab.create_point(n), hex=True)
            classify(n.tags, pt, pt)

        def way(self, w):
            t = w.tags
            if t.get("highway") in STREET_HW:
                label = label_of(t)
                if not label:
                    return
                try:
                    g = wkb.loads(fab.create_linestring(w), hex=True)
                except Exception:
                    return
                streets.append({"label": label, "subtype": t.get("highway"), "geometry": g})

        def area(self, a):
            if not a.tags:
                return
            try:
                g = wkb.loads(fab.create_multipolygon(a), hex=True)
            except Exception:
                return
            classify(a.tags, g, g.representative_point())

    H().apply_file(str(pbf), locations=True, idx="flex_mem")
    return rows, streets


def area_rows(rows: list[dict]) -> gpd.GeoDataFrame:
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326).to_crs(UTM)
    poly = gdf.geom_type.isin(["Polygon", "MultiPolygon"])
    radius = np.where(poly, np.sqrt(gdf.geometry.area / math.pi), 0.0)
    gdf["radius_m"] = np.minimum(radius, RC["max_area_radius_m"]).round(1)
    gdf["geometry"] = gdf.geometry.representative_point()
    return gdf.to_crs(4326)


def street_points(streets: list[dict]) -> gpd.GeoDataFrame:
    gdf = gpd.GeoDataFrame(streets, geometry="geometry", crs=4326).to_crs(UTM)
    step = float(RC["street_step_m"])
    out = []
    for label, sub, line in zip(gdf["label"], gdf["subtype"], gdf.geometry):
        n = max(1, int(line.length // step))
        for d in np.linspace(0, line.length, n + 1):
            out.append({"kind": "street", "subtype": sub, "label": label, "radius_m": 0.0, "geometry": line.interpolate(d)})
    pts = gpd.GeoDataFrame(out, geometry="geometry", crs=UTM)
    pts["key"] = pts["label"] + "|" + (pts.geometry.x / 5).round().astype(int).astype(str) + "|" + (pts.geometry.y / 5).round().astype(int).astype(str)
    pts = pts.drop_duplicates("key").drop(columns="key")
    return pts.to_crs(4326)


def metro_rows() -> gpd.GeoDataFrame:
    m = gpd.read_parquet(RAW / "metro.parquet").to_crs(UTM)
    out, seen = [], set()
    for _, r in m.iterrows():
        name = r.get("name:az") if isinstance(r.get("name:az"), str) else r.get("name")
        if not isinstance(name, str) or re.fullmatch(r"Y\d+", name) or re.search(r"depo|çıxış", name, re.I):
            continue
        if name in seen:
            continue
        seen.add(name)
        out.append({"kind": "metro", "subtype": "subway", "label": name, "radius_m": float(RC["metro_radius_m"]),
                    "geometry": r.geometry.representative_point()})
    return gpd.GeoDataFrame(out, geometry="geometry", crs=UTM).to_crs(4326)


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    pbf = RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1]
    rows, streets = collect(pbf)
    parts = [area_rows(rows), street_points(streets), metro_rows()]
    gdf = pd.concat(parts, ignore_index=True)
    gdf = gpd.GeoDataFrame(gdf, geometry="geometry", crs=4326)
    gdf["lat"] = gdf.geometry.y.round(6)
    gdf["lon"] = gdf.geometry.x.round(6)
    gdf["h3_id"] = [h3.latlng_to_cell(la, lo, 9) for la, lo in zip(gdf["lat"], gdf["lon"])]
    grid = pd.read_parquet(OUT / "06_final.parquet", columns=["h3_id"])
    near = set(grid["h3_id"])
    for c in list(near):
        near.update(h3.grid_disk(c, 1))
    gdf = gdf[gdf["h3_id"].isin(near) | gdf["kind"].eq("place")]
    gdf = gdf.drop_duplicates(subset=["kind", "label", "lat", "lon"])
    cols = ["kind", "subtype", "label", "lat", "lon", "radius_m", "h3_id"]
    out = pd.DataFrame(gdf[cols]).reset_index(drop=True)
    out.to_parquet(OUT / "reverse_index.parquet", index=False)
    print(out["kind"].value_counts().to_string())
    print(len(out), f"{(OUT / 'reverse_index.parquet').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()

import json
import math
import re
import sys
from importlib import import_module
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
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import RES, city_label  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
UTM = 32639
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
RC = CFG["reverse"]
HOOD = re.compile(RC["hood_names"], re.I)
CITY = import_module("01_fetch_osm").with_sumqayit()
PLACE_TYPES = set(CFG["final"]["place_types"])
CITY_AREA = import_module("01_fetch_osm").sumqayit().geometry["label"] if CITY else None
STREET_HW = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
             "service", "pedestrian", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
             "footway"}


def label_of(tags) -> str | None:
    v = tags.get("name:az") or tags.get("name")
    return v.strip() if v and v.strip() else None


def region_tag(tags) -> str | None:
    for k in ("is_in:district", "addr:district", "addr:city", "is_in"):
        v = (tags.get(k) or "").casefold()
        if not v:
            continue
        if "abşeron" in v or "absheron" in v:
            return "Abşeron rayonu"
        if re.fullmatch(r"(bak[ıiu])(,.*)?", v.strip()):
            return "Bakı"
        if CITY and re.fullmatch(r"(sumqay[ıi]t|sumgait|сумгаит)(,.*)?", v.strip()):
            return "Sumqayıt"
    return None


def tag_match(tags, spec: dict) -> str | None:
    for k, values in spec.items():
        v = tags.get(k)
        if v and ("*" in values or v in values):
            return f"{k}={v}"
    return None


def collect(pbf: Path):
    fab = WKBFactory()
    rows, streets = [], []

    def add(kind, subtype, label, geom, rtag=None):
        rows.append({"kind": kind, "subtype": subtype, "label": label, "geometry": geom, "region_tag": rtag})

    def address(tags, pt):
        st, hn = tags.get("addr:street"), tags.get("addr:housenumber")
        if st and hn:
            add("address", "addr", f"{st.strip()} {hn.strip()}", pt)

    def classify(tags, geom, pt):
        address(tags, pt)
        label = label_of(tags)
        if not label:
            return
        if CITY and tags.get("place") and CITY_AREA.contains(pt):
            label = city_label(label)
        if CITY and tags.get("place") == "city_block" and CITY_AREA.contains(pt):
            add("place", "neighbourhood", label, geom, region_tag(tags))
            return
        if tags.get("place") in PLACE_TYPES:
            add("place", tags.get("place"), label, geom, region_tag(tags))
            return
        poi = tag_match(tags, RC["poi_tags"])
        if poi:
            add("poi", poi, label, geom)
            return
        cx = tag_match(tags, RC["complex_tags"])
        if cx and geom.geom_type != "Point":
            add("complex", cx, re.split(r"\s*\\\s*", label)[0] if HOOD.search(label) else label, geom)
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


def regions() -> gpd.GeoDataFrame:
    b = import_module("01_fetch_osm").region_polygons(gpd.read_file(RAW / "boundary.gpkg").to_crs(4326))
    return b[["area", "geometry"]].rename(columns={"area": "region"}).reset_index(drop=True)


def export_regions(reg: gpd.GeoDataFrame):
    feats = []
    for name, geom in zip(reg["region"], reg.geometry):
        gj = geom.__geo_interface__
        polys = [gj["coordinates"]] if gj["type"] == "Polygon" else list(gj["coordinates"])
        feats.append({"type": "Feature", "properties": {"region": name},
                      "geometry": {"type": "MultiPolygon",
                                   "coordinates": [[[[round(x, 6), round(y, 6)] for x, y in ring] for ring in poly] for poly in polys]}})
    (OUT / "regions.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")))


def place_regions(gdf: gpd.GeoDataFrame, reg: gpd.GeoDataFrame) -> tuple[pd.Series, pd.Series]:
    pl = gdf[gdf["kind"].eq("place")].to_crs(UTM)
    ru = reg.to_crs(UTM)
    out = pd.Series(None, index=gdf.index, dtype=object)
    src = pd.Series(None, index=gdf.index, dtype=object)
    poly = pl.geom_type.isin(["Polygon", "MultiPolygon"])
    for i, g in pl[poly].geometry.items():
        shares = ru.geometry.intersection(g).area
        if shares.max() > 0:
            out[i] = ru["region"].iloc[int(shares.values.argmax())]
    pts = pl[~poly]
    j = gpd.sjoin(pts[["geometry"]], ru, predicate="within")
    out.loc[j.index] = j.groupby(level=0)["region"].first()
    areas = pl[poly]
    merge = float(RC["settlement_merge_m"])
    for i, r in pts.iterrows():
        same = areas[areas["label"].eq(r["label"]) & out.loc[areas.index].notna()]
        if same.empty:
            continue
        d = same.geometry.distance(r.geometry)
        if d.min() <= merge:
            out[i] = out[d.idxmin()]
    src.loc[out.notna()] = "geoboundaries"
    tagged = pl["region_tag"].notna()
    out.loc[pl.index[tagged]] = pl.loc[tagged, "region_tag"]
    src.loc[pl.index[tagged]] = "osm"
    for i, r in pts.iterrows():
        if pd.notna(r["region_tag"]):
            continue
        same = areas[areas["label"].eq(r["label"]) & areas["region_tag"].notna()]
        if not same.empty and same.geometry.distance(r.geometry).min() <= merge:
            j = same.geometry.distance(r.geometry).idxmin()
            out[i], src[i] = out[j], "osm"
    return out, src


def area_rows(rows: list[dict]) -> gpd.GeoDataFrame:
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)
    gdf["region"], gdf["region_src"] = place_regions(gdf, regions())
    gdf = gdf.to_crs(UTM)
    poly = gdf.geom_type.isin(["Polygon", "MultiPolygon"])
    radius = np.where(poly, np.sqrt(gdf.geometry.area / math.pi), 0.0)
    gdf["extent_m"] = np.where(gdf["kind"].eq("place"), radius.round(0), np.nan)
    gdf["radius_m"] = np.minimum(radius, RC["max_area_radius_m"]).round(1)
    gdf["geometry"] = gdf.geometry.representative_point()
    return gdf.to_crs(4326)


def contours(rows: list[dict]) -> list[dict]:
    g = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)
    reg = regions()
    g["region"], _ = place_regions(g, reg)
    named = g["kind"].eq("place") & g["subtype"].ne("city") & ~g["label"].isin(CFG["places"]["exclude"])
    g = g[g.geom_type.isin(["Polygon", "MultiPolygon"]) & (named | g["kind"].eq("complex") & g["label"].str.contains(HOOD))].to_crs(UTM)
    g = g[g.intersects(reg.to_crs(UTM).union_all())].copy()
    g["m2"] = g.geometry.area
    g["geometry"] = g.geometry.simplify(RC["contour_simplify_m"])
    out = []
    for r in g.sort_values(["m2", "label"]).to_crs(4326).itertuples():
        polys = getattr(r.geometry, "geoms", [r.geometry])
        rings = [[[round(x, 6), round(y, 6)] for x, y in ring.coords] for p in polys for ring in (p.exterior, *p.interiors)]
        out.append({"label": r.label, "place": r.kind == "place", "region": r.region if isinstance(r.region, str) else None, "rings": rings})
    return out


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
    export_regions(regions())
    hoods = contours(rows)
    (OUT / "hoods.json").write_text(json.dumps(hoods, ensure_ascii=False, separators=(",", ":")))
    print(f"məhəllə konturu {len(hoods)}, hoods.json {(OUT / 'hoods.json').stat().st_size / 1e3:.0f} KB")
    parts = [area_rows(rows), street_points(streets), metro_rows()]
    gdf = pd.concat(parts, ignore_index=True)
    gdf = gpd.GeoDataFrame(gdf, geometry="geometry", crs=4326)
    gdf["lat"] = gdf.geometry.y.round(6)
    gdf["lon"] = gdf.geometry.x.round(6)
    gdf["h3_id"] = [h3.latlng_to_cell(la, lo, RES) for la, lo in zip(gdf["lat"], gdf["lon"])]
    grid = pd.read_parquet(OUT / "06_final.parquet", columns=["h3_id"])
    near = set(grid["h3_id"])
    for c in list(near):
        near.update(h3.grid_disk(c, 3 if RES >= 10 else 1))
    gdf = gdf[gdf["h3_id"].isin(near) | gdf["kind"].eq("place")]
    gdf = gdf.drop_duplicates(subset=["kind", "label", "lat", "lon"])
    cols = ["kind", "subtype", "label", "lat", "lon", "radius_m", "h3_id", "region", "region_src", "extent_m"]
    out = pd.DataFrame(gdf[cols]).reset_index(drop=True)
    out.to_parquet(OUT / "reverse_index.parquet", index=False)
    print(out["kind"].value_counts().to_string())
    print(len(out), f"{(OUT / 'reverse_index.parquet').stat().st_size / 1e6:.1f} MB")
    print(out[out["kind"].eq("place")].groupby(["region", "region_src"], dropna=False).size().to_string())
    print(f"regions.geojson {(OUT / 'regions.geojson').stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()

import json
import re
import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import h3
import osmium
import pandas as pd
from osmium.geom import WKBFactory
from shapely import wkb
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
from api.text import normalize  # noqa: E402
from gridlib import RES, city_label  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
UTM = 32639
STREET_CLUSTER_M = 300
NAME_KEYS = ["name:az", "name", "name:en", "name:ru", "alt_name", "old_name"]
STREET_HW = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street",
             "service", "pedestrian", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link"}
PLACE_TYPES = {"city", "town", "village", "suburb", "quarter", "neighbourhood", "hamlet", "locality", "isolated_dwelling"}
CITY = "Sumqayıt"
CITY_ALTS = ["Sumqayıt", "Sumgait", "Sumgayit", "Сумгаит", "Sumqayıt şəhəri"]
CITY_BLOCK = "city_block"
POI_KEYS = ["amenity", "shop", "leisure", "tourism", "healthcare", "office", "historic"]


def names(tags) -> tuple[str | None, list[str]]:
    vals = []
    for k in NAME_KEYS:
        v = tags.get(k)
        if v:
            vals += [x.strip() for x in v.split(";") if x.strip()]
    label = tags.get("name:az") or tags.get("name") or (vals[0] if vals else None)
    seen, out = set(), []
    for v in vals:
        if v not in seen:
            seen.add(v)
            out.append(v)
    return label, out


def poi_kind(tags) -> str | None:
    if tags.get("railway") in ("station", "subway_entrance") or tags.get("public_transport") == "station":
        return "transport"
    for k in POI_KEYS:
        if tags.get(k):
            return f"{k}={tags.get(k)}"
    return None


def collect(pbf: Path):
    fab = WKBFactory()
    streets, addrs, places, pois = [], [], [], []

    def addr_row(tags, geom):
        st, hn = tags.get("addr:street"), tags.get("addr:housenumber")
        if st and hn:
            addrs.append({"label": f"{st} {hn}", "alts": [f"{st} {hn}"], "kind": "address", "subtype": "addr", "geometry": geom})

    class H(osmium.SimpleHandler):
        def node(self, n):
            if not n.tags:
                return
            t = n.tags
            g = wkb.loads(fab.create_point(n), hex=True)
            addr_row(t, g)
            label, alts = names(t)
            if not label:
                return
            if t.get("place") in PLACE_TYPES:
                places.append({"label": label, "alts": alts, "kind": "place", "subtype": t.get("place"), "geometry": g})
            k = poi_kind(t)
            if k:
                pois.append({"label": label, "alts": alts, "kind": "poi", "subtype": k, "geometry": g})

        def way(self, w):
            t = w.tags
            if t.get("highway") in STREET_HW and t.get("name"):
                try:
                    g = wkb.loads(fab.create_linestring(w), hex=True)
                except Exception:
                    return
                label, alts = names(t)
                streets.append({"label": label, "alts": alts, "kind": "street", "subtype": t.get("highway"), "geometry": g})

        def area(self, a):
            t = a.tags
            if not t:
                return
            try:
                g = wkb.loads(fab.create_multipolygon(a), hex=True)
            except Exception:
                return
            c = g.representative_point()
            addr_row(t, c)
            label, alts = names(t)
            if not label:
                return
            if t.get("place") in PLACE_TYPES:
                places.append({"label": label, "alts": alts, "kind": "place", "subtype": t.get("place"), "geometry": c})
            elif CITY_BLOCK in PLACE_TYPES and t.get("landuse") == "residential":
                places.append({"label": label, "alts": alts, "kind": "place", "subtype": CITY_BLOCK, "geometry": c})
            k = poi_kind(t)
            if k:
                pois.append({"label": label, "alts": alts, "kind": "poi", "subtype": k, "geometry": c})

    H().apply_file(str(pbf), locations=True, idx="flex_mem")
    return streets, addrs, places, pois


def cluster_streets(rows: list[dict]) -> list[dict]:
    if not rows:
        return []
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326).to_crs(UTM)
    gdf["key"] = gdf["label"].map(normalize)
    out = []
    for _, grp in gdf.groupby("key"):
        blobs = unary_union(grp.geometry.buffer(STREET_CLUSTER_M / 2))
        parts = list(getattr(blobs, "geoms", [blobs]))
        for part in parts:
            seg = grp[grp.intersects(part)]
            lines = unary_union(seg.geometry)
            pt = lines.interpolate(lines.project(lines.centroid))
            alts = sorted({a for x in seg["alts"] for a in x})
            sub = seg["subtype"].value_counts().index[0]
            out.append({"label": seg["label"].iloc[0], "alts": alts, "kind": "street", "subtype": sub,
                        "length_m": round(float(lines.length)), "geometry": gpd.GeoSeries([pt], crs=UTM).to_crs(4326).iloc[0]})
    return out


def raion_rows() -> list[dict]:
    path = OUT / "raions_osm.gpkg"
    if not path.exists():
        return []
    r = gpd.read_file(path).to_crs(UTM)
    out = []
    for name, grp in r.groupby("name"):
        pt = gpd.GeoSeries([unary_union(grp.geometry).representative_point()], crs=UTM).to_crs(4326).iloc[0]
        short = name.replace(" rayonu", "")
        out.append({"label": name, "alts": [name, short], "kind": "place", "subtype": "rayon", "geometry": pt})
    return out


def metro_rows() -> list[dict]:
    m = gpd.read_parquet(RAW / "metro.parquet")
    m = m.to_crs(UTM)
    m["pt"] = m.geometry.representative_point()
    out, seen = [], set()
    for _, r in m.iterrows():
        name = r.get("name")
        if not isinstance(name, str) or re.fullmatch(r"Y\d+", name) or re.search(r"depo|çıxış", name, re.I):
            continue
        key = normalize(name)
        if key in seen:
            continue
        seen.add(key)
        extra = [r.get(k) for k in ("name:az", "name:en") if isinstance(r.get(k), str) and not r.get(k).lower().startswith("metro")]
        alts = list(dict.fromkeys([name, *extra, f"{name} metrosu", f"{name} m/st", f"{name} metro"]))
        pt = gpd.GeoSeries([r["pt"]], crs=UTM).to_crs(4326).iloc[0]
        out.append({"label": name, "alts": alts, "kind": "metro", "subtype": "subway", "geometry": pt})
    return out


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    if import_module("01_fetch_osm").with_sumqayit():
        PLACE_TYPES.add(CITY_BLOCK)
    pbf = RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1]
    streets, addrs, places, pois = collect(pbf)
    rows = cluster_streets(streets) + addrs + places + pois + raion_rows() + metro_rows()
    gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)
    gdf["lat"] = gdf.geometry.y.round(6)
    gdf["lon"] = gdf.geometry.x.round(6)
    gdf["h3_id"] = [h3.latlng_to_cell(la, lo, RES) for la, lo in zip(gdf["lat"], gdf["lon"])]
    grid = pd.read_parquet(OUT / "06_final.parquet", columns=["h3_id", "region", "raion", "place", "neighbourhood"])
    gdf = gdf.merge(grid.rename(columns={"place": "near_place"}), on="h3_id", how="left")
    gdf["in_coverage"] = gdf["region"].notna()
    gdf = gdf[gdf["in_coverage"] & (gdf["subtype"].ne(CITY_BLOCK) | gdf["region"].eq(CITY))]
    main_city = gdf["label"].eq(CITY) & gdf["kind"].eq("place") & gdf["region"].eq(CITY)
    own = gdf["kind"].eq("place") & gdf["region"].eq(CITY)
    named = [city_label(x) if o else x for x, o in zip(gdf["label"], own)]
    gdf["alts"] = [sorted({*a, n}) if n != x else a for a, n, x in zip(gdf["alts"], named, gdf["label"])]
    gdf["label"] = named
    gdf["alts"] = [sorted({*a, *CITY_ALTS}) if m else a for a, m in zip(gdf["alts"], main_city)]
    long = gdf.drop(columns="geometry").explode("alts").rename(columns={"alts": "alt"})
    long = long[long["alt"].notna()]
    long["norm"] = long["alt"].map(normalize)
    long = long[long["norm"].str.len() > 0]
    long = long.drop_duplicates(subset=["norm", "kind", "lat", "lon"])
    cols = ["label", "alt", "norm", "kind", "subtype", "lat", "lon", "h3_id", "region", "raion", "near_place", "neighbourhood", "length_m"]
    long = long.reindex(columns=cols).reset_index(drop=True)
    long.to_parquet(OUT / "search_index.parquet", index=False)
    print(long["kind"].value_counts().to_string())
    print(len(long))


if __name__ == "__main__":
    main()

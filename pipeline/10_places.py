import json
import re
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import osmium
import pandas as pd
from osmium.geom import WKBFactory
from shapely import wkb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
from api.store import LEVELS, Store  # noqa: E402
from api.text import normalize  # noqa: E402
import slugs as registry  # noqa: E402
from importlib import import_module  # noqa: E402
from gridlib import CFG, UTM, city_label  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
fetch = import_module("01_fetch_osm")
PC = CFG["places"]
ABSHERON = "Abşeron rayonu"
CITY = "Sumqayıt"


def collect(pbf: Path) -> gpd.GeoDataFrame:
    fab = WKBFactory()
    more = set(PC["city_types"]) if fetch.with_sumqayit() else set()
    types = set(PC["types"]) | more
    rows = []

    def block(tags) -> bool:
        return bool(more) and tags.get("landuse") == "residential" and re.search(PC["city_landuse"], tags.get("name") or "") is not None

    def add(tags, geom, osm):
        name = tags.get("name:az") or tags.get("name")
        kind = tags.get("place") if tags.get("place") in types else PC["city_types"][0]
        if name and name.strip():
            rows.append({"label": name.strip(), "type": kind, "osm": osm, "geometry": geom})

    class H(osmium.SimpleHandler):
        def node(self, n):
            if n.tags.get("place") in types:
                add(n.tags, wkb.loads(fab.create_point(n), hex=True), f"n{n.id}")

        def area(self, a):
            if a.tags.get("place") not in types and not block(a.tags):
                return
            try:
                add(a.tags, wkb.loads(fab.create_multipolygon(a), hex=True), f"{'w' if a.from_way() else 'r'}{a.orig_id()}")
            except Exception:
                return

    H().apply_file(str(pbf), locations=True, idx="flex_mem")
    g = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)
    if more:
        own = g.representative_point().within(fetch.sumqayit().geometry["label"])
        g["label"] = [city_label(x) if o else x for x, o in zip(g["label"], own)]
        g = g[~g["type"].isin(more) | own].reset_index(drop=True)
    return g


def display(label: str) -> str:
    for w in PC["lower_words"]:
        label = re.sub(rf"(?<=\s){w}\b", w.lower(), label)
    head, *tail = re.split(r"\s*\\\s*", label)
    if not tail:
        return head
    inner = tail[-1].split(" ")[-1] in {w.lower() for w in PC["lower_words"]}
    return f"{head}, {tail[-1]}" if inner else f"{head} ({tail[-1]})"


def key_of(label: str) -> str:
    k = normalize(label)
    for s in PC["generic_suffixes"]:
        if k.endswith(f" {s}"):
            return k[: -len(s) - 1]
    return k


def merge(raw: gpd.GeoDataFrame, clip) -> gpd.GeoDataFrame:
    g = raw[~raw["label"].isin(PC["exclude"])].to_crs(UTM)
    g["geometry"] = g.geometry.make_valid()
    g = g[g.intersects(clip)].copy()
    g["key"] = g["label"].map(key_of)
    g["m2"] = g.geometry.area
    out = []
    for key, grp in g.sort_values(["m2", "label"], ascending=[False, True]).groupby("key", sort=True):
        blob = grp.geometry.buffer(PC["merge_m"] / 2).union_all()
        for part in getattr(blob, "geoms", [blob]):
            same = grp[grp.intersects(part)]
            polys = same[same["m2"] > 0]
            use = polys if len(polys) else same
            out.append({"key": key, "label": display(use["label"].iloc[0]), "type": use["type"].iloc[0],
                        "drawn": bool(len(polys)), "osm": sorted(use["osm"]), "geometry": use.geometry.union_all()})
    return gpd.GeoDataFrame(out, geometry="geometry", crs=UTM)


def assign(cells: gpd.GeoDataFrame, places: gpd.GeoDataFrame) -> np.ndarray:
    code = np.full(len(cells), -1)
    drawn = places[places["drawn"]]
    j = gpd.sjoin(cells[["geometry"]], drawn[["geometry"]], predicate="within")
    j["m2"] = drawn.geometry.area.reindex(j["index_right"]).to_numpy()
    j = j.sort_values(["m2", "index_right"])
    j = j[~j.index.duplicated()]
    code[j.index] = j["index_right"]
    points = places[~places["drawn"]]
    rest = cells[code < 0]
    if len(points) and len(rest):
        n = gpd.sjoin_nearest(rest[["geometry"]], points[["geometry"]], max_distance=PC["point_radius_m"])
        n = n.sort_values("index_right")
        n = n[~n.index.duplicated()]
        code[n.index] = n["index_right"]
    return code


def settle(cells: gpd.GeoDataFrame, places: gpd.GeoDataFrame) -> tuple[np.ndarray, gpd.GeoDataFrame]:
    while True:
        code = assign(cells, places)
        n = np.bincount(code[code >= 0], minlength=len(places))
        small = n < PC["min_cells"]
        if not small.any():
            return code, places.assign(cells=n)
        places = places[~small].reset_index(drop=True)


def area_of(loc: dict) -> str:
    return CITY if loc["region"] == CITY else loc["raion"] or ABSHERON


def twins(units: pd.DataFrame) -> pd.Series:
    names = units["label"].map(normalize)
    city = units["raion"].eq(CITY)
    return city & names.isin(names[~city]) | ~city & names.isin(names[city])


def build(raw: gpd.GeoDataFrame, store: Store) -> tuple[pd.DataFrame, pd.DataFrame, list]:
    rows = np.flatnonzero(store.residential)
    lat, lon = store.lat[rows], store.lon[rows]
    cells = gpd.GeoDataFrame(geometry=gpd.points_from_xy(lon, lat), crs=4326).to_crs(UTM)
    raion = np.array([area_of(store.locate(float(a), float(o), store.raion_of(i), store.region_of(i))) for a, o, i in zip(lat, lon, rows)])
    clip = cells.geometry.union_all().convex_hull.buffer(PC["point_radius_m"])
    code, places = settle(cells, merge(raw, clip))
    main = [pd.Series(raion[code == i]).mode()[0] for i in range(len(places))]
    units = pd.concat([
        pd.DataFrame({"label": sorted(set(raion)), "kind": "raion", "type": "raion", "drawn": True}).assign(raion=lambda d: d["label"], osm=lambda d: [[f"raion:{x}"] for x in d["label"]]),
        pd.DataFrame({"label": places["label"], "kind": "place", "type": places["type"], "drawn": places["drawn"], "raion": main, "osm": places["osm"]}),
    ], ignore_index=True)
    same = (units["label"].duplicated(keep=False) | twins(units)) & units["kind"].eq("place")
    units["base"] = units["label"].map(normalize).str.replace(" ", "-")
    units.loc[same, "label"] = [f"{a} ({b})" for a, b in zip(units.loc[same, "label"], units.loc[same, "raion"])]
    low = store.level[rows] == list(LEVELS).index("low")
    n_raion = int(units["kind"].eq("raion").sum())
    raion_code = units["label"].iloc[:n_raion].tolist()
    r = np.array([raion_code.index(x) for x in raion])
    p = np.where(code >= 0, code + n_raion, -1)
    member = [r == i if i < n_raion else p == i for i in range(len(units))]
    units["key"] = [key_of(a.split(" (")[0]) for a in units["label"]]
    units["cells"] = [int(m.sum()) for m in member]
    units["low_share"] = [round(float(low[m].mean()), 3) for m in member]
    units["page"] = units["kind"].eq("raion") | (units["low_share"] <= PC["max_low_share"])
    ids = [f"{int(store.ids[i]):x}" for i in rows]
    return units, pd.DataFrame({"h3_id": ids, "raion": r.astype("int16"), "place": p.astype("int16")}), [None] * n_raion + places.geometry.tolist()


def keep_slugs(units: pd.DataFrame, shapes: list, reg: dict) -> tuple[pd.DataFrame, dict, list[str]]:
    rows = [{"slug": b, "raion": normalize(u.raion).split(" ")[0], "label": u.label, "kind": u.kind, "osm": list(u.osm), "page": bool(u.page), "low_share": u.low_share, "geometry": g}
            for b, u, g in zip(units["base"], units.itertuples(), shapes)]
    slugs, reg, problems = registry.resolve(rows, reg, PC["redirects"])
    return units.drop(columns="base").assign(slug=slugs), reg, problems


def write(raw: gpd.GeoDataFrame) -> None:
    units, cells, shapes = build(raw, Store())
    units, reg, problems = keep_slugs(units, shapes, registry.load())
    if problems:
        raise SystemExit("Köhnə məhəllə ünvanları itir, sayt yenilənmir. Təsdiqlənmiş uyğunluq config.yaml-da places.redirects-ə yazılır:\n" + "\n".join(f"- {p}" for p in problems))
    registry.save(reg)
    units.to_parquet(OUT / "places.parquet", index=False)
    cells.to_parquet(OUT / "place_cells.parquet", index=False)
    p = units[units["kind"].eq("place")]
    named = cells["place"] >= 0
    drawn = cells["place"].isin(p.index[p["drawn"]])
    print(f"rayon {len(units) - len(p)}, məhəllə {len(p)} (OSM sərhədi {int(p['drawn'].sum())}, təxmini {int((~p['drawn']).sum())}), səhifə {int(units['page'].sum())}")
    print(f"yaşayış hexagonları: {len(cells)}, OSM sərhədində {drawn.mean():.1%}, ən yaxın nöqtə ilə {(named & ~drawn).mean():.1%}, yalnız rayon {(~named).mean():.1%}")


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    write(collect(RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1]))


if __name__ == "__main__":
    main()

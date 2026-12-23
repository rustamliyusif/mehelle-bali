import json
import os
import re
import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import osmium
import pandas as pd
import shapely
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
import changes  # noqa: E402
from api.text import normalize  # noqa: E402
from gridlib import UTM, cells_at, load_grid, polygons  # noqa: E402

RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
FILE = OUT / "nonres.parquet"
MANUAL = ROOT / "pipeline" / "nonres_manual.csv"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())["nonresidential"]
GROUPS = ("yaşayış", "qeyri-müəyyən", "qeyri-yaşayış")
HOME, UNSURE, NON = GROUPS
KEYS = ("landuse", "amenity", "aeroway", "military", "leisure", "tourism", "shop", "public_transport", "railway", "man_made", "power", "natural", "building", "industrial", "healthcare", "office", "place")
BUILDING_SITE = "tikinti və boş sahə"
NAMED = re.compile(CFG["living_names"])
KINDS = [
    ("aeroport", {"aeroway": {"aerodrome", "apron", "runway", "taxiway", "terminal", "hangar"}, "building": {"hangar"}}),
    ("nəqliyyat (vağzal, stansiya, depo)", {"public_transport": {"station"}, "amenity": {"bus_station", "ferry_terminal"}, "railway": {"station", "yard", "platform"}, "landuse": {"railway", "port", "depot"}, "industrial": {"depot", "port"}, "building": {"train_station", "transportation"}}),
    ("hərbi", {"military": None, "landuse": {"military"}, "building": {"military", "bunker"}}),
    ("qəbiristanlıq", {"landuse": {"cemetery"}, "amenity": {"grave_yard"}}),
    ("xəstəxana", {"amenity": {"hospital", "clinic"}, "healthcare": {"hospital", "clinic"}, "building": {"hospital", "clinic"}}),
    ("məktəb, bağça, universitet", {"amenity": {"school", "kindergarten", "university", "college"}, "landuse": {"education"}, "building": {"school", "kindergarten", "university", "college"}}),
    ("dövlət, həbsxana, ibadət", {"amenity": {"prison", "police", "fire_station", "place_of_worship", "courthouse", "townhall"}, "landuse": {"religious"}, "office": {"government"}, "building": {"mosque", "church", "temple", "synagogue", "government", "fire_station", "public", "civic", "administrative"}}),
    ("sənaye", {"landuse": {"industrial", "quarry", "landfill", "oil_field", "salt_pond"}, "industrial": None, "man_made": {"works", "wastewater_plant", "water_works", "storage_tank"}, "power": {"plant", "substation", "generator"},
                "building": {"industrial", "manufacture", "warehouse", "storage_tank", "gasometer"}}),
    ("ticarət", {"landuse": {"commercial", "retail"}, "amenity": {"marketplace", "events_venue"}, "shop": None, "building": {"commercial", "retail", "supermarket", "office", "hotel", "kiosk"}, "tourism": {"hotel", "motel"}}),
    ("idman və əyləncə", {"leisure": {"stadium", "sports_centre", "golf_course", "water_park", "horse_riding", "track", "pitch", "resort", "swimming_pool"}, "tourism": {"theme_park", "zoo", "attraction", "museum", "camp_site", "resort"}, "building": {"stadium", "sports_hall"}}),
    ("park, meşə, su", {"leisure": {"park", "garden", "nature_reserve"}, "landuse": {"forest", "recreation_ground", "reservoir", "basin"}, "natural": {"water", "wood", "wetland", "beach", "scrub"}}),
    ("kənd təsərrüfatı", {"landuse": {"farmland", "farmyard", "greenhouse_horticulture", "orchard", "vineyard", "plant_nursery", "meadow"}, "building": {"greenhouse", "cowshed", "barn", "farm_auxiliary", "stable"}}),
    ("dayanacaq və qaraj", {"amenity": {"parking", "fuel", "car_wash"}, "landuse": {"garages"}, "building": {"garage", "garages", "carport", "parking"}}),
    ("tikinti və boş sahə", {"landuse": {"construction", "brownfield", "greenfield"}}),
]
HOMES = {"house", "apartments", "residential", "detached", "dormitory", "terrace", "semidetached_house", "bungalow", "hut"}
NEUTRAL = {"roof", "service", "shed", "shelter", "ruins", "toilets", "transformer_tower", "construction", "bath", "greenhouse"}


def kind_of(t: dict) -> str | None:
    for name, rule in KINDS:
        for k, v in rule.items():
            if t.get(k) and (v is None or t[k] in v) and t[k] != "no":
                return name
    return None


def areas(files: list[Path]) -> gpd.GeoDataFrame:
    return pd.concat([read_areas(f) for f in files], ignore_index=True).drop_duplicates("osm", keep="last").reset_index(drop=True)


def read_areas(pbf: Path) -> gpd.GeoDataFrame:
    rows, geom, wkb = [], [], osmium.geom.WKBFactory()
    for o in osmium.FileProcessor(str(pbf)).with_areas().with_filter(osmium.filter.KeyFilter(*KEYS)):
        if not o.is_area():
            continue
        t = dict(o.tags)
        try:
            g = wkb.create_multipolygon(o)
        except RuntimeError:
            continue
        rows.append({"osm": f"{'way' if o.from_way() else 'relation'}/{o.orig_id()}", "name": t.get("name"), "kind": kind_of(t), "home": t.get("building") in HOMES or t.get("landuse") == "residential" and "building" in t,
                     "building": t.get("building"), "landuse": t.get("landuse"), "levels": pd.to_numeric(t.get("building:levels"), errors="coerce")})
        geom.append(g)
    g = gpd.GeoDataFrame(rows, geometry=shapely.make_valid(shapely.from_wkb(geom)), crs=4326)
    return g.to_crs(UTM)


def cover(cells: np.ndarray, polys: np.ndarray, code: np.ndarray, n_codes: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    pi, ci = shapely.STRtree(cells).query(polys, predicate="intersects")
    part = shapely.intersection(polys[pi], cells[ci])
    area = shapely.area(cells)
    by = np.zeros((len(cells), n_codes))
    total = np.zeros(len(cells))
    zone = np.full(len(cells), None, dtype=object)
    order = np.argsort(ci, kind="stable")
    ci, pi, part = ci[order], pi[order], part[order]
    cuts = np.flatnonzero(np.diff(ci)) + 1
    for idx in np.split(np.arange(len(ci)), cuts):
        if not len(idx):
            continue
        c = ci[idx[0]]
        u = shapely.union_all(part[idx])
        zone[c], total[c] = u, shapely.area(u) / area[c]
        for k in np.unique(code[pi[idx]]):
            by[c, k] = shapely.area(shapely.union_all(part[idx[code[pi[idx]] == k]])) / area[c]
    return total.clip(0, 1), by.clip(0, 1), zone


def living_names(cells: np.ndarray, a: gpd.GeoDataFrame) -> list[str | None]:
    named = a[a["name"].notna()]
    named = named[[bool(NAMED.search(normalize(x))) for x in named["name"]]]
    polys = named.geometry.to_numpy()
    pi, ci = shapely.STRtree(cells).query(polys, predicate="intersects")
    share = shapely.area(shapely.intersection(polys[pi], cells[ci])) / shapely.area(cells[ci])
    best = pd.DataFrame({"c": ci, "name": named["name"].to_numpy()[pi], "share": share})
    best = best[best["share"] >= CFG["name_share"]].sort_values("share").groupby("c")["name"].last()
    return best.reindex(range(len(cells))).astype(object).where(lambda x: x.notna(), None).tolist()


def evidence(ids: np.ndarray, a: gpd.GeoDataFrame) -> pd.DataFrame:
    cells = gpd.GeoSeries(polygons(ids), crs=4326).to_crs(UTM).to_numpy()
    names = [k for k, _ in KINDS]
    lots = a[a["kind"].notna() & a["building"].isna()]
    total, by, zone = cover(cells, lots.geometry.to_numpy(), lots["kind"].map(names.index).to_numpy(), len(names))
    typed = a[a["building"].notna() & a["kind"].notna() & ~a["home"]]
    b_total, b_by, _ = cover(cells, typed.geometry.to_numpy(), typed["kind"].map(names.index).to_numpy(), len(names))
    homes = a[a["home"]]
    homes_share, _, _ = cover(cells, homes.geometry.to_numpy(), np.zeros(len(homes), int), 1)
    lu = a[a["landuse"].eq("residential")]
    lu_share, _, lu_zone = cover(cells, lu.geometry.to_numpy(), np.zeros(len(lu), int), 1)
    both = np.array([0.0 if z is None or q is None else shapely.area(shapely.intersection(z, q)) for z, q in zip(zone, lu_zone)]) / shapely.area(cells)

    b = a[a["building"].notna()]
    pts = shapely.point_on_surface(b.geometry.to_numpy())
    ov = gpd.read_parquet(RAW / "overture" / "buildings_extra.parquet")
    frame = pd.concat([
        pd.DataFrame({"m2": b.geometry.area.to_numpy(), "type": np.where(b["home"], "home", np.where(b["kind"].notna(), "nonres", np.where(b["building"].isin(NEUTRAL), "neutral", "plain"))), "tall": (b["levels"] >= 4).to_numpy(), "g": pts}),
        pd.DataFrame({"m2": ov["area_m2"].to_numpy(), "type": np.where(ov["subtype"].eq("residential"), "home", np.where(ov["subtype"].notna() & ~ov["subtype"].isin(["outbuilding", "service"]), "nonres", "plain")), "tall": False,
                      "g": ov.to_crs(UTM).geometry.to_numpy()})], ignore_index=True)
    ll = gpd.GeoSeries(frame["g"], crs=UTM).to_crs(4326)
    pos = {c: i for i, c in enumerate(ids)}
    frame["cell"] = [pos.get(c, -1) for c in cells_at(ll.y, ll.x)]
    frame = frame[frame["cell"] >= 0]
    zones = np.array([shapely.Polygon() if zone[i] is None else zone[i] for i in range(len(ids))], dtype=object)
    frame["inside"] = shapely.dwithin(zones[frame["cell"].to_numpy()], frame["g"].to_numpy(), CFG["edge_m"])
    frame["house"] = frame["type"].eq("plain") & frame["m2"].between(*CFG["house_m2"])
    n = lambda m: np.bincount(frame.loc[m, "cell"], minlength=len(ids))
    return pd.DataFrame({
        "h3_id": ids, "nonres": total, "nonres_bld": b_total, **{f"k{j}": np.maximum(by[:, j], b_by[:, j] * 0.999) for j in range(len(names))},
        "homes_share": homes_share, "n_home": n(frame["type"].eq("home")), "n_typed": n(frame["type"].eq("nonres")),
        "n_plain": n(frame["type"].eq("plain")), "n_out": n(frame["type"].eq("plain") & ~frame["inside"] & (frame["m2"] >= CFG["house_m2"][0])), "n_in": n(frame["house"] & frame["inside"]), "n_cottage": n(frame["type"].eq("plain") & frame["m2"].between(*CFG["cottage_m2"])), "n_any": n(frame["type"].eq("plain") & (frame["m2"] >= CFG["cottage_m2"][0])),
        "n_tall": n(frame["type"].eq("plain") & frame["tall"] & ~frame["inside"]), "n_all": n(frame["type"].ne("")), "lu": lu_share, "lu_net": (lu_share - both).clip(0, 1), "living_name": living_names(cells, a)})


def is_living(name) -> bool:
    return isinstance(name, str) and bool(NAMED.search(normalize(name)))


def classify(e: pd.DataFrame) -> pd.DataFrame:
    names = [k for k, _ in KINDS]
    k = e[[f"k{j}" for j in range(len(names))]].to_numpy()
    e = e.assign(kind=np.where(k.max(axis=1) > 0, np.array(names)[k.argmax(axis=1)], None))
    home = (e["n_home"] > 0) | (e["homes_share"] > 0)
    outside = e["n_out"]
    inside = e["n_in"] >= e["kind"].map(CFG["inside_max"]).fillna(CFG["inside_max_other"])
    major = e["nonres"] >= CFG["major"]
    risky = e["kind"].isin(CFG["risky_kinds"])
    cottage = np.where(e["kind"].isin(CFG["villa_kinds"]), e["n_any"], e["n_cottage"]) > 0
    homes_near = e["lu_net"] >= np.where(risky, CFG["lu_rest_risky"], CFG["lu_rest"])
    some = e["nonres"].between(CFG["some"], CFG["major"], inclusive="left")
    empty, only_typed = e["n_all"].eq(0), e["n_all"].gt(0) & e["n_plain"].eq(0)
    rules = [
        (home, "yaşayış", "yaşayış növlü bina var"),
        (e["n_tall"] > 0, "yaşayış", "obyektdən kənarda 4+ mərtəbəli bina var"),
        (major & outside.ge(3), "yaşayış", "qarışıq: obyekt sahənin çoxudur, kənarında 3+ bina var"),
        (major & (outside.gt(0) | inside), "qeyri-müəyyən", "sahənin çoxu obyektdir, amma növü yazılmayan bina var"),
        (major & e["kind"].eq(BUILDING_SITE), "qeyri-müəyyən", "tikinti sahəsi: yeni yaşayış binası ola bilər"),
        (major & e["living_name"].notna(), "qeyri-müəyyən", "obyektin adı yaşayış yeri adına oxşayır (bağ, qəsəbə, kənd, massiv, yaşayış)"),
        (major & risky & e["place"].map(is_living), "qeyri-müəyyən", "yerin adı yaşayış yeri adıdır, obyekt isə park, istirahət yeri və ya tarladır"),
        (major & risky & cottage, "qeyri-müəyyən", "park, istirahət yeri və ya tarlada ev və ya villa ola biləcək bina var"),
        (major & homes_near, "qeyri-müəyyən", "hexagonun qalan hissəsi landuse=residential sahəsidir"),
        (major, "qeyri-yaşayış", "sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur"),
        (some & outside.eq(0), "qeyri-müəyyən", "sahənin 25–50%-i obyektdir, kənarında bina yoxdur"),
        (only_typed, "qeyri-müəyyən", "bütün binalar qeyri-yaşayış növlüdür"),
        (empty & (e["lu_net"] < CFG["major"]), "qeyri-müəyyən", "bina yoxdur, landuse=residential sahənin yarısından azdır"),
        (empty, "yaşayış", "bina yoxdur, amma landuse=residential sahənin çoxudur"),
        (e["lu_net"] >= CFG["major"], "yaşayış", "landuse=residential və növü yazılmayan binalar"),
        (outside.ge(1), "yaşayış", "növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur"),
    ]
    e["group"], e["why"] = np.select([m for m, *_ in rules], [g for _, g, _ in rules], "qeyri-müəyyən"), np.select([m for m, *_ in rules], [w for *_, w in rules], "yalnız çox kiçik tikililər")
    return e


def manual() -> pd.DataFrame:
    m = pd.read_csv(MANUAL, dtype=str, keep_default_na=False)
    if list(m.columns) != ["h3_id", "group", "reason", "date"]:
        raise SystemExit(f"{MANUAL.name}: sütunlar h3_id, group, reason, date olmalıdır")
    bad = m[~m["group"].isin(GROUPS) | ~m["h3_id"].map(h3.is_valid_cell) | m["h3_id"].duplicated(keep=False) | m["reason"].str.strip().eq("") | ~m["date"].str.fullmatch(r"\d{4}-\d{2}-\d{2}")]
    if len(bad):
        raise SystemExit(f"{MANUAL.name}: səhv sətirlər: {bad['h3_id'].tolist()}")
    return m


def apply_manual(e: pd.DataFrame, m: pd.DataFrame) -> pd.DataFrame:
    hit = m.set_index("h3_id")
    own = e["h3_id"].isin(hit.index)
    e = e.assign(auto_group=e["group"], manual=own)
    e.loc[own, "group"] = e.loc[own, "h3_id"].map(hit["group"])
    e.loc[own, "why"] = "əl ilə: " + e.loc[own, "h3_id"].map(hit["reason"])
    missing = sorted(set(hit.index) - set(e["h3_id"]))
    if missing:
        print(f"nonres_manual.csv: yaşayış maskasında olmayan hexagonlar təsirsizdir: {missing}")
    return e


def sources() -> list[Path]:
    meta = json.loads((RAW / "meta.json").read_text())
    main = Path(os.environ.get("PBF_PATH") or RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1])
    return [main, *(Path(x) for x in os.environ.get("OSM_EXTRA", "").split(":") if x)]


def nearest_places(grid: gpd.GeoDataFrame) -> np.ndarray:
    pl = import_module("06_final").place_points(json.loads((RAW / "meta.json").read_text()))
    xy = lambda d: gpd.points_from_xy(d["lon"], d["lat"], crs=4326).to_crs(UTM)
    at = shapely.STRtree(np.asarray(xy(pl))).query_nearest(np.asarray(xy(grid)), all_matches=False)[1]
    return pl["place"].to_numpy()[at]


def run() -> tuple[pd.DataFrame, gpd.GeoDataFrame]:
    s = pd.read_parquet(OUT / "04_scores.parquet", columns=["h3_id", "is_residential"])
    grid = load_grid()
    grid = grid[grid["h3_id"].isin(s.loc[s["is_residential"], "h3_id"])].reset_index(drop=True)
    a = areas(sources())
    e = evidence(grid["h3_id"].to_numpy(), a)
    e["place"] = nearest_places(grid)
    e = apply_manual(classify(e), manual())
    e["kind"] = e["kind"].astype(object).where(e["kind"].notna(), None)
    return e, a


def main() -> None:
    if not changes.on("nonres_hide"):
        FILE.unlink(missing_ok=True)
        print("nonres_hide sönülüdür")
        return
    e, _ = run()
    e.drop(columns=[c for c in e if re.fullmatch(r"k\d+", c)]).to_parquet(FILE, index=False, compression="zstd")
    print(e.groupby(["group", "why"]).size().sort_values(ascending=False).to_string())
    print(f"qruplar: {e['group'].value_counts().to_dict()}, əl ilə {int(e['manual'].sum())}")


if __name__ == "__main__":
    main()

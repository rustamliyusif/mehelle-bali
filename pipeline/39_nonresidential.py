import json
import os
import sys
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
from api.store import Store  # noqa: E402
from gridlib import UTM, cells_at, polygons  # noqa: E402

RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
KEYS = ("landuse", "amenity", "aeroway", "military", "leisure", "tourism", "shop", "public_transport", "railway", "man_made", "power", "natural", "building", "industrial", "healthcare", "office")
INSIDE = {"kənd təsərrüfatı": 1, "sənaye": 3, "hərbi": 3, "ticarət": 3, "park, meşə, su": 3, "idman və əyləncə": 3}
INSIDE_OTHER = 6
BUILDING_SITE = "tikinti və boş sahə"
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
MAJOR, SOME = 0.5, 0.25
HOUSE_M2 = (35, 400)
EDGE_M = 15
GHSL_RES = 0.1
PLACES = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())["places"]
SITE = "https://mehelle-bali.vercel.app"
GROUPS = ("yaşayış", "qeyri-müəyyən", "qeyri-yaşayış")
SEED = 20261223


INTRO = """## İndiki filtr necə işləyir

`04_scores.py`, `residential_mask`. Hexagon iki haldan birində yaşayış sayılır:

1. İçində ən azı bir bina var və özü ilə 6 qonşusunda sıxlıq 45 bina/km²-dən çoxdur. **Binanın növünə baxılmır**: köşk, qaraj və anbar da sayılır.
2. İçində ən azı 0,55 ha `landuse=residential` var.

Yalnız bir halda çıxarılır: sahənin yarısı və daha çoxu `landuse` = industrial, commercial, farmland, cemetery, military, quarry və ya railway olanda və yaşayış növlü bina olmayanda. `amenity`, `public_transport`, `aeroway`, `leisure`, `tourism`, `shop` və `landuse=retail` nəzərə alınmır.

**Bakı Beynəlxalq Avtovağzalı** (hexagon `8a2ce5800b1ffff`): içində 4 bina var (3-ü qeyri-yaşayış növlü, 1-i növsüz), qonşularla birlikdə sıxlıq həddi keçir. Vağzalın sahəsi OSM-də `amenity=parking` + `public_transport=station` kimi çəkilib, `landuse` yoxdur. Ona görə qeyri-yaşayış payı 0 çıxır və bal verilir. Yeni bölgüdə bu hexagon **qeyri-müəyyən** olur: sahənin 53%-i vağzaldır, amma kənarında növü yazılmayan bir bina var. Vağzalın içindəki iki qonşu hexagon (`8a2ce5800b17fff`, `8a2ce5800baffff`) **qeyri-yaşayış** olur.

## Bölgü qaydası

- Obyekt payı: OSM-dəki sənaye, ticarət, nəqliyyat, aeroport, hərbi, təhsil, xəstəxana, park, su, qəbiristanlıq, tarla və s. sahələrin hexagondakı ümumi payı. Bir-birinin üstünə düşən sahələr bir dəfə sayılır.
- Yaşayış sübutu: OSM və Overture-də yaşayış növlü bina; obyektdən kənarda 4+ mərtəbəli bina; obyektdən kənarda növü yazılmayan, 35 m²-dən böyük bina.
- **Qeyri-yaşayış**: obyekt payı ən azı 50% və yaşayış sübutu yoxdur.
- **Yaşayış**: sübut var, o cümlədən obyekt sahənin çoxu olsa da kənarında 3 və daha çox bina olan qarışıq yerlər.
- **Qeyri-müəyyən**: qalan şübhəli hallar.

## Gözlə yoxlama

Hər qrupdan aşağıdakı 30 təsadüfi hexagona peyk şəklində baxıldı. Qeyri-yaşayış: heç birində yaşayış məhəlləsi görünmür. Yaşayış: 30-un hamısında ev var. Qeyri-müəyyən: təxminən üçdə birində ev var, qalanı boş sahə, istixana, anbar və yoldur. Baxış Esri peyk şəkli ilədir və şəxsi qiymətdir.
"""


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
    tree = shapely.STRtree(polys)
    ci, pi = tree.query(cells, predicate="intersects")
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
    frame["inside"] = shapely.dwithin(zones[frame["cell"].to_numpy()], frame["g"].to_numpy(), EDGE_M)
    frame["house"] = frame["type"].eq("plain") & frame["m2"].between(*HOUSE_M2)
    n = lambda m: np.bincount(frame.loc[m, "cell"], minlength=len(ids))
    return pd.DataFrame({
        "h3_id": ids, "nonres": total, "nonres_bld": b_total, **{f"k{j}": np.maximum(by[:, j], b_by[:, j] * 0.999) for j in range(len(names))},
        "homes_share": homes_share, "n_home": n(frame["type"].eq("home")), "n_typed": n(frame["type"].eq("nonres")),
        "n_plain": n(frame["type"].eq("plain")), "n_out": n(frame["type"].eq("plain") & ~frame["inside"] & (frame["m2"] >= HOUSE_M2[0])), "n_in": n(frame["house"] & frame["inside"]),
        "n_tall": n(frame["type"].eq("plain") & frame["tall"] & ~frame["inside"]), "n_all": n(frame["type"].ne("")), "lu": lu_share, "lu_net": (lu_share - both).clip(0, 1)})


def classify(e: pd.DataFrame) -> pd.DataFrame:
    names = [k for k, _ in KINDS]
    k = e[[f"k{j}" for j in range(len(names))]].to_numpy()
    e = e.assign(kind=np.where(k.max(axis=1) > 0, np.array(names)[k.argmax(axis=1)], None))
    home = (e["n_home"] > 0) | (e["homes_share"] > 0)
    outside = e["n_out"]
    inside = e["n_in"] >= e["kind"].map(INSIDE).fillna(INSIDE_OTHER)
    major = e["nonres"] >= MAJOR
    some = e["nonres"].between(SOME, MAJOR, inclusive="left")
    empty, only_typed = e["n_all"].eq(0), e["n_all"].gt(0) & e["n_plain"].eq(0)
    rules = [
        (home, "yaşayış", "yaşayış növlü bina var"),
        (e["n_tall"] > 0, "yaşayış", "obyektdən kənarda 4+ mərtəbəli bina var"),
        (major & outside.ge(3), "yaşayış", "qarışıq: obyekt sahənin çoxudur, kənarında 3+ bina var"),
        (major & (outside.gt(0) | inside), "qeyri-müəyyən", "sahənin çoxu obyektdir, amma növü yazılmayan bina var"),
        (major & e["kind"].eq(BUILDING_SITE), "qeyri-müəyyən", "tikinti sahəsi: yeni yaşayış binası ola bilər"),
        (major & (e["ghsl_res"] >= GHSL_RES), "qeyri-müəyyən", "sahənin çoxu obyektdir, amma GHSL yaşayış tikilisi görür"),
        (major, "qeyri-yaşayış", "sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur"),
        (some & outside.eq(0), "qeyri-müəyyən", "sahənin 25–50%-i obyektdir, kənarında bina yoxdur"),
        (only_typed, "qeyri-müəyyən", "bütün binalar qeyri-yaşayış növlüdür"),
        (empty & (e["lu_net"] < MAJOR), "qeyri-müəyyən", "bina yoxdur, landuse=residential sahənin yarısından azdır"),
        (empty, "yaşayış", "bina yoxdur, amma landuse=residential sahənin çoxudur"),
        (e["lu_net"] >= MAJOR, "yaşayış", "landuse=residential və növü yazılmayan binalar"),
        (outside.ge(1), "yaşayış", "növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur"),
    ]
    e["group"], e["why"] = np.select([m for m, *_ in rules], [g for _, g, _ in rules], "qeyri-müəyyən"), np.select([m for m, *_ in rules], [w for *_, w in rules], "yalnız çox kiçik tikililər")
    return e


def ghsl(ids: np.ndarray, folder: Path) -> pd.DataFrame:
    import rasterio
    from rasterio.features import rasterize
    from rasterio.merge import merge

    blank = pd.DataFrame({"ghsl_all": np.nan, "ghsl_res": np.nan}, index=range(len(ids)))
    layers = {}
    for key, tag in (("all", "BUILT_S_E2018"), ("nres", "BUILT_S_NRES_E2018")):
        files = sorted(folder.glob(f"GHS_{tag}*.tif"))
        if not files:
            return blank
        cells = gpd.GeoSeries(polygons(ids), crs=4326)
        with rasterio.open(files[0]) as f:
            crs = f.crs
        cells = cells.to_crs(crs)
        b = cells.total_bounds
        data, transform = merge([str(x) for x in files], bounds=(b[0] - 100, b[1] - 100, b[2] + 100, b[3] + 100))
        v = np.where(data[0] > 100, 0, data[0]).astype("float32") / 100
        lab = rasterize(((g, i + 1) for i, g in enumerate(cells)), out_shape=v.shape, transform=transform, fill=0, dtype="int32")
        n = np.bincount(lab.ravel(), minlength=len(ids) + 1)
        layers[key] = (np.bincount(lab.ravel(), weights=v.ravel(), minlength=len(ids) + 1) / np.maximum(n, 1))[1:]
    return pd.DataFrame({"ghsl_all": layers["all"].round(3), "ghsl_res": (layers["all"] - layers["nres"]).clip(0).round(3)})


def live_pages(e: pd.DataFrame) -> tuple[list[dict], pd.Series]:
    file = json.loads((ROOT / "web" / "server-data" / "mehelle-cells.json").read_text())
    items = {i["slug"]: i for i in json.loads((ROOT / "web" / "server-data" / "mehelle.json").read_text())["items"]}

    def at(cell: str) -> int:
        runs, k, seen = file["cells"][h3.cell_to_parent(cell, 6)], h3.cell_to_child_pos(cell, 6), 0
        for code, n in zip(runs[::2], runs[1::2]):
            seen += n
            if k < seen:
                return -1 if code == "." else int(code)
        return -1

    return [items[u["slug"]] for u in file["units"]], e["h3_id"].map(at)


def page_effect(e: pd.DataFrame, drop: list[str], units: list[dict], own: pd.Series) -> tuple[list[str], list[tuple]]:
    keep = ~e["group"].isin(drop)
    lost, moved = [], []
    for i, u in enumerate(units):
        if u["kind"] == "raion":
            continue
        was, now = e[own.eq(i)], e[own.eq(i) & keep]
        assert len(was) == u["cells"], u["slug"]
        if len(now) < PLACES["min_cells"]:
            lost.append(f"{u['label']} ({len(was)} → {len(now)} hexagon)")
        elif (now["reliability"] == "low").mean() > PLACES["max_low_share"]:
            lost.append(f"{u['label']} (etibarlılığı aşağı olan pay {(now['reliability'] == 'low').mean():.0%})")
        else:
            moved.append((u["label"], len(was), len(now), was["final_score"].mean(), now["final_score"].mean()))
    return lost, sorted(moved, key=lambda m: -abs(m[4] - m[3]))


def patches(e: pd.DataFrame, a: gpd.GeoDataFrame) -> list[dict]:
    d = e[e["group"] == "qeyri-yaşayış"].set_index("h3_id")
    left, out = set(d.index), []
    lots = a[a["kind"].notna() & a["name"].notna()]
    tree = shapely.STRtree(lots.geometry.to_numpy())
    while left:
        stack, comp = [left.pop()], []
        while stack:
            c = stack.pop()
            comp.append(c)
            near = left & set(h3.grid_disk(c, 1))
            left -= near
            stack += near
        out.append(comp)
    rows = []
    for comp in sorted(out, key=lambda c: (-len(c), min(c)))[:30]:
        g = shapely.union_all(gpd.GeoSeries(polygons(np.array(comp)), crs=4326).to_crs(UTM).to_numpy())
        hit = tree.query(g, predicate="intersects")
        size = pd.Series(shapely.area(shapely.intersection(lots.geometry.to_numpy()[hit], g)), index=lots["name"].to_numpy()[hit]).groupby(level=0).sum().sort_values(ascending=False)
        m = d.loc[comp]
        mid = m.iloc[((m["lat"] - m["lat"].mean()) ** 2 + (m["lon"] - m["lon"].mean()) ** 2).to_numpy().argmin()]
        rows.append({"n": len(comp), "kind": ", ".join(m["kind"].value_counts().index[:2]), "names": "; ".join(size[size > 5000].index[:3]) or "adsız", "place": m["place"].mode().get(0, "?"), "lat": mid["lat"], "lon": mid["lon"], "score": m["final_score"].median()})
    return rows


def link(r) -> str:
    return f"[peyk]({SITE}/?lat={r['lat']:.5f}&lon={r['lon']:.5f}&z=17&base=sat)"


def report(e: pd.DataFrame, a: gpd.GeoDataFrame, meta: str) -> str:
    n = e["group"].value_counts()
    has = e["ghsl_all"].notna().any()
    L = ["# 24 — Qeyri-yaşayış hexagonları (araşdırma)", "", f"Canlı bal, filtr və data dəyişməyib. Mənbə: {meta}. Skript: `pipeline/39_nonresidential.py`.", "", INTRO,
         "## Qruplar", "", "| Qrup | Hexagon | Pay | Median bal | Etibarlılığı aşağı |", "|---|---:|---:|---:|---:|"]
    for g in GROUPS:
        m = e[e["group"] == g]
        L.append(f"| {g} | {len(m):,} | {len(m) / len(e):.1%} | {m['final_score'].median():.1f} | {(m['reliability'] == 'low').mean():.0%} |")
    L += ["", "| Qrup | Səbəb | Hexagon |", "|---|---|---:|"]
    L += [f"| {g} | {w} | {c:,} |" for (g, w), c in e.groupby(["group", "why"]).size().sort_values(ascending=False).items()]
    t = pd.crosstab(e["kind"], e["group"]).reindex(columns=GROUPS, fill_value=0).sort_values("qeyri-yaşayış", ascending=False)
    L += ["", "## Növlər üzrə", "", "Hexagonda ən çox yer tutan obyekt növü.", "", "| Növ | Qeyri-yaşayış | Qeyri-müəyyən | Yaşayış |", "|---|---:|---:|---:|"]
    L += [f"| {k} | {r['qeyri-yaşayış']:,} | {r['qeyri-müəyyən']:,} | {r['yaşayış']:,} |" for k, r in t.iterrows()]
    if has:
        L += ["", "## GHSL ilə müqayisə", "", "Tikili səthin payı (GHS-BUILT-S 2018, 10 m), hexagon üzrə median.", "", "| Qrup | Bütün tikili | Yaşayış tikilisi | Yaşayış tikilisi ≥ 10% olan |", "|---|---:|---:|---:|"]
        L += [f"| {g} | {m['ghsl_all'].median():.1%} | {m['ghsl_res'].median():.1%} | {(m['ghsl_res'] >= GHSL_RES).mean():.0%} |" for g, m in ((g, e[e["group"] == g]) for g in GROUPS)]
    else:
        L += ["", "## GHSL", "", "GHS-BUILT-S (yaşayış və qeyri-yaşayış tikilisi, 10 m) JRC serverindən yüklənmədi: server \"müvəqqəti işləmir\" səhifəsinə yönləndirir. Skript GeoTIFF-ləri `GHSL_DIR` qovluğundan oxuyur; fayllar olanda sahəsinin 10%-i və daha çoxu yaşayış tikilisi olan hexagon \"qeyri-yaşayış\" yox, \"qeyri-müəyyən\" olur.", "",
              "Əvəzinə WorldPop 2025 (R2025A, 100 m, CC BY 4.0) yoxlandı və təsnifata qatılmadı: aeroport ərazisinə də əhali paylayır, ona görə yaşayışı obyektdən ayırmır."]
    units, own = live_pages(e)
    L += ["", "## Təsir", "", "| Ssenari | Bal alan hexagon | Median bal | Orta bal | Məhəllə səhifəsi |", "|---|---:|---:|---:|---:|", f"| İndiki | {len(e):,} | {e['final_score'].median():.1f} | {e['final_score'].mean():.2f} | {len(units)} |"]
    notes = []
    for label, drop in (("Qeyri-yaşayış çıxsa", ["qeyri-yaşayış"]), ("Qeyri-müəyyən də çıxsa", ["qeyri-yaşayış", "qeyri-müəyyən"])):
        kept = e.loc[~e["group"].isin(drop), "final_score"]
        lost, moved = page_effect(e, drop, units, own)
        L.append(f"| {label} | {len(kept):,} | {kept.median():.1f} | {kept.mean():.2f} | {len(units) - len(lost)} |")
        notes += ["", f"**{label}** — itən səhifə: {len(lost)}" + (f" ({'; '.join(lost)})" if lost else "") + f". Orta balı 1-dən çox dəyişən səhifə: {sum(abs(m[4] - m[3]) > 1 for m in moved)}.", "", "| Ən çox dəyişən səhifə | Hexagon | Orta bal |", "|---|---:|---:|"]
        notes += [f"| {m[0]} | {m[1]} → {m[2]} | {m[3]:.1f} → {m[4]:.1f} |" for m in moved[:8]]
    L += ["", *notes, "", "Hesab canlı saytın öz səhifə bölgüsü ilə aparılıb (`web/server-data`). Səhifə şərti: ən azı 12 hexagon və etibarlılığı aşağı olanların payı 50%-dən çox olmasın.", "", "## Ən böyük 30 qeyri-yaşayış ərazisi", "", "| # | Hexagon | Növ | Obyektlər | Yer | Median bal | Peyk |", "|---:|---:|---|---|---|---:|---|"]
    L += [f"| {i} | {r['n']} | {r['kind']} | {r['names'].replace('|', '/')} | {r['place']} | {r['score']:.1f} | {link(r)} |" for i, r in enumerate(patches(e, a), 1)]
    for g in reversed(GROUPS):
        s = e[e["group"] == g].sort_values("h3_id").sample(30, random_state=SEED)
        L += ["", f"## Təsadüfi 30: {g}", "", "| # | Hexagon | Yer | Növ | Səbəb | Bal | Peyk |", "|---:|---|---|---|---|---:|---|"]
        L += [f"| {i} | {r['h3_id']} | {r['place']} | {r['kind'] or '—'} | {r['why']} | {r['final_score']:.1f} | {link(r)} |" for i, r in enumerate(s.to_dict("records"), 1)]
    assert n.sum() == len(e)
    return "\n".join(L) + "\n"


def main() -> None:
    meta = json.loads((RAW / "meta.json").read_text())
    pbf = Path(os.environ.get("PBF_PATH") or RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1])
    store = Store()
    ids = np.array([f"{int(x):x}" for x in store.ids[store.residential]])
    extra = [Path(x) for x in os.environ.get("OSM_EXTRA", "").split(":") if x]
    a = areas([pbf, *extra])
    e = pd.concat([evidence(ids, a), ghsl(ids, Path(os.environ.get("GHSL_DIR") or RAW / "ghsl"))], axis=1)
    f = pd.read_parquet(OUT / "06_final.parquet", columns=["h3_id", "final_score", "place", "reliability", "lat", "lon"])
    e = classify(e).merge(f, on="h3_id")
    e["kind"] = e["kind"].astype(object).where(e["kind"].notna(), None)
    e["place"] = e["place"].fillna("?")
    if len(sys.argv) > 1:
        e.to_parquet(sys.argv[1], index=False)
    text = report(e, a, f"OSM ({pbf.name}, {pd.Timestamp(pbf.stat().st_mtime, unit='s'):%Y-%m-%d}{', kənar ərazilər Overpass API' if extra else ''}) və Overture binaları; bal {store.computed_at[:10]}")
    (ROOT / "docs" / "24-nonresidential.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()

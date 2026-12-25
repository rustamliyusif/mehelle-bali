import json
import sys
import zipfile
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
from api.store import Store

acc = import_module("03_access")
official = import_module("22_enrich_official")
SLUG = "avtobuslarin-hereket-trayektoriyasi"
RAW = ROOT / "data" / "raw"
KMZ = official.DIR / f"{SLUG}__0.kmz"
DOC = ROOT / "docs" / "27-bus-gaps.md"
UTM = 32639
NEAR_M, WALK_M, FAR_M, TOP = 150, 600, 6000, 20
FAST = {"motorway", "trunk", "motorway_link", "trunk_link"}
FAST_M = 25
PORTAL = "https://opendata.az/dataset/"
STOPS_SLUG = "bakubus-mmc-ye-mexsus-avtobus-marsrutlari-uzre-dayanacaqlarin-cografi-koordinatlari"
LICENSE = [f"- [Avtobusların hərəkət trayektoriyası]({PORTAL}{SLUG}) (AYNA): **CC0** (`cc-zero`, Creative Commons CCZero), 2026-12-25-də portalda yoxlanıb.",
           f"- [BakuBus dayanacaq koordinatları]({PORTAL}{STOPS_SLUG}): portalda **\"Lisenziya göstərilməyib\"** (`notspecified`), 2026-12-25-də yoxlanıb. Fayl yüklənməyib.",
           "- map.ayna.gov.az-dan və başqa repolardan heç nə götürülməyib."]
REGIONS = ["Bakı", "Abşeron rayonu", "Sumqayıt"]


def num(v, d=0) -> str:
    return "—" if v is None or not np.isfinite(v) else f"{v:,.{d}f}".replace(",", " ")


def table(head: list[str], rows: list[list], left: int = 1) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join(["---"] * left + ["---:"] * (len(head) - left)) + "|", *("| " + " | ".join(str(x) for x in r) + " |" for r in rows)])


def walk_metres(hexes: gpd.GeoSeries, stops: gpd.GeoDataFrame) -> np.ndarray:
    acc.SLOPE["enabled"] = False
    meta = json.loads((RAW / "meta.json").read_text())
    nets, xy, snap, _, _, _ = acc.load_graph(meta, gpd.read_file(RAW / "boundary.gpkg").to_crs(4326).union_all())
    tree = cKDTree(xy)
    off, at = tree.query(np.c_[hexes.x, hexes.y])
    d, src = tree.query(np.c_[stops.geometry.x, stops.geometry.y])
    src = np.unique(snap[src[d <= acc.MAX_POI_SNAP_M]])
    dist = dijkstra(nets["flat"], directed=False, indices=src, min_only=True, limit=FAR_M / acc.M_PER_MIN)
    return dist[snap[at]] * acc.M_PER_MIN + off


def clusters(ids: list[str]) -> list[list[str]]:
    left, out = set(ids), []
    for start in ids:
        if start not in left:
            continue
        left.discard(start)
        stack, part = [start], []
        while stack:
            c = stack.pop()
            part.append(c)
            near = set(h3.grid_disk(c, 1)) & left
            left -= near
            stack.extend(near)
        out.append(part)
    return out


def route_lines() -> gpd.GeoDataFrame:
    if not KMZ.exists():
        raise SystemExit(f"{KMZ} yoxdur, avtobus xətləri olmadan qeyd hesablanmır")
    g = official.kml(SLUG)
    return g[g.geom_type.eq("LineString")].to_crs(UTM).reset_index(drop=True)


def measure(store: Store, lines: gpd.GeoDataFrame, stop_file: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = np.flatnonzero(store.residential)
    d = pd.DataFrame({"i": rows, "h3_id": [h3.int_to_str(int(x)) for x in store.ids[rows]], "lat": store.lat[rows], "lon": store.lon[rows]})
    d["region"] = [store.region_of(i) for i in rows]
    pts = gpd.GeoSeries(gpd.points_from_xy(d["lon"], d["lat"]), crs=4326).to_crs(UTM)

    stops = gpd.read_parquet(stop_file).to_crs(UTM)
    stops["geometry"] = stops.geometry.representative_point()
    d["walk"] = walk_metres(pts, stops)
    d["straight"] = cKDTree(np.c_[stops.geometry.x, stops.geometry.y]).query(np.c_[pts.x, pts.y])[0]
    tree = shapely.STRtree(lines.geometry.to_numpy())
    near = tree.query_nearest(pts.to_numpy(), all_matches=False)[1]
    d["line"] = near
    d["line_m"] = shapely.distance(pts.to_numpy(), lines.geometry.to_numpy()[near])
    a, b = tree.query(pts.to_numpy(), predicate="dwithin", distance=NEAR_M)
    names = pd.DataFrame({"r": a, "name": lines["name"].to_numpy()[b]}).drop_duplicates().groupby("r")["name"].agg(lambda x: sorted(x, key=lambda s: (len(s), s)))
    d["routes"] = names.reindex(d.index)

    d["near"] = d["line_m"] <= NEAR_M
    d["gap"] = d["near"] & ~(d["walk"] <= WALK_M)
    g = d[d["gap"]].copy()
    foot = shapely.get_point(shapely.shortest_line(pts[g.index].to_numpy(), lines.geometry.to_numpy()[g["line"]]), 1)
    road = gpd.read_parquet(RAW / "road.parquet").to_crs(UTM)
    fast = shapely.STRtree(road.loc[road["highway"].isin(FAST), "geometry"].to_numpy())
    g["fast"] = False
    g.iloc[np.unique(fast.query(foot, predicate="dwithin", distance=FAST_M)[0]), g.columns.get_loc("fast")] = True
    g["none"] = g["straight"] > WALK_M
    return d, g


def main():
    lines = route_lines()
    with zipfile.ZipFile(KMZ) as z:
        inside = [f"{n.filename} ({n.file_size / 1e6:.1f} MB)" for n in z.infolist()]
        body = z.read(next(n for n in z.namelist() if n.lower().endswith(".kml"))).decode("utf-8", "replace")
    marks = body.count("<Placemark")
    all_ = official.kml(SLUG)
    points = int(all_.geom_type.eq("Point").sum())
    raw_points = body.count("<Point")

    reg = import_module("01_fetch_osm").region_polygons(gpd.read_file(RAW / "boundary.gpkg").to_crs(4326)).to_crs(UTM).set_index("area").geometry
    km = {r: float(lines.intersection(reg[r]).length.sum() / 1000) for r in REGIONS}
    routes_in = {r: lines.loc[lines.intersects(reg[r]), "name"].nunique() for r in REGIONS}
    whole = reg.union_all()
    out_km = float(lines.length.sum() / 1000) - float(lines.intersection(whole).length.sum() / 1000)
    outside = lines.loc[~lines.intersects(whole), "name"].nunique()

    store = Store()
    d, g = measure(store, lines, RAW / "bus_stop.parquet")
    stops = gpd.read_parquet(RAW / "bus_stop.parquet")

    label = {}
    for i, la, lo in zip(d["i"], d["lat"], d["lon"]):
        r = store.reverse(float(la), float(lo), store.raion_of(i), store.region_of(i))
        label[i] = (r["neighbourhood"], r["raion"] or r["region"])
    d["hood"], d["area"] = [label[i][0] or "(adsız)" for i in d["i"]], [label[i][1] for i in d["i"]]
    g[["hood", "area"]] = d.loc[g.index, ["hood", "area"]]

    def spot(x: pd.DataFrame) -> str:
        p = np.c_[x["lat"], x["lon"]]
        k = int(((p - p.mean(0)) ** 2 * [1, 0.58]).sum(1).argmin())
        return f"{p[k][0]:.5f}, {p[k][1]:.5f}"

    def routes(x: pd.DataFrame) -> str:
        c = x["routes"].explode().value_counts()
        shown = ", ".join(c.index[:5])
        return shown + (f" və daha {len(c) - 5}" if len(c) > 5 else "")

    def walk(x: pd.DataFrame) -> str:
        m = x["walk"].fillna(np.inf).median()
        return num(m) if np.isfinite(m) else f">{num(FAR_M)}"

    by_region = [[r, num(len(x)), num(x["near"].sum()), num(x["gap"].sum()), f"{100 * x['gap'].sum() / max(1, x['near'].sum()):.1f}%", num((g["region"].eq(r) & g["none"]).sum()), num((g["region"].eq(r) & g["fast"]).sum())]
                 for r in REGIONS for x in [d[d["region"].eq(r)]]]
    by_region.append(["**Cəmi**", num(len(d)), num(d["near"].sum()), num(len(g)), f"{100 * len(g) / d['near'].sum():.1f}%", num(g["none"].sum()), num(g["fast"].sum())])
    parts = sorted(clusters(g["h3_id"].tolist()), key=len, reverse=True)
    gi = g.set_index("h3_id")
    top = []
    for k, ids in enumerate(parts[:TOP], 1):
        x = gi.loc[ids]
        hood, area = x.groupby(["hood", "area"]).size().idxmax()
        more = x["hood"].nunique() - 1
        top.append([k, hood.replace("|", "/") + (f" (+{more} məhəllə)" if more else ""), area, len(x), spot(x), walk(x), num(x["straight"].median()), int(x["none"].sum()), int(x["fast"].sum()), routes(x)])
    total = d.groupby(["hood", "area"]).agg(all=("near", "size"), near=("near", "sum"))
    hoods = [[h.replace("|", "/"), ar, len(x), int(total.loc[(h, ar), "near"]), int(total.loc[(h, ar), "all"]), int(x["none"].sum()), int(x["fast"].sum()), walk(x), spot(x)] for (h, ar), x in g.groupby(["hood", "area"])]
    hoods.sort(key=lambda r: (-r[2], r[0]))
    meta = json.loads((RAW / "meta.json").read_text())

    L = ["# 27 — Avtobus boşluqları (diaqnostika)", "",
         "AYNA-nın rəsmi marşrut xətləri keçən, amma piyada məsafədə OpenStreetMap dayanacağı olmayan yaşayış hexagonları. Bal, düstur və sayt dəyişməyib.", "",
         "## Lisenziya", "", *LICENSE, "",
         "## KMZ-də nə var", "",
         f"- Fayl: mövcud pipeline nüsxəsi, {KMZ.stat().st_size / 1e6:.1f} MB; içində {', '.join(inside)}.",
         f"- {marks} Placemark, {len(lines)} xətt, {lines['name'].nunique()} fərqli marşrut adı, cəmi {num(lines.length.sum() / 1000)} km.",
         f"- Dayanacaq nöqtəsi: {raw_points if raw_points else 'yoxdur'}" + (f" ({points} oxunub)." if raw_points else ". Portaldakı təsvirdə \"dayanacaqlar\" sözü keçsə də, faylda yalnız xətlər var."),
         f"- Bütövlükdə ərazidən kənarda qalan marşrut: {outside}. Ərazidən kənar uzunluq: {num(out_km)} km.", "",
         table(["Region", "Keçən marşrut", "Xətlərin uzunluğu, km"], [[r, routes_in[r], num(km[r])] for r in REGIONS]), "",
         "Bir marşrut bir neçə regiondan keçə bilər. Uzunluq xətlərin cəmidir: eyni küçədən keçən marşrutlar ayrıca sayılır.", "",
         "## Üsul", "",
         f"- Hexagonun mərkəzi istənilən AYNA xəttindən düz xətlə ən çox {NEAR_M} m uzaqdadır.",
         f"- OSM dayanacağına (`highway=bus_stop`, {num(len(stops))} dənə) piyada yol {WALK_M} m-dən uzundur. Yol balda istifadə olunan OSM piyada qrafı ilə, yoxuş nəzərə alınmadan ölçülür.",
         f"- \"{WALK_M} m-də heç yoxdur\": düz xətlə də {WALK_M} m-də dayanacaq yoxdur. Qalanında dayanacaq yaxındır, amma yol dolanır.",
         f"- \"Magistral\": hexagona ən yaxın xətt nöqtəsi OSM-də motorway və ya trunk yolundadır ({FAST_M} m). Avtobus orada dayanmaya bilər.",
         f"- OSM tarixi: {meta['source'].get('data_timestamp')}. Yaşayış hexagonları saytdakı ilə eynidir.", "",
         "## Nəticəni necə oxumaq", "",
         "- Bu siyahı OSM-də dayanacağın yazılmadığını göstərir. Orada həqiqətən dayanacaq olub-olmadığını xətt sübut etmir: yerində və ya lisenziyalı dayanacaq siyahısı ilə yoxlanmalıdır.",
         "- Magistral boyu hexagonlar ən zəif namizədlərdir, avtobus oradan dayanmadan keçə bilər.",
         "- Məhəllə adı ən yaxın addır, rəsmi sərhəd deyil. Böyük boşluq marşrut boyu bir neçə məhəlləni birləşdirə bilər.", "",
         "## Region üzrə", "",
         table(["Region", "Yaşayış hexagonu", f"Xəttə ≤{NEAR_M} m", "Boşluq", "Xəttə yaxınların payı", f"{WALK_M} m-də heç yoxdur", "Magistral"], by_region), "",
         f"## Ən böyük {TOP} boşluq", "",
         f"Bitişik boşluq hexagonları bir boşluq sayılır, cəmi {num(len(parts))} boşluq var. Məsafələr hexagonların medianıdır. Koordinat boşluğun ortasına ən yaxın hexagonun mərkəzidir.", "",
         table(["#", "Məhəllə", "Rayon", "Hexagon", "Koordinat", "Dayanacağa yol, m", "Düz xətlə, m", f"{WALK_M} m-də heç yoxdur", "Magistral", "Marşrutlar"], top, 3), "",
         "## Məhəllə üzrə", "",
         f"Boşluğu olan {len(hoods)} məhəllə. \"Xəttə yaxın\" və \"Cəmi\" həmin məhəllənin yaşayış hexagonlarıdır.", "",
         table(["Məhəllə", "Rayon", "Boşluq", "Xəttə yaxın", "Cəmi", f"{WALK_M} m-də heç yoxdur", "Magistral", "Dayanacağa yol, m", "Koordinat"], hoods, 2), ""]
    DOC.write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()

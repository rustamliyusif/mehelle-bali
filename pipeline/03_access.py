import gc
import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import yaml
import osmnx as ox
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from shapely.geometry import Point

sys.path.insert(0, str(Path(__file__).resolve().parent))
import metro
import terrain
from gridlib import RES, load_grid

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
INTERIM.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("fetch", ROOT / "pipeline" / "01_fetch_osm.py")
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)

UTM = 32639
CONFIG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
SPEED_KMH = CONFIG["walk_speed_kmh"]
SLOPE = CONFIG["slope"]
PARK_MIN_M2 = CONFIG["park"]["min_area_ha"] * 10_000
M_PER_MIN = SPEED_KMH * 1000 / 60
THRESHOLDS = [5, 10, 15]
NEAREST_LIMIT_MIN = 60
POLY_BUFFER_M = 20
MAX_POI_SNAP_M = 500
CATS = ["metro", "bus_stop", "school", "kindergarten", "market", "pharmacy", "clinic", "park", "park_large"]
LABELS = {"metro": "Metro", "bus_stop": "Avtobus dayanacağı", "school": "Məktəb", "kindergarten": "Bağça",
          "market": "Market", "pharmacy": "Aptek", "clinic": "Poliklinika / xəstəxana", "park": "Park / bağ", "park_large": f"Park ≥{CONFIG['park']['min_area_ha']} ha"}
SAMPLE_PLACES = ["28 May", "Koroğlu", "Əhmədli", "Nəriman Nərimanov", "İçərişəhər", "Avtovağzal"]
SAMPLE_SETTLEMENTS = ["Binəqədi", "Masazır", "Mərdəkan", "Bilgəh", "Buzovna", "Zabrat"]


def walk_rules():
    filt = ox._overpass._get_network_filter("walk")
    rules = []
    for k, op, v in re.findall(r'\["([^"]+)"(?:(!~)"([^"]+)")?\]', filt):
        rules.append((k, op, re.compile(v) if v else None))
    return filt, rules


def walkable(tags, rules) -> bool:
    for k, op, rx in rules:
        val = tags.get(k)
        if not op:
            if val is None:
                return False
        elif val is not None and rx.search(val):
            return False
    return True


EARTH_R = 6371009
GRAPH_BUFFER_DEG = 0.05


def osmnx_graph(meta: dict, study_area):
    filt, _ = walk_rules()
    src = meta["source"]
    ox.settings.overpass_url = src["url"].rsplit("/", 1)[0]
    poly = gpd.GeoSeries([study_area], crs=4326).to_crs(UTM).buffer(2000).to_crs(4326).iloc[0]
    G = ox.graph_from_polygon(poly, network_type="walk", retain_all=False)
    Gp = ox.project_graph(G, to_crs=f"EPSG:{UTM}")
    del G
    nodes = list(Gp.nodes)
    idx = {n: i for i, n in enumerate(nodes)}
    u, v, length = [], [], []
    for a, b, d in Gp.edges(data=True):
        u.append(idx[a])
        v.append(idx[b])
        length.append(d["length"])
    xy = np.array([(Gp.nodes[x]["x"], Gp.nodes[x]["y"]) for x in nodes])
    del Gp, idx, nodes
    gc.collect()
    n = len(xy)
    A, km = csr_from_edges(np.array(u, dtype=np.int32), np.array(v, dtype=np.int32), np.array(length), n)
    return {"flat": A}, xy, np.arange(n, dtype=np.int32), km, filt, f"OSMnx `graph_from_polygon(network_type='walk')`, {src['url']}"


def csr_from_edges(u: np.ndarray, v: np.ndarray, length: np.ndarray, n: int):
    keep = u != v
    u, v, length = u[keep], v[keep], length[keep]
    a, b = np.minimum(u, v).astype(np.int64), np.maximum(u, v).astype(np.int64)
    key = a * n + b
    order = np.lexsort((length, key))
    key, length = key[order], length[order]
    first = np.r_[True, key[1:] != key[:-1]]
    key, length = key[first], length[first]
    a, b = (key // n).astype(np.int32), (key % n).astype(np.int32)
    w = (length / M_PER_MIN).astype(np.float32)
    A = csr_matrix((np.r_[w, w], (np.r_[a, b], np.r_[b, a])), shape=(n, n), dtype=np.float32)
    return A, float(length.sum() / 1000)


def pbf_graph(meta: dict, study_area):
    import osmium

    filt, rules = walk_rules()
    pbf = fetch.PBF_DIR / meta["source"]["url"].rsplit("/", 1)[1]
    x0, y0, x1, y1 = study_area.bounds
    x0, y0, x1, y1 = x0 - GRAPH_BUFFER_DEG, y0 - GRAPH_BUFFER_DEG, x1 + GRAPH_BUFFER_DEG, y1 + GRAPH_BUFFER_DEG
    ids, lons, lats, starts = [], [], [], []

    class H(osmium.SimpleHandler):
        def way(self, w):
            if not walkable(w.tags, rules):
                return
            try:
                pts = [(n.ref, n.lon, n.lat) for n in w.nodes]
            except osmium.InvalidLocationError:
                return
            if len(pts) < 2 or not any(x0 <= lo <= x1 and y0 <= la <= y1 for _, lo, la in pts):
                return
            starts.append(len(ids))
            for r, lo, la in pts:
                ids.append(r)
                lons.append(lo)
                lats.append(la)

    H().apply_file(str(pbf), locations=True, idx="flex_mem")
    ids = np.array(ids, dtype=np.int64)
    lon = np.array(lons, dtype=np.float64)
    lat = np.array(lats, dtype=np.float64)
    del lons, lats
    starts = np.array(starts + [len(ids)], dtype=np.int64)
    seg = np.ones(len(ids), dtype=bool)
    seg[starts[1:] - 1] = False
    seg[-1] = False
    i0 = np.nonzero(seg)[0]
    uniq, inv = np.unique(ids, return_inverse=True)
    inv = inv.astype(np.int32)
    del ids
    p1, p2 = np.radians(lat[i0]), np.radians(lat[i0 + 1])
    dl = np.radians(lon[i0 + 1] - lon[i0])
    h = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    length = 2 * EARTH_R * np.arcsin(np.sqrt(np.clip(h, 0, 1)))
    u, v = inv[i0], inv[i0 + 1]
    n = len(uniq)
    node_lon = np.zeros(n)
    node_lat = np.zeros(n)
    node_lon[inv], node_lat[inv] = lon, lat
    del lon, lat, inv, uniq, i0, p1, p2, dl, h
    gc.collect()

    A, _ = csr_from_edges(u, v, length, n)
    _, comp = connected_components(A, directed=False)
    big = np.bincount(comp).argmax()
    keep = np.nonzero(comp == big)[0].astype(np.int32)
    remap = np.full(n, -1, dtype=np.int32)
    remap[keep] = np.arange(len(keep), dtype=np.int32)
    ok = (remap[u] >= 0) & (remap[v] >= 0)
    u, v, length = remap[u[ok]], remap[v[ok]], length[ok]
    node_lon, node_lat = node_lon[keep], node_lat[keep]
    n = len(keep)
    del A, comp, keep, remap, ok
    gc.collect()

    A, km = csr_from_edges(u, v, length, n)
    nets = {"flat": A}
    if SLOPE["enabled"]:
        for kind in (SLOPE["dem"], SLOPE["check"]):
            s = terrain.slopes(kind, node_lon, node_lat, u, v, length)
            nets[kind], _ = csr_from_edges(u, v, length * terrain.both_ways(s), n)
        del s
    loop = u == v
    selfloop = np.bincount(u[loop], minlength=n) > 0
    m = np.bincount(np.r_[u[~loop], v[~loop]], minlength=n)
    nb = np.diff(A.indptr)
    endpoint = selfloop | ~((nb == 2) & (m == 2))
    del u, v, length, m, nb
    snap = np.nonzero(endpoint)[0].astype(np.int32)
    pts = gpd.GeoSeries(gpd.points_from_xy(node_lon[snap], node_lat[snap]), crs=4326).to_crs(UTM)
    xy = np.c_[pts.x.to_numpy(), pts.y.to_numpy()]
    del pts, node_lon, node_lat
    gc.collect()
    how = (f"`{pbf.name}`-dən OSMnx `walk` filtri ilə seçilmiş yollar (sərhəd + {GRAPH_BUFFER_DEG}° bufer), osmium ilə birbaşa "
           "`scipy.sparse` CSR qrafına çevrilib (node indeksi int32, çəki float32), ən böyük əlaqəli komponent saxlanılıb. "
           "Hexagon və obyektlər OSMnx `simplify` qaydası ilə seçilən node-lara (kəsişmə və dalan nöqtələri) bağlanır")
    return nets, xy, snap, km, filt, how


def load_graph(meta: dict, study_area):
    if meta["source"]["kind"] == "overpass":
        return osmnx_graph(meta, study_area)
    return pbf_graph(meta, study_area)


def drop_points_in_polygons(gdf):
    pts = gdf[gdf.geom_type == "Point"]
    polys = gdf[gdf.geom_type != "Point"]
    if pts.empty or polys.empty:
        return gdf, 0
    inside = gpd.sjoin(pts[["geometry"]], polys[["geometry"]], predicate="within").index.unique()
    return gdf.drop(index=inside), len(inside)


def objects_for(cat: str):
    name = "park" if cat == "park_large" else cat
    path = RAW / "poi" / f"{name}.parquet"
    use_poi = path.exists() and os.environ.get("MB_ACCESS_POI") != "osm"
    gdf = gpd.read_parquet(path if use_poi else RAW / f"{name}.parquet")
    src = gdf["source"] if "source" in gdf else pd.Series("osm", index=gdf.index)
    notes = {"raw": len(gdf), "overture": int((src == "overture").sum()), "enriched": int((~src.isin(["osm", "overture", "bakubus"])).sum()), "bakubus": int((src == "bakubus").sum())}
    if cat == "park_large":
        area = gdf.to_crs(UTM).area
        notes["too_small"] = int((area < PARK_MIN_M2).sum())
        gdf = gdf[area >= PARK_MIN_M2]
    if cat == "metro":
        ways = metro.is_exit(gdf)
        notes["construction"] = int((metro.shut(gdf) & ~ways).sum())
        notes["entrance_mistag"] = int(ways.sum())
        gdf = metro.link(gdf, gpd.read_parquet(RAW / "metro_entrance.parquet"))
        gdf["obj"] = gdf["station"]
    else:
        gdf, dup = drop_points_in_polygons(gdf)
        notes["point_in_polygon_dup"] = dup
        gdf = gdf.copy()
        gdf["obj"] = gdf["element"].astype(str) + "/" + gdf["id"].astype(str)
    return gdf.to_crs(UTM), notes


def source_nodes(gdf, xy, tree):
    objs = {}
    snaps = {}
    for obj, grp in gdf.groupby("obj"):
        nodes = set()
        best = np.inf
        for geom in grp.geometry:
            if geom.geom_type == "Point":
                d, i = tree.query([geom.x, geom.y])
                nodes.add(int(i))
                best = min(best, d)
            else:
                b = geom.buffer(POLY_BUFFER_M)
                minx, miny, maxx, maxy = b.bounds
                cand = tree.query_ball_point([(minx + maxx) / 2, (miny + maxy) / 2],
                                             r=np.hypot(maxx - minx, maxy - miny) / 2)
                inside = [i for i in cand if b.contains(Point(xy[i]))]
                if inside:
                    nodes.update(inside)
                    best = 0.0
                else:
                    p = geom.representative_point()
                    d, i = tree.query([p.x, p.y])
                    nodes.add(int(i))
                    best = min(best, Point(xy[i]).distance(geom))
        objs[obj] = sorted(nodes)
        snaps[obj] = best
    return objs, snaps


def sample_points(grid):
    import osmium

    meta = json.loads((RAW / "meta.json").read_text())
    rows = []
    m = gpd.read_parquet(RAW / "metro.parquet")
    for name in SAMPLE_PLACES:
        r = m[m["name"] == name]
        if not r.empty:
            g = r.geometry.iloc[0]
            rows.append({"place": f"{name} m/st", "lat": g.y, "lon": g.x})
    if meta["source"]["kind"] == "pbf":
        found = {}

        class P(osmium.SimpleHandler):
            def node(self, n):
                nm = n.tags.get("name")
                if nm in SAMPLE_SETTLEMENTS and n.tags.get("place") in ("village", "town", "suburb", "neighbourhood", "quarter") \
                        and nm not in found:
                    found[nm] = (n.location.lat, n.location.lon)

        P().apply_file(str(fetch.PBF_DIR / meta["source"]["url"].rsplit("/", 1)[1]))
        for nm in SAMPLE_SETTLEMENTS:
            if nm in found:
                rows.append({"place": f"{nm} qəs.", "lat": found[nm][0], "lon": found[nm][1]})
    import h3
    out = []
    ids = set(grid["h3_id"])
    for r in rows:
        c = h3.latlng_to_cell(r["lat"], r["lon"], RES)
        if c in ids:
            out.append({**r, "h3_id": c})
    return pd.DataFrame(out)


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    grid = load_grid()
    boundary = gpd.read_file(RAW / "boundary.gpkg").to_crs(4326)

    print("building walk graph ...", flush=True)
    nets, xy, snap_idx, net_km, filt, how = load_graph(meta, boundary.union_all())
    A = nets.get(SLOPE["dem"], nets["flat"])
    gc.collect()
    from scipy.spatial import cKDTree
    tree = cKDTree(xy)
    print(f"  nodes {A.shape[0]:,} (snap {len(snap_idx):,}), edges {A.nnz // 2:,}, {net_km:,.0f} km", flush=True)

    centers = gpd.GeoSeries(gpd.points_from_xy(grid.lon, grid.lat), crs=4326).to_crs(UTM)
    hex_snap, hex_s = tree.query(np.c_[centers.x, centers.y])
    uniq_node, back = np.unique(snap_idx[hex_s], return_inverse=True)
    hex_snap_min = hex_snap / M_PER_MIN
    res = pd.DataFrame({"h3_id": grid["h3_id"], "snap_m": hex_snap.round(1)})

    cat_stats = {}
    for cat in CATS:
        print(f"{cat} ...", flush=True)
        gdf, notes = objects_for(cat)
        if cat == "metro":
            gdf = metro.drop_unreachable(gdf, xy)
            stops = gdf.drop(columns="obj").to_crs(4326)
            gdf = gdf[gdf["status"].eq("used")]
        objs, snaps = source_nodes(gdf, xy, tree)
        objs = {o: sorted(int(snap_idx[i]) for i in ns) for o, ns in objs.items()}
        far = [o for o, s in snaps.items() if s > MAX_POI_SNAP_M]
        for o in far:
            objs.pop(o)
        notes["far_from_network"] = len(far)
        notes["used"] = len(objs)
        notes["used_overture"] = sum(1 for o in objs if o.startswith("overture/"))
        notes["used_enriched"] = sum(1 for o in objs if o.startswith("enriched/"))
        all_src = sorted({i for v in objs.values() for i in v})
        if all_src:
            d, _, src_of = dijkstra(A, directed=False, indices=all_src, min_only=True, limit=NEAREST_LIMIT_MIN,
                                    return_predecessors=True)
            dh = d[uniq_node][back]
            near = np.where(np.isfinite(dh), dh + hex_snap_min, np.nan)
            if cat == "metro" and SLOPE["check"] in nets:
                a, b = (dijkstra(nets[k], directed=False, indices=all_src, min_only=True)[uniq_node][back] for k in (SLOPE["dem"], SLOPE["check"]))
                res["metro_dem_diff"] = np.round(np.abs(a - b), 2)
            if cat == "metro":
                owner = {}
                for o, ns in sorted(objs.items()):
                    for n in ns:
                        owner[n] = f"{owner[n]} / {o}" if n in owner and o not in owner[n] else owner.get(n, o)
                src_hex = src_of[uniq_node][back]
                res["metro_name"] = [owner.get(int(x)) if np.isfinite(v) and x >= 0 else None for x, v in zip(src_hex, near)]
        else:
            near = np.full(len(grid), np.nan)
        res[f"{cat}_min"] = np.round(near, 1)
        counts = {t: np.zeros(len(uniq_node), dtype=np.int32) for t in THRESHOLDS}
        for src in objs.values():
            d = dijkstra(A, directed=False, indices=src, min_only=True, limit=max(THRESHOLDS))
            dh = d[uniq_node]
            for t in THRESHOLDS:
                counts[t] += dh <= t
        for t in THRESHOLDS:
            res[f"{cat}_n{t}"] = counts[t][back]
        cat_stats[cat] = notes

    if os.environ.get("MB_ACCESS_OUT"):
        res.to_parquet(os.environ["MB_ACCESS_OUT"], index=False)
        return
    res.to_parquet(OUT / "03_access.parquet", index=False, compression="zstd")
    stops.to_parquet(OUT / "metro_points.parquet", index=False)
    write_doc(meta, grid, res, stops, cat_stats, filt, how, A.shape[0], A.nnz // 2, net_km)


def write_doc(meta, grid, res, stops, cat_stats, filt, how, n_nodes, n_edges, net_km):
    L = ["# 03 — Piyada əlçatanlığı (multi-source Dijkstra)\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append(f"- OSM mənbəyi: {meta['source']['name']} ({meta['source'].get('data_timestamp') or meta['fetched_at']})")
    L.append(f"- Grid: `data/processed/h3_grid.parquet`, {len(grid):,} hexagon (res {RES})")
    L.append("- Çıxış: `data/processed/03_access.parquet` (`h3_id` ilə grid-ə birləşir)\n")

    L.append("## 1. Metod\n")
    L.append(f"1. **Şəbəkə:** {how}. Filtr OSMnx-in `walk` şəbəkə tipindən götürülüb:\n\n   `{filt}`\n")
    L.append(f"   Nəticədə ən böyük əlaqəli komponent saxlanılıb: {n_nodes:,} node, {n_edges:,} kənar, {net_km:,.0f} km. "
             "Şəbəkə yönsüzdür, çünki piyada üçün birtərəfli hərəkət nəzərə alınmır.")
    L.append(f"2. **Vaxt:** düz yolda kənar çəkisi `uzunluq / {M_PER_MIN:.0f} m/dəq` ({SPEED_KMH} km/s). Svetofor və keçid gözləmələri nəzərə alınmır.")
    if "metro_dem_diff" in res:
        d = res["metro_dem_diff"]
        L.append(f"   **Yoxuş:** hər parçanın vaxtı Tobler funksiyası ilə yamaca görə düzəldilir, gediş və qayıdışın ortası götürülür. Relyef Copernicus DEM GLO-90-dır. "
                 f"SRTM 30 m ilə yoxlama: metroya vaxt hexagonların {100 * (d < SLOPE['max_diff_min']).mean():.2f}%-ində {SLOPE['max_diff_min']} dəqiqədən az fərqlənir (maks. {d.max():.1f} dəq).")
    L.append("3. **Obyektlərin şəbəkəyə bağlanması:**")
    L.append("   - Nöqtə obyekt ən yaxın node-a bağlanır.")
    L.append(f"   - Poliqon obyekt (park, məktəb həyəti və s.) {POLY_BUFFER_M} m buferi daxilindəki bütün node-lara bağlanır. "
             "Belə node yoxdursa, daxili nöqtəyə ən yaxın node götürülür. Bu, böyük parkların girişini təqribən verir.")
    L.append("   - Eyni kateqoriyalı poliqonun içindəki nöqtə dublikat sayılıb çıxarılır.")
    L.append(f"   - Şəbəkədən {MAX_POI_SNAP_M} m-dən uzaq olan obyektlər istifadə olunmur.")
    lost = stops[stops["kind"].eq("entrance") & stops["status"].ne("used")]
    n_in = int((stops["kind"].eq("entrance") & stops["status"].eq("used")).sum())
    lone = sorted(set(stops.loc[stops["kind"].eq("center") & stops["status"].eq("used"), "station"]))
    L.append(f"   - Metroya vaxt stansiyanın işləyən girişlərindən hesablanır (`pipeline/metro.py`): {n_in} giriş, {stops['station'][stops['status'].eq('used')].nunique()} stansiya. "
             f"Bağlı, tikilən və ya işləməyən stansiyaya aid {len(lost)} giriş çıxarılıb ({', '.join(f'n{r.id} {r.station}' for r in lost.itertuples()) or 'yoxdur'}). "
             f"Girişi olmayan stansiyada mərkəz nöqtəsi qalır ({', '.join(lone) or 'belə stansiya yoxdur'}). Siyahı: `data/processed/metro_points.parquet`.")
    L.append("   - Tikilən stansiyalar çıxarılıb. Eyni adlı stansiyalar (məsələn, Memar Əcəmi) bir obyekt sayılır.")
    L.append(f"4. **Ən yaxın obyekt:** hər kateqoriya üçün bütün mənbə node-larından bir multi-source Dijkstra (`scipy.sparse.csgraph.dijkstra`, `min_only=True`, limit {NEAREST_LIMIT_MIN} dəq). "
             "Hexagon mərkəzi ən yaxın node-a bağlanır və nəticəyə mərkəzdən o node-a qədər düz xətt üzrə yol vaxtı (`snap_m / 80`) əlavə olunur. "
             f"{NEAREST_LIMIT_MIN} dəqiqədən uzaq olanlar `NaN` yazılır.")
    L.append(f"5. **5/10/15 dəqiqədə obyekt sayı:** hər obyekt üçün öz node-larından {max(THRESHOLDS)} dəqiqə limitli Dijkstra işlədilir və obyekt həddə çatdığı hexagon node-larında sayılır. "
             "Sayda bağlanma məsafəsi nəzərə alınmır: hədd hexagonun node-unda yoxlanır.")
    L.append("6. **Sütunlar:** `h3_id`, `snap_m` (mərkəzdən node-a, m), sonra hər kateqoriya üçün `{cat}_min`, `{cat}_n5`, `{cat}_n10`, `{cat}_n15`.\n")

    L.append("## 2. İstifadə olunan obyektlər\n")
    L.append("Obyektlər `data/raw/poi/*.parquet`-dən oxunur: OSM üstəgəl OSM-də olmayan Overture Maps POI-ləri (`01b_overture.py`, docs/11-overture.md) və yoxlanmış əlavə obyektlər (`22_enrich_poi.py`, docs/18-bal-yenilenmesi.md).\n")
    if cat_stats["bus_stop"]["bakubus"]:
        L.append(f"Avtobus dayanacaqlarına {cat_stats['bus_stop']['bakubus']:,} BakuBus dayanacağı daxildir (opendata.az, yalnız bal hesablamasında, docs/28-bakubus.md).\n")
    L.append("| Kateqoriya | Xam | o cümlədən Overture | Dublikat (poliqon içində nöqtə) | Çıxarılan (metro: tikinti/giriş; park: sahə həddi) | Şəbəkədən uzaq | İstifadə olunan | o cümlədən Overture | o cümlədən əlavə mənbələr |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for c in CATS:
        s = cat_stats[c]
        rem = s.get("construction", 0) + s.get("entrance_mistag", 0) + s.get("too_small", 0)
        L.append(f"| {LABELS[c]} | {s['raw']:,} | {s['overture']:,} | {s.get('point_in_polygon_dup', 0):,} | {rem if c in ('metro', 'park_large') else '—'} | {s['far_from_network']:,} | {s['used']:,} | {s['used_overture']:,} | {s['used_enriched']:,} |")

    snap = res["snap_m"]
    L.append(f"\nHexagon mərkəzindən ən yaxın node-a məsafə: median {snap.median():.0f} m, p90 {snap.quantile(0.9):.0f} m. "
             f"{(snap > 300).mean() * 100:.1f}% hexagon node-dan 300 m-dən uzaqdır: bunlar dəniz sahili, boş torpaq və ya OSM-də yolu olmayan sahələrdir.\n")

    L.append("## 3. Nümunə statistika (bütün hexagonlar)\n")
    L.append("Faizlər bütün hexagonlara görədir, boş torpaq və sahil hexagonları da daxildir. Kvantillər `NaN` olmayan hexagonlar üzrə hesablanıb.\n")
    L.append("| Kateqoriya | Ən yaxın, median dəq | p25 | p75 | p90 | ≤5 dəq % | ≤10 dəq % | ≤15 dəq % | 15 dəqiqədə orta say | >60 dəq / NaN % |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for c in CATS:
        v = res[f"{c}_min"]
        q = v.quantile([0.25, 0.5, 0.75, 0.9])
        L.append(f"| {LABELS[c]} | {q[0.5]:.1f} | {q[0.25]:.1f} | {q[0.75]:.1f} | {q[0.9]:.1f} | "
                 f"{(v <= 5).mean() * 100:.1f} | {(v <= 10).mean() * 100:.1f} | {(v <= 15).mean() * 100:.1f} | "
                 f"{res[f'{c}_n15'].mean():.2f} | {v.isna().mean() * 100:.1f} |")

    g = res.merge(grid[["h3_id", "region", "raion"]], on="h3_id")
    L.append("\n### Rayonlar üzrə median dəqiqə (poliqonu tam olan OSM rayonları)\n")
    L.append("| Rayon | Hexagon | " + " | ".join(LABELS[c] for c in CATS) + " |")
    L.append("|---|---:|" + "---:|" * len(CATS))
    for r, grp in g[g["raion"].notna()].groupby("raion"):
        L.append(f"| {r} | {len(grp):,} | " + " | ".join(f"{grp[f'{c}_min'].median():.1f}" for c in CATS) + " |")
    for reg, grp in g.groupby("region"):
        L.append(f"| *{reg} (bütün)* | {len(grp):,} | " + " | ".join(f"{grp[f'{c}_min'].median():.1f}" for c in CATS) + " |")

    sp = sample_points(grid)
    if not sp.empty:
        s = sp.merge(res, on="h3_id")
        L.append("\n### Nümunə nöqtələr\n")
        L.append("Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon. Hücrələrdə: ən yaxına dəqiqə / 15 dəqiqədə say.\n")
        L.append("| Yer | h3_id | " + " | ".join(LABELS[c] for c in CATS) + " |")
        L.append("|---|---|" + "---|" * len(CATS))
        for _, r in s.iterrows():
            cells = []
            for c in CATS:
                m = r[f"{c}_min"]
                cells.append(("—" if pd.isna(m) else f"{m:.1f}") + f" / {int(r[f'{c}_n15'])}")
            L.append(f"| {r['place']} | `{r['h3_id']}` | " + " | ".join(cells) + " |")

    L.append("\n## 4. Məhdudiyyətlər\n")
    L.append("- OSM-də `sidewalk` demək olar ki, yoxdur (99.8% boş). Şəbəkə yol oxları üzərində qurulub, səki və yeraltı keçidlər ayrıca modelləşdirilməyib.")
    L.append("- Obyektin node-a bağlanma məsafəsi vaxta əlavə olunmur, yalnız hexagon tərəfindəki bağlanma məsafəsi əlavə olunur. Şəbəkədən uzaq obyektlərdə vaxt bir qədər az çıxa bilər.")
    L.append("- Metroya vaxt girişə qədərdir. Girişdən platformaya enmə vaxtı əlavə olunmayıb.")
    L.append("- Ən yaxın metronun adı (`metro_name`) Dijkstra-nın sələf massivindən tapılır: hexagonun node-una ən qısa yolun başladığı stansiya. Bir node-a bir neçə stansiya bağlanıbsa, adlar ` / ` ilə birləşdirilir.")
    L.append(f"- `park` kateqoriyasına kiçik həyət bağçaları da daxildir (01-data-audit). `park_large` yalnız sahəsi ≥{CONFIG['park']['min_area_ha']} ha olan poliqonları saxlayır, bal 4-cü mərhələdə buna görə hesablanır.")
    (DOCS / "03-access.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

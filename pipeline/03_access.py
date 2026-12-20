import importlib.util
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import numpy as np
import yaml
import osmnx as ox
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import Point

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


def pbf_to_walk_xml(pbf: Path, out: Path, rules) -> None:
    import osmium

    way_ids, node_ids = set(), set()

    class Collect(osmium.SimpleHandler):
        def way(self, w):
            if walkable(w.tags, rules):
                way_ids.add(w.id)
                node_ids.update(n.ref for n in w.nodes)

    Collect().apply_file(str(pbf))
    tmp = out.with_suffix(".tmp.osm")
    if tmp.exists():
        tmp.unlink()
    writer = osmium.SimpleWriter(str(tmp))

    class Write(osmium.SimpleHandler):
        def node(self, n):
            if n.id in node_ids:
                writer.add_node(n)

        def way(self, w):
            if w.id in way_ids:
                writer.add_way(w)

    Write().apply_file(str(pbf))
    writer.close()
    tmp.rename(out)


def load_graph(meta: dict, study_area):
    filt, rules = walk_rules()
    src = meta["source"]
    if src["kind"] == "overpass":
        ox.settings.overpass_url = src["url"].rsplit("/", 1)[0]
        poly = gpd.GeoSeries([study_area], crs=4326).to_crs(UTM).buffer(2000).to_crs(4326).iloc[0]
        G = ox.graph_from_polygon(poly, network_type="walk", retain_all=False)
        how = f"OSMnx `graph_from_polygon(network_type='walk')`, {src['url']}"
    else:
        pbf = fetch.PBF_DIR / src["url"].rsplit("/", 1)[1]
        xml = INTERIM / f"walk_{pbf.stem.replace('.osm', '')}.osm"
        if not xml.exists() or xml.stat().st_mtime < pbf.stat().st_mtime:
            pbf_to_walk_xml(pbf, xml, rules)
        G = ox.graph_from_xml(xml, bidirectional=True, simplify=True, retain_all=False)
        how = (f"`{pbf.name}`-dən OSMnx `walk` filtri ilə seçilmiş yollar, "
               "`ox.graph_from_xml(bidirectional=True, simplify=True, retain_all=False)`")
    return ox.project_graph(G, to_crs=f"EPSG:{UTM}"), filt, how


def to_csr(Gp):
    nodes = list(Gp.nodes)
    idx = {n: i for i, n in enumerate(nodes)}
    w = {}
    for u, v, d in Gp.edges(data=True):
        a, b = idx[u], idx[v]
        if a == b:
            continue
        key = (min(a, b), max(a, b))
        m = d["length"] / M_PER_MIN
        if key not in w or m < w[key]:
            w[key] = m
    keys = np.array(list(w.keys()))
    vals = np.array(list(w.values()))
    n = len(nodes)
    A = csr_matrix((np.concatenate([vals, vals]), (np.concatenate([keys[:, 0], keys[:, 1]]),
                                                   np.concatenate([keys[:, 1], keys[:, 0]]))), shape=(n, n))
    xy = np.array([(Gp.nodes[x]["x"], Gp.nodes[x]["y"]) for x in nodes])
    return A, nodes, idx, xy, sum(w.values()) * M_PER_MIN / 1000


def drop_points_in_polygons(gdf):
    pts = gdf[gdf.geom_type == "Point"]
    polys = gdf[gdf.geom_type != "Point"]
    if pts.empty or polys.empty:
        return gdf, 0
    inside = gpd.sjoin(pts[["geometry"]], polys[["geometry"]], predicate="within").index.unique()
    return gdf.drop(index=inside), len(inside)


def objects_for(cat: str):
    gdf = gpd.read_parquet(RAW / f"{'park' if cat == 'park_large' else cat}.parquet")
    notes = {"raw": len(gdf)}
    if cat == "park_large":
        area = gdf.to_crs(UTM).area
        notes["too_small"] = int((area < PARK_MIN_M2).sum())
        gdf = gdf[area >= PARK_MIN_M2]
    if cat == "metro":
        name = gdf.get("name", pd.Series(index=gdf.index, dtype=object)).fillna("")
        constr = gdf["construction"].notna() if "construction" in gdf else pd.Series(False, index=gdf.index)
        entrance = name.str.contains("çıxış", case=False)
        notes["construction"] = int(constr.sum())
        notes["entrance_mistag"] = int(entrance.sum())
        gdf = gdf[~constr & ~entrance].copy()
        gdf["obj"] = gdf["name"].fillna(gdf["id"].astype(str))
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
        c = h3.latlng_to_cell(r["lat"], r["lon"], 9)
        if c in ids:
            out.append({**r, "h3_id": c})
    return pd.DataFrame(out)


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    grid = gpd.read_parquet(OUT / "h3_grid.parquet")
    boundary = gpd.read_file(RAW / "boundary.gpkg").to_crs(4326)

    print("building walk graph ...", flush=True)
    Gp, filt, how = load_graph(meta, boundary.union_all())
    A, nodes, idx, xy, net_km = to_csr(Gp)
    from scipy.spatial import cKDTree
    tree = cKDTree(xy)
    print(f"  nodes {len(nodes):,}, edges {A.nnz // 2:,}, {net_km:,.0f} km", flush=True)

    centers = gpd.GeoSeries(gpd.points_from_xy(grid.lon, grid.lat), crs=4326).to_crs(UTM)
    hex_snap, hex_node = tree.query(np.c_[centers.x, centers.y])
    hex_snap_min = hex_snap / M_PER_MIN
    res = pd.DataFrame({"h3_id": grid["h3_id"], "snap_m": hex_snap.round(1)})

    cat_stats = {}
    for cat in CATS:
        print(f"{cat} ...", flush=True)
        gdf, notes = objects_for(cat)
        objs, snaps = source_nodes(gdf, xy, tree)
        far = [o for o, s in snaps.items() if s > MAX_POI_SNAP_M]
        for o in far:
            objs.pop(o)
        notes["far_from_network"] = len(far)
        notes["used"] = len(objs)
        all_src = sorted({i for v in objs.values() for i in v})
        if all_src:
            d, _, src_of = dijkstra(A, directed=False, indices=all_src, min_only=True, limit=NEAREST_LIMIT_MIN,
                                    return_predecessors=True)
            near = d[hex_node] + hex_snap_min
            near[~np.isfinite(d[hex_node])] = np.nan
            if cat == "metro":
                owner = {}
                for o, ns in sorted(objs.items()):
                    for n in ns:
                        owner[n] = f"{owner[n]} / {o}" if n in owner and o not in owner[n] else owner.get(n, o)
                src_hex = src_of[hex_node]
                res["metro_name"] = [owner.get(int(x)) if np.isfinite(v) and x >= 0 else None for x, v in zip(src_hex, near)]
        else:
            near = np.full(len(grid), np.nan)
        res[f"{cat}_min"] = np.round(near, 1)
        counts = {t: np.zeros(len(grid), dtype=np.int32) for t in THRESHOLDS}
        for src in objs.values():
            d = dijkstra(A, directed=False, indices=src, min_only=True, limit=max(THRESHOLDS))
            dh = d[hex_node]
            for t in THRESHOLDS:
                counts[t] += dh <= t
        for t in THRESHOLDS:
            res[f"{cat}_n{t}"] = counts[t]
        cat_stats[cat] = notes

    res.to_parquet(OUT / "03_access.parquet", index=False)
    write_doc(meta, grid, res, cat_stats, filt, how, len(nodes), A.nnz // 2, net_km)


def write_doc(meta, grid, res, cat_stats, filt, how, n_nodes, n_edges, net_km):
    L = ["# 03 — Piyada əlçatanlığı (multi-source Dijkstra)\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append(f"- OSM mənbəyi: {meta['source']['name']} ({meta['source'].get('data_timestamp') or meta['fetched_at']})")
    L.append(f"- Grid: `data/processed/h3_grid.parquet`, {len(grid):,} hexagon (res 9)")
    L.append("- Çıxış: `data/processed/03_access.parquet` (`h3_id` ilə grid-ə birləşir)\n")

    L.append("## 1. Metod\n")
    L.append(f"1. **Şəbəkə:** {how}. Filtr OSMnx-in `walk` şəbəkə tipindən götürülüb:\n\n   `{filt}`\n")
    L.append(f"   Nəticədə ən böyük əlaqəli komponent saxlanılıb: {n_nodes:,} node, {n_edges:,} kənar, {net_km:,.0f} km. "
             "Şəbəkə yönsüzdür, çünki piyada üçün birtərəfli hərəkət nəzərə alınmır.")
    L.append(f"2. **Vaxt:** kənar çəkisi `uzunluq / {M_PER_MIN:.0f} m/dəq` ({SPEED_KMH} km/s). Yamac, svetofor və keçid gözləmələri nəzərə alınmır.")
    L.append("3. **Obyektlərin şəbəkəyə bağlanması:**")
    L.append("   - Nöqtə obyekt ən yaxın node-a bağlanır.")
    L.append(f"   - Poliqon obyekt (park, məktəb həyəti və s.) {POLY_BUFFER_M} m buferi daxilindəki bütün node-lara bağlanır. "
             "Belə node yoxdursa, daxili nöqtəyə ən yaxın node götürülür. Bu, böyük parkların girişini təqribən verir.")
    L.append("   - Eyni kateqoriyalı poliqonun içindəki nöqtə dublikat sayılıb çıxarılır.")
    L.append(f"   - Şəbəkədən {MAX_POI_SNAP_M} m-dən uzaq olan obyektlər istifadə olunmur.")
    L.append("   - Metroda `construction=*` olanlar və \"çıxış\" adlı səhv işarələnmiş giriş çıxarılıb. Eyni adlı stansiyalar (məsələn, Memar Əcəmi) bir obyekt sayılır.")
    L.append(f"4. **Ən yaxın obyekt:** hər kateqoriya üçün bütün mənbə node-larından bir multi-source Dijkstra (`scipy.sparse.csgraph.dijkstra`, `min_only=True`, limit {NEAREST_LIMIT_MIN} dəq). "
             "Hexagon mərkəzi ən yaxın node-a bağlanır və nəticəyə mərkəzdən o node-a qədər düz xətt üzrə yol vaxtı (`snap_m / 80`) əlavə olunur. "
             f"{NEAREST_LIMIT_MIN} dəqiqədən uzaq olanlar `NaN` yazılır.")
    L.append(f"5. **5/10/15 dəqiqədə obyekt sayı:** hər obyekt üçün öz node-larından {max(THRESHOLDS)} dəqiqə limitli Dijkstra işlədilir və obyekt həddə çatdığı hexagon node-larında sayılır. "
             "Sayda bağlanma məsafəsi nəzərə alınmır: hədd hexagonun node-unda yoxlanır.")
    L.append("6. **Sütunlar:** `h3_id`, `snap_m` (mərkəzdən node-a, m), sonra hər kateqoriya üçün `{cat}_min`, `{cat}_n5`, `{cat}_n10`, `{cat}_n15`.\n")

    L.append("## 2. İstifadə olunan obyektlər\n")
    L.append("| Kateqoriya | Xam | Dublikat (poliqon içində nöqtə) | Çıxarılan (metro: tikinti/giriş; park: sahə həddi) | Şəbəkədən uzaq | İstifadə olunan |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for c in CATS:
        s = cat_stats[c]
        rem = s.get("construction", 0) + s.get("entrance_mistag", 0) + s.get("too_small", 0)
        L.append(f"| {LABELS[c]} | {s['raw']:,} | {s.get('point_in_polygon_dup', 0):,} | {rem if c in ('metro', 'park_large') else '—'} | {s['far_from_network']:,} | {s['used']:,} |")

    L.append("\nMetroda 34 xam obyektdən 6-sı `construction=*` (5 tikilən stansiya və Dərnəgül deposu), 1-i səhv işarələnmiş girişdir. "
             "Qalan 27 nöqtədən Memar Əcəminin iki platforması bir obyektə birləşir, nəticədə 26 unikal stansiya qalır.")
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
    L.append("- Data BBBike kəsiyi ilə məhdudlaşır. Kəsik sərhədinə yaxın hexagonlarda kəsikdən kənardakı obyektlər görünmür, ona görə vaxt bir qədər çox çıxa bilər.")
    L.append("- OSM-də `sidewalk` demək olar ki, yoxdur (99.8% boş). Şəbəkə yol oxları üzərində qurulub, səki və yeraltı keçidlər ayrıca modelləşdirilməyib.")
    L.append("- Obyektin node-a bağlanma məsafəsi vaxta əlavə olunmur, yalnız hexagon tərəfindəki bağlanma məsafəsi əlavə olunur. Şəbəkədən uzaq obyektlərdə vaxt bir qədər az çıxa bilər.")
    L.append("- Metro stansiyası nöqtəsi platformanın mərkəzidir, girişlər istifadə olunmayıb. Ona görə real vaxt bir neçə dəqiqə fərqlənə bilər.")
    L.append("- Ən yaxın metronun adı (`metro_name`) Dijkstra-nın sələf massivindən tapılır: hexagonun node-una ən qısa yolun başladığı stansiya. Bir node-a bir neçə stansiya bağlanıbsa, adlar ` / ` ilə birləşdirilir.")
    L.append(f"- `park` kateqoriyasına kiçik həyət bağçaları da daxildir (01-data-audit). `park_large` yalnız sahəsi ≥{CONFIG['park']['min_area_ha']} ha olan poliqonları saxlayır, bal 4-cü mərhələdə buna görə hesablanır.")
    (DOCS / "03-access.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

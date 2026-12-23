import json
import sys
import time
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import osmium
import pandas as pd
import requests
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
UTM = 32639
API = "https://api.openstreetmap.org/api/0.6"
NEAR_M = 30
MOVED_M = 20
MASS = 10
s = requests.Session()
s.headers["User-Agent"] = "open-data-audit/1.0"


def read(pbf: str) -> tuple[dict, list]:
    stops, roads = {}, []

    class H(osmium.SimpleHandler):
        def node(self, n):
            t = n.tags
            kind = "bus_stop" if t.get("highway") == "bus_stop" else "digər" if t.get("public_transport") in ("platform", "stop_position", "station") or t.get("amenity") == "bus_station" else None
            if kind:
                stops[n.id] = {"kind": kind, "name": t.get("name:az") or t.get("name"), "lat": n.location.lat, "lon": n.location.lon, "version": n.version, "date": str(n.timestamp)[:19], "tags": dict(t)}

        def way(self, w):
            if w.tags.get("highway") in ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential"):
                try:
                    pts = [(n.lon, n.lat) for n in w.nodes]
                except osmium.InvalidLocationError:
                    return
                if len(pts) > 1:
                    roads.append(LineString(pts))

    H().apply_file(pbf, locations=True, idx="flex_mem")
    return stops, roads


def ask(path: str) -> dict:
    for i in range(4):
        r = s.get(f"{API}/{path}", headers={"Accept": "application/json"}, timeout=40)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (404, 410):
            return {}
        time.sleep(3 * (i + 1))
    r.raise_for_status()


def frame(stops: dict, area) -> gpd.GeoDataFrame:
    rows = [{"id": i, **v} for i, v in stops.items()]
    g = gpd.GeoDataFrame(rows, geometry=[Point(r["lon"], r["lat"]) for r in rows], crs=4326)
    return g[g.within(area)].set_index("id")


def main(old_pbf: str, new_pbf: str):
    area = gpd.read_file(ROOT / "data/raw/boundary.gpkg").to_crs(4326).union_all()
    (a, _), (b, roads) = read(old_pbf), read(new_pbf)
    A, B = frame(a, area), frame(b, area)
    a, b = A[A["kind"] == "bus_stop"], B[B["kind"] == "bus_stop"]
    added, gone = b.index.difference(a.index), a.index.difference(b.index)
    both = a.index.intersection(b.index)
    shift = a.loc[both].to_crs(UTM).distance(b.loc[both].to_crs(UTM))
    moved = shift[shift > MOVED_M]
    print(f"dayanacaq: köhnə {len(a)}, yeni {len(b)}, əlavə {len(added)}, silinən {len(gone)}, >{MOVED_M} m köçən {len(moved)}")
    print("digər nəqliyyat nöqtələri (highway=bus_stop deyil):", sum(A["kind"] == "digər"), "->", sum(B["kind"] == "digər"))

    P = import_module("10_places")
    places = P.collect(Path(new_pbf))
    places = places[places.geom_type != "Point"]
    places = places.assign(m2=places.to_crs(UTM).area).sort_values("m2")
    where = lambda p: next(iter(places.loc[places.contains(p), "label"]), "—")

    who, facts = {}, []
    for kind, ids in (("əlavə", added), ("silinən", gone), ("köçən", moved.index)):
        for i in ids:
            h = ask(f"node/{i}/history.json").get("elements", [])
            tagged = [v for v in h if v.get("tags", {}).get("highway") == "bus_stop"]
            now = h[-1] if h else {}
            v = (tagged[0] if tagged else now) if kind == "əlavə" else now
            src = b if i in b.index else a
            facts.append({"kind": kind, "id": i, "name": src.name[i], "lat": src.lat[i], "lon": src.lon[i], "place": where(src.geometry[i]), "created": h[0]["timestamp"] if h else None,
                          "date": v.get("timestamp"), "changeset": v.get("changeset"), "user": v.get("user"), "version": now.get("version"), "deleted": now.get("visible") is False,
                          "tags": " ".join(f"{k}={x}" for k, x in src.tags[i].items())})
            time.sleep(0.15)
    f = pd.DataFrame(facts)
    f["who"] = f["user"].map(lambda u: who.setdefault(u, chr(65 + len(who))) if u else "—")

    m = B.to_crs(UTM)
    road = gpd.GeoSeries(roads, crs=4326).to_crs(UTM)
    dup = []
    stops = m[m["kind"] == "bus_stop"]
    done = set()
    for i in added:
        d = stops.distance(stops.geometry[i]).drop(i)
        for j in d[d <= NEAR_M].index:
            if (j, i) in done:
                continue
            done.add((i, j))
            line = LineString([stops.geometry[i], stops.geometry[j]])
            hit = road.iloc[road.sindex.query(line, predicate="intersects")]
            dup.append({"id": i, "qonşu": j, "m": round(d[j], 1), "yol aradadır": bool(len(hit)), "qonşu yeni": j in added, "ad": m.name[i], "qonşu adı": m.name[j]})
    print("\n## stansiyalar")
    print(f.drop(columns=["user"]).sort_values(["kind", "place", "date"]).to_csv(index=False, sep="|"))
    print("## 30 m-dən yaxın cütlər")
    print(pd.DataFrame(dup).to_csv(index=False, sep="|") if dup else "yoxdur")
    print("## yerlər", dict(Counter(f.loc[f["kind"] == "əlavə", "place"])))
    print("## istifadəçilər")
    for (k, w), g in f.groupby(["kind", "who"]):
        print(k, w, len(g), "kütləvi" if len(g) >= MASS else "", dict(Counter(g["changeset"])))
    print("## changeset-lər")
    for c in sorted({int(x) for x in f["changeset"].dropna()}):
        r = ask(f"changeset/{c}.json")
        r = r.get("changeset") or (r.get("elements") or [{}])[0]
        t = r.get("tags", {})
        print(c, r.get("created_at"), r.get("closed_at"), "dəyişiklik", r.get("changes_count"), "|", t.get("created_by"), "|", t.get("comment"), "|", t.get("source"))

    print("## Maştağada köhnə faylda olan digər nəqliyyat nöqtələri")
    town = places.loc[places["label"].str.startswith("Maştağa")].union_all()
    for name, g in (("köhnə", A), ("yeni", B)):
        x = g[g.within(town)]
        print(name, x["kind"].value_counts().to_dict())
    print(A[(A["kind"] == "digər") & A.within(town)][["name", "lat", "lon", "tags"]].to_string())
    ov = gpd.read_parquet(ROOT / "data/raw/poi/bus_stop.parquet")
    ov = ov[ov["source"].ne("osm")]
    print("Overture/əlavə dayanacaq Maştağada:", int(ov.within(town).sum()))

    print("## ən çox dəyişən hexagonlar")
    o, n = pd.read_parquet(sys.argv[3]).set_index("h3_id"), pd.read_parquet(ROOT / "data/processed/03_access.parquet").set_index("h3_id")
    d = (o["bus_stop_min"].fillna(61) - n["bus_stop_min"].fillna(61))
    fin = pd.read_parquet(ROOT / "data/processed/06_final.parquet").set_index("h3_id")
    top = d[fin.index[fin["is_residential"]]].nlargest(12).index
    ao, bo = a.to_crs(UTM), b.to_crs(UTM)
    for h in top:
        p = gpd.GeoSeries([Point(fin.lon[h], fin.lat[h])], crs=4326).to_crs(UTM).iloc[0]
        x, y = ao.distance(p), bo.distance(p)
        print(h, f"köhnə {o.bus_stop_min[h]} dəq, düz xətt {x.min():.0f} m (n{x.idxmin()})", f"| yeni {n.bus_stop_min[h]} dəq, {y.min():.0f} m (n{y.idxmin()}, {'yeni əlavə' if y.idxmin() in added else 'köhnədə də var'})")
    near = fin[fin["is_residential"]]
    pts = gpd.GeoSeries(gpd.points_from_xy(near.lon, near.lat), index=near.index, crs=4326).to_crs(UTM)
    lost = d[(d < -3) & d.index.isin(near.index)]
    print("dayanacağa vaxtı 3+ dəqiqə artan yaşayış hexagonu:", len(lost))


if __name__ == "__main__":
    main(*sys.argv[1:3])

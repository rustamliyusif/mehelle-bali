import re
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import osmium
import pandas as pd

UTM = 32639
LINES = ("BPS", "BXS")
STATION_M = 600


def short(name: str) -> str:
    return re.sub(r"\s+(Dəmiryol\s+)?Stansiyası$", "", name, flags=re.IGNORECASE)


def stations(pbf: Path) -> pd.DataFrame:
    stops, nodes = set(), {}
    for o in osmium.FileProcessor(str(pbf)).with_filter(osmium.filter.KeyFilter("railway", "route", "public_transport")):
        if o.is_relation() and o.tags.get("route") == "train" and o.tags.get("ref") in LINES:
            stops |= {m.ref for m in o.members if m.type == "n"}
        elif o.is_node():
            nodes[o.id] = (o.lat, o.lon, o.tags.get("name:az") or o.tags.get("name"), o.tags.get("railway"), o.tags.get("station"))
    named = [v for v in nodes.values() if v[3] in ("station", "halt") and v[4] not in ("subway", "funicular") and v[2] and not v[2].startswith("№")]
    out = {}
    for s in stops & nodes.keys():
        lat, lon = nodes[s][:2]
        far = [(h3.great_circle_distance((lat, lon), v[:2], unit="m"), v) for v in named]
        d, near = min(far, key=lambda t: t[0])
        name = short(near[2]) if d <= STATION_M else nodes[s][2] or f"n{s}"
        out.setdefault(name, []).append((lat, lon))
    return pd.DataFrame([{"name": k, "lat": a, "lon": o} for k, v in out.items() for a, o in v])


def nearest(cells: pd.DataFrame, pbf: Path) -> pd.DataFrame:
    s = stations(pbf)
    if s.empty:
        raise SystemExit("OSM-də qatar stansiyası tapılmadı")
    xy = lambda d: gpd.points_from_xy(d["lon"], d["lat"], crs=4326).to_crs(UTM)
    p, q = xy(cells), xy(s)
    d = np.hypot(np.asarray(p.x)[:, None] - np.asarray(q.x), np.asarray(p.y)[:, None] - np.asarray(q.y))
    i = d.argmin(axis=1)
    return pd.DataFrame({"train_m": d.min(axis=1).round(), "train_name": s["name"].to_numpy()[i]}, index=cells.index)

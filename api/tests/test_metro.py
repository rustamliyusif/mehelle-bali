import sys
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
sys.path.insert(0, str(ROOT / "pipeline"))
import metro  # noqa: E402
from gridlib import CFG, UTM  # noqa: E402

X, Y = 400000, 4470000
LIMIT = CFG["metro"]["detour"]


def frame(rows):
    base = {"name": None, "construction": None, "railway": "station"}
    return gpd.GeoDataFrame([base | r for r in rows], geometry="geometry", crs=UTM)


def at(x, y=0):
    return Point(X + x, Y + y)


@pytest.fixture
def points():
    st = frame([{"id": 1, "name": "A", "geometry": at(0)}, {"id": 2, "name": "B", "geometry": at(2000)},
                {"id": 3, "name": "C", "construction": "station", "geometry": at(4000)}, {"id": 4, "name": "A 2-ci çıxış", "geometry": at(90)}])
    en = frame([{"id": i, "railway": "subway_entrance", "geometry": at(x), **t} for i, x, t in
                [(10, 100, {}), (11, -100, {"construction": "yes"}), (12, 4050, {}), (13, 3000, {}), (14, 120, {"access": "no"})]])
    return metro.link(st, en).set_index("id")


def test_only_open_entrances_are_used(points):
    assert points["status"].to_dict() == {10: "used", 11: "closed", 12: "station_closed", 13: "far", 14: "closed", 1: "has_entrance", 2: "used"}
    assert points.loc[10, "station"] == "A"


def test_center_returns_when_entrance_has_no_path(points):
    p = metro.drop_unreachable(points.reset_index(), np.array([[X, Y], [X + 2000, Y]])).set_index("id")
    assert p.loc[10, "status"] == "used"
    p = metro.drop_unreachable(points.reset_index(), np.array([[X - 500, Y], [X + 2000, Y]])).set_index("id")
    assert p.loc[10, "status"] == "no_path" and p.loc[1, "status"] == "used"


def test_every_open_station_is_reachable():
    p = gpd.read_parquet(DATA / "metro_points.parquet")
    used = p[p["status"].eq("used")]
    assert set(p.loc[p["kind"].eq("center"), "station"]) == set(used["station"])
    assert not (set(used.loc[used["kind"].eq("center"), "station"]) & set(used.loc[used["kind"].eq("entrance"), "station"]))
    names = pd.read_parquet(DATA / "03_access.parquet", columns=["metro_name"])["metro_name"].dropna()
    assert {n for v in names.unique() for n in v.split(" / ")} <= set(used["station"])


def test_metro_detours_are_listed():
    a = pd.read_parquet(DATA / "03_access.parquet", columns=["h3_id", "metro_min"])
    f = pd.read_parquet(DATA / "06_final.parquet", columns=["h3_id", "lat", "lon", "is_residential"])
    d = f[f["is_residential"]].merge(a, on="h3_id").reset_index(drop=True)
    out = metro.detours(d["lat"].to_numpy(), d["lon"].to_numpy(), d["metro_min"].to_numpy(), CFG["walk_speed_kmh"] * 1000 / 60, gpd.read_parquet(DATA / "metro_points.parquet"))
    rows = "\n".join(f"{d['h3_id'].iloc[r.Index]} {r.station}: düz xətt {r.straight_m:.0f} m, yol {r.route_m:.0f} m" for r in out.sort_values("route_m", ascending=False).itertuples())
    text = f"metroya düz xətlə <{LIMIT['straight_m']} m, yolu >{LIMIT['route_m']} m: {len(out)} hexagon\n{rows}"
    if len(out):
        warnings.warn(text, stacklevel=1)
    assert len(out) <= LIMIT["max_cells"], text

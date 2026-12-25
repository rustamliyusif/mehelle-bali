import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
changes = import_module("changes")
poi_fixes = import_module("poi_fixes")
scores = import_module("04_scores")

DATA = ROOT / "data" / "processed"
HERE = (40.4005, 49.8515)


def test_env_overrides_config(monkeypatch):
    monkeypatch.setenv("MB_CHANGES", "none")
    assert changes.active() == []
    monkeypatch.setenv("MB_CHANGES", "noise_mean,heat_fill")
    assert changes.active() == ["heat_fill", "noise_mean"]
    monkeypatch.setenv("MB_CHANGES", "all")
    assert changes.active() == list(changes.NAMES)
    monkeypatch.setenv("MB_CHANGES", "typo")
    with pytest.raises(SystemExit):
        changes.active()


def layer(rows):
    df = pd.DataFrame(rows, columns=["element", "id", "name", "lat", "lon"])
    return gpd.GeoDataFrame(df[["element", "id", "name"]], geometry=gpd.points_from_xy(df["lon"], df["lat"]), crs=4326)


def test_poi_fixes(tmp_path):
    layer([("node", "1", "Kurs", *HERE), ("node", "2", "Aptek", *HERE), ("node", "3", "Zeytun Aptek", 40.41, 49.85), ("node", "4", "52 saylı", *HERE), ("node", "5", "Yeni ad", *HERE)]).to_parquet(tmp_path / "school.parquet")
    layer([("node", "9", "Avis", 40.4006, 49.8515)]).to_parquet(tmp_path / "pharmacy.parquet")
    rows = [("remove", "node/1", "Kurs", ""), ("move", "node/2", "Aptek", "pharmacy"), ("move", "node/3", "Zeytun Aptek", "pharmacy"), ("remove", "node/5", "Köhnə ad", ""), ("remove", "node/7", "Yox", "")]
    fixes = pd.DataFrame([(a, i, "school", n, t) for a, i, n, t in rows], columns=["action", "id", "category", "name", "to_category"])
    st = poi_fixes.apply(tmp_path, fixes)
    assert (st["removed"], st["moved"], st["duplicate"]) == (1, 1, 1)
    assert st["renamed"] == ["node/5"] and st["missing"] == ["node/7"]
    assert list(gpd.read_parquet(tmp_path / "school.parquet")["id"]) == ["4", "5"]
    assert list(gpd.read_parquet(tmp_path / "pharmacy.parquet")["id"]) == ["9", "3"]


def test_fix_lists_are_complete():
    f, d = poi_fixes.load(), pd.read_csv(ROOT / "pipeline" / "poi_doubtful.csv")
    assert set(f["action"]) == {"remove", "move"} and f["id"].is_unique and d["id"].is_unique
    assert not set(f["id"]) & set(d["id"])
    assert f[["kind", "evidence", "checked"]].ne("").all().all()
    assert (f["to_category"].ne("") == f["action"].eq("move")).all()


def test_noise_mean_is_average_over_the_cell(tmp_path, monkeypatch):
    cell = h3.latlng_to_cell(*HERE, 10)
    lat, lon = h3.cell_to_latlng(cell)
    road = LineString([(lon - 0.01, lat), (lon + 0.01, lat)])
    gpd.GeoDataFrame({"highway": ["motorway"]}, geometry=[road], crs=4326).to_parquet(tmp_path / "road.parquet")
    gpd.GeoDataFrame({"railway": ["rail"]}, geometry=[LineString([(50.2, 40.4), (50.3, 40.4)])], crs=4326).to_parquet(tmp_path / "railway.parquet")
    monkeypatch.setattr(scores, "RAW", tmp_path)
    cfg = {"exclude_tunnel": True, "sample_res": 12, "sources": {"motorway": {"tag": "highway", "values": ["motorway"], "tau_m": 100}, "rail": {"tag": "railway", "values": ["rail"], "tau_m": 80}}}
    grid = gpd.GeoDataFrame({"h3_id": [cell, "x"]}, geometry=[Point(lon, lat)] * 2, crs=4326)
    mean, source = scores.noise_means(grid, np.array([True, False]), cfg)
    kids = np.array([h3.cell_to_latlng(c)[0] for c in h3.cell_to_children(cell, 12)])
    expected = (100 * (1 - np.exp(-np.abs(kids - lat) * 111_050 / 100))).mean()
    assert len(kids) == 49
    assert mean[0] == pytest.approx(expected, abs=0.3) and mean[0] > 10
    assert source[0] == "motorway" and np.isnan(mean[1])


@pytest.mark.skipif(not (DATA / "06_final.parquet").exists(), reason="06_final yoxdur")
def test_estimated_heat_is_labelled():
    df = pd.read_parquet(DATA / "06_final.parquet")
    if "heat_estimated" not in df or not df["heat_estimated"].any():
        pytest.skip("istilik doldurulmayıb")
    est = df[df["heat_estimated"]]
    assert est["is_residential"].all() and est["heat_score"].notna().all()
    marked = df["explanation_text"].str.contains(r"°C \(təxmini\)", na=False)
    assert (marked[df["is_residential"]] == df.loc[df["is_residential"], "heat_estimated"]).all()


def test_city_fill_touches_only_the_gap_and_its_edge(monkeypatch):
    sat = import_module("05_satellite")
    ids = np.array(h3.grid_disk(h3.latlng_to_cell(*HERE, 10), 4))
    grid = gpd.GeoDataFrame({"h3_id": ids}, geometry=gpd.points_from_xy(*zip(*(h3.cell_to_latlng(c)[::-1] for c in ids))), crs=4326)
    own = set(h3.grid_disk(ids[0], 2))
    gap = np.isin(ids, h3.grid_disk(ids[0], 1))
    out = pd.DataFrame({"h3_id": ids, "lst_c_mean": np.where(gap, np.nan, 40.0), "is_residential": True, "lst_filled": False})
    fill = pd.DataFrame({"h3_id": ids, "fill": 42.0})
    monkeypatch.setattr(sat.lst_fill, "cached", lambda *a: (fill, {"mae_c": 0.4}))
    got, info = sat.fill_city(grid, out, own, "k")
    done = np.isin(ids, h3.grid_disk(ids[0], 2))
    assert (got["h3_id"] == ids).all() and (got["lst_filled"] == done).all()
    assert (got["lst_c_mean"] == np.where(done, 42.0, 40.0)).all()
    assert info["edge"] == 12 and info["cells"] == 19 and info["empty_homes"] == 0


def test_heat_edge_and_border_check():
    lst_fill = import_module("lst_fill")
    ids = np.array(h3.grid_disk(h3.latlng_to_cell(*HERE, 10), 3))
    gap = ids == ids[0]
    side = lst_fill.edge(ids, gap)
    assert set(ids[side]) == set(h3.grid_disk(ids[0], 1)) - {ids[0]}
    v = np.where(gap | side, 41.0, 40.0)
    v[-1] = np.nan
    c = lst_fill.border_check(ids, v, gap | side, np.ones(len(ids), dtype=bool))
    assert c["border_pairs"] == 18 and c["border_c"] == 1.0 and c["signed_c"] == 1.0 and c["usual_c"] == 0.0 and c["filled_c"] == 0.0

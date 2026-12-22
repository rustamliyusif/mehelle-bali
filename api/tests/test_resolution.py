import shutil

import h3
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app, get_store
from api.store import AGG_RES, COMPONENTS, DATA_DIR, FINE_ZOOM, LEVELS, SNAP_MAX_M, Store

CENTER = (40.4028, 49.8706)
BBOX = "49.84,40.39,49.88,40.42"
need = pytest.mark.skipif(not (DATA_DIR / "06_final.parquet").exists(), reason="06_final.parquet yoxdur")
COLS = [c for c, _ in COMPONENTS.values()]


def near_center(df, k):
    c = h3.latlng_to_cell(*CENTER, AGG_RES)
    keep = set(h3.grid_disk(c, k))
    res = h3.get_resolution(df["h3_id"].iloc[0])
    par = df["h3_id"] if res == AGG_RES else df["h3_id"].map(lambda x: h3.cell_to_parent(x, AGG_RES))
    return df[par.isin(keep)]


def to_fine(df):
    if h3.get_resolution(df["h3_id"].iloc[0]) == AGG_RES + 1:
        return df
    rows = []
    for r in df.to_dict("records"):
        for j, c in enumerate(sorted(h3.cell_to_children(r["h3_id"], AGG_RES + 1))):
            lat, lon = h3.cell_to_latlng(c)
            x = {**r, "h3_id": c, "lat": lat, "lon": lon}
            if r["is_residential"]:
                x.update({k: None if pd.isna(r[k]) else min(100.0, max(0.0, r[k] + 3 * (j - 3))) for k in COLS})
            rows.append(x)
    return pd.DataFrame(rows).astype({k: float for k in COLS})


def to_coarse(df):
    if h3.get_resolution(df["h3_id"].iloc[0]) == AGG_RES:
        return df
    g = df.assign(p=df["h3_id"].map(lambda x: h3.cell_to_parent(x, AGG_RES))).sort_values("is_residential", ascending=False)
    out = g.drop_duplicates("p").copy()
    out["h3_id"] = out["p"]
    out[["lat", "lon"]] = [h3.cell_to_latlng(c) for c in out["p"]]
    return out.drop(columns="p")


def make_store(tmp, df):
    df.sort_values("h3_id").to_parquet(tmp / "06_final.parquet", index=False)
    for f in ("search_index.parquet", "reverse_index.parquet", "regions.geojson"):
        shutil.copy(DATA_DIR / f, tmp / f)
    return Store(data_dir=tmp)


@pytest.fixture(scope="module")
def frame():
    return near_center(pd.read_parquet(DATA_DIR / "06_final.parquet"), 14)


@pytest.fixture(scope="module")
def fine_store(frame, tmp_path_factory):
    return make_store(tmp_path_factory.mktemp("r10"), to_fine(frame))


@pytest.fixture(scope="module")
def coarse_store(frame, tmp_path_factory):
    return make_store(tmp_path_factory.mktemp("r9"), to_coarse(frame))


class Client:
    def __init__(self, store):
        self.store, self.http = store, TestClient(app)

    def get(self, *a, **k):
        app.dependency_overrides[get_store] = lambda: self.store
        try:
            return self.http.get(*a, **k)
        finally:
            app.dependency_overrides.pop(get_store)


@pytest.fixture
def fine(fine_store):
    return Client(fine_store)


@pytest.fixture
def coarse(coarse_store):
    return Client(coarse_store)


def layer(c, **params):
    r = c.get("/hexes", params={"bbox": BBOX, **params})
    assert r.status_code == 200
    return r.json()


@need
def test_zoom_selects_resolution(fine):
    old = layer(fine)
    low = layer(fine, zoom=FINE_ZOOM - 0.01)
    high = layer(fine, zoom=FINE_ZOOM)
    assert old == low and low["resolution"] == 9 and high["resolution"] == 10
    assert high["count"] > 4 * low["count"] > 0
    for j, res in ((low, 9), (high, 10)):
        assert all(h3.get_resolution(f["properties"]["h3_id"]) == res for f in j["features"])


@need
def test_coarse_data_serves_every_zoom(coarse):
    a, b = layer(coarse, zoom=10), layer(coarse, zoom=16)
    assert a == b and a["resolution"] == 9 and a["count"] > 0
    assert coarse.get("/health").json()["resolution"] == 9


@need
def test_old_ids_work_on_fine_data(fine):
    store = fine.store
    for f in layer(fine, w_noise=40)["features"][:40]:
        h, p = f["properties"]["h3_id"], f["properties"]
        r = fine.get(f"/hex/{h}", params={"w_noise": 40}).json()
        kids = [i for i in map(store.row, h3.cell_to_children(h, 10)) if i is not None and store.residential[i]]
        final, _ = store.final_scores(np.array(kids), store.weights({"noise": 40}))
        assert r["h3_id"] == h and r["is_residential"] and r["aggregated_from"] == len(kids)
        assert r["final_score"] == pytest.approx(final.mean(), abs=0.06) == pytest.approx(p["final_score"], abs=0.11)
        assert r["explanations"] and r["reliability"] == p["reliability"] in LEVELS
        assert r["weighted_mean"] >= r["final_score"]


@need
def test_fine_ids_work_on_coarse_data(coarse):
    h = layer(coarse)["features"][0]["properties"]["h3_id"]
    r = coarse.get(f"/hex/{h3.cell_to_center_child(h, 10)}").json()
    assert r["h3_id"] == h and r["final_score"] == coarse.get(f"/hex/{h}").json()["final_score"]


@need
def test_shared_point_keeps_score_near_residential_cell(fine):
    store = fine.store
    n = 0
    for i in np.flatnonzero(~store.residential):
        lat, lon = float(store.lat[i]), float(store.lon[i])
        r = fine.get("/score", params={"lat": lat, "lon": lon}).json()
        if r["is_residential"]:
            assert 0 < r["snap_m"] <= SNAP_MAX_M and "ən yaxın" in r["message"]
            n += 1
        else:
            assert "snap_m" not in r and "final_score" not in r
        if n >= 5:
            break
    i = int(np.flatnonzero(store.residential)[0])
    assert "snap_m" not in fine.get("/score", params={"lat": float(store.lat[i]), "lon": float(store.lon[i])}).json()


@need
def test_search_and_score_agree(fine, coarse):
    for c in (fine, coarse):
        for hit in c.get("/search", params={"q": "nerimanov", "limit": 5}).json()["results"]:
            s = c.get("/score", params={"lat": hit["lat"], "lon": hit["lon"]}).json()
            assert hit["h3_id"] == s["h3_id"] and hit["is_residential"] == s["is_residential"]
            assert hit.get("final_score") == s.get("final_score")

import json
import sys
from importlib import import_module
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
nonres = import_module("nonres")
DATA = ROOT / "data" / "processed"
STATION = "8a2ce5800b1ffff"
KIND = [k for k, _ in nonres.KINDS]


def cell(kind="sənaye", **kw):
    base = {"h3_id": "x", "nonres": 0.9, "homes_share": 0.0, "n_home": 0, "n_typed": 0, "n_plain": 0, "n_out": 0, "n_in": 0, "n_cottage": 0, "n_any": 0, "n_tall": 0, "n_all": 0, "lu": 0.0, "lu_net": 0.0,
            "living_name": None, "place": "Bakı", **{f"k{j}": 0.9 * (k == kind) for j, k in enumerate(KIND)}}
    return {**base, **kw}


@pytest.mark.parametrize("row, group", [
    (cell(), nonres.NON),
    (cell("park, meşə, su"), nonres.NON),
    (cell(n_home=1), nonres.HOME),
    (cell(living_name="Zağulba Hökümət bağları"), nonres.UNSURE),
    (cell("park, meşə, su", place="Fatmayı bağları"), nonres.UNSURE),
    (cell("kənd təsərrüfatı", n_cottage=1, n_any=1, n_plain=1, n_all=1), nonres.UNSURE),
    (cell("kənd təsərrüfatı", n_any=1, n_plain=1, n_all=1), nonres.NON),
    (cell("park, meşə, su", n_any=1, n_plain=1, n_all=1), nonres.UNSURE),
    (cell("kənd təsərrüfatı", lu_net=0.1), nonres.UNSURE),
    (cell(lu_net=0.1), nonres.NON),
    (cell(lu_net=0.3), nonres.UNSURE),
    (cell("tikinti və boş sahə"), nonres.UNSURE),
])
def test_rules(row, group):
    assert nonres.classify(pd.DataFrame([row]))["group"].iloc[0] == group


@pytest.mark.parametrize("name, living", [("Zağulba bağları", True), ("8-ci mikrorayon qəsəbəsi", True), ("Yeni Yaşayış Massivi", True), ("Badamdar kəndi", True), ("Bağdad", False), ("Sədərək", False), (None, False)])
def test_living_names(name, living):
    assert nonres.is_living(name) is living


def test_manual_wins_over_automatic():
    e = pd.DataFrame({"h3_id": ["a", "b"], "group": [nonres.NON, nonres.HOME], "why": ["", ""]})
    m = pd.DataFrame({"h3_id": ["a", "b"], "group": [nonres.UNSURE, nonres.NON], "reason": ["ev", "vağzal"], "date": "2026-12-23"})
    r = nonres.apply_manual(e, m)
    assert r["group"].tolist() == m["group"].tolist() and r["auto_group"].tolist() == e["group"].tolist() and r["manual"].all()


def test_manual_file_is_valid(tmp_path, monkeypatch):
    m = nonres.manual().set_index("h3_id")
    assert m.at[STATION, "group"] == nonres.NON and h3.latlng_to_cell(40.41811, 49.79691, 10) == STATION
    bad = tmp_path / "m.csv"
    monkeypatch.setattr(nonres, "MANUAL", bad)
    for row in (f"{STATION},park,səbəb,2026-12-23", f"{STATION},{nonres.NON},,2026-12-23", f"{STATION},{nonres.NON},səbəb,23.12.2026", f"zzz,{nonres.NON},səbəb,2026-12-23"):
        bad.write_text(f"h3_id,group,reason,date\n{row}\n")
        with pytest.raises(SystemExit):
            nonres.manual()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def final():
    f = pd.read_parquet(DATA / "06_final.parquet").set_index("h3_id")
    if "nonres" not in f or not f["nonres"].any():
        pytest.skip("nonres_hide sönülüdür")
    return f


def test_hidden_cells_have_no_score(final):
    d = final[final["nonres"]]
    assert not d["is_residential"].any() and d["final_score"].isna().all() and not d["is_estimate"].any()
    assert d["explanations"].map(len).ge(4).all() and STATION in d.index
    g = pd.read_parquet(DATA / "nonres.parquet").set_index("h3_id")["group"]
    assert set(d.index) == set(g.index[g == nonres.NON])
    assert final.loc[g.index[g != nonres.NON], "is_residential"].all()


def test_api_returns_nearby_without_score_or_snap(client, final):
    r = client.get("/score", params={"lat": 40.41811, "lon": 49.79691}).json()
    assert r["h3_id"] == STATION and r["nonres"] is True and r["is_residential"] is False
    assert r["message"].startswith("Bura yaşayış ərazisi deyil") and "final_score" not in r and "snap_m" not in r
    assert any("metro" in x.lower() for x in r["explanations"]) and r["sources"] and r["computed_at"]


def test_neighbours_never_snap_to_hidden(client, final):
    d = final[~final["is_residential"] & ~final["nonres"]].sample(60, random_state=3)
    for h in d.index:
        lat, lon = h3.cell_to_latlng(h)
        r = client.get("/score", params={"lat": lat, "lon": lon}).json()
        assert not r["is_residential"] or final.at[r["h3_id"], "is_residential"]


def test_hidden_cells_are_in_no_ranking(final):
    n = int(final["is_residential"].sum())
    m = json.loads((ROOT / "web/public/data/manifest.json").read_text())
    if m["info"]["computed_at"] != final["computed_at"].iloc[0]:
        pytest.skip("web/public/data başqa hesablamadandır")
    assert m["info"]["residential"] == n and "nonres" in m
    h = json.loads((ROOT / f"web/public/data/nonres-{m['nonres']}.json").read_text())
    assert sum(h["count"]) == len(h["pos"]) == int(final["nonres"].sum())
    ids = [h3.child_pos_to_cell(str(g), 10, int(p)) for g, p in zip(np.repeat(h["groups"], h["count"]), h["pos"], strict=True)]
    assert set(ids) == set(final.index[final["nonres"]])

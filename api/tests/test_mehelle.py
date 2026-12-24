import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
DATA = ROOT / "data" / "processed"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())["places"]
COMPONENTS = ["transport", "education", "daily", "green", "noise", "heat"]
NODE = shutil.which("node")
LOCATIVE = {
    "Nərimanov": "Nərimanovda", "Xırdalan": "Xırdalanda", "Binə": "Binədə", "Dərnəgül": "Dərnəgüldə", "Biləcəri": "Biləcəridə",
    "Nəsimi rayonu": "Nəsimi rayonunda", "28 May qəsəbəsi": "28 May qəsəbəsində", "Corat bağları": "Corat bağlarında",
    "Yeni Ramana (Sabunçu)": "Yeni Ramanada (Sabunçu)", "Qala 2": "Qala 2-də", "Massiv 3 (Qobustan)": "Massiv 3-də (Qobustan)",
    "Massiv 6": "Massiv 6-da", "Massiv 9": "Massiv 9-da", "Motodrom YS": "Motodrom YS-də", "Yeni Günəşli Yaylası": "Yeni Günəşli Yaylasında",
}


@pytest.fixture(scope="module")
def page():
    return json.loads((WEB / "server-data" / "mehelle.json").read_text())


@pytest.fixture(scope="module")
def units():
    return pd.read_parquet(DATA / "places.parquet")


@pytest.fixture(scope="module")
def cells():
    d = pd.read_parquet(DATA / "06_final.parquet", columns=["h3_id", "is_residential", "final_score", "reliability", *[f"{c}_score" for c in COMPONENTS]])
    a = pd.read_parquet(DATA / "03_access.parquet", columns=["h3_id", "metro_name", "metro_min", "school_n15", "market_n15"])
    return d[d["is_residential"]].merge(a, on="h3_id").merge(pd.read_parquet(DATA / "place_cells.parquet"), on="h3_id").set_index("h3_id")


def members(cells: pd.DataFrame, units: pd.DataFrame, slug: str) -> pd.DataFrame:
    i = units.index[units["slug"].eq(slug)][0]
    return cells[cells["raion" if units["kind"].iloc[i] == "raion" else "place"].eq(i)]


def same_means(got: dict, d: pd.DataFrame) -> None:
    assert got["cells"] == len(d)
    assert got["score"] == pytest.approx(d["final_score"].mean(), abs=0.0501)
    for c, v in zip(COMPONENTS, got["components"], strict=True):
        mean = d[f"{c}_score"].mean()
        assert v is None if np.isnan(mean) else v == pytest.approx(mean, abs=0.06)
    assert got["schools"] == pytest.approx(d["school_n15"].mean(), abs=0.0501)
    assert got["markets"] == pytest.approx(d["market_n15"].mean(), abs=0.0501)


def test_city_is_baku_without_absheron(page, units, cells):
    other = units.index[units["kind"].eq("raion") & units["label"].isin(["Abşeron rayonu", "Sumqayıt"])]
    same_means(page["city"], cells[~cells["raion"].isin(other)])


def test_every_page_matches_the_data(page, units, cells):
    assert len(page["items"]) >= 100
    for u in page["items"]:
        d = members(cells, units, u["slug"])
        same_means(u, d)
        assert u["min"] == pytest.approx(d["final_score"].min(), abs=0.0501)
        assert u["max"] == pytest.approx(d["final_score"].max(), abs=0.0501)
        assert u["heat_gap"] == pytest.approx(d["heat_score"].isna().mean(), abs=0.0006)
        assert u["metro"]["share"] == pytest.approx(d["metro_min"].notna().mean(), abs=0.0006)
        if d["metro_min"].notna().any():
            near = d[d["metro_min"].notna()]
            assert u["metro"]["min"] == max(1, round(near["metro_min"].min()))
            assert u["metro"]["mean"] == pytest.approx(near["metro_min"].mean(), abs=0.0501)
            counts = Counter(near["metro_name"])
            assert counts[u["metro"]["name"]] == max(counts.values())
        assert sum(u["levels"].values()) == pytest.approx(1, abs=0.002)


def test_best_and_worst_parts(page, units, cells):
    for u in page["items"]:
        if not u["parts"]:
            continue
        d = members(cells, units, u["slug"])["final_score"]
        for p in u["parts"]:
            ring = [c for c in h3.grid_disk(h3.latlng_to_cell(p["lat"], p["lon"], 10), 1) if c in d.index]
            assert len(ring) >= CFG["part_min_cells"]
            assert p["score"] == pytest.approx(d[ring].mean(), abs=0.0501)
        assert u["parts"][0]["score"] >= u["score"] - 0.1 >= u["parts"][1]["score"] - 0.2


def test_only_places_with_enough_data_have_pages(page, units):
    slugs = [u["slug"] for u in page["items"]]
    assert len(slugs) == len(set(slugs)) == int(units["page"].sum())
    assert len({(u["label"], u["raion"]) for u in page["items"]}) == len(slugs)
    places = units[units["kind"].ne("raion")].set_index("slug")
    for u in page["items"]:
        assert set(u["neighbours"]) <= set(slugs) - {u["slug"]}
        assert u["raion"] in slugs
        if u["kind"] == "place":
            assert places.loc[u["slug"], "cells"] >= CFG["min_cells"]
            assert places.loc[u["slug"], "low_share"] <= CFG["max_low_share"]


def test_cell_lookup_points_to_the_right_page(units, cells):
    file = json.loads((WEB / "server-data" / "mehelle-cells.json").read_text())
    slugs = [u["slug"] for u in file["units"]]
    shown = set(slugs)
    for cell, row in cells.sample(400, random_state=7).iterrows():
        runs, pos = file["cells"][h3.cell_to_parent(cell, 6)], h3.cell_to_child_pos(cell, 6)
        flat, i, got = runs, 0, None
        while i < len(flat):
            value, count = flat[i], int(flat[i + 1])
            if pos < count:
                got = value
                break
            pos -= count
            i += 2
        own = [units["slug"].iloc[row[k]] for k in ("place", "raion") if row[k] >= 0]
        want = next((s for s in own if s in shown), None)
        assert (None if got in (None, ".") else slugs[int(got)]) == want


@pytest.mark.skipif(not NODE, reason="node lazımdır")
def test_locative_suffixes():
    code = f"import {{ locative }} from './src/lib/az.ts'; console.log(JSON.stringify({json.dumps(list(LOCATIVE))}.map(locative)))"
    run = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", code], cwd=WEB, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr[-2000:]
    assert json.loads(run.stdout) == list(LOCATIVE.values())

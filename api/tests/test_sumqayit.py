import gzip
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.main import app, get_store
from api.store import Store

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
DATA = ROOT / "data" / "processed"
CITY = "Sumqayıt"
NODE = shutil.which("node")
NO_METRO = "Sumqayıtda metro yoxdur, bal avtobus dayanacağına görə hesablanır"
HAS_CITY = json.loads((WEB / "server-data" / "coverage.json").read_text())["sumqayit"]
city_only = pytest.mark.skipif(not HAS_CITY, reason="datada Sumqayıt yoxdur")
needs_node = pytest.mark.skipif(not NODE, reason="node lazımdır")


def node(code: str):
    run = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", code], cwd=WEB, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout)


@pytest.fixture(scope="module")
def final():
    return pd.read_parquet(DATA / "06_final.parquet")


@pytest.fixture(scope="module")
def city(final):
    return final[final["region"].eq(CITY) & final["is_residential"]]


@pytest.fixture(scope="module")
def client():
    store = Store()
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def pages():
    return json.loads((WEB / "server-data" / "mehelle.json").read_text())


def test_switch_matches_the_data(final):
    assert HAS_CITY == bool(final["region"].eq(CITY).any())


@needs_node
def test_suffixes():
    names = ["Sumqayıt", "Corat", "Hacı Zeynalabdin", "9-cu Mikrorayon", "Corat (Sumqayıt)"]
    got = node(f"import {{ locative }} from './src/lib/az.ts'; console.log(JSON.stringify({json.dumps(names)}.map(locative)))")
    assert got == ["Sumqayıtda", "Coratda", "Hacı Zeynalabdində", "9-cu Mikrorayonda", "Coratda (Sumqayıt)"]


@needs_node
def test_metro_rule_is_off_only_for_the_city_alone():
    sets = [["sumqayit"], ["nesimi", "sumqayit"], []]
    code = (f"import {{ effective }} from './src/lib/finder/rules.ts'; const f = (raions) => effective({{ limits: {{ metro: 15, bus: 5 }}, raions, hideEstimates: false }}).limits; "
            f"console.log(JSON.stringify({json.dumps(sets)}.map(f)))")
    assert node(code) == [{"bus": 5}, {"metro": 15, "bus": 5}, {"metro": 15, "bus": 5}]


@needs_node
def test_page_texts_name_the_average():
    mean = {"score": 30, "components": [30] * 6, "schools": 2, "markets": 3, "cells": 10}
    unit = {**mean, "score": 41, "slug": "corat", "label": "Corat", "kind": "place", "raion": "sumqayit", "min": 20, "max": 60, "metro": {"share": 0, "name": "X", "km": 20},
            "bus": {"share": 1, "mean": 4.2}, "industry": {"median_m": 1400, "within_km": 0.3},
            "train": {"name": "Sumqayıt", "km": 2.3}, "bus_gap": True}
    file = {"city": mean, "sumqayit": {**mean, "score": 38}, "notable": 8}
    town = {**unit, "slug": "sumqayit", "label": CITY, "kind": "raion"}
    code = (f"import * as t from './src/lib/mehelle/text.ts'; const [u, c, f] = {json.dumps([unit, town, file])}; "
            "console.log(JSON.stringify([t.intro(u, f), t.intro(c, f), t.metroText(u), t.industryText(u), t.description(u, f), t.trainText(u)]))")
    place, whole, metro, industry, seo, train = node(code)
    assert place.startswith("Coratda orta") and "Sumqayıt ortasından 3 bal yüksəkdir" in place and "Bakı ortası 30 baldır" in place
    assert whole.startswith("Sumqayıtda orta") and "Bakı ortasından 11 bal yüksəkdir" in whole
    assert metro.startswith(NO_METRO) and "4 dəqiqə" in metro
    assert "natamam ola bilər" in metro and train == "Ən yaxın qatar stansiyası: Sumqayıt, ərazinin mərkəzindən düz xətlə 2,3 km. Bu məlumat bala daxil deyil."
    assert "1,4 kilometrdir" in industry and "Hava keyfiyyəti ölçülmür" in industry and "bala daxil deyil" in industry
    assert "Metro X" not in seo and "Sumqayıt ortası 38" in seo


@city_only
def test_transport_is_bus_only(city):
    s = pd.read_parquet(DATA / "04_scores.parquet").set_index("h3_id").loc[city["h3_id"]]
    assert len(city) > 2000
    assert s["metro_score"].fillna(0).max() == 0
    assert np.allclose(s["transport_score"], s["bus_stop_score"] * 0.8, atol=0.091)
    assert city["metro_name"].isna().all()
    assert all(x[0] == NO_METRO and x[1].startswith("Avtobus") for x in city["explanations"])
    assert not city["explanation_text"].str.contains("metrosuna").any()


@city_only
def test_city_is_not_a_part_of_baku(final, city):
    assert city["raion"].isna().all()
    assert city["reliability"].eq("low").mean() < 0.5
    assert final["h3_id"].is_unique
    assert not final.loc[final["region"].ne(CITY), "explanation_text"].str.contains(NO_METRO).any()


@city_only
@pytest.mark.parametrize("q", ["sumqayit", "Sumqayıt", "Сумгаит", "sumgait", "SUMQAYIT"])
def test_city_spellings(client, q):
    top = client.get("/search", params={"q": q}).json()["results"][0]
    assert (top["label"], top["region"], top["kind"]) == (CITY, CITY, "place")


@city_only
@pytest.mark.parametrize("q", ["9-cu mikrorayon sumqayıt", "sumgait 1-ci mikrorayon", "Nizami küçəsi sumqayit", "corat", "Hacı Zeynalabdin"])
def test_city_word_puts_the_city_first(client, q):
    top = client.get("/search", params={"q": q}).json()["results"][0]
    assert top["region"] == CITY


@city_only
def test_same_names_differ_by_city(client):
    found = client.get("/search", params={"q": "9-cu mikrorayon", "limit": 20}).json()["results"]
    assert {"Bakı", CITY} <= {r["region"] for r in found}


@city_only
def test_pages(pages):
    items = {u["slug"]: u for u in pages["items"]}
    assert items["sumqayit"]["label"] == CITY and items["sumqayit"]["kind"] == "raion"
    own = [u for u in pages["items"] if u["raion"] == "sumqayit" and u["kind"] == "place"]
    assert len(own) >= 5 and any(u["label"].startswith("Corat") for u in own)
    assert all(u["bus"] and u["industry"] and u["train"]["name"] for u in [items["sumqayit"], *own])
    assert pages["sumqayit"]["cells"] == items["sumqayit"]["cells"]
    assert len({u["label"] for u in pages["items"]}) == len(items)


@city_only
def test_bus_gap_is_shown_only_where_it_is_known(pages):
    assert [u["slug"] for u in pages["items"] if u.get("bus_gap")] == ["haci-zeynalabdin"]


@city_only
def test_train_is_information_only(city):
    lay = pd.read_parquet(DATA / "14_layers.parquet").set_index("h3_id")
    assert lay.loc[city["h3_id"], ["train_m", "train_name"]].notna().all().all()
    assert not city["explanation_text"].str.contains("qatar").any()


@city_only
def test_settlements_are_in_the_right_region(final):
    units = pd.read_parquet(DATA / "places.parquet")
    cells = pd.read_parquet(DATA / "place_cells.parquet").merge(final[["h3_id", "region"]], on="h3_id")
    where = {k: set(cells.loc[cells["place"].isin(units.index[units["label"].str.split(" (", regex=False).str[0].eq(k)]), "region"]) for k in ("Corat", "Köhnə Corat", "Corat bağları", "Hacı Zeynalabdin", "Ceyranbatan")}
    assert where["Ceyranbatan"] == {"Abşeron rayonu"}
    assert all(CITY in where[k] for k in where if k != "Ceyranbatan" and where[k])


def test_files_are_small():
    root = WEB / "public" / "data"
    m = json.loads((root / "manifest.json").read_text())
    size = {k: len(gzip.compress((root / f"{k}-{m[k]}.json").read_bytes(), 9)) for k in ("agg", "scores", "finder")}
    assert size["agg"] <= 600_000 and size["scores"] <= 600_000 and size["finder"] <= 500_000, size

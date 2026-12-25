import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import yaml
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "enriched"
EC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())


def module(name: str):
    spec = importlib.util.spec_from_file_location(name.lstrip("0123456789"), ROOT / "pipeline" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def poi():
    return module("22_enrich_poi")


@pytest.fixture()
def merged(poi, tmp_path, monkeypatch):
    (tmp_path / "poi").mkdir()
    monkeypatch.setattr(poi, "RAW", tmp_path)

    def make(cat, rows):
        g = gpd.GeoDataFrame([{"element": "node", "id": str(i), "name": n, "source": "osm"} for i, (n, _) in enumerate(rows)],
                             geometry=[Point(p) for _, p in rows], crs=4326)
        g.to_parquet(tmp_path / "poi" / f"{cat}.parquet")
        return poi.Merged(cat, lambda lat, lon: ["Bakı"] * len(lat))
    return make


def utm(lon, lat):
    return gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(32639).iloc[0]


def test_same_place_is_not_added_twice(merged):
    m = merged("market", [("Bravo", (49.85, 40.38))])
    row = {"id": "x", "source": "overture_low", "precision": "point"}
    assert m.offer(utm(49.8502, 40.38), "Bravo Supermarket", "Bakı", row) == "duplicate"
    assert m.offer(utm(49.86, 40.38), "Bravo", "Bakı", row) == "added"
    assert m.offer(utm(49.8601, 40.38), "bravo market", "Bakı", row) == "duplicate"
    assert len(m.added) == 1


def test_school_number_is_unique_in_baku(merged):
    m = merged("school", [("23 nömrəli tam orta məktəb", (49.85, 40.38))])
    row = {"id": "x", "source": "eco_ministry", "precision": "point"}
    assert m.offer(utm(49.90, 40.40), "23 nömrəli məktəb", "Bakı", row) == "same_number"
    assert m.offer(utm(49.90, 40.40), "24 nömrəli məktəb", "Bakı", row) == "added"
    assert m.offer(utm(49.95, 40.42), "24 nömrəli məktəb", "Bakı", row) == "same_number"


def test_source_field_is_kept(merged, tmp_path):
    m = merged("pharmacy", [("Zəfəran", (49.85, 40.38))])
    m.offer(utm(49.90, 40.40), "Avis Aptek", "Bakı", {"id": "x", "source": "overture_low", "precision": "point"})
    g = m.save(tmp_path)
    assert g["source"].tolist() == ["osm", "overture_low"]


@pytest.mark.parametrize("cat,name,ok", [
    ("clinic", "WhiteDent_clinic", False), ("clinic", "4 Saylı Şəhər Xəstəxanası", True), ("clinic", "Tibbi avadanlıq və ləvazimatlar", False),
    ("market", "Bravo Travel Nesimi", False), ("market", "Bravo", True), ("pharmacy", "Pivnaya Apteka", False),
    ("school", "Fast Brain", False), ("school", "Школа 60", True), ("park", "Almaz Residence Park", False),
])
def test_strict_filter(poi, cat, name, ok):
    assert poi.strict_ok(cat, name) is ok


def test_medical_numbers_need_the_same_kind(poi):
    assert poi.medical_key("14 nömrəli Şəhər Poliklinikası") == poi.medical_key("Polyclinic 14") == ("poly", "14")
    assert poi.medical_key("14 nömrəli uşaq poliklinikası") == ("child_poly", "14")
    assert poi.medical_key("9 Nömrəli Stomatoloji Poliklinika") is None


def test_personal_columns_are_dropped():
    m = module("22_enrich_official")
    for c in ("Direktor(SAA)", "Əlaqə nömrəsi", "Elektron poçt"):
        assert m.PRIVATE.search(c)
    assert not m.PRIVATE.search("Müəssisənin adı")


def test_tobler_keeps_flat_speed_and_slows_hills():
    t = module("24_enrich_access").tobler
    assert t(np.array([0.0]))[0] == pytest.approx(1)
    s = np.array([0.05, 0.1, 0.2])
    trip = (1 / t(s) + 1 / t(-s)) / 2
    assert (trip >= 1).all() and (np.diff(trip) > 0).all()


def test_only_open_licences():
    assert set(EC["opendata"]["allowed_licenses"]) == {"cc-zero", "cc-by"}


needs_data = pytest.mark.skipif(not (OUT / "summary.json").exists(), reason="data/enriched hələ yoxdur")


@needs_data
def test_enriched_covers_the_same_hexes_and_baseline_matches_live():
    live = pd.read_parquet(ROOT / "data" / "processed" / "06_final.parquet", columns=["h3_id", "region", "is_residential", "final_score", "methods"])
    live = live[live["region"].ne("Sumqayıt")]
    layers = pd.read_parquet(OUT / "hex_layers.parquet")
    sim = pd.read_parquet(OUT / "hex_simulation.parquet")
    assert layers["h3_id"].is_unique and sim["h3_id"].is_unique
    assert set(layers["h3_id"]) == set(sim["h3_id"])
    j = live[live["is_residential"]].merge(sim, on="h3_id")
    assert len(j) > 0.97 * live["is_residential"].sum()
    if "bakubus_stops" in live["methods"].iloc[0].split(","):
        s = pd.read_parquet(ROOT / "data" / "processed" / "04_scores.parquet", columns=["h3_id", "metro_score", "transport_score"])
        j = j[j["h3_id"].isin(s.loc[s["metro_score"].fillna(0) >= s["transport_score"], "h3_id"])]
        assert len(j) > 1000
    assert abs(j["final_score"].median() - j["base"].median()) < 1


@needs_data
def test_coarse_wind_is_one_value_per_res9_cell():
    import h3
    s = json.loads((OUT / "summary.json").read_text())
    assert s["coarse_layers"]["wind_10m"] == {"native_m": 250, "h3_res": 9}
    d = pd.read_parquet(OUT / "hex_layers.parquet", columns=["h3_id", "wind_10m"]).dropna()
    assert d.groupby(d["h3_id"].map(lambda c: h3.cell_to_parent(c, 9)))["wind_10m"].nunique().max() == 1


@needs_data
def test_new_places_never_lower_reliability():
    d = pd.read_parquet(OUT / "hex_simulation.parquet")
    rank = {"low": 0, "medium": 1, "high": 2}
    assert (d["rich_rel"].map(rank) >= d["base_rel"].map(rank)).all()

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.store import DATA_DIR

pytestmark = pytest.mark.skipif(
    not all((DATA_DIR / f).exists() for f in ("06_final.parquet", "search_index.parquet", "reverse_index.parquet", "regions.geojson")),
    reason="data/processed hazır deyil: pipeline/01–08 skriptlərini işlədin",
)

NARIMANOV = (40.4028, 49.8706)
MASAZIR = (40.4719, 49.7552)
OUTSIDE = (41.5, 48.0)
ZERO = {f"w_{k}": 0 for k in ["transport", "education", "daily", "green", "noise", "heat"]}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_info(client):
    r = client.get("/")
    assert r.status_code == 200
    j = r.json()
    assert j["hexagons"] > 0 and 0 < j["residential"] <= j["hexagons"]
    assert sum(j["default_weights"].values()) == 100
    assert "OpenStreetMap" in j["attribution"]


def test_info_exposes_config(client):
    import yaml
    from api.store import CONFIG_PATH
    cfg = yaml.safe_load(CONFIG_PATH.read_text())
    c = client.get("/").json()["config"]
    assert c["weights"]["default"] == {k: float(v) for k, v in cfg["final"]["weights"].items()}
    assert c["weights"]["min"] == 0 and c["weights"]["max"] == 100
    assert c["weakest"] == {k: cfg["final"]["weakest"][k] for k in ("enabled", "n", "share")}
    assert c["bus_factor"] == cfg["scores"]["transport"]["bus_factor"]
    assert c["decay_tau_min"] == cfg["scores"]["decay_tau_min"]
    assert c["count_k"] == cfg["scores"]["count"]["k"]
    assert set(c["noise_sources"]) == set(cfg["scores"]["noise"]["sources"])
    over = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1], "w_noise": c["weights"]["max"] + 1})
    assert over.status_code == 422


def test_score_residential(client):
    r = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1]})
    assert r.status_code == 200
    j = r.json()
    assert j["in_coverage"] and j["is_residential"]
    assert 0 <= j["final_score"] <= 100
    assert j["reliability"] in {"high", "medium", "low"}
    assert [c["key"] for c in j["components"]] == ["transport", "education", "daily", "green", "noise", "heat"]
    assert abs(sum(c["weight_pct"] for c in j["components"]) - 100) < 0.5
    assert j["explanations"] and any("metro" in e.lower() for e in j["explanations"])
    assert j["sources"] and j["computed_at"]


def test_score_matches_pipeline(client):
    import pandas as pd

    df = pd.read_parquet(DATA_DIR / "06_final.parquet")
    row = df[df["is_residential"]].iloc[0]
    j = client.get(f"/hex/{row['h3_id']}").json()
    assert j["final_score"] == pytest.approx(row["final_score"], abs=0.1)


def test_custom_weights_single_component(client):
    base = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1]}).json()
    transport = next(c["score"] for c in base["components"] if c["key"] == "transport")
    r = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1], **ZERO, "w_transport": 30})
    j = r.json()
    assert j["final_score"] == pytest.approx(transport, abs=0.1)
    assert j["weights"]["transport"] == 100


def test_partial_weight_override_keeps_defaults(client):
    j = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1], "w_transport": 50}).json()
    assert j["weights"]["transport"] == pytest.approx(50 / 125 * 100, abs=0.1)


def test_zero_weights_rejected(client):
    r = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1], **ZERO})
    assert r.status_code == 422


def test_negative_weight_rejected(client):
    r = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1], "w_heat": -5})
    assert r.status_code == 422


def test_missing_component_redistributed(client, monkeypatch):
    import numpy as np
    import pandas as pd

    df = pd.read_parquet(DATA_DIR / "06_final.parquet", columns=["h3_id", "is_residential"])
    row = df[df["is_residential"]].iloc[0]
    store = client.app.state.store
    s = store.S.copy()
    s[store.row(row["h3_id"]), 5] = np.nan
    monkeypatch.setattr(store, "S", s)
    j = client.get(f"/hex/{row['h3_id']}").json()
    heat = next(c for c in j["components"] if c["key"] == "heat")
    assert not heat["available"] and heat["weight_pct"] == 0
    assert "İstilik" in j["missing_components"]
    assert abs(sum(c["weight_pct"] for c in j["components"]) - 100) < 0.5


def test_non_residential_returns_flag(client):
    import pandas as pd

    df = pd.read_parquet(DATA_DIR / "06_final.parquet")
    h = df.loc[~df["is_residential"], "h3_id"].iloc[0]
    r = client.get(f"/hex/{h}")
    assert r.status_code == 200
    j = r.json()
    assert j["is_residential"] is False and j["in_coverage"] is True
    assert "final_score" not in j


def test_outside_coverage(client):
    r = client.get("/score", params={"lat": OUTSIDE[0], "lon": OUTSIDE[1]})
    assert r.status_code == 200
    j = r.json()
    assert j["in_coverage"] is False and j["is_residential"] is False


def test_invalid_hex(client):
    assert client.get("/hex/notahex").status_code == 422
    assert client.get("/hex/882ce580a5fffff").status_code == 422
    assert client.get("/hex/8b2ce580a536fff").status_code == 422


def test_compare(client):
    r = client.get("/compare", params={"a": f"{NARIMANOV[0]},{NARIMANOV[1]}", "b": f"{MASAZIR[0]},{MASAZIR[1]}"})
    assert r.status_code == 200
    j = r.json()
    assert j["a"]["is_residential"] and j["b"]["is_residential"]
    assert j["diff_a_minus_b"]["final_score"] == pytest.approx(j["a"]["final_score"] - j["b"]["final_score"], abs=0.11)
    assert set(j["diff_a_minus_b"]) >= {"final_score", "transport", "heat"}


def test_compare_bad_format(client):
    assert client.get("/compare", params={"a": "40.4", "b": "40.4,49.8"}).status_code == 422


def test_hexes_geojson(client):
    r = client.get("/hexes", params={"bbox": "49.86,40.40,49.88,40.41"})
    assert r.status_code == 200
    j = r.json()
    assert j["type"] == "FeatureCollection" and j["count"] == len(j["features"]) > 0
    f = j["features"][0]
    assert f["geometry"]["type"] == "Polygon" and len(f["geometry"]["coordinates"][0]) == 7
    assert set(f["properties"]) == {"h3_id", "final_score", "reliability", "best", "worst"}


def test_hexes_best_worst_match_components(client):
    j = client.get("/hexes", params={"bbox": "49.86,40.40,49.88,40.41"}).json()
    f = next(x for x in j["features"] if x["properties"]["best"])
    p = f["properties"]
    s = client.get(f"/hex/{p['h3_id']}").json()
    comps = {c["key"]: c["score"] for c in s["components"] if c["available"]}
    assert comps[p["best"]] == max(comps.values())
    assert comps[p["worst"]] == min(comps.values())


def test_hexes_best_worst_skip_zero_weight(client):
    j = client.get("/hexes", params={"bbox": "49.86,40.40,49.88,40.41", **ZERO, "w_heat": 1, "w_green": 1}).json()
    for f in j["features"]:
        assert f["properties"]["best"] in {"heat", "green", None}
        assert f["properties"]["worst"] in {"heat", "green", None}


def test_hexes_weights_change_scores(client):
    bbox = {"bbox": "49.86,40.40,49.88,40.41"}
    a = client.get("/hexes", params=bbox).json()
    b = client.get("/hexes", params={**bbox, **ZERO, "w_heat": 1}).json()
    assert [f["properties"]["final_score"] for f in a["features"]] != [f["properties"]["final_score"] for f in b["features"]]


def test_hexes_bad_bbox(client):
    assert client.get("/hexes", params={"bbox": "49.9,40.4,49.8,40.5"}).status_code == 422
    assert client.get("/hexes", params={"bbox": "a,b,c,d"}).status_code == 422


@pytest.mark.parametrize("q,expected", [
    ("nerimanov", "Nərimanov"),
    ("NƏRİMANOV", "Nərimanov"),
    ("Нариманов", "Nərimanov"),
    ("genclik", "Gənclik"),
    ("masazir", "Masazır"),
    ("icerisheher", "İçəri"),
])
def test_search_fuzzy_az(client, q, expected):
    r = client.get("/search", params={"q": q})
    assert r.status_code == 200
    labels = [x["label"] for x in r.json()["results"]]
    assert labels and any(expected in lbl for lbl in labels[:5])


def test_search_result_has_score(client):
    j = client.get("/search", params={"q": "yasamal", "limit": 5}).json()
    top = j["results"][0]
    assert top["label"] == "Yasamal rayonu"
    assert {"lat", "lon", "h3_id", "is_residential", "match_score"} <= set(top)


def test_search_validation(client):
    assert client.get("/search", params={"q": "a"}).status_code == 422
    assert client.get("/search", params={"q": "baki", "limit": 500}).status_code == 422


def test_cors(client):
    r = client.get("/", headers={"Origin": "http://localhost:3000"})
    assert r.headers.get("access-control-allow-origin") in {"*", "http://localhost:3000"}


@pytest.mark.parametrize("q,kind,subtype,label", [
    ("Gənclik", "metro", "subway", "Gənclik"),
    ("28 May", "metro", "subway", "28 May"),
    ("Nərimanov", "place", "rayon", "Nərimanov rayonu"),
    ("Əhmədli", "metro", "subway", "Əhmədli"),
    ("Xırdalan", "place", "city", "Xırdalan"),
    ("Binəqədi qəsəbəsi", "place", None, "Binəqədi"),
])
def test_search_ranking(client, q, kind, subtype, label):
    res = client.get("/search", params={"q": q, "limit": 5}).json()["results"]
    top = res[0]
    assert top["kind"] == kind and top["label"] == label
    if subtype:
        assert top["subtype"] == subtype
    street_ranks = [i for i, r in enumerate(res) if r["kind"] == "street"]
    assert all(i > 0 for i in street_ranks)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    j = r.json()
    assert j["status"] == "ok" and j["hexagons"] > 0 and j["residential"] > 0
    assert j["version"] and j["reverse_index"] is True and j["reverse_rows"] > 100000
    files = {f["name"]: f for f in j["data_files"]}
    assert set(files) == {"06_final.parquet", "search_index.parquet", "reverse_index.parquet", "regions.geojson"}
    assert all(f["exists"] and f["size"] > 0 and len(f["sha256"]) == 12 for f in files.values())


def test_health_commit_from_env(client, monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abcdef1234567")
    assert client.get("/health").json()["commit"] == "abcdef1"


def test_missing_reverse_index_fails_loudly(tmp_path, caplog):
    from api.store import DataFilesMissing, Store
    for f in ("06_final.parquet", "search_index.parquet"):
        (tmp_path / f).symlink_to(DATA_DIR / f)
    with caplog.at_level("ERROR", logger="mehelle_bali"), pytest.raises(DataFilesMissing, match="reverse_index.parquet"):
        Store(data_dir=tmp_path)
    assert "reverse_index.parquet" in caplog.text


def test_cors_origins_parsing():
    from api.main import cors_origins
    assert cors_origins(None) == ["*"]
    assert cors_origins("") == ["*"]
    assert cors_origins("https://a.vercel.app, https://b.az/ ,") == ["https://a.vercel.app", "https://b.az"]
    assert cors_origins("https://a.vercel.app,*") == ["*"]


def test_score_has_hex_geometry(client):
    j = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1]}).json()
    g = j["geometry"]
    assert g["type"] == "Polygon" and len(g["coordinates"][0]) == 7
    assert g["coordinates"][0][0] == g["coordinates"][0][-1]
    lons = [p[0] for p in g["coordinates"][0]]
    lats = [p[1] for p in g["coordinates"][0]]
    assert min(lons) <= j["center"]["lon"] <= max(lons) and min(lats) <= j["center"]["lat"] <= max(lats)


def test_profiles_in_config(client):
    c = client.get("/").json()["config"]
    ids = [p["id"] for p in c["profiles"]]
    assert ids == ["balanced", "family", "carfree", "quiet"]
    by = {p["id"]: p["weights"] for p in c["profiles"]}
    assert by["balanced"] == c["weights"]["default"]
    for p in c["profiles"]:
        assert set(p["weights"]) == set(c["weights"]["default"])
        assert all(c["weights"]["min"] <= v <= c["weights"]["max"] for v in p["weights"].values())
        assert sum(p["weights"].values()) > 0
    assert by["family"]["education"] > by["balanced"]["education"] and by["family"]["green"] > by["balanced"]["green"]
    assert by["carfree"]["transport"] == max(by["carfree"].values())
    assert by["quiet"]["noise"] > by["balanced"]["noise"] and by["quiet"]["green"] > by["balanced"]["green"]


def test_profile_weights_accepted_by_score(client):
    c = client.get("/").json()["config"]
    for p in c["profiles"]:
        params = {"lat": 40.4093, "lon": 49.8671, **{f"w_{k}": v for k, v in p["weights"].items()}}
        assert client.get("/score", params=params).status_code == 200


def test_hexes_gzip(client):
    r = client.get("/hexes", params={"bbox": "49.80,40.36,49.92,40.44"}, headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and r.headers.get("content-encoding") == "gzip"


YASAMAL_INNER = (40.3925, 49.8195)
NARIMANOV_BLOCK = (40.40930, 49.86750)


def first(client, q, kind):
    res = client.get("/search", params={"q": q, "limit": 5}).json()["results"]
    return next(r for r in res if r["kind"] == kind)


def place_at(client, lat, lon):
    return client.get("/score", params={"lat": lat, "lon": lon}).json()["place"]


@pytest.mark.parametrize("q,nearest", [("Avtovağzal", {"Avtovağzal"}), ("28 May", {"28 May", "Cəfər Cabbarlı"}), ("Gənclik", {"Gənclik"})])
def test_place_metro_click(client, q, nearest):
    hit = first(client, q, "metro")
    p = place_at(client, hit["lat"], hit["lon"])
    assert p["title"] == q and p["kind"] == "metro" and p["distance_m"] == 0
    assert p["subtitle"].endswith("Bakı")
    ex = client.get("/score", params={"lat": hit["lat"], "lon": hit["lon"]}).json()["explanations"]
    assert " metrosuna " in ex[0] and set(ex[0].split(" metrosuna ")[0].split(" / ")) <= nearest and ex[0].endswith(" piyada")


def test_place_residential_click(client):
    p = place_at(client, *NARIMANOV_BLOCK)
    assert p["kind"] in {"address", "street", "place", "building", "complex", "poi"}
    assert p["title"] and p["title"] != "Nərimanov rayonu"
    assert "Nərimanov rayonu" in p["subtitle"]


def test_place_rules(client):
    from api.store import CONFIG_PATH
    import yaml
    rc = yaml.safe_load(CONFIG_PATH.read_text())["reverse"]
    limits = {"poi": rc["poi_radius_m"], "metro": rc["poi_radius_m"], "building": rc["poi_radius_m"], "complex": rc["poi_radius_m"],
              "address": rc["address_radius_m"], "street": rc["street_radius_m"]}
    seen = set()
    for lat in (40.37, 40.39, 40.41, 40.43, 40.45):
        for lon in (49.80, 49.83, 49.86, 49.89, 49.92, 49.95):
            r = client.get("/score", params={"lat": lat, "lon": lon}).json()
            p = r.get("place")
            if not r["in_coverage"] or not p:
                continue
            seen.add(p["kind"])
            if p["kind"] in limits:
                assert p["distance_m"] <= limits[p["kind"]]
            if p["kind"] == "street":
                assert p["title"].endswith(" yaxınlığı")
            if p["kind"] in ("metro", "poi", "building", "complex", "address"):
                assert p["title"].endswith(" yaxınlığı") == (p["distance_m"] > rc["near_suffix_m"])
            if p["kind"] == "raion":
                assert p["title"] == r.get("raion") or p["title"] == r.get("region")
    assert len(seen) >= 3


def test_place_falls_back_to_raion(client):
    p = place_at(client, *YASAMAL_INNER)
    assert p == {"title": "Yasamal rayonu", "subtitle": "Bakı", "kind": "raion"}


def test_place_reverse_unit(client):
    store = client.app.state.store
    r = store.reverse(40.0, 52.0, "Test rayonu", "Bakı")
    assert r["place"] == {"title": "Test rayonu", "subtitle": "Bakı", "kind": "raion", "distance_m": None}
    assert store.reverse(40.0, 52.0, "Test rayonu", "Abşeron rayonu")["raion"] is None
    assert store.reverse(40.0, 52.0)["place"] is None


def search_place(client, q):
    res = client.get("/search", params={"q": q, "limit": 5}).json()["results"]
    return next(r for r in res if r["kind"] == "place" and r["label"] == q)


@pytest.mark.parametrize("q", ["Hökməli", "Xırdalan", "Masazır"])
def test_region_absheron_search(client, q):
    res = [r for r in client.get("/search", params={"q": q, "limit": 10}).json()["results"] if r["kind"] == "place" and r["label"] == q]
    assert res
    for hit in res:
        assert hit["region"] == "Abşeron rayonu" and "raion" not in hit
        s = client.get("/score", params={"lat": hit["lat"], "lon": hit["lon"]}).json()
        assert s["region"] == "Abşeron rayonu" and "raion" not in s
        sub = s["place"]["subtitle"]
        assert sub.endswith("Abşeron rayonu") and "Bakı" not in sub.split(" · ")


@pytest.mark.parametrize("q,sub", [("28 May", "Nəsimi rayonu · Bakı"), ("Avtovağzal", "Binəqədi rayonu · Bakı")])
def test_region_baku_metro(client, q, sub):
    hit = first(client, q, "metro")
    s = client.get("/score", params={"lat": hit["lat"], "lon": hit["lon"]}).json()
    assert s["region"] == "Bakı" and s["place"]["subtitle"].endswith(sub)


def test_region_geoboundaries_point_in_polygon(client):
    store = client.app.state.store
    assert store.regions.locate(40.4028, 49.8706)[0] == "Bakı"
    assert store.regions.locate(40.4719, 49.7552)[0] == "Abşeron rayonu"
    assert store.regions.locate(41.5, 48.0)[0] is None


def test_region_osm_settlement_overrides_coarse_border(client):
    store = client.app.state.store
    assert store.regions.locate(40.430875, 49.737298)[0] == "Bakı"
    loc = store.locate(40.430875, 49.737298, None, "Bakı")
    assert loc["region"] == "Abşeron rayonu" and loc["neighbourhood"] == "Hökməli"


def test_region_conflict_drops_osm_raion(client):
    import pandas as pd
    df = client.app.state.store.df
    rows = df[df["raion"].notna() & df["region"].eq("Abşeron rayonu") & df["is_residential"]]
    assert len(rows)
    for _, r in rows.head(10).iterrows():
        s = client.get("/score", params={"lat": r["lat"], "lon": r["lon"]}).json()
        if s["region"] != "Bakı":
            assert "raion" not in s and "rayonu · Bakı" not in (s["place"].get("subtitle") or "")
        assert pd.notna(r["raion"])


def test_region_never_constant_baku(client):
    store = client.app.state.store
    df = store.df[store.df["is_residential"]].sample(400, random_state=1)
    for la, lo, rr, rg in zip(df["lat"], df["lon"], df["raion"], df["region"]):
        out = store.reverse(la, lo, None if pd_isna(rr) else rr, None if pd_isna(rg) else rg)
        sub = (out["place"] or {}).get("subtitle") or ""
        parts = sub.split(" · ") if sub else []
        if out["region"] == "Abşeron rayonu":
            assert "Bakı" not in parts and not any(p.endswith("rayonu") and p != "Abşeron rayonu" for p in parts)
        if "Bakı" in parts:
            assert out["region"] == "Bakı" and parts[-1] == "Bakı"


def pd_isna(v):
    import pandas as pd
    return pd.isna(v)


def test_place_in_hex_and_compare(client):
    s = client.get("/score", params={"lat": NARIMANOV[0], "lon": NARIMANOV[1]}).json()
    h = client.get(f"/hex/{s['h3_id']}").json()
    assert h["place"]["title"]
    c = client.get("/compare", params={"a": f"{NARIMANOV[0]},{NARIMANOV[1]}", "b": f"{MASAZIR[0]},{MASAZIR[1]}"}).json()
    assert c["a"]["place"] == s["place"] and c["b"]["place"]["title"]
    assert "near_place" in s and isinstance(s["near_place"], str)

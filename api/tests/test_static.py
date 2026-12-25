import json
import os
import random
import re
import shutil
import subprocess
from pathlib import Path

import h3
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.main import app, get_store, weight_profiles
from api.store import AGG_MIN_CELLS, COMPONENTS, LEVELS, Store

WEB = Path(__file__).resolve().parents[2] / "web"
NODE = shutil.which("node")
MANIFEST = WEB / "public" / "data" / "manifest.json"
TOL = 0.1 + 1e-9
QUERIES = ["nərim", "28 May", "gənclik", "Xırdalan", "Hökməli", "Masazır", "avtovagzal", "Nizami küçəsi", "nizami", "bakı", "Yasamal rayonu", "masazir qəsəbəsi",
           "Нариманов", "бинагади", "sahil", "ab", "8 noyabr prospekti", "Tbilisi prospekti 34", "məktəb 6", "hospital", "zığ", "əhmədli metro", "xyzqwv", "Heydər Əliyev",
           "ag seher", "Ağ Şəhər bulvarı", "NƏSİMİ", "İçərişəhər", "icheri sheher", "20 yanvar metrosunun yanındakı uzun bir ünvan axtarışı"]

pytestmark = pytest.mark.skipif(not NODE or not (WEB / "node_modules" / "h3-js").exists(), reason="node və web/node_modules lazımdır")


@pytest.fixture(scope="module")
def store():
    s = Store()
    if s.agg is None:
        pytest.skip("Statik data yalnız res 10 üçündür")
    return s


@pytest.fixture(scope="module")
def request_data(store):
    rnd = random.Random(10)
    profiles = [p["weights"] for p in weight_profiles(store)]
    labels = sorted({x for x in store.search_cols["label"] if x})
    queries = list(QUERIES)
    while len(queries) < 100:
        label = rnd.choice(labels)
        n = rnd.randint(3, max(3, len(label)))
        q = label[:n].strip()
        if rnd.random() < 0.3 and len(q) > 4:
            i = rnd.randrange(1, len(q))
            q = q[:i] + q[i + 1:]
        if len(q) >= 2:
            queries.append(q)
    res = np.flatnonzero(store.residential)
    rows = [*rnd.sample(res.tolist(), 150), *rnd.sample(np.flatnonzero(~store.residential).tolist(), 40)]
    points = [{"lat": round(float(store.lat[i]) + rnd.uniform(-6e-4, 6e-4), 6), "lon": round(float(store.lon[i]) + rnd.uniform(-6e-4, 6e-4), 6)} for i in rows]
    points += [{"lat": round(rnd.uniform(40.30, 40.47), 6), "lon": round(rnd.uniform(49.70, 50.05), 6)} for _ in range(7)]
    hidden = np.flatnonzero(store.nonres).tolist()
    rnd2 = random.Random(5)
    points[150:150 + min(15, len(hidden))] = [{"lat": round(float(store.lat[i]), 6), "lon": round(float(store.lon[i]), 6)} for i in rnd2.sample(hidden, min(15, len(hidden)))]
    points += [{"lat": 41.2, "lon": 48.0}, {"lat": 40.379862, "lon": 49.848636}, {"lat": 40.3925, "lon": 49.8195}]
    for i, p in enumerate(points):
        p["weights"] = {} if i % 2 else profiles[1 + i % 3]
    return {"profiles": profiles, "points": points, "queries": queries}


@pytest.fixture(scope="module")
def static(store, request_data, tmp_path_factory):
    assert json.loads(MANIFEST.read_text())["info"]["computed_at"] == store.computed_at, "web/public/data köhnədir: pipeline/12_static.py-ı işlədin"
    d = tmp_path_factory.mktemp("parity")
    (d / "in.json").write_text(json.dumps(request_data))
    run = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "scripts/parity.mjs", str(d / "in.json"), str(d / "out.json")],
                         cwd=WEB, capture_output=True, text=True, timeout=300, env={**os.environ, "NODE_NO_WARNINGS": "1"})
    assert run.returncode == 0, run.stderr[-3000:]
    print(run.stdout)
    return json.loads((d / "out.json").read_text())


@pytest.fixture(scope="module")
def client(store):
    app.dependency_overrides[get_store] = lambda: store
    yield TestClient(app)
    app.dependency_overrides.clear()


def unpack(rows):
    return {r[0]: r[1:] for r in rows}


def compare(ids, final, level, S, ends, got):
    assert len(got) == len(ids)
    rows = [got[h3.int_to_str(int(x))] for x in ids]
    diff = np.abs(np.array([r[0] for r in rows], dtype=float) - final)
    assert diff.max() <= TOL, f"maks. fərq {diff.max()}"
    assert [r[1] for r in rows] == [LEVELS[v] for v in level]
    keys = list(COMPONENTS)
    for j, want in ((2, ends[0]), (3, ends[1])):
        bad = [i for i, (r, k) in enumerate(zip(rows, want)) if r[j] != k and abs(S[i][keys.index(r[j])] - S[i][keys.index(k)]) > 1e-9]
        assert not bad
    return diff


def test_every_residential_hex_matches_api(store, request_data, static):
    rows = np.flatnonzero(store.residential)
    for w, got in zip(request_data["profiles"], static["fine"], strict=True):
        final = store.final_scores(rows, w)[0]
        compare(store.ids[rows], final, store.level[rows], store.S[rows], store.extremes(store.S[rows], w), unpack(got))


def test_res9_aggregate_matches_api_with_custom_weights(store, request_data, static):
    a = store.agg
    p = np.flatnonzero(a["n"] >= AGG_MIN_CELLS)
    for w, got in zip(request_data["profiles"], static["coarse"], strict=True):
        compare(a["ids"][p], store.parent_scores(p, w), a["level"][p], a["S"][p], store.extremes(a["S"][p], w), unpack(got))


def test_explanations_match(store, static):
    rows = np.flatnonzero(store.residential | store.nonres)
    assert len(static["explanations"]) == len(rows)
    bad = [i for i in rows if static["explanations"][h3.int_to_str(int(store.ids[i]))] != [x.replace("-0.00", "0.00") for x in store.explanations(i)]]
    assert not bad


def close(a, b, path=""):
    if isinstance(a, dict):
        assert isinstance(b, dict) and a.keys() == b.keys(), f"{path}: {a} != {b}"
        for k in a:
            close(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            close(x, y, f"{path}[{i}]")
    elif isinstance(a, float) or isinstance(b, float):
        tol = 1e-6 if re.search(r"lat|lon|coordinates", path) else TOL
        assert abs(a - b) <= tol, f"{path}: {a} != {b}"
    else:
        assert a == b, f"{path}: {a!r} != {b!r}"


def test_points_match_api(client, request_data, static):
    assert len(request_data["points"]) == 200
    for p, got in zip(request_data["points"], static["scores"], strict=True):
        params = {"lat": p["lat"], "lon": p["lon"], **{f"w_{k}": v for k, v in p["weights"].items()}}
        want = client.get("/score", params=params).json()
        want.pop("near_place", None)
        for k in ("industry_m", "train", "bus_gap", "bus_line", "heat_near_industry"):
            got.pop(k, None)
        close(want, got, f"{p['lat']},{p['lon']}")


def test_searches_match_api(client, request_data, static):
    assert len(request_data["queries"]) == 100
    for q, got in zip(request_data["queries"], static["searches"], strict=True):
        want = client.get("/search", params={"q": q, "limit": 8}).json()["results"]
        for r in want:
            r.pop("match_score")
        close(want, got, q)


def test_no_stale_files():
    m = json.loads(MANIFEST.read_text())
    want = {"manifest.json", *(f"{k}-{m[k]}.json" for k in ("agg", "scores", "cover", "finder", "layers", "nonres") if k in m), *(f"r10/{k[:7]}-{v[0]}.json" for k, v in m["r10"].items())}
    root = MANIFEST.parent
    assert {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()} == want
    assert list(m["labels"]) == list(COMPONENTS)

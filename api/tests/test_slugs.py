import json
import subprocess
import sys
from pathlib import Path

import pytest
from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
import slugs as S  # noqa: E402

SERVER = ROOT / "web" / "server-data"
X, Y = 400_000, 4_470_000


def unit(slug, osm, shape=(0, 0, 1000, 1000), page=True, raion="sabuncu"):
    g = shape if isinstance(shape, Point) else box(X + shape[0], Y + shape[1], X + shape[2], Y + shape[3])
    return {"slug": slug, "raion": raion, "label": slug, "kind": "place", "osm": osm, "page": page, "low_share": 0.1, "geometry": g}


def saved(tmp_path, *units):
    _, reg, problems = S.resolve(list(units), {})
    assert not problems
    S.save(reg, tmp_path / "r.geojson")
    return S.load(tmp_path / "r.geojson")


def test_rename_keeps_the_slug(tmp_path):
    reg = saved(tmp_path, unit("bayil-qesebesi", ["r1"]))
    slugs, reg, problems = S.resolve([unit("bayil", ["r1"])], reg)
    assert slugs == ["bayil-qesebesi"] and not problems and not S.redirects(reg)


def test_new_osm_id_with_the_same_border_keeps_the_slug(tmp_path):
    reg = saved(tmp_path, unit("qala", ["w1"]))
    slugs, reg, problems = S.resolve([unit("qala-kendi", ["r9"], (0, 0, 1000, 900))], reg)
    assert slugs == ["qala"] and reg["qala"]["osm"] == ["r9"] and not problems


def test_second_place_with_the_same_name_does_not_change_the_first(tmp_path):
    reg = saved(tmp_path, unit("massiv-1", ["w1"]))
    slugs, _, problems = S.resolve([unit("massiv-1", ["w1"]), unit("massiv-1", ["w2"], (5000, 0, 6000, 1000), raion="xetai")], reg)
    assert slugs == ["massiv-1", "massiv-1-xetai"] and not problems


def test_same_name_somewhere_else_is_not_the_same_place(tmp_path):
    reg = saved(tmp_path, unit("massiv-1", ["w1"]))
    slugs, _, problems = S.resolve([unit("massiv-1", ["w2"], (5000, 0, 6000, 1000))], reg)
    assert slugs == ["massiv-1-sabuncu"] and len(problems) == 1 and problems[0].startswith("massiv-1:")


def test_merged_places_redirect_and_chains_are_flat(tmp_path):
    reg = saved(tmp_path, unit("a", ["w1"]), unit("b", ["w2"], (1000, 0, 1500, 1000)))
    slugs, reg, problems = S.resolve([unit("a", ["w1", "w2"], (0, 0, 1500, 1000))], reg)
    assert slugs == ["a"] and S.redirects(reg) == {"b": "a"} and not problems
    slugs, reg, problems = S.resolve([unit("c", ["w1", "w7"], (0, 0, 2500, 1000))], reg)
    assert slugs == ["a"] and S.redirects(reg) == {"b": "a"} and not problems
    reg["a"]["osm"], reg["c"] = ["w1"], {**reg["a"], "slug": "c", "osm": ["w8"], "geometry": S.slim(box(X, Y, X + 3000, Y + 1000))}
    slugs, reg, problems = S.resolve([unit("c", ["w1", "w8"], (0, 0, 3000, 1000))], reg)
    assert slugs == ["c"] and S.redirects(reg) == {"a": "c", "b": "c"} and not problems


def test_containment_alone_is_not_a_match(tmp_path):
    reg = saved(tmp_path, unit("kicik", ["w1"]), unit("boyuk", ["w2"], (0, 0, 9000, 9000)))
    _, _, problems = S.resolve([unit("boyuk", ["w2"], (0, 0, 9000, 9000))], reg)
    assert len(problems) == 1 and problems[0].startswith("kicik:")
    _, fixed, problems = S.resolve([unit("boyuk", ["w2"], (0, 0, 9000, 9000))], reg, {"kicik": "boyuk"})
    assert S.redirects(fixed) == {"kicik": "boyuk"} and not problems


def test_lost_page_is_reported(tmp_path):
    reg = saved(tmp_path, unit("qala", ["n1"], Point(X, Y)), unit("held", ["w5"], (5000, 0, 6000, 1000), page=False))
    _, _, problems = S.resolve([unit("qala", ["n1"], Point(X, Y), page=False)], reg)
    assert len(problems) == 1 and "etibarlılıq" in problems[0]


def committed(name):
    r = subprocess.run(["git", "show", f"HEAD:web/server-data/{name}"], cwd=ROOT, capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def test_no_known_address_is_lost():
    pages = {u["slug"] for u in json.loads((SERVER / "mehelle.json").read_text())["items"]}
    moved = json.loads((SERVER / "redirects.json").read_text())
    reg = S.load()
    before = committed("mehelle.json")
    if before is None:
        pytest.skip("git tarixçəsi yoxdur")
    known = {u["slug"] for u in before["items"]} | set(committed("redirects.json") or {}) | {s for s, e in reg.items() if e["status"] != "held"}
    lost = {s: moved.get(s) for s in known if s not in pages and moved.get(s) not in pages}
    assert not lost, f"nə səhifə, nə yönləndirmə: {lost}"
    assert not set(moved) & pages
    assert moved == S.redirects(reg)
    assert pages == {s for s, e in reg.items() if e["status"] == "page"}

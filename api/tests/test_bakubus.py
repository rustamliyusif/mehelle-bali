import json
import re
import shutil
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import pytest
import yaml
from shapely.geometry import LineString, box

from api.store import COMPONENTS, blend

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
DATA = ROOT / "data" / "processed"
sys.path.insert(0, str(ROOT / "pipeline"))
bb = import_module("bakubus")
note = import_module("43_bus_note")
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
NODE = shutil.which("node")
UTM = 32639
X, Y = 400_000, 4_470_000
FAKE = "Uydurma Dayanacaq"


def degrees(points):
    p = gpd.GeoSeries.from_xy(*zip(*points), crs=UTM).to_crs(4326)
    return [(round(a, 6), round(b, 6)) for a, b in zip(p.y, p.x)]


def csv_file(points, kinds=None, ids=None) -> bytes:
    rows = [f"{(ids or range(1, 999))[i]},{FAKE} {i},000{i},{lon},{lat},{(kinds or ['Yol Nişanı'] * len(points))[i]}" for i, (lat, lon) in enumerate(degrees(points))]
    return ("\ufeffID,AD,ID,LONGITUDE,LATITUDE,Tip\n" + "\n".join(rows) + "\n").encode()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    (raw / "poi").mkdir(parents=True)
    gpd.GeoDataFrame({"element": ["node"], "id": [1], "source": ["osm"]}, geometry=gpd.GeoSeries.from_xy([X], [Y], crs=UTM).to_crs(4326)).to_parquet(raw / "poi" / "bus_stop.parquet")
    gpd.GeoDataFrame(geometry=[box(X - 5000, Y - 5000, X + 5000, Y + 5000)], crs=UTM).to_file(raw / "coverage.gpkg")
    monkeypatch.setattr(bb, "ROOT", tmp_path)
    monkeypatch.setattr(bb, "RAW", raw)
    monkeypatch.setattr(bb, "TMP", tmp_path / "data" / "tmp" / "bakubus")
    monkeypatch.setattr(bb, "FILE", tmp_path / "data" / "tmp" / "bakubus" / "stops.csv")
    monkeypatch.setitem(bb.BC, "min_rows", 3)
    monkeypatch.setenv("MB_BAKUBUS", "1")
    return tmp_path


POINTS = [(X + 30, Y), (X + 900, Y), (X + 905, Y), (X + 1500, Y), (X + 2000, Y), (X + 9000, Y), (X + 960, Y)]
KINDS = ["Yol Nişanı", "Yol Nişanı", "BNA Yeni Pavilion", "Təklif", "Köşk", "Yol Nişanı", "Yol Nişanı"]


def test_rules_and_output(repo, monkeypatch, capsys):
    monkeypatch.setattr(bb, "download", lambda: csv_file(POINTS, KINDS))
    bb.fetch()
    stats = bb.merge()
    assert stats == {"rows": 7, "proposed": 1, "bad_coordinates": 0, "same_id": 0, "outside": 1, "repeated": 1, "known": 1, "new": 3}
    assert bb.merge() == stats
    g = gpd.read_parquet(repo / "data/raw/poi/bus_stop.parquet")
    assert g["source"].tolist() == ["osm"] + ["bakubus"] * 3 and set(g.columns) == {"element", "id", "source", "geometry"}
    log = capsys.readouterr().out
    assert FAKE not in log and not re.search(r"\d+\.\d{3,}", log)
    bb.clean()
    assert not bb.TMP.exists() and gpd.read_parquet(repo / "data/raw/poi/bus_stop.parquet")["source"].tolist() == ["osm"]


def test_repeated_ids_and_bad_numbers():
    d = bb.table(csv_file(POINTS[1:3] + POINTS[4:5], ids=[7, 8, 7]).replace(b"49.", b"x", 1))
    pts, stats = bb.new_stops(d, gpd.GeoSeries.from_xy([X], [Y], crs=UTM), box(-180, -90, 180, 90))
    assert stats["bad_coordinates"] == 1 and stats["new"] == len(pts) == 2


def test_off_changes_nothing(repo, monkeypatch):
    path = repo / "data/raw/poi/bus_stop.parquet"
    before = path.read_bytes()
    monkeypatch.setenv("MB_BAKUBUS", "0")
    monkeypatch.setattr(bb, "download", lambda: pytest.fail("açar bağlı olanda yükləmə olmamalıdır"))
    bb.fetch()
    assert bb.merge() is None
    bb.clean()
    assert path.read_bytes() == before
    assert note.with_method("heat_fill,noise_mean", False) == "heat_fill,noise_mean"


def test_switch_follows_config(monkeypatch):
    monkeypatch.delenv("MB_BAKUBUS", raising=False)
    for value in (True, False):
        monkeypatch.setitem(bb.CFG, "bakubus_stops", value)
        assert bb.enabled() is value
    assert isinstance(CFG["bakubus_stops"], bool)


@pytest.mark.parametrize("body", [b"<html></html>", b"", csv_file(POINTS[:2]), csv_file(POINTS).replace(b"LATITUDE", b"ENLIK")])
def test_broken_file_stops_the_pipeline(repo, monkeypatch, body):
    monkeypatch.setattr(bb, "download", lambda: body)
    with pytest.raises(SystemExit) as e:
        bb.fetch()
    assert "Pipeline dayandırıldı" in str(e.value) and FAKE not in str(e.value) and not bb.FILE.exists()


def test_failed_download_stops_the_pipeline(repo, monkeypatch):
    def refuse(*a, **k):
        raise bb.requests.ConnectionError("https://data-storage.example/imza")

    monkeypatch.setattr(bb.requests, "get", refuse)
    with pytest.raises(SystemExit) as e:
        bb.fetch()
    assert "yüklənmədi" in str(e.value) and "imza" not in str(e.value)
    with pytest.raises(SystemExit):
        bb.merge()


def test_leak_check(repo, monkeypatch):
    monkeypatch.setitem(bb.BC, "leak_tolerance", 0)
    d = bb.table(csv_file(POINTS))
    lat, lon = d.loc[1, ["lat", "lon"]]
    (repo / "docs").mkdir()
    (repo / "docs" / "a.md").write_text("Koordinat 40.12345, 49.98765")
    assert bb.leaks(d, repo) == {}
    (repo / "docs" / "a.md").write_text(f"| {lat:.5f}, {lon:.5f} |")
    (repo / "web/public/data").mkdir(parents=True)
    (repo / "web/public/data/a.json").write_text(json.dumps({"c": [lon, lat]}))
    (repo / "data/processed").mkdir(parents=True)
    pd.DataFrame({"lat": [lat], "lon": [lon]}).to_parquet(repo / "data/processed/a.parquet")
    assert set(bb.leaks(d, repo)) == {"docs/a.md", "web/public/data/a.json", "data/processed/a.parquet"}
    bb.TMP.mkdir(parents=True)
    bb.FILE.write_bytes(csv_file(POINTS))
    with pytest.raises(SystemExit) as e:
        bb.check()
    assert str(lat) not in str(e.value)


def test_temporary_files_stay_out_of_git_cache_and_artifacts():
    for p in ("data/tmp/bakubus/stops.csv", "data/raw/poi/bus_stop.parquet"):
        assert subprocess.run(["git", "check-ignore", "-q", p], cwd=ROOT).returncode == 0
        assert not subprocess.run(["git", "ls-files", p], cwd=ROOT, capture_output=True, text=True).stdout
    assert bb.BC["dataset"] not in yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())["opendata"]["datasets"]
    for f in (ROOT / ".github" / "workflows").glob("*.yml"):
        for job in yaml.safe_load(f.read_text())["jobs"].values():
            for s in job["steps"]:
                if "cache" in s.get("uses", "") or "artifact" in s.get("uses", ""):
                    for p in str(s["with"].get("path", "")).split():
                        assert p not in ("data", "data/", "data/raw", "data/raw/") and not p.startswith(("data/tmp", "data/raw/poi")), f"{f.name}: {p}"


def test_workflow_order():
    steps = yaml.safe_load((ROOT / ".github/workflows/data-pipeline.yml").read_text())["jobs"]["pipeline"]["steps"]
    at = {s.get("name"): i for i, s in enumerate(steps)}
    order = ["Fetch BakuBus stops", "25 use enriched places", "Merge BakuBus stops", "03 access", "06 final", "43 bus line note", "12 static site data", "Tests", "BakuBus leak check", "Remove BakuBus stops", "Upload results", "Commit results"]
    assert [at[k] for k in order] == sorted(at[k] for k in order)
    assert steps[at["Remove BakuBus stops"]]["if"] == "always()"
    assert "steps.leak.outcome == 'success'" in steps[at["Upload results"]]["if"]
    assert not any(steps[at[k]].get("continue-on-error") for k in order[:9])


def test_a_new_stop_never_lowers_the_score():
    s4 = import_module("04_scores")
    rng = np.random.default_rng(7)
    n, sc = 20_000, CFG["scores"]
    s = rng.uniform(0, 100, (n, len(COMPONENTS)))
    s[rng.random((n, len(COMPONENTS))) < 0.1] = np.nan
    j = list(COMPONENTS).index("transport")
    old, new = pd.Series(rng.uniform(0, 60, n)), pd.Series(rng.uniform(0, 60, n))
    metro = rng.uniform(0, 100, n)
    w = np.where(np.isnan(s), 0, np.array([CFG["final"]["weights"][k] for k in COMPONENTS], dtype=float))
    w[:, j] = CFG["final"]["weights"]["transport"]
    out = []
    for bus in (old, np.minimum(old, new)):
        s[:, j] = np.maximum(metro, s4.time_score(bus, sc["decay_tau_min"]["bus_stop"]) * sc["transport"]["bus_factor"])
        out.append(np.round(blend(s, w, CFG["final"]["weakest"]), 1))
    assert (out[1] - out[0]).min() >= 0


def test_gap_closes_with_a_new_stop(tmp_path, monkeypatch):
    gaps = note.gaps
    cells = [h3.latlng_to_cell(la, lo, 10) for la, lo in degrees([(X + 1000, Y), (X + 1000, Y + 3000)])]
    ll = np.array([h3.cell_to_latlng(c) for c in cells])
    store = SimpleNamespace(residential=np.array([True, True]), ids=np.array([h3.str_to_int(c) for c in cells], dtype=np.uint64), lat=ll[:, 0], lon=ll[:, 1], region_of=lambda i: "Bakı")
    lines = gpd.GeoDataFrame({"name": ["1"]}, geometry=[LineString([(X, Y), (X + 2000, Y)])], crs=UTM)
    gpd.GeoDataFrame({"highway": ["primary"]}, geometry=[LineString([(X, Y), (X + 2000, Y)])], crs=UTM).to_parquet(tmp_path / "road.parquet")
    monkeypatch.setattr(gaps, "RAW", tmp_path)
    monkeypatch.setattr(gaps, "walk_metres", lambda p, s: np.array([s.distance(x).min() for x in p]))
    counts = []
    for x in (X - 3000, X + 1100):
        gpd.GeoDataFrame(geometry=gpd.GeoSeries.from_xy([x], [Y], crs=UTM)).to_parquet(tmp_path / "stops.parquet")
        g = gaps.measure(store, lines, tmp_path / "stops.parquet")[1]
        counts.append(g["h3_id"].tolist())
        assert not g["fast"].any()
    assert counts == [[cells[0]], []]


def test_sources_text():
    base = "OSM (x); relyef Copernicus; sərhəd geoBoundaries"
    on = note.with_sources(base, True)
    assert on == f"OSM (x); relyef Copernicus; {note.LINES}; {note.STOPS}; sərhəd geoBoundaries"
    assert note.with_sources(on, True) == on and note.STOPS not in note.with_sources(on, False)
    assert note.with_method(note.with_method("a,b", True), True) == "a,b,bakubus_stops" and note.with_method("a,bakubus_stops", False) == "a"


@pytest.mark.skipif(not NODE, reason="node lazımdır")
def test_card_and_page_texts():
    code = "import { BUS_LINE_TEXT, BUS_LINE_SHORT, citySources } from './src/lib/region.ts'; console.log(JSON.stringify([BUS_LINE_TEXT, BUS_LINE_SHORT, citySources('a; b; sərhəd c')]))"
    run = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", code], cwd=WEB, capture_output=True, text=True, timeout=60)
    long, short, city = json.loads(run.stdout)
    assert long == "Yaxınlıqdan avtobus xətti keçir, amma datamızda yaxın dayanacaq yoxdur. Nəqliyyat balı real vəziyyətdən aşağı ola bilər."
    assert "real vəziyyətdən aşağı ola bilər" in short and city == "a; b; sərhəd OpenStreetMap"


@pytest.mark.skipif(not (DATA / "bus_note.parquet").exists(), reason="qeyd hələ hesablanmayıb")
def test_note_in_static_files():
    d = pd.read_parquet(DATA / "bus_note.parquet")
    final = pd.read_parquet(DATA / "06_final.parquet", columns=["h3_id", "is_residential", "sources", "methods"])
    assert list(d.columns) == ["h3_id"] and set(d["h3_id"]) <= set(final.loc[final["is_residential"], "h3_id"])
    manifest = json.loads((WEB / "public/data/manifest.json").read_text())
    shown = sum(sum(json.loads((WEB / f"public/data/r10/{k[:7]}-{v[0]}.json").read_text())["facts"].get("busLine", [])) for k, v in manifest["r10"].items())
    pages = json.loads((WEB / "server-data" / "mehelle.json").read_text())
    assert shown == pages["bus_note"] == len(d)
    assert all(u["bus_line"] > CFG["places"]["bus_line_share"] for u in pages["items"] if "bus_line" in u)
    text = final["sources"].iloc[0]
    assert note.LINES in text and (note.STOPS in text) == ("bakubus_stops" in final["methods"].iloc[0].split(","))

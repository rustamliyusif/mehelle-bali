import gzip
import json
import os
import random
import shutil
import subprocess
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
DATA = ROOT / "data" / "processed"
NODE = shutil.which("node")
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
FINDER = CFG["finder"]
COMPONENTS = ["transport", "education", "daily", "green", "noise", "heat"]
CITY = "sumqayit"
MINUTES = {"metro": "metro_min", "bus": "bus_stop_min", "school": "school_min", "kindergarten": "kindergarten_min",
           "market": "market_min", "pharmacy": "pharmacy_min", "clinic": "clinic_min", "park": "park_large_min",
           "university": "university_min", "hospital": "hospital_min"}
METERS = {"sea": "coastline_m", "industry": "industrial_m"}
SCORES = {"quiet": "noise_score", "green": "green_score", "heat": "heat_score"}
MAX_GZIP = 500_000

pytestmark = pytest.mark.skipif(not NODE or not (WEB / "node_modules" / "h3-js").exists(), reason="node və web/node_modules lazımdır")


def shown(v: pd.Series) -> pd.Series:
    return np.floor(v.map(lambda x: round(x, 1)) + 0.5)


def blend(d: pd.DataFrame, w: dict) -> pd.Series:
    s = d[[f"{c}_score" for c in COMPONENTS]].round(1).to_numpy(float)
    k = np.array([w[c] for c in COMPONENTS], float)
    use = ~np.isnan(s) & (k > 0)
    mean = np.where(use, s * k, 0).sum(1) / np.where(use, k, 0).sum(1)
    low = np.sort(np.where(use, s, np.inf), axis=1)[:, : CFG["final"]["weakest"]["n"]]
    low = np.nanmean(np.where(np.isinf(low), np.nan, low), axis=1)
    share = CFG["final"]["weakest"]["share"]
    return pd.Series((1 - share) * mean + share * low, index=d.index)


def checks(d: pd.DataFrame, rules: dict, weights: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    ok, gap = {}, {}
    none = pd.Series(False, index=d.index)
    for k, v in rules["limits"].items():
        if k in MINUTES:
            m = d[MINUTES[k]]
            ok[k], gap[k] = m.notna() & (np.rint(m.fillna(999)).clip(lower=1) <= v), none
        elif k in METERS:
            m = d[METERS[k]]
            ok[k], gap[k] = (m <= v) if k == "sea" else (m >= v), none
        else:
            s = blend(d, weights) if k == "min" else d[SCORES[k]]
            ok[k], gap[k] = shown(s) >= v, s.isna()
    if rules["raions"]:
        ok["raion"], gap["raion"] = d["raion_id"].isin(rules["raions"]), none
    if rules["hideEstimates"]:
        ok["est"], gap["est"] = ~d["reliability"].isin(CFG["final"]["reliability"]["estimate_levels"]), none
    return pd.DataFrame(ok), pd.DataFrame(gap)


def effective(rules: dict) -> dict:
    if rules["raions"] != [CITY]:
        return rules
    return {**rules, "limits": {k: v for k, v in rules["limits"].items() if k != "metro"}}


def pairs(sets: list, got: dict):
    return [({**q, "rules": effective(q["rules"])}, g) for q, g in zip(sets, got["sets"], strict=True)]


@pytest.fixture(scope="module")
def cells():
    d = pd.read_parquet(DATA / "06_final.parquet", columns=["h3_id", "is_residential", "reliability", "heat_estimated", *[f"{c}_score" for c in COMPONENTS]])
    d = d[d["is_residential"]].merge(pd.read_parquet(DATA / "03_access.parquet", columns=["h3_id", *[c for c in MINUTES.values() if c not in ("university_min", "hospital_min")]]), on="h3_id")
    d = d.merge(pd.read_parquet(DATA / "14_layers.parquet"), on="h3_id")
    units = pd.read_parquet(DATA / "places.parquet")
    d = d.merge(pd.read_parquet(DATA / "place_cells.parquet"), on="h3_id").set_index("h3_id")
    d["raion_id"] = units["slug"].str.removesuffix("-rayonu").reindex(d["raion"]).to_numpy()
    return d


@pytest.fixture(scope="module")
def sets(cells):
    rnd = random.Random(20)
    default = CFG["final"]["weights"]
    raions = sorted(cells["raion_id"].unique())
    out = [{"rules": {"limits": p["rules"], "raions": [], "hideEstimates": False}, "weights": default} for p in FINDER["profiles"]]
    for i in range(20):
        keys = rnd.sample([*MINUTES, *METERS, *SCORES, "min"], rnd.randint(1, 5))
        limits = {k: rnd.choice(FINDER["minutes"]) if k in MINUTES else rnd.choice(FINDER["distances"][k]) if k in METERS else rnd.randrange(20, 85, 5) for k in keys}
        weights = default if i % 2 else {c: rnd.randrange(0, 100, 5) or 1 for c in COMPONENTS}
        out.append({"rules": {"limits": limits, "raions": rnd.sample(raions, rnd.choice([0, 0, 1, 3])), "hideEstimates": rnd.random() < 0.3}, "weights": weights})
    every = {**{k: 20 for k in MINUTES}, "sea": 5000, "industry": 300, "quiet": 5, "green": 5, "heat": 5, "min": 5}
    out.append({"rules": {"limits": every, "raions": raions[:-1], "hideEstimates": True}, "weights": default})
    out.append({"rules": {"limits": {"sea": 500, "metro": 5, "industry": 2000}, "raions": [], "hideEstimates": False}, "weights": default})
    out.append({"rules": {"limits": {"metro": 5, "quiet": 95, "green": 95, "heat": 90}, "raions": [], "hideEstimates": False}, "weights": default})
    if CITY in raions:
        for limits in [*(p["rules"] for p in FINDER["profiles"]), {"metro": 5}, {"metro": 5, "quiet": 95, "green": 95}]:
            out.append({"rules": {"limits": limits, "raions": [CITY], "hideEstimates": False}, "weights": default})
        out.append({"rules": {"limits": {"metro": 10, "bus": 5}, "raions": [CITY, "nesimi"], "hideEstimates": False}, "weights": default})
    return out


@pytest.fixture(scope="module")
def got(sets, tmp_path_factory):
    d = tmp_path_factory.mktemp("finder")
    (d / "in.json").write_text(json.dumps({"sets": sets}))
    run = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "scripts/finder-parity.mjs", str(d / "in.json"), str(d / "out.json")],
                         cwd=WEB, capture_output=True, text=True, timeout=120, env={**os.environ, "NODE_NO_WARNINGS": "1"})
    assert run.returncode == 0, run.stderr[-3000:]
    print(run.stdout)
    return json.loads((d / "out.json").read_text())


def test_same_hexes(cells, got):
    assert sorted(got["all"]) == sorted(cells.index)


def test_matches_and_missing(cells, sets, got):
    for q, g in pairs(sets, got):
        ok, gap = checks(cells, q["rules"], q["weights"])
        want = set(cells.index[ok.all(axis=1)])
        assert set(g["ids"]) == want, (q, len(want), len(g["ids"]), cells.loc[sorted(want ^ set(g["ids"]))[:3]].T.to_string())
        assert g["cells"] == int(ok.all(axis=1).sum())
        assert g["missing"] == int(((ok | gap).all(axis=1) & gap.any(axis=1)).sum()), q


def test_areas_are_connected_and_ranked(cells, sets, got):
    for q, g in pairs(sets, got):
        left = set(g["ids"])
        final = blend(cells.loc[g["ids"]], q["weights"]).round(1) if g["ids"] else None
        parts = 0
        while left:
            stack, parts = [left.pop()], parts + 1
            while stack:
                near = set(h3.grid_disk(stack.pop(), 1)) & left
                left -= near
                stack.extend(near)
        assert g["areas"] >= parts
        assert len(g["top"]) == min(FINDER["top"], g["areas"])
        big = [a["score"] for a in g["top"] if a["cells"] >= FINDER["small_cells"]]
        assert big == sorted(big, reverse=True)
        for a in g["top"]:
            assert a["id"] in set(g["ids"])
            assert final[a["id"]] >= a["score"] - 0.11
            if a["cells"] == 1:
                assert a["heatEstimated"] == bool(cells.loc[a["id"], "heat_estimated"])
            if a["heatEstimated"]:
                assert "heat" not in {s["key"] for s in a["strengths"]}
            for r in a["reasons"]:
                limit = q["rules"]["limits"][r["key"]]
                assert r["hi"] <= limit if r["key"] in {*MINUTES, "sea"} else r["lo"] >= limit - 0.51


def test_relax_opens_the_most(cells, sets, got):
    empty = 0
    for q, g in pairs(sets, got):
        if g["cells"]:
            assert g["relax"] is None
            continue
        empty += 1
        opens = {}
        for final_step in (False, True):
            for k in [*q["rules"]["limits"], *(["raion"] if q["rules"]["raions"] else []), *(["est"] if q["rules"]["hideEstimates"] else [])]:
                limits = dict(q["rules"]["limits"])
                old = limits.pop(k, None)
                if old is not None and not final_step:
                    steps = FINDER["distances"].get(k, FINDER["minutes"])
                    softer = next((m for m in steps if m > old), None) if k in MINUTES or k == "sea" else next((m for m in steps[::-1] if m < old), None) if k == "industry" else (old - FINDER["relax_score"] if old - FINDER["relax_score"] >= 5 else None)
                    if softer is not None:
                        limits[k] = softer
                rules = {"limits": limits, "raions": [] if k == "raion" else q["rules"]["raions"], "hideEstimates": k != "est" and q["rules"]["hideEstimates"]}
                ok, _ = checks(cells, rules, q["weights"])
                opens[k] = int(ok.all(axis=1).sum()) if len(ok.columns) else len(cells)
            if any(opens.values()):
                break
        assert (g["relax"] or {"opens": 0})["opens"] == max(opens.values()), q
        if g["relax"]:
            assert opens[g["relax"]["key"]] == g["relax"]["opens"]
    assert empty


def test_file_is_small():
    m = json.loads((WEB / "public" / "data" / "manifest.json").read_text())
    f = WEB / "public" / "data" / f"finder-{m['finder']}.json"
    assert len(gzip.compress(f.read_bytes(), 9)) < MAX_GZIP

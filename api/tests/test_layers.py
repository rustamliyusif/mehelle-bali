import gzip
import json
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "processed"
PUBLIC = ROOT / "web" / "public" / "data"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def test_layer_file_matches_the_table():
    m = json.loads((PUBLIC / "manifest.json").read_text())
    path = PUBLIC / f"layers-{m['layers']}.json"
    assert len(gzip.compress(path.read_bytes(), 9)) < 150_000
    f, agg = json.loads(path.read_text()), json.loads((PUBLIC / f"agg-{m['agg']}.json").read_text())
    ids, at, pos, i = [], 0, 0, 0
    for g, count in zip(agg["groups"], agg["count"]):
        pos = 0
        for _ in range(count):
            pos += agg["pos"][i]
            parent = h3.child_pos_to_cell(g, m["aggResolution"], pos)
            ids += [h3.child_pos_to_cell(parent, m["resolution"], DIGITS.index(c)) for c in f["child"][at: at + agg["n"][i]]]
            at += agg["n"][i]
            i += 1
    d = pd.read_parquet(DATA / "14_layers.parquet").set_index("h3_id").loc[ids]
    v = {k: np.array([DIGITS.index(c) for c in f[k]]) for k in ("tree", "sea", "industry")}
    assert len(ids) == len(v["sea"]) == m["info"]["residential"]
    assert (v["sea"] == np.minimum(np.ceil(d["coastline_m"] / 100), 63)).all()
    assert (v["industry"] == np.minimum(np.floor(d["industrial_m"] / 100), 63)).all()
    assert (np.abs(v["tree"] - np.minimum(d["tree_pct"].fillna(0), 63)) <= 0.5).all()


def test_terrain_models_agree_on_metro_time():
    acc = pd.read_parquet(DATA / "03_access.parquet", columns=["h3_id", "metro_dem_diff"])
    res = pd.read_parquet(DATA / "06_final.parquet", columns=["h3_id", "is_residential"])
    d = acc.merge(res[res["is_residential"]], on="h3_id")["metro_dem_diff"]
    assert d.notna().all()
    assert (d < CFG["slope"]["max_diff_min"]).mean() >= CFG["slope"]["min_share"]


def test_layers_do_not_enter_the_score():
    assert set(CFG["final"]["weights"]) == {"transport", "education", "daily", "green", "noise", "heat"}
    cols = pd.read_parquet(DATA / "06_final.parquet").columns
    assert not {"tree_pct", "coastline_m", "industrial_m", "university_min", "hospital_min"} & set(cols)

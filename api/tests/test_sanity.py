import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from api.store import COMPONENTS, CONFIG_PATH, DATA_DIR, Store

ROOT = Path(__file__).resolve().parents[2]
CFG = yaml.safe_load(CONFIG_PATH.read_text())
SC = CFG["scores"]

need_final = pytest.mark.skipif(not (DATA_DIR / "06_final.parquet").exists(), reason="06_final.parquet yoxdur")
need_access = pytest.mark.skipif(
    not (DATA_DIR / "03_access.parquet").exists() or not (DATA_DIR / "04_scores.parquet").exists(),
    reason="03_access/04_scores yoxdur: pipeline/03–04 işlədin",
)


def load_scores_module():
    spec = importlib.util.spec_from_file_location("scores04", ROOT / "pipeline" / "04_scores.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def store():
    return Store()


@pytest.fixture(scope="module")
def final():
    return pd.read_parquet(DATA_DIR / "06_final.parquet")


def test_time_score_never_increases_with_walk_time():
    mod = load_scores_module()
    t = pd.Series(np.linspace(0, 70, 701))
    s = mod.time_score(t, SC["metro"]["full_min"], SC["metro"]["zero_min"])
    assert (s.diff().dropna() <= 1e-9).all()
    assert s.iloc[0] == 100 and s.iloc[-1] == 0


def test_transport_does_not_drop_when_metro_gets_closer():
    mod = load_scores_module()
    bf = SC["transport"]["bus_factor"]
    metro_min = pd.Series(np.linspace(60, 0, 121))
    for bus_min in [1, 5, 10, 20, 60]:
        metro = mod.time_score(metro_min, SC["metro"]["full_min"], SC["metro"]["zero_min"])
        bus = mod.time_score(pd.Series([bus_min] * len(metro_min)), SC["bus_stop"]["full_min"], SC["bus_stop"]["zero_min"])
        transport = np.maximum(metro, bus * bf)
        assert (np.diff(transport) >= -1e-9).all()


@need_access
def test_transport_monotonic_in_real_data():
    acc = pd.read_parquet(DATA_DIR / "03_access.parquet", columns=["h3_id", "metro_min", "bus_stop_min"])
    sc = pd.read_parquet(DATA_DIR / "04_scores.parquet", columns=["h3_id", "is_residential", "metro_score", "transport_score"])
    d = acc.merge(sc, on="h3_id")
    d = d[d["is_residential"] & d["metro_min"].notna()].sort_values("metro_min")
    worst_by_time = d.groupby("metro_min")["metro_score"].agg(["min", "max"])
    assert (worst_by_time["min"].shift(1).dropna() + 0.05 >= worst_by_time["max"].iloc[1:]).all()
    assert (d["transport_score"] + 0.05 >= d["metro_score"]).all()


@need_final
def test_null_component_does_not_pull_final_to_zero(final):
    r = final[final["is_residential"]]
    cols = [c for c, _ in COMPONENTS.values()]
    w = np.array([CFG["final"]["weights"][k] for k in COMPONENTS], dtype=float)
    missing = r[r[cols].isna().any(axis=1)]
    assert len(missing) > 0
    S = missing[cols].to_numpy(dtype=float)
    W = np.where(np.isnan(S), 0, w)
    expected = np.nansum(np.nan_to_num(S) * W, axis=1) / W.sum(axis=1)
    np.testing.assert_allclose(missing["final_score"], expected, atol=0.06)
    as_zero = (np.nan_to_num(S) * w).sum(axis=1) / w.sum()
    has_signal = expected > 0
    assert (missing["final_score"].to_numpy()[has_signal] > as_zero[has_signal]).all()
    assert (missing["final_score"] >= np.nanmin(S, axis=1) - 0.06).all()
    assert (missing["final_score"] <= np.nanmax(S, axis=1) + 0.06).all()


@need_final
def test_null_component_with_extreme_weight(store):
    rows = np.flatnonzero(store.residential & np.isnan(store.S[:, list(COMPONENTS).index("heat")]))
    assert len(rows) > 0
    w = dict(store.default_weights, heat=100.0)
    f, eff = store.final_scores(rows, w)
    base, _ = store.final_scores(rows, store.default_weights)
    np.testing.assert_allclose(f, base, atol=1e-9)
    assert np.allclose(eff[:, list(COMPONENTS).index("heat")], 0)


@need_final
def test_all_scores_between_0_and_100(final, store):
    cols = [c for c, _ in COMPONENTS.values()] + ["final_score"]
    v = final[cols].to_numpy(dtype=float)
    v = v[~np.isnan(v)]
    assert v.size > 0 and v.min() >= 0 and v.max() <= 100
    rng = np.random.default_rng(9)
    rows = np.flatnonzero(store.residential)
    for _ in range(25):
        w = {k: float(x) for k, x in zip(COMPONENTS, rng.integers(0, 101, len(COMPONENTS)))}
        if sum(w.values()) == 0:
            continue
        f, eff = store.final_scores(rows, w)
        f = f[~np.isnan(f)]
        assert f.min() >= 0 and f.max() <= 100
        assert np.allclose(np.nansum(eff, axis=1), 100)


@need_final
def test_non_residential_has_no_score(final):
    nr = final[~final["is_residential"]]
    assert nr["final_score"].isna().all()
    assert final.loc[final["is_residential"], "final_score"].notna().all()

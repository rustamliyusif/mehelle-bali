import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from api.store import COMPONENTS, CONFIG_PATH, DATA_DIR, Store, blend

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
    for c, tau in SC["decay_tau_min"].items():
        s = mod.time_score(t, tau)
        assert (s.diff().dropna() < 0).all(), c
        assert s.iloc[0] == 100 and 0 < s.iloc[-1] < 100
        assert abs(mod.time_score(pd.Series([tau]), tau).iloc[0] - 100 / np.e) < 1e-9
    assert mod.time_score(pd.Series([np.nan]), 12).iloc[0] == 0


def test_count_score_has_diminishing_returns():
    mod = load_scores_module()
    n = pd.Series(np.arange(0, 41))
    for c, k in SC["count"]["k"].items():
        s = mod.count_score(n, k)
        d = s.diff().dropna()
        assert s.iloc[0] == 0 and s.max() < 100, c
        assert (d > 0).all() and (d.diff().dropna() < 0).all(), c


def test_transport_does_not_drop_when_metro_gets_closer():
    mod = load_scores_module()
    bf = SC["transport"]["bus_factor"]
    metro_min = pd.Series(np.linspace(60, 0, 121))
    for bus_min in [1, 5, 10, 20, 60]:
        metro = mod.time_score(metro_min, SC["decay_tau_min"]["metro"])
        bus = mod.time_score(pd.Series([bus_min] * len(metro_min)), SC["decay_tau_min"]["bus_stop"])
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
    if missing.empty:
        pytest.skip("bütün yaşayış hexagonlarında hər komponent var")
    S = missing[cols].to_numpy(dtype=float)
    W = np.where(np.isnan(S), 0, w)
    expected = blend(S, W, CFG["final"]["weakest"])
    np.testing.assert_allclose(missing["final_score"], expected, atol=0.06)
    as_zero = blend(np.nan_to_num(S), np.tile(w, (len(S), 1)), CFG["final"]["weakest"])
    has_signal = expected > 0
    assert (missing["final_score"].to_numpy()[has_signal] > as_zero[has_signal]).all()
    assert (missing["final_score"] >= np.nanmin(S, axis=1) - 0.06).all()
    assert (missing["final_score"] <= np.nanmax(S, axis=1) + 0.06).all()


@need_final
def test_null_component_with_extreme_weight(store, monkeypatch):
    rows = np.flatnonzero(store.residential)[:500]
    s = store.S.copy()
    s[rows, list(COMPONENTS).index("heat")] = np.nan
    monkeypatch.setattr(store, "S", s)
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


def test_one_bad_component_pulls_final_down():
    wk = CFG["final"]["weakest"]
    w = np.array([CFG["final"]["weights"][k] for k in COMPONENTS], dtype=float)
    good = np.full((1, len(w)), 90.0)
    bad = good.copy()
    bad[0, list(COMPONENTS).index("noise")] = 0.0
    W = np.tile(w, (1, 1))
    on = dict(wk, enabled=True)
    off = dict(wk, enabled=False)
    assert blend(good, W, on)[0] == pytest.approx(90.0)
    plain = blend(bad, W, off)[0]
    pen = blend(bad, W, on)[0]
    assert plain == pytest.approx(90 * (1 - w[list(COMPONENTS).index("noise")] / w.sum()))
    assert pen == pytest.approx((1 - wk["share"]) * plain + wk["share"] * 45.0)
    assert plain - pen >= 5


def test_weakest_ignores_zero_weight_and_null():
    wk = dict(CFG["final"]["weakest"], enabled=True)
    S = np.array([[80.0, 70.0, 60.0, np.nan, 0.0, 50.0]])
    W = np.array([[25.0, 20.0, 20.0, 0.0, 0.0, 10.0]])
    mean = (80 * 25 + 70 * 20 + 60 * 20 + 50 * 10) / 75
    assert blend(S, W, wk)[0] == pytest.approx((1 - wk["share"]) * mean + wk["share"] * 55.0)


@need_final
def test_distribution_targets(final):
    t = CFG["final"]["targets"]
    r = final[final["is_residential"] & final["reliability"].isin(t["population"]["reliability"])]["final_score"]
    assert len(r) > 500
    assert r.quantile(0.9) <= t["p90_max"]
    assert t["median_min"] <= r.median() <= t["median_max"]
    assert (r >= t["top_score"]).mean() * 100 < t["top_max_pct"]


@need_final
def test_weakest_penalty_matches_blend(final, store):
    r = final[final["is_residential"]]
    assert (r["weakest_penalty"] >= 0).all()
    i = store.row(r["h3_id"].iloc[0])
    mean, fin, weak = store.breakdown(i, store.default_weights)
    assert len(weak) == CFG["final"]["weakest"]["n"]
    assert abs((mean - fin) - r["weakest_penalty"].iloc[0]) < 0.06


@need_final
def test_noise_score_takes_worst_source():
    mod = load_scores_module()
    cfg = SC["noise"]
    d = pd.DataFrame({k: [400.0, 50.0] for k in cfg["sources"]})
    first = next(iter(cfg["sources"]))
    d.loc[0, first] = 30.0
    s, src = mod.noise_scores(d, cfg)
    assert src.iloc[0] == first
    assert s.iloc[0] == pytest.approx(100 * (1 - np.exp(-30 / cfg["sources"][first]["tau_m"])))
    assert s.iloc[1] == pytest.approx(min(100 * (1 - np.exp(-50 / v["tau_m"])) for v in cfg["sources"].values()))
    assert (mod.proximity_score(pd.Series(np.linspace(0, 1000, 101)), 100).diff().dropna() > 0).all()


@need_final
def test_validation_group_order(store):
    spec = importlib.util.spec_from_file_location("val09", ROOT / "pipeline" / "09_validation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    oc = mod.order_check(mod.validate(store))
    assert oc["ordered"], oc["median"]
    assert oc["spearman"] > 0

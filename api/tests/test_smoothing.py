import sys
from importlib import import_module
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
sat = import_module("05_satellite")
from gridlib import ring_mean  # noqa: E402

CENTER = h3.latlng_to_cell(40.4005, 49.8515, 10)
IDS = [CENTER, *(c for c in h3.grid_disk(CENTER, 1) if c != CENTER)]


def test_ring_mean_skips_missing_neighbours():
    v = np.array([46.0, 40.0, 42.0, np.nan, np.nan, np.nan, np.nan])
    out = ring_mean(v, IDS, 1)
    assert out[0] == pytest.approx(128 / 3)
    assert np.isnan(out[3:]).all()
    assert np.allclose(ring_mean(v, IDS, 0), v, equal_nan=True)


def test_window_matches_old_cell_area():
    assert sat.smooth_k(0.016) == 1 and sat.smooth_k(0.1118) == 0


def test_one_hot_roof_does_not_zero_heat():
    df = pd.DataFrame({"h3_id": IDS, "is_residential": True, "park_score": 50.0, "ndvi_mean": 0.2, "lst_c_mean": [47.0] + [42.0] * 6})
    one, ring = sat.add_scores(df, 0), sat.add_scores(df, 1)
    assert one["heat_score"].iloc[0] == 0 and ring["heat_score"].iloc[0] > 45
    assert ring["ndvi_score"].iloc[0] == one["ndvi_score"].iloc[0]
    df.loc[1, "is_residential"] = False
    out = sat.add_scores(df, 1)
    assert np.isnan(out["heat_score"].iloc[1]) and out["heat_score"].iloc[0] == ring["heat_score"].iloc[0]

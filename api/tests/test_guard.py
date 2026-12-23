import sys
from importlib import import_module
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
guard = import_module("37_change_guard")
COLS = list(guard.COLS.values())


def frame(n=300, changed=0, noise=80.0):
    d = pd.DataFrame({"h3_id": [f"c{i}" for i in range(n)], "is_residential": True, "raion": None, "place": "Yer", "sources": "OSM", "methods": "", **{c: 50.0 for c in COLS}})
    d.loc[: changed - 1, "transport_score"] = noise if changed else 50.0
    d["final_score"] = guard.final(d[COLS].to_numpy(float)).round(1)
    return d


def run(monkeypatch, tmp_path, changed, **env):
    (tmp_path / "data" / "processed").mkdir(parents=True, exist_ok=True)
    frame().to_parquet(tmp_path / "old.parquet")
    frame(changed=changed).to_parquet(tmp_path / "data" / "processed" / "06_final.parquet")
    monkeypatch.setattr(guard, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["guard", str(tmp_path / "old.parquet")])
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary.md"))
    for k in ("MB_APPROVE_CHANGES", "MB_WILL_COMMIT"):
        monkeypatch.setenv(k, env.get(k, "false"))
    return guard.main()


@pytest.mark.parametrize("changed,env,code", [
    (100, {"MB_WILL_COMMIT": "true"}, 0),
    (101, {"MB_WILL_COMMIT": "true"}, 1),
    (101, {"MB_WILL_COMMIT": "true", "MB_APPROVE_CHANGES": "true"}, 0),
    (101, {}, 0),
])
def test_guard_exit_code(monkeypatch, tmp_path, changed, env, code):
    assert run(monkeypatch, tmp_path, changed, **env) == code


def test_guard_report_names_the_cause(monkeypatch, tmp_path):
    run(monkeypatch, tmp_path, 150, MB_WILL_COMMIT="true")
    s = (tmp_path / "summary.md").read_text()
    assert "HƏDD AŞILIB" in s and "| Nəqliyyat | 150 | 0 |" in s and "approve_changes" in s and "Nəqliyyat 50→80" in s


def test_guard_ignores_small_but_counts_lost_and_new():
    old, new = frame(changed=0), frame(changed=60)
    old.loc[290:, "is_residential"] = False
    new.loc[100:129, "is_residential"] = False
    r = guard.compare(old, new)
    assert (len(r["big"]), r["lost"], r["new"], r["total"], r["moved"]) == (60, 30, 10, 100, False)
    new.loc[130, "final_score"] = None
    r = guard.compare(old, new)
    assert (r["lost"], r["total"], r["moved"]) == (31, 101, True)
    out = guard.report(r, False)
    assert "HƏDD AŞILIB" in out and "| Balı itən | 31 |" in out and "Yeni bal alan, rayonlar: Abşeron rayonu 10" in out
    small = frame()
    small["final_score"] += 5.0
    assert guard.compare(frame(), small)["total"] == 0


def test_overture_release_retries_then_uses_last_known(monkeypatch):
    ov = import_module("01b_overture")
    calls = []

    def limited():
        calls.append(1)
        raise OSError("429")

    monkeypatch.delenv("MB_OVERTURE_RELEASE", raising=False)
    monkeypatch.setattr(ov, "RETRY_S", (0, 0))
    monkeypatch.setattr(ov, "get_latest_release", limited)
    monkeypatch.setattr(ov, "known_release", lambda: "2026-12-16.0")
    assert ov.latest_release() == "2026-12-16.0" and len(calls) == 3
    monkeypatch.setattr(ov, "known_release", lambda: None)
    with pytest.raises(RuntimeError):
        ov.latest_release()

import sys
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
lock = import_module("formula_lock")


def test_formula_is_frozen():
    assert lock.problems() == []


def test_changed_weight_is_reported(monkeypatch):
    now = lock.current()
    now["config"]["final"]["weights"]["heat"] = 11
    monkeypatch.setattr(lock, "current", lambda: now)
    assert lock.problems() == ["config.final.weights.heat: 10 → 11"]


def test_commit_with_trial_switches_is_refused(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["formula_lock.py"])
    monkeypatch.setenv("MB_WILL_COMMIT", "true")
    monkeypatch.setenv("MB_CHANGES", "none")
    assert lock.main() == 1
    monkeypatch.setenv("MB_CHANGES", "")
    assert lock.main() == 0

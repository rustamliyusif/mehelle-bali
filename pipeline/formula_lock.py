import ast
import hashlib
import json
import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "pipeline" / "formula.lock.json"
KEYS = ("walk_speed_kmh", "slope", "h3_resolution", "residential", "park", "changes", "nonresidential", "scores", "final")
SATELLITE = ("n_summers", "months", "scores")
CODE = {
    "pipeline/04_scores.py": ("time_score", "count_score", "mixed_score", "proximity_score", "cluster_filter", "residential_mask", "noise_distance", "noise_scores", "noise_means", "main"),
    "pipeline/05_satellite.py": ("lin", "smooth_k", "add_scores"),
    "pipeline/06_final.py": ("reliability", "hidden", "main"),
    "pipeline/nonres.py": ("kind_of", "evidence", "classify", "apply_manual"),
    "api/store.py": ("blend_parts", "blend"),
}


def digest(file: str, names: tuple[str, ...]) -> dict[str, str]:
    found = {n.name: n for n in ast.parse((ROOT / file).read_text()).body if isinstance(n, ast.FunctionDef)}
    return {f"{file}:{n}": hashlib.sha256(ast.dump(found[n]).encode()).hexdigest()[:16] for n in names}


def current() -> dict:
    cfg = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
    conf = {**{k: cfg[k] for k in KEYS}, "satellite": {k: cfg["satellite"][k] for k in SATELLITE}}
    code = {k: v for file, names in CODE.items() for k, v in digest(file, names).items()}
    return {"config": conf, "code": code}


def flat(d, path: str = "") -> dict:
    if not isinstance(d, dict):
        return {path: d}
    return {a: b for k, v in d.items() for a, b in flat(v, f"{path}.{k}" if path else str(k)).items()}


def problems() -> list[str]:
    old, new = flat(json.loads(LOCK.read_text())["locked"]), flat(json.loads(json.dumps(current(), ensure_ascii=False)))
    return [f"{k}: {old.get(k, 'yox')} → {new.get(k, 'yox')}" for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)]


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--write":
        LOCK.write_text(json.dumps({"version": sys.argv[2], "locked": current()}, ensure_ascii=False, indent=1) + "\n")
        print(f"{LOCK.name}: {sys.argv[2]}")
        return 0
    bad = problems()
    if os.environ.get("MB_WILL_COMMIT") == "true" and os.environ.get("MB_CHANGES", "").strip():
        bad.append("`changes` yalnız commit=false sınağında verilə bilər")
    if bad:
        print("::error title=Düstur kilidi::Düstur və ya çəkilər dondurulmuş versiyadan fərqlənir")
        print("\n".join(f"- {b}" for b in bad))
        print("Dəyişiklik layihə sahibi tərəfindən təsdiqlənibsə: uv run python pipeline/formula_lock.py --write vX.Y")
        return 1
    print(f"Düstur {json.loads(LOCK.read_text())['version']} ilə eynidir")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

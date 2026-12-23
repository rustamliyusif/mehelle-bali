import os
import sys
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent / "config.yaml"
NAMES = ("heat_fill", "poi_fixes", "noise_mean", "nonres_hide")


def active() -> list[str]:
    env = os.environ.get("MB_CHANGES", "").strip()
    if env:
        want = set(NAMES) if env == "all" else {x.strip() for x in env.split(",") if x.strip()} - {"none"}
        if want - set(NAMES):
            raise SystemExit(f"naməlum dəyişiklik: {sorted(want - set(NAMES))}")
        return [n for n in NAMES if n in want]
    cfg = yaml.safe_load(CONFIG.read_text()).get("changes", {})
    return [n for n in NAMES if cfg.get(n)]


def on(name: str) -> bool:
    return name in active()


if __name__ == "__main__":
    print(sys.argv[2] if on(sys.argv[1]) else "")

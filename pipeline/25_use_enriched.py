import json
import shutil
from pathlib import Path

import changes
import poi_fixes

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
SRC = RAW / "enrich"


def main():
    st = json.loads((SRC / "poi_stats.json").read_text())
    added: dict[str, int] = {}
    for by in st["added"].values():
        for k, v in by.items():
            added[k] = added.get(k, 0) + v
    files = sorted((SRC / "rich" / "poi").glob("*.parquet"))
    if {f.stem for f in files} != set(st["base"]):
        raise SystemExit(f"kateqoriyalar tam deyil: {[f.stem for f in files]}")
    for f in files:
        shutil.copy(f, RAW / "poi" / f.name)
    p = RAW / "poi" / "stats.json"
    stats = json.loads(p.read_text())
    stats["enriched"] = {"by_source": added, "by_category": {c: sum(v.values()) for c, v in st["added"].items()}}
    if changes.on("poi_fixes"):
        stats["fixes"] = poi_fixes.apply(RAW / "poi")
        print(json.dumps(stats["fixes"], ensure_ascii=False), flush=True)
    p.write_text(json.dumps(stats, ensure_ascii=False, indent=2))
    print(json.dumps(stats["enriched"], ensure_ascii=False))


if __name__ == "__main__":
    main()

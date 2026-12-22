import os
import sys
from pathlib import Path

import pandas as pd

TOL = 0.5


def main():
    old_p, new_p = Path(sys.argv[1]), Path(sys.argv[2])
    if not old_p.exists() or not new_p.exists():
        print("parity: input missing")
        return
    o, n = pd.read_parquet(old_p), pd.read_parquet(new_p)
    m = o.merge(n, on="h3_id", suffixes=("_o", "_n"))
    cols = [c[:-2] for c in m.columns if c.endswith("_min_o")]
    L = ["### 03 access paritet (yeni kod, yalnız OSM POI) vs əvvəlki 03", "",
         f"Ortaq hexagon: {len(m):,}. Hədd ±{TOL} dəq. Fərqin bir hissəsi OSM-in yeni günlük çıxarışından gələ bilər.", "",
         "| Sütun | Hər ikisində var | ±0.5 daxilində | Maks. \\|Δ\\| | >0.5 | NaN uyğunsuzluğu |", "|---|---:|---:|---:|---:|---:|"]
    worst = 0
    for c in cols:
        a, b = m[f"{c}_o"], m[f"{c}_n"]
        both = a.notna() & b.notna()
        d = (a[both] - b[both]).abs()
        nm = int((a.isna() != b.isna()).sum())
        over = int((d > TOL).sum())
        worst += over + nm
        L.append(f"| {c} | {int(both.sum()):,} | {100 * (d <= TOL).mean() if len(d) else 100:.2f}% | {d.max() if len(d) else 0:.2f} | {over:,} | {nm:,} |")
    L.append("")
    L.append("Nəticə: " + ("✅ bütün hexagonlar hədd daxilindədir" if worst == 0 else f"⚠️ {worst:,} hexagon/sütun hədd xaricindədir"))
    text = "\n".join(L) + "\n"
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()

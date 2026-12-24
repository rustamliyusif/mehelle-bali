import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
from api.store import COMPONENTS, blend  # noqa: E402
from gridlib import CFG  # noqa: E402

GUARD = CFG["guard"]
COLS = {label: col for _, (col, label) in COMPONENTS.items()}
WEIGHTS = np.array([CFG["final"]["weights"][k] for k in COMPONENTS], dtype=float)


def final(s: np.ndarray) -> np.ndarray:
    return blend(s, np.where(np.isnan(s), 0, WEIGHTS), CFG["final"]["weakest"])


def compare(old: pd.DataFrame, new: pd.DataFrame) -> dict:
    a, b = (d[d["is_residential"] & d["final_score"].notna()].set_index("h3_id") for d in (old, new))
    both = a.index.intersection(b.index)
    d = b.loc[both, "final_score"] - a.loc[both, "final_score"]
    big = d[d.abs().round(1) > GUARD["points"]]
    s0, s1 = (x.loc[big.index, list(COLS.values())].to_numpy(float) for x in (a, b))
    base = final(s0)
    push = np.zeros(s0.shape)
    for j in range(len(COLS)):
        s = s0.copy()
        s[:, j] = s1[:, j]
        push[:, j] = final(s) - base
    main = np.abs(push).argmax(axis=1) if len(big) else np.array([], int)
    return {"compared": len(both), "lost": len(a.index.difference(b.index)), "new": len(b.index.difference(a.index)), "big": big, "main": pd.Series([list(COLS)[j] for j in main], index=big.index, dtype=object),
            "old": a, "now": b, "total": (total := len(big) + len(a.index.symmetric_difference(b.index))), "moved": total > GUARD["max_cells"]}


def region(d: pd.DataFrame) -> pd.Series:
    return d["region"] if "region" in d else pd.Series("Abşeron rayonu", index=d.index)


def text(value) -> str:
    return "?" if value is None or value != value else str(value)


def report(r: dict, approved: bool) -> str:
    big, a, b = r["big"], r["old"], r["now"]
    state = "hədd daxilindədir" if not r["moved"] else "hədd aşılıb, əl ilə təsdiqlənib" if approved else "HƏDD AŞILIB, commit edilmir"
    L = ["## Dəyişiklik qoruması", "", f"**{state}**: cəmi {r['total']:,} hexagon (hədd {GUARD['max_cells']}).", "",
         "| Dəyişiklik | Hexagon |", "|---|---:|", f"| Balı {GUARD['points']}-dən çox dəyişən | {len(big):,} |", f"| Balı itən | {r['lost']:,} |", f"| Yeni bal alan | {r['new']:,} |", "",
         f"Müqayisə: {r['compared']:,} yaşayış hexagonu.", ""]
    for title, ids, d in (("Balı itən", a.index.difference(b.index), a), ("Yeni bal alan", b.index.difference(a.index), b)):
        if len(ids):
            where = d.loc[ids, "raion"].fillna(region(d.loc[ids])).value_counts()
            L += [f"{title}, rayonlar: " + ", ".join(f"{k} {v:,}" for k, v in where.items()) + f". Nümunə: {', '.join(ids[:5])}", ""]
    if len(big):
        L += ["### Səbəb: ən çox təsir edən komponent", "", "| Komponent | Artan | Azalan |", "|---|---:|---:|"]
        L += [f"| {k} | {(big[r['main'] == k] > 0).sum():,} | {(big[r['main'] == k] < 0).sum():,} |" for k in r["main"].value_counts().index]
        where = b.loc[big.index, "raion"].fillna(region(b.loc[big.index])).value_counts()
        L += ["", "Rayonlar: " + ", ".join(f"{k} {v:,}" for k, v in where.items()), "", "### Ən böyük dəyişikliklər", "",
              "| Hexagon | Yer | Əvvəl | Sonra | Komponentlər |", "|---|---|---:|---:|---|"]
        for h in big.abs().sort_values(ascending=False).index[:GUARD["examples"]]:
            diff = [f"{k} {a.at[h, c]:.0f}→{b.at[h, c]:.0f}" for k, c in COLS.items() if not abs(a.at[h, c] - b.at[h, c]) < 0.5 and not (pd.isna(a.at[h, c]) and pd.isna(b.at[h, c]))]
            L.append(f"| {h} | {text(b.at[h, 'place'])} | {a.at[h, 'final_score']:.1f} | {b.at[h, 'final_score']:.1f} | {', '.join(diff).replace('nan', 'yox')} |")
    L += ["", "### Mənbə və üsul", ""]
    for name, col in (("Mənbələr", "sources"), ("Üsul açarları", "methods")):
        x, y = (text(d[col].iloc[0]) if col in d and len(d) else "" for d in (a, b))
        L.append(f"- {name}: dəyişməyib" if x == y else f"- {name}: `{x or 'yox'}` → `{y or 'yox'}`")
    if r["moved"] and not approved:
        L += ["", "Nəticə düzgündürsə, Actions → data-pipeline → Run workflow bölməsində `approve_changes` seçib yenidən işə salın."]
    return "\n".join(L) + "\n"


def main() -> int:
    r = compare(pd.read_parquet(sys.argv[1]), pd.read_parquet(ROOT / "data" / "processed" / "06_final.parquet"))
    approved = os.environ.get("MB_APPROVE_CHANGES") == "true"
    out = report(r, approved)
    print(out, flush=True)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("\n" + out)
    stop = r["moved"] and not approved and os.environ.get("MB_WILL_COMMIT") == "true"
    if stop:
        print(f"::error title=Dəyişiklik qoruması::{r['total']} hexagon: {len(r['big'])} balı {GUARD['points']}-dən çox dəyişir, {r['lost']} balı itir, {r['new']} yeni bal alır. Commit dayandırıldı", flush=True)
    return int(stop)


if __name__ == "__main__":
    raise SystemExit(main())

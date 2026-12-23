import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
import changes  # noqa: E402
import poi_fixes  # noqa: E402

from api.store import COMPONENTS, blend  # noqa: E402
from gridlib import CFG  # noqa: E402

PREV = Path(sys.argv[1])
OUT = ROOT / "data" / "processed"
COLS = {k: c for k, (c, _) in COMPONENTS.items()}
WEIGHTS = np.array([CFG["final"]["weights"][k] for k in COLS], dtype=float)
PARTS = {"İstilik": ["heat"], "Məktəb, bağça və aptek": ["education", "daily"], "Səs-küy": ["noise"]}
REST = ["transport", "green"]
KINDS = {"school": "məktəb", "kindergarten": "bağça", "pharmacy": "aptek"}


def final(s: pd.DataFrame) -> np.ndarray:
    v = s.to_numpy(float)
    return blend(v, np.where(np.isnan(v), 0, WEIGHTS), CFG["final"]["weakest"])


def effect(d: np.ndarray) -> str:
    return f"{(d > 1).sum():,} | {(d < -1).sum():,} | {(d > 5).sum():,} | {(d < -5).sum():,} | {(np.abs(d) >= 0.05).sum():,} | {d.min():+.1f} … {d.max():+.1f}"


def pages(path: Path) -> dict:
    return {u["slug"]: u for u in json.loads(path.read_text())["items"]}


def main() -> None:
    old = pd.read_parquet(PREV / "06_final.parquet").set_index("h3_id")
    new = pd.read_parquet(OUT / "06_final.parquet").set_index("h3_id")
    both = old.index[old["is_residential"]].intersection(new.index[new["is_residential"]])
    cols = list(COLS.values())
    a, b = old.loc[both, cols].astype(float), new.loc[both, cols].astype(float)
    base, after = final(a), final(b)
    L = ["# 22 — Üç dəyişikliyin təsiri", "", f"Aktiv: {', '.join(changes.active()) or 'heç biri'}. Hesablanıb: {new['computed_at'].iloc[0][:16]} UTC. Skript: `pipeline/36_change_effect.py`.", "",
         f"Müqayisə: {len(both):,} yaşayış hexagonu. Yaşayış maskasından çıxan {int(old['is_residential'].sum()) - len(both)}, əlavə olunan {int(new['is_residential'].sum()) - len(both)}. "
         f"Yekun balın yenidən hesablanması bazadakı balla ən çoxu {max(np.abs(base - old.loc[both, 'final_score']).max(), np.abs(after - new.loc[both, 'final_score']).max()):.2f} fərqlənir.", "",
         "## Təsir", "", "| Dəyişiklik | >1 artan | >1 azalan | >5 artan | >5 azalan | Dəyişən | Aralıq |", "|---|---:|---:|---:|---:|---:|---|"]
    for name, keys in PARTS.items():
        s = a.copy()
        for k in keys:
            s[COLS[k]] = b[COLS[k]]
        L.append(f"| {name} | {effect(final(s) - base)} |")
    s = b.copy()
    for k in REST:
        s[COLS[k]] = a[COLS[k]]
    L.append(f"| **Üçü birlikdə** | {effect(final(s) - base)} |")
    s = a.copy()
    for k in REST:
        s[COLS[k]] = b[COLS[k]]
    L += [f"| Digər (nəqliyyat, yaşıllıq: data yenilənməsi) | {effect(final(s) - base)} |", ""]

    filled = new.loc[both, "heat_estimated"].to_numpy()
    gap = a[COLS["heat"]].isna().to_numpy()
    moved = (a[COLS["heat"]] - b[COLS["heat"]]).abs().gt(0.05).to_numpy() & ~gap
    L += [f"İstilik: əvvəl boş {gap.sum():,}, doldurulan {filled.sum():,}, hələ boş {b[COLS['heat']].isna().sum():,}. Boş olmayan, amma qonşusu dolduğu üçün istiliyi dəyişən: {moved.sum():,}.", "",
          "## Median və etibarlılıq", "", "| Göstərici | Əvvəl | Sonra |", "|---|---:|---:|",
          f"| Median bal | {np.median(old.loc[old['is_residential'], 'final_score']):.1f} | {np.median(new.loc[new['is_residential'], 'final_score']):.1f} |",
          f"| Orta bal | {old.loc[old['is_residential'], 'final_score'].mean():.2f} | {new.loc[new['is_residential'], 'final_score'].mean():.2f} |"]
    for level, label in (("low", "aşağı"), ("medium", "orta"), ("high", "yüksək")):
        L.append(f"| Etibarlılığı {label} | {(old['reliability'][old['is_residential']] == level).sum():,} | {(new['reliability'][new['is_residential']] == level).sum():,} |")

    val = pd.read_csv(PREV / "09_validation.csv")
    names = {"heat": "istilik", "education": "təhsil", "daily": "gündəlik", "noise": "səs-küy", "transport": "nəqliyyat", "green": "yaşıllıq"}
    L += ["", "## 20 nəzarət ünvanı", "", "| Ünvan | Əvvəl | Sonra | Fərq | Dəyişən komponentlər |", "|---|---:|---:|---:|---|"]
    show = lambda v: "yox" if pd.isna(v) else f"{v:.0f}"
    for r in val.itertuples():
        if r.h3_id not in both:
            L.append(f"| {r.name} | {r.final} | yaşayış deyil | | |")
            continue
        x, y = old.loc[r.h3_id], new.loc[r.h3_id]
        diff = [f"{names[k]} {show(x[c])}→{show(y[c])}" for k, c in COLS.items() if pd.isna(x[c]) != pd.isna(y[c]) or abs(x[c] - y[c]) >= 0.5]
        L.append(f"| {r.name} | {x['final_score']:.1f} | {y['final_score']:.1f} | {y['final_score'] - x['final_score']:+.1f} | {', '.join(diff) or '—'} |")

    p, q = pages(PREV / "mehelle.json"), pages(ROOT / "web" / "server-data" / "mehelle.json")
    L += ["", "## Məhəllə səhifələri", "", f"Əvvəl {len(p)}, sonra {len(q)}.", "",
          f"- İtən: {', '.join(p[s]['label'] for s in p if s not in q) or 'yoxdur'}", f"- Yeni: {', '.join(q[s]['label'] for s in q if s not in p) or 'yoxdur'}", ""]
    top = sorted((s for s in q if s in p), key=lambda s: -abs(q[s]["score"] - p[s]["score"]))[:10]
    L += ["Orta balı ən çox dəyişən səhifələr:", "", "| Səhifə | Əvvəl | Sonra |", "|---|---:|---:|"] + [f"| {q[s]['label']} | {p[s]['score']} | {q[s]['score']} |" for s in top]

    fixes, doubt = poi_fixes.load(), pd.read_csv(ROOT / "pipeline" / "poi_doubtful.csv", dtype=str)
    here = {c: set(poi_fixes.key(gpd.read_parquet(ROOT / "data" / "raw" / "poi" / f"{c}.parquet"))) for c in KINDS}
    state = lambda f: "çıxıb" if f.action == "remove" and f.id not in here[f.category] else "köçüb" if f.action == "move" and f.id not in here[f.category] and f.id in here[f.to_category] else "dəyişməyib"
    L += ["", "## Çıxarılan və köçürülən obyektlər", "", "| ID | Ad | Siyahı | Nədir | Sübut | Vəziyyət |", "|---|---|---|---|---|---|"]
    L += [f"| {f.id} | {f.name} | {KINDS[f.category]}{' → ' + KINDS[f.to_category] if f.to_category else ''} | {f.kind} | {f.evidence} | {state(f)} |" for f in fixes.itertuples(index=False)]
    L += ["", "## Şübhəli, saxlanılan obyektlər", "", "| ID | Ad | Siyahı | Qeyd |", "|---|---|---|---|"]
    L += [f"| {d.id} | {d.name} | {KINDS[d.category]} | {d.note} |" for d in doubt.itertuples(index=False)]
    text = "\n".join(L) + "\n"
    (ROOT / "docs" / "22-change-effect.md").write_text(text)
    print(text, flush=True)


if __name__ == "__main__":
    main()

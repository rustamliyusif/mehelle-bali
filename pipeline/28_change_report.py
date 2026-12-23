import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import CFG, cells_at  # noqa: E402

RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
SRC = RAW / "enrich"
PREV = Path(os.environ.get("MB_PREV_DIR") or Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "prev")
BIG = 5
COMP = {"transport_score": "nəqliyyat", "education_score": "təhsil", "daily_score": "gündəlik ehtiyac", "green_score": "yaşıllıq", "noise_score": "səs-küy", "heat_score": "istilik"}
NEAR = {"transport_score": ["metro", "bus_stop"], "education_score": ["school", "kindergarten"], "daily_score": ["market", "pharmacy", "clinic"], "green_score": ["park_large"]}
AZ = {"metro": "metro", "bus_stop": "dayanacaq", "school": "məktəb", "kindergarten": "bağça", "market": "market", "pharmacy": "aptek", "clinic": "poliklinika/xəstəxana", "park": "park", "park_large": "park"}
SOURCE = {"eco_ministry": "Ekologiya Nazirliyi (rəsmi siyahı ilə təsdiqlənib)", "edu_ministry": "Elm və Təhsil Nazirliyi", "tebib": "TƏBİB", "itsda": "İTSDA", "overture_low": "Overture 0.4–0.6, süzgəclə", "overture_name": "Overture ≥0.6, addan tapılan"}
CAUSE = {"poi": "yeni obyekt", "slope": "yoxuş", "refresh": "OSM/Overture yenilənməsi"}


def table(name: str) -> pd.DataFrame:
    return pd.read_parquet(SRC / "sim" / f"{name}.parquet").set_index("h3_id")


def why(r, steps: dict, cause: str) -> str:
    a, b = steps[cause]
    a, b = a.loc[r.h3_id], b.loc[r.h3_id]
    d = {c: b[c] - a[c] for c in COMP if pd.notna(a[c]) and pd.notna(b[c])}
    if not d:
        return "—"
    c = max(d, key=lambda k: abs(d[k]))
    text = f"{COMP[c]} {a[c]:.0f} → {b[c]:.0f}"
    if cause == "refresh" or c not in NEAR:
        return text
    x, y = ACCESS["base" if cause == "poi" else "rich"].loc[r.h3_id], ACCESS["rich" if cause == "poi" else "rich_slope"].loc[r.h3_id]
    parts = []
    for k in NEAR[c]:
        m, n = x[f"{k}_min"], y[f"{k}_min"]
        fmt = lambda v: "60+" if pd.isna(v) else f"{v:.0f}"
        if fmt(m) != fmt(n):
            parts.append(f"{AZ[k]} {fmt(m)} → {fmt(n)} dəq")
        elif cause == "poi" and y[f"{k}_n15"] != x[f"{k}_n15"]:
            parts.append(f"15 dəqiqədə {AZ[k]} {x[f'{k}_n15']} → {y[f'{k}_n15']}")
    return text + (f" ({', '.join(parts)})" if parts else "")


def main():
    global ACCESS
    new, old = pd.read_parquet(OUT / "06_final.parquet"), pd.read_parquet(PREV / "06_final.parquet")
    ACCESS = {k: pd.read_parquet(SRC / "access" / f"{k}.parquet").set_index("h3_id") for k in ("base", "rich", "slope", "rich_slope")}
    acc = pd.read_parquet(OUT / "03_access.parquet").set_index("h3_id")
    cols = [c for c in ACCESS["rich_slope"] if c.endswith("_min") or "_n" in c and c != "metro_name"]
    gap = float(np.nanmax(np.abs(acc[cols].to_numpy(float) - ACCESS["rich_slope"].loc[acc.index, cols].to_numpy(float))))
    if gap > 0.11:
        raise SystemExit(f"03 ilə yoxlama hesabı fərqlidir: {gap}")
    base, rich, final = table("base"), table("rich"), new.set_index("h3_id")
    prev = old.set_index("h3_id")
    steps = {"refresh": (prev, base), "poi": (base, rich), "slope": (rich, final)}
    m = new.loc[new["is_residential"], ["h3_id", "lat", "lon", "raion", "neighbourhood", "place", "final_score", "reliability"]].rename(columns={"final_score": "after"})
    m["before"] = m["h3_id"].map(prev["final_score"])
    m["refresh"] = m["h3_id"].map(base["final_score"]) - m["before"]
    m["poi"] = m["h3_id"].map(rich["final_score"]) - m["h3_id"].map(base["final_score"])
    m["slope"] = m["after"] - m["h3_id"].map(rich["final_score"])
    m["change"] = m["after"] - m["before"]
    m["where"] = m["neighbourhood"].fillna(m["place"]).fillna(m["raion"]).fillna("—")
    both = m.dropna(subset=["before", "after"])
    big = both[both["change"].abs() > BIG].copy()
    big["cause"] = big[list(CAUSE)].abs().idxmax(axis=1) if len(big) else []
    big["reason"] = [why(r, steps, r.cause) for r in big.itertuples()]
    big = big.sort_values("change", key=lambda s: -s.abs())
    out = ROOT / "data" / "enriched"
    out.mkdir(exist_ok=True)
    big[["h3_id", "lat", "lon", "where", "raion", "before", "after", "change", *CAUSE, "cause", "reason"]].round(6).to_csv(out / "changes_over5.csv", index=False)

    st = json.loads((RAW / "poi" / "stats.json").read_text())["enriched"]
    src = json.loads((SRC / "poi_stats.json").read_text())
    d = acc["metro_dem_diff"].loc[m["h3_id"]]
    lim = CFG["slope"]
    f = lambda v: f"{v:.1f}"
    L = ["# 18 — Balın yenilənməsi: yeni obyektlər və yoxuş\n"]
    L += [f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
          f"- Əvvəl: saytdakı bal ({old['computed_at'].iloc[0]}). Sonra: bu işləmə.",
          f"- Mənbələr: {new['sources'].iloc[0]}",
          "- Düstur, çəkilər, etibarlılıq qaydası və 50% səhifə həddi dəyişməyib. Tam siyahı: `data/enriched/changes_over5.csv`\n"]
    L += ["## 1. Nə əlavə olundu\n", "| Mənbə | " + " | ".join(AZ[c] for c in src["added"]) + " | Cəmi |", "|---|" + "---:|" * (len(src["added"]) + 1)]
    for s in st["by_source"]:
        v = [src["added"][c].get(s, 0) for c in src["added"]]
        L.append(f"| {SOURCE.get(s, s)} | " + " | ".join(map(str, v)) + f" | {sum(v)} |")
    v = list(st["by_category"].values())
    L += ["| **Cəmi** | " + " | ".join(map(str, v)) + f" | **{sum(v)}** |\n"]
    L += ["## 2. Yoxuş yoxlaması\n",
          f"Metroya piyada vaxt bütün {len(d):,} yaşayış hexagonunda iki relyeflə, vaxt məhdudiyyəti olmadan hesablanıb: Copernicus GLO-90 və SRTM 30 m.\n",
          "| Göstərici | Dəyər |", "|---|---:|",
          f"| Fərq {lim['max_diff_min']} dəqiqədən az | **{100 * (d < lim['max_diff_min']).mean():.2f}%** (hədd {100 * lim['min_share']:.0f}%) |",
          f"| Median fərq | {d.median():.2f} dəq |", f"| p99 | {d.quantile(.99):.2f} dəq |", f"| Ən böyük fərq | {d.max():.2f} dəq |\n",
          "Hədd ödənir, ona görə yoxuş bala əlavə olunub. Eyni yoxlama hər hesablamada təkrarlanır: hədd ödənməsə, proses dayanır və sayt dəyişmir.\n"]
    L += ["## 3. Ümumi təsir\n", "| Göstərici | Əvvəl | Sonra |", "|---|---:|---:|"]
    po, pn = old[old["is_residential"]], new[new["is_residential"]]
    q = lambda x, p: f(x["final_score"].quantile(p))
    L += [f"| Yaşayış hexagonu | {len(po):,} | {len(pn):,} |", f"| Median bal | {q(po, .5)} | {q(pn, .5)} |", f"| p10 / p90 | {q(po, .1)} / {q(po, .9)} | {q(pn, .1)} / {q(pn, .9)} |"]
    L += [f"| {k} etibarlılıq | {(po['reliability'] == k).sum():,} | {(pn['reliability'] == k).sum():,} |" for k in ("high", "medium", "low")]
    ch = both["change"].abs()
    L += ["", "| Dəyişmə | Hexagon | Pay |", "|---|---:|---:|"]
    for name, x in (("dəyişməyib (≤0.1)", ch <= 0.1001), ("0.1–1", (ch > 0.1001) & (ch <= 1)), ("1–3", (ch > 1) & (ch <= 3)), (f"3–{BIG}", (ch > 3) & (ch <= BIG)), (f">{BIG}", ch > BIG)):
        L.append(f"| {name} | {x.sum():,} | {100 * x.mean():.1f}% |")
    L += [f"\n## 4. {BIG} baldan çox dəyişən hexagonlar\n", f"Cəmi **{len(big)}**: artan {(big['change'] > 0).sum()}, azalan {(big['change'] < 0).sum()}. Səbəb balı ən çox dəyişən addımdır.\n"]
    if len(big):
        L += ["| Səbəb | Artan | Azalan |", "|---|---:|---:|"]
        for k, t in CAUSE.items():
            g = big[big["cause"] == k]
            L.append(f"| {t} | {(g['change'] > 0).sum()} | {(g['change'] < 0).sum()} |")
        L += ["\nYerlər üzrə, hər yerdə ən çox dəyişən hexagonun izahı ilə:\n", "| Yer | Rayon | Səbəb | Hexagon | Dəyişmə | Ən çox dəyişən hexagon |", "|---|---|---|---:|---:|---|"]
        g = sorted(big.groupby(["where", "cause"], sort=False), key=lambda kv: -len(kv[1]))
        for (w, c), x in g:
            t = x.iloc[0]
            lo, hi = x["change"].min(), x["change"].max()
            L.append(f"| {w} | {t['raion'] if pd.notna(t['raion']) else '—'} | {CAUSE[c]} | {len(x)} | {lo:+.1f}{'' if lo == hi else f' … {hi:+.1f}'} | {t['before']:.1f} → {t['after']:.1f}: {t['reason']} |")
    val = pd.read_csv(OUT / "09_validation.csv")[["name", "lat", "lon", "h3_id"]]
    val["h3_id"] = val["h3_id"].fillna(pd.Series(cells_at(val["lat"], val["lon"])))
    val = val.merge(m, on="h3_id", how="left", suffixes=("", "_m"))
    L += ["\n## 5. 20 ünvan\n", "| Ünvan | Əvvəl | Sonra | Fərq | Yeni obyekt | Yoxuş | OSM/Overture yenilənməsi |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in val.itertuples():
        L.append(f"| {r.name} | {f(r.before)} | {f(r.after)} | {r.change:+.1f} | {r.poi:+.1f} | {r.slope:+.1f} | {r.refresh:+.1f} |")
    L.append(f"\nMedian: {f(val['before'].median())} → {f(val['after'].median())}.")
    (ROOT / "docs" / "18-bal-yenilenmesi.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

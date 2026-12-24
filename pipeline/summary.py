import json
import os
import sys
from pathlib import Path

import h3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
MEMORY_GB = 16


def stats(df: pd.DataFrame) -> dict:
    res = df[df["is_residential"]]
    return {"cells": len(df), "residential": len(res),
            "median": float(res["final_score"].median()) if len(res) else float("nan"),
            "low": int((res["reliability"] == "low").sum()),
            "by_region": res.groupby("region").size().to_dict(),
            "areas": {r: (len(g), 100 * float(g["reliability"].eq("low").mean()), float(g["final_score"].median())) for r, g in res.groupby("region")}}


def resolution(df: pd.DataFrame) -> int:
    return h3.get_resolution(df["h3_id"].iloc[0])


def to_parents(df: pd.DataFrame, res: int) -> pd.DataFrame:
    d = df[df["is_residential"]]
    g = d.groupby(d["h3_id"].map(lambda c: h3.cell_to_parent(c, res)))["final_score"].mean()
    return g.rename_axis("h3_id").reset_index().assign(is_residential=True)


def memory() -> list[tuple[str, float]]:
    path = Path(os.environ.get("RUNNER_TEMP", "/nonexistent")) / "rss.md"
    rows = [x.split("|") for x in path.read_text().splitlines()[2:]] if path.exists() else []
    return [(r[1].strip(), float(r[2].split()[0])) for r in rows if len(r) > 3]


def fmt(v) -> str:
    if isinstance(v, float):
        return f"{v:.1f}"
    if isinstance(v, int):
        return f"{v:,}".replace(",", " ")
    return str(v)


def main():
    new = pd.read_parquet(OUT / "06_final.parquet")
    gmeta = json.loads((OUT / "h3_grid_meta.json").read_text())
    meta = json.loads((RAW / "meta.json").read_text())
    old_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    old = pd.read_parquet(old_path) if old_path and old_path.exists() else None

    s_new = stats(new)
    cover = 100 * gmeta["covered_km2"] / gmeta["boundary_km2"]
    src = meta["source"]
    L = ["## Məhəllə Balı — data pipeline", ""]
    L.append(f"- OSM mənbəyi: **{src['name']}** ({src.get('data_timestamp') or meta['fetched_at']})")
    L.append(f"- Grid əhatəsi: {gmeta['extent']}, sərhədin **{cover:.1f}%**-i "
             f"({gmeta['covered_km2']:,.0f} / {gmeta['boundary_km2']:,.0f} km²)")
    ovp = RAW / "poi" / "stats.json"
    if ovp.exists():
        ov = json.loads(ovp.read_text())
        if ov.get("enabled"):
            added = sum(v["added"] for v in ov["places"].values())
            cand = sum(v["overture"] for v in ov["places"].values())
            L.append(f"- Overture {ov['release']}: POI {cand:,} namizəd, **{added:,} əlavə**; "
                     f"bina {ov['buildings']['overture_total']:,}, **{ov['buildings']['added']:,} əlavə** (OSM {ov['buildings']['osm_buildings']:,})")
        else:
            L.append("- Overture: söndürülüb")
    if cover < 99.5:
        L.append(f"- ⚠️ Əhatə tam deyil: {src['name']} fallback kimi istifadə olunub")
    L.append("")
    L.append("| Göstərici | Əvvəl | İndi | Fərq |")
    L.append("|---|---:|---:|---:|")
    s_old = stats(old) if old is not None else None
    for key, label in [("cells", "Hexagon"), ("residential", "Yaşayış hexagonu"),
                       ("low", "Etibarlılıq: low"), ("median", "Yekun bal medianı (yaşayış)")]:
        nv = s_new[key]
        if s_old is None:
            L.append(f"| {label} | — | {fmt(nv)} | — |")
        else:
            ov = s_old[key]
            d = nv - ov
            sign = "+" if d > 0 else ""
            L.append(f"| {label} | {fmt(ov)} | {fmt(nv)} | {sign}{fmt(d)} |")
    regions = sorted(set(s_new["by_region"]) | set(s_old["by_region"] if s_old else []))
    for r in regions:
        nv = int(s_new["by_region"].get(r, 0))
        ov = int(s_old["by_region"].get(r, 0)) if s_old else None
        L.append(f"| Yaşayış: {r} | {fmt(ov) if ov is not None else '—'} | {fmt(nv)} | "
                 f"{('+' if nv - ov > 0 else '') + fmt(nv - ov) if ov is not None else '—'} |")

    L += ["", "| Region | Yaşayış hexagonu | low, % | Median bal |", "|---|---:|---:|---:|"]
    L += [f"| {r} | {fmt(n)} | {low:.1f} | {med:.1f} |" for r, (n, low, med) in s_new["areas"].items()]
    steps = memory()
    if steps:
        top = max(steps, key=lambda x: x[1])
        L += ["", f"- Yaddaş həddi {MEMORY_GB} GB: ən çox **{top[1]:.2f} GB** ({top[0]}){'' if top[1] < MEMORY_GB else ' ⚠️ HƏDD AŞILIB'}"]

    if old is not None:
        ro, rn = resolution(old), resolution(new)
        if ro != rn:
            L.append("")
            L.append(f"- ⚠️ H3 resolution dəyişib: {ro} → {rn}. Aşağıdakı müqayisə res {min(ro, rn)}-a toplanmış yaşayış hexagonlarındadır (docs/13-res10.md)")
            old = to_parents(old, min(ro, rn)) if ro > rn else old[old["is_residential"]]
            new = to_parents(new, min(ro, rn)) if rn > ro else new[new["is_residential"]]
        o = old.set_index("h3_id")
        n = new.set_index("h3_id")
        added = n.index.difference(o.index)
        removed = o.index.difference(n.index)
        common = n.index.intersection(o.index)
        both = common[n.loc[common, "is_residential"].to_numpy() & o.loc[common, "is_residential"].to_numpy()]
        delta = (n.loc[both, "final_score"] - o.loc[both, "final_score"]).dropna()
        L.append("")
        L.append(f"- Yeni hexagon: {fmt(len(added))}, silinən: {fmt(len(removed))}, ortaq: {fmt(len(common))}")
        if len(delta):
            L.append(f"- Ortaq yaşayış hexagonlarında bal dəyişməsi: median {delta.median():+.2f}, "
                     f"|Δ| > 5 olan {fmt(int((delta.abs() > 5).sum()))} hexagon")

    text = "\n".join(L) + "\n"
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a") as f:
            f.write(text)
    print(text)


if __name__ == "__main__":
    main()

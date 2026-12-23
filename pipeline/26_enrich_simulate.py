import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from api.store import blend_parts  # noqa: E402

RAW = ROOT / "data" / "raw"
SRC = RAW / "enrich"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
SC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())["simulate"]
COMP = {k: f"{k}_score" for k in CFG["final"]["weights"]}
VARIANTS = {"base": ("base", "poi"), "rich": ("rich", "rich"), "slope": ("slope", "poi"), "rich_slope": ("rich_slope", "rich")}


def sandbox(name: str) -> Path:
    access, poi = VARIANTS[name]
    box = SRC / "sandbox" / name
    if box.exists():
        shutil.rmtree(box)
    (box / "data" / "raw").mkdir(parents=True)
    (box / "docs").mkdir()
    for d in ("pipeline", "api"):
        shutil.copytree(ROOT / d, box / d, ignore=shutil.ignore_patterns("__pycache__", "tests"))
    shutil.copytree(ROOT / "data" / "processed", box / "data" / "processed")
    for p in RAW.iterdir():
        if p.name not in ("poi", "enrich"):
            (box / "data" / "raw" / p.name).symlink_to(p)
    shutil.copytree(RAW / "poi", box / "data" / "raw" / "poi")
    for f in (SRC / ("rich" if poi == "rich" else "base") / "poi").glob("*.parquet"):
        shutil.copy(f, box / "data" / "raw" / "poi" / f.name)
    shutil.copy(SRC / "access" / f"{access}.parquet", box / "data" / "processed" / "03_access.parquet")
    return box


def run(name: str) -> str:
    t0, box = time.time(), sandbox(name)
    for s in ("04_scores", "06_final"):
        r = subprocess.run([sys.executable, str(box / "pipeline" / f"{s}.py")], cwd=box, capture_output=True, text=True, env=os.environ | {"PYTHONPATH": str(box)})
        if r.returncode:
            raise RuntimeError(f"{name} {s}: {r.stderr[-2000:]}")
    out = SRC / "sim"
    out.mkdir(exist_ok=True)
    shutil.copy(box / "data" / "processed" / "06_final.parquet", out / f"{name}.parquet")
    shutil.rmtree(box)
    return f"  {name}: {time.time() - t0:.0f} s"


def blend(df: pd.DataFrame) -> np.ndarray:
    w = pd.Series(CFG["final"]["weights"], dtype=float)
    S = df[[COMP[k] for k in w.index]].to_numpy(dtype=float)
    W = np.where(np.isnan(S), 0.0, w.to_numpy())
    _, final, _ = blend_parts(S, W, CFG["final"]["weakest"])
    return np.where(df["is_residential"] & (W.sum(axis=1) > 0), np.round(final, 1), np.nan)


def options(base: pd.DataFrame, lay: pd.DataFrame, acc: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out = {}
    d = base.copy()
    parts = [100 * np.exp(-acc[f"{c}_min"].fillna(np.inf) / t) for c, t in SC["daily_tau_min"].items()]
    s = SC["daily_share"]
    d["daily_score"] = (1 - s) * d["daily_score"] + s * np.mean(parts, axis=0)
    out["daily_plus"] = d
    n = base.copy()
    near = [100 * (1 - np.exp(-lay[f"{c}_m"].fillna(np.inf) / t)) for c, t in SC["nuisance_tau_m"].items()]
    n["noise_score"] = np.minimum(n["noise_score"], np.min(near, axis=0))
    out["nuisance"] = n
    g = base.copy()
    s = SC["green_share"]
    g["green_score"] = (1 - s) * g["green_score"] + s * np.clip(lay["tree_chm_ring"].fillna(0) / SC["tree_full"], 0, 1) * 100
    out["canopy"] = g
    a = base.copy()
    a["daily_score"], a["noise_score"], a["green_score"] = d["daily_score"], n["noise_score"], g["green_score"]
    out["layers_all"] = a
    return out


def main():
    with ThreadPoolExecutor(2) as ex:
        for line in ex.map(run, VARIANTS):
            print(line, flush=True)
    base = pd.read_parquet(SRC / "sim" / "base.parquet")
    if os.environ.get("MB_ENRICH_LAYERS") == "0":
        return
    order = base[["h3_id"]]
    lay = order.merge(pd.read_parquet(SRC / "layers_all.parquet"), on="h3_id", how="left")
    acc = order.merge(pd.read_parquet(SRC / "access" / "layers.parquet"), on="h3_id", how="left")
    check = blend(base)
    diff = float(np.nanmax(np.abs(check - base["final_score"].to_numpy())))
    if diff > 0.11:
        raise SystemExit(f"düstur uyğun deyil: {diff}")
    out = order.assign(residential=base["is_residential"])
    for v in VARIANTS:
        d = order.merge(pd.read_parquet(SRC / "sim" / f"{v}.parquet", columns=["h3_id", "final_score", "reliability", "poi_ring"]), on="h3_id")
        out[v], out[f"{v}_rel"], out[f"{v}_poi"] = d["final_score"], d["reliability"], d["poi_ring"]
    for k, d in options(base, lay, acc).items():
        out[k] = blend(d)
    both = order.merge(pd.read_parquet(SRC / "sim" / "rich_slope.parquet"), on="h3_id")
    out["everything"] = blend(options(both, lay, acc)["layers_all"])
    out.to_parquet(SRC / "sim" / "all.parquet", index=False)
    r = out[out["residential"]]
    print(json.dumps({c: round(float(r[c].median()), 1) for c in [*VARIANTS, "daily_plus", "nuisance", "canopy", "layers_all", "everything"]}))
    print(json.dumps({v: r[f"{v}_rel"].value_counts().to_dict() for v in VARIANTS}))


if __name__ == "__main__":
    main()

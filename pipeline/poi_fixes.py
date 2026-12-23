from pathlib import Path

import geopandas as gpd
import pandas as pd
from gridlib import UTM

FIXES = Path(__file__).resolve().parent / "poi_fixes.csv"
SAME_M = 50


def load() -> pd.DataFrame:
    return pd.read_csv(FIXES, dtype=str).fillna("")


def key(g: gpd.GeoDataFrame) -> pd.Series:
    return g["element"].astype(str) + "/" + g["id"].astype(str)


def apply(poi: Path, fixes: pd.DataFrame | None = None) -> dict:
    fixes = load() if fixes is None else fixes
    st = {"removed": 0, "moved": 0, "duplicate": 0, "missing": [], "renamed": []}
    files = {p.stem: gpd.read_parquet(p) for p in poi.glob("*.parquet")}
    for f in fixes.itertuples():
        g = files[f.category]
        hit = key(g).eq(f.id)
        if not hit.any():
            st["missing"].append(f.id)
            continue
        if set(g.loc[hit, "name"].fillna("").str.strip()) != {f.name}:
            st["renamed"].append(f.id)
            continue
        files[f.category] = g[~hit].reset_index(drop=True)
        if f.action == "remove":
            st["removed"] += 1
            continue
        to = files[f.to_category]
        row = g[hit].iloc[[0]]
        near = to.to_crs(UTM).distance(row.to_crs(UTM).geometry.iloc[0]).min() if len(to) else float("inf")
        if near <= SAME_M:
            st["duplicate"] += 1
            print(f"{f.id} köçürülmür: {f.to_category} siyahısında {near:.0f} m-də obyekt var", flush=True)
            continue
        moved = row[[c for c in row.columns if c in to.columns]]
        files[f.to_category] = gpd.GeoDataFrame(pd.concat([to, moved], ignore_index=True), geometry="geometry", crs=to.crs)
        st["moved"] += 1
        print(f"{f.id} {f.category} → {f.to_category}, ən yaxın mövcud obyekt {near:.0f} m", flush=True)
    for c in {*fixes["category"], *fixes["to_category"]} - {""}:
        files[c].to_parquet(poi / f"{c}.parquet")
    for k in ("missing", "renamed"):
        if st[k]:
            print(f"DİQQƏT, {k}: {st[k]}", flush=True)
    return st

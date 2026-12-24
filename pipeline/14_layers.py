import importlib.util
import json
import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import CFG, cell_km2, load_grid, ring_k, ring_mean  # noqa: E402


def load(name: str):
    spec = importlib.util.spec_from_file_location(name[3:], ROOT / "pipeline" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


layers, walk = load("23_enrich_layers"), load("24_enrich_access")
EC, SRC = layers.EC, layers.SRC
SITE = EC["site"]


def main():
    grid = load_grid()
    osm = layers.osm_layers([*SITE["walk"], *SITE["distance"]])
    extra = layers.overture_layers(layers.area())
    dest = SRC / "layers" / "poi"
    dest.mkdir(parents=True, exist_ok=True)
    stats = {}
    for k in SITE["walk"]:
        g, stats[k] = layers.combine(osm[k], extra[extra["cat"] == k].reset_index(drop=True))
        g.to_parquet(dest / f"{k}.parquet")
    for k in SITE["distance"]:
        stats[k] = {"osm": len(osm[k])}
        if not len(osm[k]):
            raise SystemExit(f"{k}: OSM-də obyekt yoxdur")

    out = grid[["h3_id"]].join(layers.distances(grid, osm, SITE["distance"]))
    meta = json.loads((layers.RAW / "meta.json").read_text())
    net = walk.walk_net(meta, import_module("01_fetch_osm").coverage(gpd.read_file(layers.RAW / "boundary.gpkg").to_crs(4326)))
    key = CFG["slope"]["dem"] if CFG["slope"]["enabled"] else "flat"
    walk.NET[key] = walk.slope_matrix(net, key)[0] if key != "flat" else net["A"]
    table = walk.Table(net, grid)
    for k in SITE["walk"]:
        out[f"{k}_min"] = table.column(key, SRC / "layers", k, [], None)[f"{k}_min"].to_numpy()

    own = grid["region"].eq("Sumqayıt")
    if own.any():
        near = import_module("train").nearest(grid.loc[own, ["lat", "lon"]], layers.RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1])
        out = out.join(near)

    share, _ = layers.Zones(grid).mean(sorted((SRC / "canopy").glob("*.tif")), layers.at_least(EC["canopy"]["tree_m"]))
    k = ring_k(CFG["satellite"]["scores"]["smooth_km2"], cell_km2(grid))
    out["tree_pct"] = np.round(100 * ring_mean(share, grid["h3_id"].tolist(), k), 1)
    gap = float(out["tree_pct"].isna().mean())
    if gap > 0.02:
        raise SystemExit(f"ağac örtüyü hexagonların {100 * gap:.1f}%-ində yoxdur")
    out.to_parquet(ROOT / "data" / "processed" / "14_layers.parquet", index=False, compression="zstd")
    print(json.dumps(stats, ensure_ascii=False))
    print(out.describe().T.to_string())


if __name__ == "__main__":
    main()

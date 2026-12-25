import sys
from importlib import import_module
from pathlib import Path

import h3
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import lst_fill  # noqa: E402
from gridlib import load_grid  # noqa: E402

sat = import_module("05_satellite")
OUT = ROOT / "data" / "processed"
LIMITS = (0.5, 1.5, 90)
BANDS = [("≤ 250 m", -1, 250), ("250–500 m", 250, 500), ("500–1000 m", 500, 1000), ("> 1000 m", 1000, np.inf)]


def row(name: str, d: pd.Series) -> str:
    a = d.dropna().abs()
    return f"| {name} | {len(a):,} | {a.mean():.2f} | {d.mean():+.2f} | {a.quantile(0.9):.2f} | {100 * (a < LIMITS[1]).mean():.1f} | {a.max():.1f} |"


def main():
    grid = load_grid()
    read = lambda name, cols: pd.read_parquet(OUT / name, columns=["h3_id", *cols]).set_index("h3_id").reindex(grid["h3_id"])
    final, layers = read("06_final.parquet", ["is_residential", "region"]), read("14_layers.parquet", ["industrial_m"])
    city, homes = final["region"].eq(sat.CITY).to_numpy(), final["is_residential"].to_numpy(bool)
    keep = grid["h3_id"].isin({n for c in grid["h3_id"][city] for n in h3.grid_disk(c, 1)}).to_numpy()
    area = grid[keep].reset_index(drop=True)
    f, info = sat.fill_build(area, (homes & city)[keep], homes[keep], grid.total_bounds)
    f["d"], f["industrial_m"] = f["cv"] - f["official"], layers["industrial_m"].to_numpy()[keep]
    f["edge"] = lst_fill.edge(f["h3_id"].to_numpy(), f["official"].isna().to_numpy())
    f = f[(homes & city)[keep]]
    print("| Sumqayıt, yaşayış | Hexagon | Orta fərq, °C | İşarəli | p90 | < 1.5 °C, % | Maks. |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    print(row("Hamısı", f["d"]))
    print(row("Boşluğun kənar halqası", f["d"][f["edge"]]))
    print(row("Kənar halqasız", f["d"][~f["edge"]]))
    for name, a, b in BANDS:
        m = f["industrial_m"].gt(a) & f["industrial_m"].le(b)
        print(row(f"Sənaye zonasına {name}", f["d"][m]))
        print(row(f"Sənaye zonasına {name}, kənar halqasız", f["d"][m & ~f["edge"]]))
    d = f["d"].dropna().abs()
    print(f"\nŞərt ödənir: {bool(d.mean() < LIMITS[0] and 100 * (d < LIMITS[1]).mean() >= LIMITS[2])}")


if __name__ == "__main__":
    main()

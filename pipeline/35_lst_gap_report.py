import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
from importlib import import_module
import numpy as np, pandas as pd
from api.store import blend

sat = import_module("05_satellite")
from gridlib import CFG, load_grid, cell_km2

s5 = pd.read_parquet(ROOT / "data/processed/05_satellite.parquet").set_index("h3_id")
x = pd.read_parquet(ROOT / "data/interim/lst_fill.parquet").set_index("h3_id").reindex(s5.index)
f = pd.read_parquet(ROOT / "data/processed/06_final.parquet").set_index("h3_id").reindex(s5.index)
res = s5.is_residential
k = sat.smooth_k(cell_km2(load_grid()))
v = s5.lst_c_mean.notna() & x.cv.notna()
d = (x.cv - s5.lst_c_mean)[v]
r = v & res
print(
    "hex yoxlama n",
    v.sum(),
    "bias",
    d.mean().round(2),
    "mae",
    d.abs().mean().round(2),
    "p95",
    d.abs().quantile(0.95).round(2),
    "| yaşayış n",
    r.sum(),
    "bias",
    (x.cv - s5.lst_c_mean)[r].mean().round(2),
    "mae",
    (x.cv - s5.lst_c_mean)[r].abs().mean().round(2),
    "p95",
    (x.cv - s5.lst_c_mean)[r].abs().quantile(0.95).round(2),
    "r",
    np.corrcoef(x.cv[r], s5.lst_c_mean[r])[0, 1].round(3),
)
z = s5.reset_index()
b0 = sat.add_scores(z, k).set_index("h3_id")
sim = z.copy()
sim["lst_c_mean"] = np.where(v, x.cv, np.nan)
b1 = sat.add_scores(sim, k).set_index("h3_id")
q = res & b0.heat_score.notna() & b1.heat_score.notna()
print(
    "istilik balı fərqi yaşayış: mae",
    (b1.heat_score - b0.heat_score)[q].abs().mean().round(1),
    "bias",
    (b1.heat_score - b0.heat_score)[q].mean().round(1),
    "p95",
    (b1.heat_score - b0.heat_score)[q].abs().quantile(0.95).round(1),
)
fl = z.copy()
fl["lst_c_mean"] = z.lst_c_mean.fillna(pd.Series(x.fill.to_numpy()))
b2 = sat.add_scores(fl, k).set_index("h3_id")
K = ["transport", "education", "daily", "green", "noise", "heat"]
w0 = np.array([float(CFG["final"]["weights"][c]) for c in K])


def fin(h):
    a = f[[c + "_score" for c in K]].to_numpy(float).copy()
    a[:, 5] = h
    w = np.where(np.isnan(a), 0, w0)
    return pd.Series(blend(a, w, CFG["final"]["weakest"]), index=f.index)


o, n = fin(f.heat_score.to_numpy(float)), fin(b2.heat_score.to_numpy(float))
print("yenidən hesab fərqi maks", (o - f.final_score)[res].abs().max().round(2))
m = res & f.heat_score.isna()
dd = n - o
print("boş", m.sum(), "öz pikseli yox", (res & s5.lst_c_mean.isna()).sum(), "dolan", (m & b2.heat_score.notna()).sum())
t = b2.lst_c_ring[m]
print("LST", t.describe().round(1).to_dict(), "heat", b2.heat_score[m].describe().round(1).to_dict(), "datası olanlarda heat", f.heat_score[res].median(), "LST", b0.lst_c_ring[res].median())
print(
    "bal fərqi",
    dd[m].describe().round(2).to_dict(),
    "artan>1",
    (dd[m] > 1).sum(),
    "azalan>1",
    (dd[m] < -1).sum(),
    ">5 artan",
    (dd[m] > 5).sum(),
    ">5 azalan",
    (dd[m] < -5).sum(),
    "orta",
    o[m].mean().round(1),
    n[m].mean().round(1),
)
print("kənar hexagonlar (datası olan) >1 dəyişən", (dd[res & ~m].abs() > 1).sum(), dd[res & ~m].abs().max())
p = pd.read_parquet(ROOT / "data/processed/places.parquet")
c = pd.read_parquet(ROOT / "data/processed/place_cells.parquet").set_index("h3_id")
g = pd.DataFrame({"yer": p.label.reindex(c.place.reindex(m[m].index)).fillna("(yalnız rayon)").to_numpy(), "heat": b2.heat_score[m], "lst": t, "o": o[m], "n": n[m], "d": dd[m]})
A = g.groupby("yer").agg(say=("d", "size"), lst=("lst", "mean"), heat=("heat", "mean"), o=("o", "mean"), n=("n", "mean"), d=("d", "mean")).round(1).sort_values("say", ascending=False)
print(A.to_string())
g["r"] = p.label.reindex(c.raion.reindex(m[m].index)).to_numpy()
print(g.groupby("r").agg(say=("d", "size"), d=("d", "mean")).round(1))
for h in ("8a2ce5820347fff",):
    print(h, b2.lst_c_ring[h], b2.heat_score[h], o[h].round(1), n[h].round(1))
print("xırdalan ümumi", (c.place.map(p.label) == "Xırdalan").sum(), "NDVI var", s5.ndvi_mean[m].notna().mean())

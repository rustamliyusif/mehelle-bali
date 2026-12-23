import sys, time, warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
warnings.filterwarnings("ignore")
from importlib import import_module
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, geopandas as gpd, odc.stac, planetary_computer as pc
from odc.geo.geobox import GeoBox
from rasterio.features import rasterize

sat = import_module("05_satellite")
lc = sat.SAT["lst"]
t0 = time.time()
K = {"LC08": (774.8853, 1321.0789), "LC09": (799.0284, 1329.2405)}
g = sat.load_grid()
b = g.total_bounds
gu = g.to_crs(32639)
its = sat.search(lc["collection"], [float(b[0]) - 0.01, float(b[1]) - 0.01, float(b[2]) + 0.01, float(b[3]) + 0.01], {"eo:cloud_cover": {"lt": lc["max_cloud"]}, "platform": {"in": lc["platforms"]}})
its = [i for i in its if i.properties["landsat:wrs_path"] in ("166", "167")]
days = {}
for i in its:
    days.setdefault((i.datetime.date(), i.id[:4]), []).append(i)
f = pd.read_parquet(ROOT / "data/processed/06_final.parquet", columns=["h3_id", "is_residential", "heat_score"]).set_index("h3_id").reindex(g.h3_id)
c = gu.geometry.centroid
x0, x1 = 360000, 440000
miss = (f.is_residential & f.heat_score.isna()).to_numpy()
y0 = np.floor(c.y[miss].min() / 1000) * 1000 - 1000
y1 = np.ceil(c.y[miss].max() / 1000) * 1000 + 1000
x0 = np.floor(c.x[miss].min() / 1000) * 1000 - 1000
gb = GeoBox.from_bbox((x0, y0, x1, y1), crs="EPSG:32639", resolution=30)
print(gb.shape, len(days), flush=True)


def one(kv):
    (day, sat8), it = kv
    d = odc.stac.load(
        [pc.sign(i) for i in it], bands=["lwir11", "trad", "atran", "urad", "drad", "emis", "qa_pixel", "red", "nir08"], geobox=gb, resampling="nearest", groupby="solar_day", chunks=None
    ).isel(time=0)
    h = lambda k, s, nd=-9999: np.where(d[k].values == nd, np.nan, d[k].values.astype("float32") * s)
    fill = (d.qa_pixel.values & 1) > 0
    red = h("red", 2.75e-5, 0) - 0.2
    nir = h("nir08", 2.75e-5, 0) - 0.2
    r = [h("lwir11", 0.00341802, 0) + 149 - 273.15, (h("trad", 0.001) - h("urad", 0.001)) / h("atran", 1e-4), h("drad", 0.001), h("emis", 1e-4), (nir - red) / (nir + red), red]
    r = [np.where(fill, np.nan, q).astype("float32") for q in r]
    print(day, sat8, round(time.time() - t0), flush=True)
    return sat8, r


with ThreadPoolExecutor(6) as ex:
    R = list(ex.map(one, days.items()))
md = lambda k: np.nanmedian(np.stack([r[k] for _, r in R]), axis=0)
off = md(0)
emis = md(3)
nd = md(4)
red = md(5)
ok = np.isfinite(emis) & np.isfinite(nd) & np.isfinite(red)
X = np.stack([np.ones_like(nd), nd, nd**2, red, red**2], -1)
fold = (np.arange(gb.shape[1]) // 66 % 4)[None, :] * np.ones((gb.shape[0], 1), int)


def fit(m):
    return np.linalg.lstsq(X[m], emis[m], rcond=None)[0]


def lst(e):
    out = []
    for s8, r in R:
        k1, k2 = K[s8]
        out.append((k2 / np.log(k1 / ((r[1] - (1 - e) * r[2]) / e) + 1) - 273.15).astype("float32"))
    return np.nanmedian(np.stack(out), axis=0)


e_cv = np.full(nd.shape, np.nan)
for k in range(4):
    e_cv[fold == k] = np.clip(X[fold == k] @ fit(ok & (fold != k)), 0.88, 0.995)
cv = lst(e_cv)
e_all = np.clip(X @ fit(ok), 0.88, 0.995)
full = lst(e_all)
v = np.isfinite(off) & np.isfinite(cv)
bias = float(np.nanmedian((cv - off)[v]))
print("piksel: n", v.sum(), "bias", round(bias, 3), "sd", (cv - off)[v].std().round(3), "emis sd", (e_cv - emis)[ok].std().round(4), flush=True)
lab = rasterize(((q, i + 1) for i, q in enumerate(gu.geometry)), out_shape=gb.shape, transform=gb.transform, fill=0, dtype="int32")


def hx(a):
    m = (lab > 0) & np.isfinite(a)
    n = np.bincount(lab[m], minlength=len(g) + 1)
    return (np.bincount(lab[m], weights=a[m], minlength=len(g) + 1) / np.where(n, n, np.nan))[1:], n[1:]


o = {"h3_id": g.h3_id.to_numpy()}
for k, a in (("off", off), ("cv", cv - bias), ("fill", full - bias), ("nd", nd), ("red", red)):
    o[k], o[k + "_n"] = hx(a)
pd.DataFrame(o).to_parquet(ROOT / "data/interim/lst_fill.parquet")
print("done", round(time.time() - t0))

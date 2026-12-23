import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from multiprocessing import get_context
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from shapely import STRtree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
from api.store import blend  # noqa: E402
from api.text import normalize  # noqa: E402
from gridlib import CFG, RES, UTM, load_grid  # noqa: E402

W = import_module("24_enrich_access")
P4 = import_module("04_scores")
A = W.access
OUT = ROOT / "data" / "processed"
KEYS = ["transport", "education", "daily", "green", "noise", "heat"]
SC = CFG["scores"]
SUB_RES = RES + 2
TYPES = [
    ("çıxarılmır", r"iran tedris mektebi|xabad or avner|avtomobilist|buratino mektebeqeder"),
    ("başqa obyekt", r"\baptek|mediline|medilayn|yataqxana|yatagxana|dusergesi|asude vaxt|cay bagcasi|siginacag|usaq evi\b"),
    ("avtoməktəb", r"\bavto ?mekteb|\bavtomekteb|suruculuk|driving|avtosus"),
    ("kollec və peşə təhsili", r"kollec|college|texniik?um|\bpese\b|hospitality|universitet(?!i nezdinde)|institut"),
    ("kurs və tədris mərkəzi", r"\bkurs|kuesl|tedris merkez|tehsil merkez|hazirliq|edu company|school of data|startup|tedris kurs|language|course|training|yaradiciliq merkez|sagird evi"),
    ("musiqi, idman, şahmat", r"musiqi|\bidman|sahmat|shahmat|qizil firca|incesenet mekteb"),
]
DOUBT = r"english school|master school|genius school|emi school|demir ?yolu? lise|akademiya|inkisaf merkez|montessori|abc first|istedadlar"
ASKED = ["avtoməktəb", "kollec və peşə təhsili", "kurs və tədris mərkəzi"]


def kind_of(name) -> str:
    if not isinstance(name, str):
        return "adsız"
    n = normalize(name)
    if re.search(r"olimpiya idman liseyi", n):
        return "uyğundur"
    for kind, rx in TYPES:
        if re.search(rx, n):
            return "uyğundur" if kind == "çıxarılmır" else kind
    return "uyğundur"


def scores() -> pd.DataFrame:
    f = pd.read_parquet(OUT / "06_final.parquet").set_index("h3_id")
    return f[f["is_residential"]]


def total(f: pd.DataFrame, **over) -> np.ndarray:
    s = np.column_stack([over.get(k, f[f"{k}_score"]) for k in KEYS]).astype(float)
    w = np.where(np.isnan(s), 0.0, [float(CFG["final"]["weights"][k]) for k in KEYS])
    return blend(s, w, CFG["final"]["weakest"])


def effect(title: str, f: pd.DataFrame, base: np.ndarray, new: np.ndarray):
    d = new - base
    print(f"{title}: dəyişən (>0,1) {int((abs(d) > 0.1).sum())}, >1 {int((abs(d) > 1).sum())}, >5 {int((abs(d) > 5).sum())} (artan {int((d > 5).sum())}, azalan {int((d < -5).sum())}), min {d.min():.1f}, maks {d.max():.1f}, orta {d.mean():+.2f}")
    return pd.Series(d, index=f.index)


def place_of() -> pd.Series:
    p, c = pd.read_parquet(OUT / "places.parquet"), pd.read_parquet(OUT / "place_cells.parquet").set_index("h3_id")
    return c["place"].map(p["label"]).fillna(c["raion"].map(p["label"]))


def education(f: pd.DataFrame, base: np.ndarray, where: pd.Series):
    print("\n# Məktəb və bağça siyahısı")
    lists = {}
    for cat in SC["education"]["categories"]:
        g, _ = A.objects_for(cat)
        g["kind"] = g["name"].map(kind_of)
        lists[cat] = g
        print(f"\n## {cat}: {len(g)}", g["kind"].value_counts().to_dict())
        src = g["source"].fillna("osm") if "source" in g else pd.Series("osm", index=g.index)
        for k, x in g[~g["kind"].isin(["uyğundur", "adsız"])].groupby("kind"):
            pt = x.geometry.representative_point().to_crs(4326)
            for i in x.index:
                print(f"{cat}|{k}|{x.at[i, 'name']}|{x.at[i, 'obj']}|{src[i]}|{pt[i].y:.5f}, {pt[i].x:.5f}")
        for i in g.index[g["kind"].eq("uyğundur") & g["name"].map(lambda v: bool(re.search(DOUBT, normalize(v))) if isinstance(v, str) else False)]:
            print(f"{cat}|şübhəli, çıxarılmayıb|{g.at[i, 'name']}|{g.at[i, 'obj']}|{src[i]}")
    meta = json.loads((A.RAW / "meta.json").read_text())
    grid = load_grid()
    net = W.walk_net(meta, gpd.read_file(A.RAW / "boundary.gpkg").to_crs(4326).union_all())
    W.NET["dem"], _ = W.slope_matrix(net, CFG["slope"]["dem"])
    t = W.Table(net, grid)
    win = SC["count"]["window_min"]
    sets = {"indiki": [], "soruşulan növlər çıxarılır": ASKED, "əlavə olaraq səhv obyektlər": [*ASKED, "başqa obyekt"],
            "əlavə olaraq musiqi, idman, şahmat": [*ASKED, "başqa obyekt", "musiqi, idman, şahmat"]}
    keys = {}
    for cat, g in lists.items():
        objs, snaps = A.source_nodes(g, net["xy"], t.tree)
        kinds = g.drop_duplicates("obj").set_index("obj")["kind"]
        for title, drop in sets.items():
            v = Path(f"{len(keys)}")
            keys[(title, cat)] = v
            t.objs[(str(v), cat)] = {o: sorted(int(net["snap"][i]) for i in ns) for o, ns in objs.items() if snaps[o] <= A.MAX_POI_SNAP_M and kinds[o] not in drop}
    ed, res = {}, grid["h3_id"].isin(f.index).to_numpy()
    with ProcessPoolExecutor(4, mp_context=get_context("fork")) as pool:
        for title in sets:
            cols = pd.concat([t.column("dem", keys[(title, c)], c, [win], pool) for c in lists], axis=1)
            sub = [P4.mixed_score(cols, c, SC).round(1) for c in lists]
            ed[title] = pd.Series(pd.concat(sub, axis=1).mean(axis=1).to_numpy()[res], index=grid["h3_id"][res]).reindex(f.index)
    print("\nyoxlama: indiki təhsil balı ilə fərq, maks", round(float((ed["indiki"] - f["education_score"]).abs().max()), 2))
    for title in list(sets)[1:]:
        d = effect(title, f, base, total(f, education=f["education_score"] + ed[title] - ed["indiki"]))
        if title == "soruşulan növlər çıxarılır":
            show = d[d.abs() > 5]
            print("  >5 yerlər:", where.reindex(show.index).value_counts().to_dict())
            for h in d.abs().nlargest(15).index:
                print(f"  {h}|{where[h]}|təhsil {f.education_score[h]:.1f} → {f.education_score[h] + ed[title][h] - ed['indiki'][h]:.1f}|yekun {f.final_score[h]:.1f} → {f.final_score[h] + d[h]:.1f}")
    print("  Koroğlu", {t_: round(float(ed[t_]["8a2ce58e58affff"]), 1) for t_ in sets})


def noise(f: pd.DataFrame, base: np.ndarray, where: pd.Series):
    print("\n# Səs-küy hexagon üzrə orta ilə")
    cfg = SC["noise"]
    layers = {"highway": gpd.read_parquet(A.RAW / "road.parquet"), "railway": gpd.read_parquet(A.RAW / "railway.parquet")}
    kids = [h3.cell_to_children(h, SUB_RES) for h in f.index]
    n = len(kids[0])
    ll = np.array([h3.cell_to_latlng(c) for k in kids for c in k])
    pts = gpd.GeoSeries(gpd.points_from_xy(np.r_[f["lon"], ll[:, 1]], np.r_[f["lat"], ll[:, 0]]), crs=4326).to_crs(UTM).to_numpy()
    per = []
    for src in cfg["sources"].values():
        g = layers[src["tag"]]
        g = g[g[src["tag"]].isin(src["values"])]
        if cfg.get("exclude_tunnel"):
            g = g[g.get("tunnel", pd.Series(index=g.index)).ne("yes")]
        idx, dist = STRtree(g.to_crs(UTM).geometry.to_numpy()).query_nearest(pts, return_distance=True, all_matches=False)
        d = np.full(len(pts), np.nan)
        d[idx[0]] = dist
        per.append(P4.proximity_score(d, src["tau_m"]).to_numpy())
    s = np.min(per, axis=0)
    center, mean = s[: len(f)], s[len(f):].reshape(len(f), n).mean(axis=1)
    print(f"nöqtə: hər hexagonda {n}; yoxlama: indiki səs-küy balı ilə fərq, maks {np.abs(center - f['noise_score']).max():.2f}")
    dn = mean - center
    print(f"səs-küy balı: orta fərq {dn.mean():+.2f}, |fərq| >5 {int((abs(dn) > 5).sum())}, >10 {int((abs(dn) > 10).sum())}, min {dn.min():.1f}, maks {dn.max():.1f}")
    d = effect("yekun", f, base, total(f, noise=mean))
    low = center < 20
    print(f"mərkəzi yolun yanında olan (<20 bal) {int(low.sum())} hexagon: səs-küy orta {center[low].mean():.1f} → {mean[low].mean():.1f}, yekun {d[low].mean():+.2f}")
    m = pd.Series(mean, index=f.index)
    for h in ["8a2ce581dbb7fff", *d.abs().nlargest(20).index]:
        print(f"{h}|{where[h]}|{f.lat[h]:.5f}, {f.lon[h]:.5f}|{f.noise_score[h]:.1f}|{m[h]:.1f}|{f.final_score[h]:.1f}|{f.final_score[h] + d[h]:.1f}|{d[h]:+.1f}")


def main():
    f, where = scores(), place_of()
    base = total(f)
    print("yoxlama: indiki yekun balla fərq, maks", round(float(np.abs(base - f["final_score"]).max()), 2))
    noise(f, base, where)
    education(f, base, where)


if __name__ == "__main__":
    main()

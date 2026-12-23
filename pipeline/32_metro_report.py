import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
import metro  # noqa: E402
from gridlib import CFG, UTM  # noqa: E402

DATA = ROOT / "data" / "processed"
M_PER_MIN = CFG["walk_speed_kmh"] * 1000 / 60
PARTS = ["education", "daily", "green", "noise", "heat"]


def num(v, d: int = 1) -> str:
    return "60+" if pd.isna(v) else f"{v:.{d}f}".replace(".", ",")


def load(d: Path) -> pd.DataFrame:
    f = pd.read_parquet(d / "06_final.parquet", columns=["h3_id", "lat", "lon", "is_residential", "final_score", "transport_score", "metro_name", *[f"{p}_score" for p in PARTS]])
    a = pd.read_parquet(d / "03_access.parquet", columns=["h3_id", "metro_min", "bus_stop_min"])
    return f.merge(a, on="h3_id").set_index("h3_id")


def main(prev: str):
    old, new = load(Path(prev)), load(DATA)
    both = old.index[old["is_residential"]].intersection(new.index[new["is_residential"]])
    old, new = old.loc[both], new.loc[both]
    same = np.isclose(old["bus_stop_min"], new["bus_stop_min"], equal_nan=True)
    for p in PARTS:
        same &= np.isclose(old[f"{p}_score"], new[f"{p}_score"], equal_nan=True)
    d = (new["final_score"] - old["final_score"]).round(1)
    pts = gpd.read_parquet(DATA / "metro_points.parquet").to_crs(UTM)
    ent, cen = pts[pts["kind"].eq("entrance")], pts[pts["kind"].eq("center")]
    used = pts[pts["status"].eq("used")]
    c = gpd.GeoSeries(gpd.points_from_xy(new["lon"], new["lat"]), crs=4326).to_crs(UTM)
    xy = np.c_[c.x, c.y]
    dc, ic = cKDTree(np.c_[cen.geometry.x, cen.geometry.y]).query(xy)
    du, _ = cKDTree(np.c_[used.geometry.x, used.geometry.y]).query(xy)
    t = pd.DataFrame({"station": cen["station"].to_numpy()[ic], "center_m": dc, "used_m": du, "delta": d, "old": old["final_score"], "new": new["final_score"],
                      "told": old["metro_min"], "tnew": new["metro_min"], "same": same}, index=both)
    counts = {"up1": int((d > 1).sum()), "up5": int((d > 5).sum()), "down1": int((d < -1).sum()), "max": float(d.max()), "min": float(d.min()),
              "changed": int((d != 0).sum()), "other_components_changed": int((~same).sum())}
    print(json.dumps(counts))
    meta = json.loads((ROOT / "data/raw/meta.json").read_text())["source"]
    L = ["# 20 — Metroya vaxt girişlərdən\n",
         f"OSM: {meta['name']}, {meta.get('data_timestamp')}. Müqayisə stansiyanın mərkəzindən hesablanan əvvəlki nəticə ilədir.\n", "## Girişlər\n",
         f"- OSM-də {len(ent)} giriş var, {int(ent['status'].eq('used').sum())}-i istifadə olunur. Onların hər biri işləyən stansiyaya bağlıdır.",
         f"- Girişi olmayan və mərkəz nöqtəsi qalan stansiyalar: {', '.join(cen.loc[cen['status'].eq('used'), 'station']) or 'yoxdur'}.", ""]
    why = {"closed": "tikilir və ya bağlıdır", "station_closed": "stansiya işləmir", "far": "işləyən stansiyadan uzaqdır", "no_path": "piyada yoluna bağlanmır"}
    out = ent[ent["status"].ne("used")]
    if len(out):
        L += ["| Çıxarılan giriş | Stansiya | Səbəb |", "|---|---|---|"] + [f"| n{r.id} | {r.station} | {why[r.status]} |" for r in out.itertuples()] + [""]
    L += ["| Stansiya | İstifadə olunan giriş | Stansiyadan ən uzaq giriş, m |", "|---|---:|---:|"]
    for s, g in ent[ent["status"].eq("used")].groupby("station"):
        L.append(f"| {s} | {len(g)} | {g['station_m'].max():.0f} |")
    L += ["", "## Balın dəyişməsi\n", f"- 1-dən çox artan: {counts['up1']} hexagon, 5-dən çox artan: {counts['up5']}, ən böyük artım {num(counts['max'])}.",
          f"- 1-dən çox azalan: {counts['down1']} hexagon, ən böyük azalma {num(-counts['min'])}.",
          f"- Metrodan başqa komponenti dəyişən hexagon: {counts['other_components_changed']}.\n", "## Balı 1-dən çox azalan hexagonlar\n",
          "Əvvəl marşrut stansiyanın mərkəz nöqtəsində bitirdi. Bu nöqtə yerin altındadır və ora küçədən giriş yoxdur. İndi marşrut real girişə qədər gedir.\n",
          "| Hexagon | Stansiya | Mərkəzə düz xətt, m | Ən yaxın girişə düz xətt, m | Metro əvvəl, dəq | Metro indi, dəq | Bal əvvəl | Bal indi |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    low = t[t["delta"] < -1].sort_values(["station", "delta"])
    for r in low.itertuples():
        L.append(f"| {r.Index} | {r.station} | {r.center_m:.0f} | {r.used_m:.0f} | {num(r.told)} | {num(r.tnew)} | {num(r.old)} | {num(r.new)} |")
    lim = CFG["metro"]["detour"]
    far = metro.detours(new["lat"].to_numpy(), new["lon"].to_numpy(), new["metro_min"].to_numpy(), M_PER_MIN, pts)
    was = metro.detours(new["lat"].to_numpy(), new["lon"].to_numpy(), old["metro_min"].to_numpy(), M_PER_MIN, pts)
    L += ["", f"## Metroya düz xətlə {lim['straight_m']} m-dən yaxın, yolu {lim['route_m']} m-dən uzun hexagonlar\n", f"Əvvəl {len(was)}, indi {len(far)}. Yol vaxtdan hesablanıb (dəqiqədə {M_PER_MIN:.0f} m).\n",
          "| Hexagon | Koordinat | Stansiya | Düz xətt, m | Yol, m |", "|---|---|---|---:|---:|"]
    for r in far.sort_values("route_m", ascending=False).itertuples():
        L.append(f"| {both[r.Index]} | {new['lat'].iloc[r.Index]:.5f}, {new['lon'].iloc[r.Index]:.5f} | {r.station} | {r.straight_m:.0f} | {num(r.route_m, 0)} |")
    (ROOT / "docs" / "20-metro-girisleri.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    print(low["station"].value_counts().to_dict(), "mərkəz girişdən yaxın", int((low["center_m"] < low["used_m"]).sum()), "/", len(low))


if __name__ == "__main__":
    main(sys.argv[1])

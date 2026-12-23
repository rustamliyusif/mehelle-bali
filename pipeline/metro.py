import geopandas as gpd
import numpy as np
import pandas as pd
from gridlib import CFG, UTM
from scipy.spatial import cKDTree

MC = CFG["metro"]
COLUMNS = ["id", "station", "kind", "status", "station_m", "geometry"]


def shut(g: pd.DataFrame) -> pd.Series:
    out = g["construction"].notna() if "construction" in g else pd.Series(False, index=g.index)
    for tag, values in MC["closed_tags"].items():
        if tag in g:
            out |= g[tag].astype(str).str.strip().str.lower().isin(values)
    return out


def is_exit(g: pd.DataFrame) -> pd.Series:
    return g["name"].fillna("").str.contains("çıxış", case=False) | g["railway"].eq("subway_entrance")


def link(stations: gpd.GeoDataFrame, entrances: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    st = stations[~is_exit(stations)].to_crs(UTM).reset_index(drop=True)
    st["station"] = st["name"].fillna(st["id"].astype(str))
    st["open"] = ~shut(st).to_numpy()
    en = entrances.to_crs(UTM).reset_index(drop=True)
    en["point"] = en.geometry.representative_point()
    en = en.set_geometry("point")
    dist = np.array([st.geometry.distance(p).to_numpy() for p in en["point"]]).reshape(len(en), len(st))
    near = dist.argmin(axis=1) if len(en) else np.array([], dtype=int)
    closed = shut(en).to_numpy()
    rows = []
    for i in range(len(en)):
        named = MC["entrance_station"].get(int(en["id"].iloc[i]))
        j, d = near[i], dist[i, near[i]]
        if named is not None and st.loc[st["open"], "station"].eq(named).any():
            mine = np.flatnonzero(st["station"].eq(named) & st["open"])
            j = mine[dist[i, mine].argmin()]
            d = dist[i, j]
        status = "closed" if closed[i] else "far" if d > MC["entrance_max_m"] else "station_closed" if not st["open"].iloc[j] else "used"
        rows.append({"id": int(en["id"].iloc[i]), "station": st["station"].iloc[j], "kind": "entrance", "status": status,
                     "station_m": round(float(d), 1), "geometry": en["point"].iloc[i]})
    has = {r["station"] for r in rows if r["status"] == "used"}
    for r in st[st["open"]].itertuples():
        rows.append({"id": int(r.id), "station": r.station, "kind": "center", "status": "has_entrance" if r.station in has else "used",
                     "station_m": 0.0, "geometry": r.geometry})
    return gpd.GeoDataFrame(rows, columns=COLUMNS, geometry="geometry", crs=UTM)


def drop_unreachable(points: gpd.GeoDataFrame, xy: np.ndarray) -> gpd.GeoDataFrame:
    out = points.copy()
    d, _ = cKDTree(xy).query(np.c_[out.geometry.x, out.geometry.y])
    out["snap_m"] = np.round(d, 1)
    off = out["kind"].eq("entrance") & out["status"].eq("used") & (d > MC["entrance_snap_m"])
    out.loc[off, "status"] = "no_path"
    has = set(out.loc[out["kind"].eq("entrance") & out["status"].eq("used"), "station"])
    center = out["kind"].eq("center")
    out.loc[center, "status"] = np.where(out.loc[center, "station"].isin(has), "has_entrance", "used")
    return out


def detours(lat, lon, minutes, m_per_min: float, points: gpd.GeoDataFrame) -> pd.DataFrame:
    c = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=4326).to_crs(UTM)
    p = points[points["status"].eq("used")].to_crs(UTM)
    d, i = cKDTree(np.c_[p.geometry.x, p.geometry.y]).query(np.c_[c.x, c.y])
    out = pd.DataFrame({"straight_m": np.round(d), "route_m": np.round(np.asarray(minutes, dtype=float) * m_per_min), "station": p["station"].to_numpy()[i]})
    lim = MC["detour"]
    return out[(out["straight_m"] < lim["straight_m"]) & ~(out["route_m"] <= lim["route_m"])]

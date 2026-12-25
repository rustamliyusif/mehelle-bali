import h3
import h3.api.numpy_int as h3n
import numpy as np
import pandas as pd
from api.places import meters
from api.store import COMPONENTS, LEVELS, Store
from api.text import normalize
from gridlib import CFG

PC = CFG["places"]
ABSHERON = "Abşeron rayonu"
CITY = "Sumqayıt"


def one(v, digits: int = 1) -> float | None:
    return None if v is None or not np.isfinite(v) else round(float(v), digits)


def component_means(s: np.ndarray) -> list[float | None]:
    return [one(np.nanmean(c)) if np.isfinite(c).any() else None for c in s.T]


def street(store: Store, lat: float, lon: float) -> str | None:
    idx = store.nearby(lat, lon)
    idx = np.array([i for i in idx if store.rv_kinds[store.rv_kind_code[i]] == "street"], dtype=int)
    if not len(idx):
        return None
    d = meters(lat, lon, store.rv_lat[idx], store.rv_lon[idx])
    return store.rv_label(int(idx[d.argmin()])) if d.min() <= PC["street_radius_m"] else None


def parts(store: Store, ids: list[int], final: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> list[dict] | None:
    at = {c: i for i, c in enumerate(ids)}
    means = np.full(len(ids), np.nan)
    for i, c in enumerate(ids):
        near = [at[x] for x in h3n.grid_disk(c, 1).tolist() if x in at]
        if len(near) >= PC["part_min_cells"]:
            means[i] = final[near].mean()
    if np.isfinite(means).sum() < 2:
        return None
    return [{"score": one(means[i]), "lat": round(float(lat[i]), 6), "lon": round(float(lon[i]), 6), "street": street(store, lat[i], lon[i])}
            for i in (int(np.nanargmax(means)), int(np.nanargmin(means)))]


def metro(a: pd.DataFrame, lat: float, lon: float, stations: pd.DataFrame) -> dict:
    reach = a["metro_min"].notna()
    out = {"share": round(float(reach.mean()), 3)}
    if reach.any():
        near = a[reach]
        out |= {"name": near["metro_name"].mode().sort_values().iloc[0], "min": int(max(1, round(near["metro_min"].min()))), "mean": one(near["metro_min"].mean())}
    else:
        d = meters(lat, lon, stations["lat"].to_numpy(), stations["lon"].to_numpy())
        out |= {"name": stations["label"].iloc[int(d.argmin())], "km": one(d.min() / 1000)}
    return out


def bus(v: np.ndarray) -> dict:
    near = v[np.isfinite(v)]
    return {"share": round(len(near) / len(v), 3), **({"mean": one(near.mean())} if len(near) else {})}


def near_industry(v: np.ndarray) -> dict:
    return {"median_m": int(round(float(np.median(v)), -2)), "within_km": round(float((v <= 1000).mean()), 3)}


def neighbours(units: pd.DataFrame, members: dict[int, np.ndarray], lat: np.ndarray, lon: np.ndarray) -> dict[int, list[int]]:
    out = {}
    for i, rows in members.items():
        found = []
        for j, other in members.items():
            if i == j or units["kind"].iloc[i] != units["kind"].iloc[j]:
                continue
            gap = max(lat[other].min() - lat[rows].max(), lat[rows].min() - lat[other].max(), 0) * 111_320
            if gap > PC["neighbour_max_m"]:
                continue
            small, big = (rows, other) if len(rows) <= len(other) else (other, rows)
            d = min(float(meters(lat[k], lon[k], lat[big], lon[big]).min()) for k in small[:: max(1, len(small) // 150)])
            if d <= PC["neighbour_max_m"]:
                found.append((round(d / 200), -len(other), j))
        out[i] = [j for *_, j in sorted(found)[: PC["neighbours"]]]
    return out


def neighbourhoods(store: Store, units: pd.DataFrame, cells: pd.DataFrame) -> tuple[dict, list[str], list[dict]]:
    rows = np.flatnonzero(store.residential)
    ids = [h3.int_to_str(int(x)) for x in store.ids[rows]]
    cells = cells.loc[ids]
    a = pd.read_parquet(store.data_dir / "03_access.parquet", columns=["h3_id", "metro_name", "metro_min", "bus_stop_min", "school_n15", "market_n15"]).set_index("h3_id").loc[ids]
    final = pd.read_parquet(store.data_dir / "06_final.parquet", columns=["h3_id", "final_score"]).set_index("h3_id")["final_score"].loc[ids].to_numpy(float)
    lat, lon, s, level = store.lat[rows], store.lon[rows], store.S[rows], store.level[rows]
    place, raion = cells["place"].to_numpy(), cells["raion"].to_numpy()
    n_raion = int(units["kind"].eq("raion").sum())
    c = store.search_cols
    stations = pd.DataFrame([{"label": c["label"][i], "lat": c["lat"][i], "lon": c["lon"][i]} for i in range(len(c["label"])) if c["kind"][i] == "metro"])
    shown = np.flatnonzero(units["page"].to_numpy())
    members = {int(i): np.flatnonzero((raion if i < n_raion else place) == i) for i in shown}
    near = neighbours(units, members, lat, lon)
    area = units["label"].iloc[:n_raion].tolist()
    city = ~np.isin(raion, [area.index(x) for x in (ABSHERON, CITY) if x in area])
    own_city = raion == area.index(CITY) if CITY in area else np.zeros(len(rows), dtype=bool)
    lay = pd.read_parquet(store.data_dir / "14_layers.parquet").set_index("h3_id").loc[ids]
    industry = lay["industrial_m"].to_numpy(float)
    train = lambda k: {"train": {"name": lay["train_name"].iloc[k], "km": one(lay["train_m"].iloc[k] / 1000)}}
    slug = units["slug"].tolist()
    path = store.data_dir / "bus_note.parquet"
    line = np.isin(ids, pd.read_parquet(path)["h3_id"]) if path.exists() else np.zeros(len(ids), dtype=bool)

    def stats(m: np.ndarray) -> dict:
        return {"score": one(final[m].mean()), "components": component_means(s[m]), "schools": one(a["school_n15"].to_numpy()[m].mean()), "markets": one(a["market_n15"].to_numpy()[m].mean())}

    out = []
    for i, m in members.items():
        u = units.iloc[i]
        mid = m[int(meters(lat[m].mean(), lon[m].mean(), lat[m], lon[m]).argmin())]
        out.append({
            "slug": u["slug"], "label": u["label"], "kind": u["kind"], "raion": units["slug"].iloc[units.index[units["label"].eq(u["raion"])][0]],
            "border": "admin" if u["kind"] == "raion" else "osm" if u["drawn"] else "point", "cells": len(m), **stats(m),
            "min": one(final[m].min()), "max": one(final[m].max()), "heat_gap": round(float(np.isnan(s[m][:, list(COMPONENTS).index("heat")]).mean()), 3),
            **({"heat_est": round(float(store.heat_est[rows][m].mean()), 3)} if store.heat_est[rows][m].any() else {}),
            "levels": {k: round(float((level[m] == j).mean()), 3) for j, k in enumerate(LEVELS)},
            "metro": metro(a.iloc[m], lat[mid], lon[mid], stations),
            **({"bus": bus(a["bus_stop_min"].to_numpy(float)[m]), "industry": near_industry(industry[m]), **train(mid), **({"bus_gap": True} if u["label"].split(" (")[0] in PC["bus_gap"] else {})} if u["raion"] == CITY else {}),
            **({"bus_line": round(float(line[m].mean()), 3)} if line[m].mean() > PC["bus_line_share"] else {}),
            "parts": parts(store, store.ids[rows][m].tolist(), final[m], lat[m], lon[m]),
            "center": [round(float(lat[mid]), 6), round(float(lon[mid]), 6)], "neighbours": [slug[j] for j in near[i]],
        })
    keys = [{"slug": u["slug"], "label": u["label"], "key": normalize(u["label"]) if u["kind"] == "raion" else units["key"].iloc[units.index[units["slug"].eq(u["slug"])][0]],
             "lat": u["center"][0], "lon": u["center"][1]} for u in out]
    at = {int(i): str(k) for k, i in enumerate(members)}
    own = [at.get(int(p)) or at.get(int(r)) or "." for p, r in zip(place, raion)]
    data = {"computed_at": store.computed_at, "methods": store.methods, "radius_m": PC["point_radius_m"], "notable": PC["notable_diff"], **({"bus_note": int(line.sum())} if path.exists() else {}), "skipped": int((~units["page"]).sum()),
            **({"sumqayit": {"cells": int(own_city.sum()), **stats(np.flatnonzero(own_city))}} if own_city.any() else {}),
            "min_cells": PC["min_cells"], "max_low_share": PC["max_low_share"], "city": {"cells": int(city.sum()), **stats(np.flatnonzero(city))}, "items": out}
    return data, own, keys

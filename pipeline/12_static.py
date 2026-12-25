import hashlib
import json
import sys
from importlib import import_module
from pathlib import Path

import h3
import h3.api.numpy_int as h3n
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from api.main import info
from api.store import AGG_RES, COMPONENTS, LEVELS, Store
from gridlib import cell_km2, load_grid
from neighbourhoods import neighbourhoods
import slugs

F = import_module("06_final")
ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "web" / "public" / "data"
SERVER = ROOT / "web" / "server-data"
CHUNK_RES = 6
NONE = -1
DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
FINDER_MINUTES = {"metro": "metro_min", "bus": "bus_stop_min", "school": "school_min", "kindergarten": "kindergarten_min",
                  "market": "market_min", "pharmacy": "pharmacy_min", "clinic": "clinic_min", "park": "park_large_min"}
LAYER_MINUTES = {"university": "university_min", "hospital": "hospital_min"}


def dump(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


class Writer:
    def __init__(self, root: Path):
        self.root = root
        self.kept: set[Path] = set()

    def hashed(self, name: str, obj) -> str:
        body = dump(obj)
        digest = hashlib.sha256(body).hexdigest()[:10]
        self.plain(f"{name}-{digest}.json", body)
        return digest

    def plain(self, name: str, body: bytes) -> None:
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_bytes() != body:
            p.write_bytes(body)
        self.kept.add(p)

    def prune(self) -> int:
        old = [p for p in self.root.rglob("*") if p.is_file() and p not in self.kept]
        for p in old:
            p.unlink()
        return len(old)


def ints(v: np.ndarray, scale: int) -> list[int]:
    return np.where(np.isnan(v), NONE, np.round(np.nan_to_num(v) * scale)).astype(int).tolist()


def columns(S: np.ndarray, scale: int) -> list[list[int]]:
    return [ints(S[:, j], scale) for j in range(S.shape[1])]


def delta(v: list[int]) -> list[int]:
    return [b - a for a, b in zip([0, *v], v)]


def groups(ids: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    parent = np.fromiter((h3n.cell_to_parent(x, CHUNK_RES) for x in ids), dtype=np.uint64, count=len(ids))
    pos = np.fromiter((h3n.cell_to_child_pos(x, CHUNK_RES) for x in ids), dtype=np.int64, count=len(ids))
    return parent, pos, np.lexsort((pos, parent))


def bus_gap(store: Store) -> set[str]:
    units, cells = pd.read_parquet(store.data_dir / "places.parquet"), pd.read_parquet(store.data_dir / "place_cells.parquet")
    names = units.index[units["label"].str.split(" (", regex=False).str[0].isin(F.CFG["places"]["bus_gap"])]
    return set(cells.loc[cells["place"].isin(names), "h3_id"])


def bus_line(store: Store) -> set[str]:
    path = store.data_dir / "bus_note.parquet"
    return set(pd.read_parquet(path)["h3_id"]) if path.exists() else set()


def hex_facts(store: Store) -> list[dict | None]:
    df = pd.read_parquet(store.data_dir / "03_access.parquet")
    df = df.merge(pd.read_parquet(store.data_dir / "04_scores.parquet"), on="h3_id")
    s5 = F.sat.add_scores(pd.read_parquet(store.data_dir / "05_satellite.parquet"), F.sat.smooth_k(cell_km2(load_grid())))
    if "lst_filled" not in s5:
        s5["lst_filled"] = False
    df = df.merge(s5[["h3_id", "ndvi_ring", "lst_c_ring", "lst_filled"]], on="h3_id")
    df = df.merge(pd.read_parquet(store.data_dir / "h3_grid.parquet", columns=["h3_id", "region"]), on="h3_id")
    lay = pd.read_parquet(store.data_dir / "14_layers.parquet")
    df = df.merge(lay[[k for k in ("h3_id", "industrial_m", "train_m", "train_name") if k in lay]], on="h3_id", how="left").set_index("h3_id")
    gap, line = bus_gap(store), bus_line(store)
    want = [h3.int_to_str(int(x)) for x in store.ids]
    df = df.reindex(want).reset_index()
    out: list[dict | None] = [None] * len(want)
    for r in df[store.residential | store.nonres].to_dict("records"):
        i = store.row(r["h3_id"])
        text = F.explain(r)
        if text != store.explanations(i):
            raise SystemExit(f"{r['h3_id']}: izah 06_final ilə uyğun deyil: {text} != {store.explanations(i)}")
        own = r["region"] == F.NO_METRO
        out[i] = F.facts(r) | {
            "industry": int(r["industrial_m"] // 100 * 100) if own else None,
            "near_industry": bool(r["industrial_m"] < F.CFG["places"]["heat_near_industry_m"]),
            "train": int(round(r["train_m"], -2)) if own else None,
            "train_name": r["train_name"] if own else None,
            "bus_gap": own and r["h3_id"] in gap,
            "bus_line": bool(store.residential[i]) and r["h3_id"] in line,
        }
    return out


def chunk(store: Store, facts: list, rows: np.ndarray, pos: np.ndarray) -> dict:
    f = [facts[i] for i in rows]
    names = sorted({x["metro_name"] for x in f if x["metro_name"]})
    noise = sorted({x["noise"] for x in f if x["noise"]})
    trains = sorted({x["train_name"] for x in f if x["train_name"]})
    num = lambda k: [NONE if x[k] is None else x[k] for x in f]
    fixed = lambda k, m: [None if x[k] is None else round(float(x[k]) * m) for x in f]
    return {
        "pos": delta(pos.tolist()),
        "level": store.level[rows].tolist(),
        "s": columns(store.S[rows], 10),
        "metroNames": names,
        **({"trainNames": trains} if trains else {}),
        "noiseKinds": [F.NOISE_AZ.get(k, k) for k in noise],
        "facts": {
            "metro": num("metro"),
            "metroName": [names.index(x["metro_name"]) if x["metro_name"] else NONE for x in f],
            **{k: num(k) for k in ("bus", "schools", "kindergartens", "school", "markets", "pharmacies", "clinic", "park")},
            "ndvi": fixed("ndvi", 100),
            "noise": [noise.index(x["noise"]) if x["noise"] else NONE for x in f],
            "noiseM": num("noise_m"),
            "lst": fixed("lst", 10),
            **({"industry": num("industry")} if any(x["industry"] is not None for x in f) else {}),
            **({"train": num("train"), "trainName": [trains.index(x["train_name"]) if x["train_name"] else NONE for x in f]} if trains else {}),
            **({"busGap": [int(x["bus_gap"]) for x in f]} if any(x["bus_gap"] for x in f) else {}),
            **({"busLine": [int(x["bus_line"]) for x in f]} if any(x["bus_line"] for x in f) else {}),
            **({"lstEst": [2 if x["lst_est"] and x["near_industry"] else int(x["lst_est"]) for x in f]} if any(x["lst_est"] for x in f) else {}),
        },
    }


def nonres(store: Store, facts: list) -> dict:
    parent, pos, order = groups(store.ids)
    rows = order[store.nonres[order]]
    c = chunk(store, facts, rows, pos[rows])
    ids, count = np.unique(parent[rows], return_counts=True)
    return {"groups": [h3.int_to_str(int(x)) for x in ids], "count": count.tolist(), "pos": pos[rows].tolist(), "metroNames": c["metroNames"], **({"trainNames": c["trainNames"]} if "trainNames" in c else {}), "noiseKinds": c["noiseKinds"], "facts": c["facts"]}


def bounds(store: Store, rows: np.ndarray) -> list[float]:
    lat, lon = store.lat[rows], store.lon[rows]
    lo, hi = lambda v: float(np.floor(v.min() * 1e4) / 1e4), lambda v: float(np.ceil(v.max() * 1e4) / 1e4)
    return [lo(lon), lo(lat), hi(lon), hi(lat)]


def digits(v) -> str:
    return "".join(DIGITS[int(x)] for x in v)


def places() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = ROOT / "data" / "processed"
    return pd.read_parquet(d / "places.parquet"), pd.read_parquet(d / "place_cells.parquet").set_index("h3_id")


def steps(v, up: bool) -> str:
    x = np.asarray(v, dtype=float) / 100
    if np.isnan(x).any():
        raise SystemExit("məsafə qatında boş dəyər var")
    return digits(np.clip(np.ceil(x) if up else np.floor(x), 0, 63))


def extra(store: Store, rows: np.ndarray) -> pd.DataFrame:
    ids = [h3.int_to_str(int(x)) for x in store.ids[rows]]
    return pd.read_parquet(store.data_dir / "14_layers.parquet").set_index("h3_id").loc[ids]


def layers(store: Store, rows: np.ndarray) -> dict:
    d = extra(store, rows)
    return {
        "child": digits(h3n.cell_to_child_pos(x, AGG_RES) for x in store.ids[rows]),
        "tree": digits(np.clip(np.round(d["tree_pct"].fillna(0)), 0, 63)),
        "sea": steps(d["coastline_m"], True),
        "industry": steps(d["industrial_m"], False),
    }


def finder(store: Store, rows: np.ndarray) -> dict:
    units, cells = places()
    ids = [h3.int_to_str(int(x)) for x in store.ids[rows]]
    cells = cells.loc[ids]
    a = pd.read_parquet(store.data_dir / "03_access.parquet", columns=["h3_id", "metro_name", *FINDER_MINUTES.values()]).set_index("h3_id").loc[ids]
    near = a["metro_min"].le(F.CFG["places"]["metro_label_min"]) & a["metro_name"].notna()
    more = extra(store, rows)
    names = np.where(cells["place"] >= 0, units["label"].reindex(cells["place"]).to_numpy(),
                     np.where(near, a["metro_name"].astype(str) + " metrosu ətrafı", units["label"].reindex(cells["raion"]).to_numpy()))
    values = sorted(set(names))
    index = {v: i for i, v in enumerate(values)}
    raions = units[units["kind"].eq("raion")]
    return {
        "child": digits(h3n.cell_to_child_pos(x, AGG_RES) for x in store.ids[rows]),
        "level": digits(store.level[rows]),
        "raion": digits(cells["raion"]),
        "raions": [{"id": s.removesuffix("-rayonu"), "label": n} for s, n in zip(raions["slug"], raions["label"])],
        "names": values,
        "name": runs([index[x] for x in names]),
        "heatEst": runs([int(store.heat_est[i]) for i in rows]),
        "minutes": {k: digits(F.minutes(v) for v in d[c]) for d, keys in ((a, FINDER_MINUTES), (more, LAYER_MINUTES)) for k, c in keys.items()},
        "meters": {"sea": steps(more["coastline_m"], True), "industry": steps(more["industrial_m"], False)},
    }


def aggregate(store: Store) -> tuple[dict, dict, dict, dict]:
    a = store.agg
    parent, pos, order = groups(a["ids"])
    ids, count = np.unique(parent[order], return_counts=True)
    final = store.parent_scores(order, store.default_weights)
    keys = list(COMPONENTS)
    best, worst = ([keys.index(k) for k in v] for v in store.extremes(a["S"][order], store.default_weights))
    p = pos[order]
    first = np.r_[True, parent[order][1:] != parent[order][:-1]]
    d = np.where(first, p, np.r_[0, np.diff(p)])
    agg = {"groups": [h3.int_to_str(int(x)) for x in ids], "count": count.tolist(), "pos": d.tolist(),
           "n": a["n"][order].tolist(), "level": a["level"][order].tolist(), "best": best, "worst": worst,
           "final": [int(f"{x:.1f}".replace(".", "")) for x in final]}
    rows, _ = store.children(order)
    return agg, {"s": columns(store.S[rows], 10)}, finder(store, rows), layers(store, rows)


def coverage(parent: np.ndarray, pos: np.ndarray, value: list[str]) -> dict[str, list[str]]:
    size = 7 ** (AGG_RES + 1 - CHUNK_RES)
    out: dict[str, list[str]] = {}
    for x, p, v in zip(parent, pos, value):
        out.setdefault(h3.int_to_str(int(x)), ["."] * size)[p] = v
    return out


def runs(s) -> list:
    out: list = []
    for ch in s:
        if out and out[-2] == ch:
            out[-1] += 1
        else:
            out += [ch, 1]
    return out


def public_data(store: Store) -> dict:
    w = Writer(PUBLIC)
    facts = hex_facts(store)
    parent, pos, order = groups(store.ids)
    keep = order[store.residential[order]]
    r10 = {}
    for p in np.unique(parent[keep]):
        rows = keep[parent[keep] == p]
        key = h3.int_to_str(int(p))
        r10[key] = [w.hashed(f"r10/{key[:7]}", chunk(store, facts, rows, pos[rows])), *bounds(store, rows)]
    agg, fine, find, lay = aggregate(store)
    cover = {k: runs(v) for k, v in coverage(parent[order], pos[order], ["1"] * len(order)).items()}
    manifest = {
        "version": 1, "resolution": store.res, "aggResolution": AGG_RES, "chunkResolution": CHUNK_RES,
        "levels": list(LEVELS), "labels": {k: v[1] for k, v in COMPONENTS.items()},
        "estimateLevels": store.cfg["final"]["reliability"]["estimate_levels"],
        "agg": w.hashed("agg", agg), "scores": w.hashed("scores", fine), "cover": w.hashed("cover", cover), "finder": w.hashed("finder", find), "layers": w.hashed("layers", lay), "r10": r10,
        **({"nonres": w.hashed("nonres", nonres(store, facts))} if store.nonres.any() else {}),
        "finderConfig": F.CFG["finder"],
        "info": info(store).model_dump(exclude_none=True),
    }
    w.plain("manifest.json", dump(manifest))
    return {"files": len(w.kept), "removed": w.prune(), "manifest": manifest}


def server_data(store: Store) -> dict:
    w = Writer(SERVER)
    c = store.search_cols
    table = {}
    for k in ("label", "alt", "norm", "kind", "subtype", "region", "raion", "near_place"):
        values = list(dict.fromkeys(v for v in c[k] if v is not None))
        index = {v: i for i, v in enumerate(values)}
        table[k] = {"values": values, "code": [NONE if v is None else index[v] for v in c[k]]}
    for k in ("lat", "lon", "prio", "center_km", "length_m"):
        table[k] = c[k].tolist()
    sc = store.search_cfg
    w.plain("search.json", dump({"config": {k: sc[k] for k in ("place_suffixes", "prio_weight", "km_penalty", "max_km_penalty", "place_hint_bonus")}, "columns": table}))

    f = store.places
    w.plain("reverse.json", dump({
        "config": store.rc, "kinds": [k or "" for k in store.rv_kinds], "labels": store.rv_labels.to_pylist(),
        "cells": len(store.rv_ids), "rows": len(store.rv_lat),
        "places": {"label": f.labels, "lat": f.lat.tolist(), "lon": f.lon.tolist(), "rank": f.rank.tolist(), "radius": f.radius.tolist(), **f.extra},
    }))
    parts = [store.rv_ids.astype("<u8"), np.round(store.rv_lat * 1e6).astype("<i4"), np.round(store.rv_lon * 1e6).astype("<i4"),
             store.rv_label_code.astype("<u4"), store.rv_radius.astype("<f4"), store.rv_start.astype("<u4"), store.rv_kind_code.astype("u1")]
    w.plain("reverse.bin", b"".join(p.tobytes() for p in parts))
    w.plain("hoods.json", dump(store.hoods.rows))
    w.plain("regions.json", dump([{"name": n, "rings": [r.tolist() for r in rings]} for n, rings in zip(store.regions.names, store.regions.rings)]))

    parent, pos, order = groups(store.ids)
    pair = [(store.region_of(i), store.raion_of(i)) for i in range(len(store.ids))]
    areas = sorted(set(pair), key=lambda x: (x[0] or "", x[1] or ""))
    code = {a: chr(65 + i) for i, a in enumerate(areas)}
    cells = coverage(parent[order], pos[order], [code[pair[i]] for i in order])
    w.plain("cells.json", dump({"areas": areas, "cells": {k: runs(v) for k, v in cells.items()}}))

    units, own, mine = neighbourhoods(store, *places())
    w.plain("mehelle.json", dump(units))
    w.plain("coverage.json", dump({"sumqayit": F.NO_METRO in store.regions.names}))
    w.plain("redirects.json", dump(slugs.redirects(slugs.load())))
    rows = np.flatnonzero(store.residential)
    code = dict(zip(rows.tolist(), own))
    cells = coverage(parent[order], pos[order], [code.get(int(i), ".") for i in order])
    w.plain("mehelle-cells.json", dump({"units": mine, "cells": {k: runs(v) for k, v in cells.items()}}))
    return {"files": len(w.kept), "removed": w.prune()}


def main():
    store = Store()
    if store.agg is None:
        raise SystemExit(f"Statik data res {AGG_RES + 1} tələb edir, data/processed isə res {store.res}-dir")
    pub, srv = public_data(store), server_data(store)
    size = lambda root: sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) / 1e6
    print(f"web/public/data: {pub['files']} fayl, {size(PUBLIC):.1f} MB, {pub['removed']} köhnə fayl silindi")
    print(f"web/server-data: {srv['files']} fayl, {size(SERVER):.1f} MB, {srv['removed']} köhnə fayl silindi")


if __name__ == "__main__":
    main()

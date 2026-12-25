import ctypes
import hashlib
import logging
import os
import re
import threading
from functools import cached_property
from pathlib import Path

os.environ.setdefault("ARROW_DEFAULT_MEMORY_POOL", "system")

import h3
import h3.api.numpy_int as h3n
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import yaml
from rapidfuzz import fuzz, process

from api.admin import HoodIndex, RegionIndex
from api.places import PlaceFinder, meters
from api.text import normalize

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data" / "processed"))
CONFIG_PATH = Path(os.environ.get("CONFIG_PATH", ROOT / "pipeline" / "config.yaml"))
AGG_RES = 9
FINE_ZOOM = 13
SNAP_MAX_M = 200
AGG_MIN_CELLS = 2
LEVELS = ("low", "medium", "high")

COMPONENTS = {
    "transport": ("transport_score", "Nəqliyyat"),
    "education": ("education_score", "Təhsil"),
    "daily": ("daily_score", "Gündəlik ehtiyac"),
    "green": ("green_score", "Yaşıllıq"),
    "noise": ("noise_score", "Səs-küy"),
    "heat": ("heat_score", "İstilik"),
}
MAX_SAME_LABEL = 3
CITY = "Sumqayıt"
CITY_WORDS = {"sumqayit", "sumgait", "sumqait", "sumgayit"}
CITY_BONUS = 20
CITY_BORDER = re.compile(r"sərhəd [^;]*$")
CITY_BORDER_TEXT = "sərhəd OpenStreetMap"
DATA_FILES = ("06_final.parquet", "search_index.parquet", "reverse_index.parquet", "regions.geojson")
log = logging.getLogger("mehelle_bali")


class DataFilesMissing(RuntimeError):
    pass


def file_sha(p: Path) -> str:
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def data_file_info(data_dir: Path) -> list[dict]:
    out = []
    for name in DATA_FILES:
        p = data_dir / name
        if p.is_file():
            out.append({"name": name, "exists": True, "size": p.stat().st_size, "sha256": file_sha(p)[:12]})
        else:
            out.append({"name": name, "exists": False})
    return out


def check_data_files(data_dir: Path) -> list[dict]:
    info = data_file_info(data_dir)
    missing = [f["name"] for f in info if not f["exists"]]
    if missing:
        msg = (f"Data faylları tapılmadı: {', '.join(missing)} (DATA_DIR={data_dir}). "
               "API köhnə formata qayıtmır, işə düşmür. Faylların git-də (git ls-files data/processed), "
               ".dockerignore və Dockerfile COPY sətrində olduğunu yoxlayın.")
        log.error(msg)
        raise DataFilesMissing(msg)
    return info


def blend_parts(S: np.ndarray, W: np.ndarray, weakest: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    wsum = W.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.nansum(np.nan_to_num(S) * W, axis=1) / wsum
    n = int(weakest.get("n", 0)) if weakest.get("enabled") else 0
    if n == 0:
        return mean, mean, np.full((len(S), 0), -1)
    share = float(weakest["share"])
    use = (W > 0) & ~np.isnan(S)
    order = np.argsort(np.where(use, S, np.inf), axis=1, kind="stable")[:, :n]
    picked = np.take_along_axis(use, order, axis=1)
    vals = np.take_along_axis(np.nan_to_num(S), order, axis=1)
    cnt = picked.sum(axis=1)
    low = np.where(picked, vals, 0.0).sum(axis=1) / np.where(cnt > 0, cnt, 1)
    final = np.where(cnt > 0, (1 - share) * mean + share * low, mean)
    return mean, final, np.where(picked, order, -1)


def blend(S: np.ndarray, W: np.ndarray, weakest: dict) -> np.ndarray:
    return blend_parts(S, W, weakest)[1]


WEIGHT_MIN, WEIGHT_MAX = 0.0, 100.0


def limit_malloc() -> None:
    try:
        libc = ctypes.CDLL("libc.so.6")
        libc.mallopt(-8, 2)
        libc.mallopt(-3, 256 * 1024)
    except (OSError, AttributeError):
        pass


def trim_memory() -> None:
    pa.default_memory_pool().release_unused()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except (OSError, AttributeError):
        pass


class Columns:
    def __init__(self, path: Path, dictionary: tuple[str, ...] = ()):
        self.f = pq.ParquetFile(path, read_dictionary=list(dictionary))
        self.names = set(self.f.schema_arrow.names)
        self.rows = self.f.metadata.num_rows

    def arrow(self, name: str) -> pa.Array:
        c = self.f.read(columns=[name], use_threads=False).column(0).unify_dictionaries().combine_chunks()
        return c.chunk(0) if isinstance(c, pa.ChunkedArray) else c

    def num(self, name: str, dtype=np.float64) -> np.ndarray:
        return np.array(self.arrow(name).to_numpy(zero_copy_only=False), dtype=dtype)

    def codes(self, name: str) -> tuple[np.ndarray, list]:
        a = self.arrow(name)
        if not pa.types.is_dictionary(a.type):
            a = pc.dictionary_encode(a)
        values = a.dictionary.to_pylist()
        code = np.array(pc.fill_null(a.indices, len(values)).to_numpy(zero_copy_only=False), dtype=np.int32)
        return code, [*values, None]

    def strings(self, name: str) -> list:
        code, values = self.codes(name)
        return [values[c] for c in code]


def first_value(col: Columns, name: str) -> str:
    return next(col.f.iter_batches(batch_size=1, columns=[name])).column(0)[0].as_py()


def to_ids(a: pa.Array) -> np.ndarray:
    return np.fromiter((int(x, 16) for b in range(0, len(a), 65536) for x in a[b:b + 65536].to_pylist()), dtype=np.uint64, count=len(a))


class Store:
    def __init__(self, data_dir: Path = DATA_DIR, config_path: Path = CONFIG_PATH):
        limit_malloc()
        self.files = check_data_files(data_dir)
        self.data_dir = data_dir
        cfg = yaml.safe_load(config_path.read_text())
        self.default_weights = {k: float(cfg["final"]["weights"][k]) for k in COMPONENTS}
        self.weakest = cfg["final"].get("weakest", {"enabled": False})
        self.cfg = cfg
        self.heavy = threading.Semaphore(1)
        self.load_hexes(data_dir / "06_final.parquet")
        self.load_search(data_dir / "search_index.parquet")
        self.load_reverse(data_dir / "reverse_index.parquet")
        self.regions = RegionIndex(data_dir / "regions.geojson")
        self.load_hoods(data_dir / "hoods.json")
        trim_memory()

    @cached_property
    def df(self):
        import pandas as pd
        return pd.read_parquet(self.data_dir / "06_final.parquet")

    def load_hexes(self, path: Path) -> None:
        c = Columns(path, ("region", "raion", "place", "reliability"))
        self.ids = to_ids(c.arrow("h3_id"))
        self.res = h3n.get_resolution(self.ids[0])
        self.order = None if (self.ids[1:] > self.ids[:-1]).all() else np.argsort(self.ids)
        self.sorted_ids = self.ids if self.order is None else self.ids[self.order]
        self.S = np.column_stack([c.num(COMPONENTS[k][0]) for k in COMPONENTS])
        self.residential = c.num("is_residential", bool)
        self.lat, self.lon = c.num("lat"), c.num("lon")
        self.region_code, self.region_names = c.codes("region")
        self.raion_code, self.raion_names = c.codes("raion")
        self.place_code, self.place_names = c.codes("place")
        code, names = c.codes("reliability")
        rank = np.array([LEVELS.index(n) if n in LEVELS else 0 for n in names], dtype=np.int8)
        self.level = rank[code]
        self.estimate = c.num("is_estimate", bool)
        self.nonres = c.num("nonres", bool) if "nonres" in c.names else np.zeros(c.rows, dtype=bool)
        self.heat_est = c.num("heat_estimated", bool) if "heat_estimated" in c.names else np.zeros(c.rows, dtype=bool)
        self.methods = [x for x in first_value(c, "methods").split(",") if x] if "methods" in c.names else []
        self.explain_text = c.arrow("explanation_text")
        self.sources, self.computed_at = first_value(c, "sources"), first_value(c, "computed_at")
        self.agg = self.build_parents() if self.res > AGG_RES else None

    def build_parents(self) -> dict:
        rows = np.flatnonzero(self.residential)
        par = np.fromiter((h3n.cell_to_parent(x, AGG_RES) for x in self.ids[rows]), dtype=np.uint64, count=len(rows))
        order = np.argsort(par, kind="stable")
        rows, par = rows[order], par[order]
        ids, start, n = np.unique(par, return_index=True, return_counts=True)
        inv = np.repeat(np.arange(len(ids)), n)
        S = self.S[rows]
        ok = ~np.isnan(S)
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = np.column_stack([np.bincount(inv, np.where(ok[:, j], S[:, j], 0), len(ids)) / np.bincount(inv, ok[:, j], len(ids))
                                    for j in range(S.shape[1])])
        votes = np.column_stack([np.bincount(inv, self.level[rows] == v, len(ids)) for v in range(len(LEVELS))])
        ll = np.array([h3n.cell_to_latlng(x) for x in ids])
        return {"ids": ids, "rows": rows, "start": start, "n": n, "S": mean, "level": votes.argmax(axis=1).astype(np.int8),
                "lat": ll[:, 0], "lon": ll[:, 1]}

    def load_search(self, path: Path) -> None:
        c = Columns(path, ("label", "alt", "norm", "kind", "subtype", "region", "raion", "near_place"))
        sc = self.cfg["search"]
        self.search_cfg = sc
        pr = sc["priority"]
        cols = {k: c.strings(k) for k in ("label", "alt", "norm", "kind", "subtype", "region", "raion", "near_place")}
        kind, sub = np.array(cols["kind"], dtype=object), np.array(cols["subtype"], dtype=object)
        prio = np.array([pr.get(k, 0) for k in cols["kind"]], dtype=float)
        prio[sub == "transport"] = pr["transport"]
        prio[sub == "rayon"] = pr["rayon"]
        prio[(kind == "place") & np.isin(sub.astype(str), sc["place_types_low"])] = pr["street"]
        lat, lon = c.num("lat"), c.num("lon")
        ce = sc["center"]
        dy = (lat - ce["lat"]) * 111.32
        dx = (lon - ce["lon"]) * 111.32 * np.cos(np.radians(ce["lat"]))
        self.search_cols = {**cols, "lat": lat, "lon": lon, "prio": prio, "center_km": np.hypot(dx, dy).round(2),
                            "length_m": np.nan_to_num(c.num("length_m"))}
        self.search_norms = cols["norm"]
        self.city_norms = {i: n for i, (n, r) in enumerate(zip(cols["norm"], cols["region"])) if r == CITY}

    def load_reverse(self, path: Path) -> None:
        c = Columns(path, ("kind", "subtype", "label", "region", "region_src"))
        rc = self.rc = self.cfg["reverse"]
        self.rv_total = c.rows
        code, kinds = c.codes("kind")
        lat, lon, radius = c.num("lat"), c.num("lon"), np.nan_to_num(c.num("radius_m"))
        lcode, labels = c.codes("label")
        is_place = code == (kinds.index("place") if "place" in kinds else -1)
        p = np.flatnonzero(is_place)
        if not len(p) or len(p) == c.rows:
            msg = f"reverse_index.parquet boşdur (DATA_DIR={path.parent}); pipeline/08_reverse_index.py-ı yenidən işlədin."
            log.error(msg)
            raise DataFilesMissing(msg)

        def at(name):
            k, v = c.codes(name)
            return [v[x] for x in k[p]]
        ext = c.num("extent_m")[p]
        extra = {"region": at("region"), "region_src": at("region_src"), "extent_m": [None if np.isnan(v) else float(v) for v in ext]}
        self.places = PlaceFinder([labels[x] for x in lcode[p]], at("subtype"), lat[p], lon[p],
                                  rc["neighbourhood_types"], rc["neighbourhood_radius_m"], extra)
        keep = np.flatnonzero(~is_place)
        cell = np.fromiter((h3n.latlng_to_cell(a, o, AGG_RES) for a, o in zip(lat[keep], lon[keep])), dtype=np.uint64, count=len(keep))
        order = np.argsort(cell, kind="stable")
        keep = keep[order]
        self.rv_ids, start = np.unique(cell[order], return_index=True)
        self.rv_start = np.append(start, len(keep)).astype(np.int32)
        self.rv_kind_code, self.rv_kinds = code[keep].astype(np.int8), kinds
        self.rv_label_code, self.rv_labels = lcode[keep], pa.array(labels, type=pa.string())
        self.rv_lat, self.rv_lon, self.rv_radius = lat[keep], lon[keep], radius[keep].astype(np.float32)
        self.rv_prio = np.array([float(rc["priority"].get(k, 0)) for k in kinds])[self.rv_kind_code]

    def weights(self, override: dict[str, float | None]) -> dict[str, float]:
        w = dict(self.default_weights)
        for k, v in override.items():
            if v is not None:
                w[k] = float(v)
        return w

    def final_scores(self, rows: np.ndarray, w: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
        S = self.S[rows]
        wv = np.array([w[k] for k in COMPONENTS])
        W = np.where(np.isnan(S), 0.0, wv)
        wsum = W.sum(axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            final = blend(S, W, self.weakest)
            eff = W / wsum[:, None] * 100
        final = np.where(self.residential[rows] & (wsum > 0), final, np.nan)
        return final, eff

    @staticmethod
    def extremes(S: np.ndarray, w: dict[str, float]) -> tuple[list[str | None], list[str | None]]:
        wv = np.array([w[k] for k in COMPONENTS])
        ok = ~np.isnan(S) & (wv > 0)
        keys = list(COMPONENTS)
        hi = np.where(ok, S, -np.inf).argmax(axis=1)
        lo = np.where(ok, S, np.inf).argmin(axis=1)
        any_ok = ok.any(axis=1)
        best = [keys[j] if a else None for j, a in zip(hi, any_ok)]
        worst = [keys[j] if a else None for j, a in zip(lo, any_ok)]
        return best, worst

    def breakdown(self, i: int | np.ndarray, w: dict[str, float]) -> tuple[float, float, list[str]]:
        S = np.atleast_2d(self.S[i] if isinstance(i, (int, np.integer)) else i)
        wv = np.array([w[k] for k in COMPONENTS])
        W = np.where(np.isnan(S), 0.0, wv)
        mean, final, idx = blend_parts(S, W, self.weakest)
        keys = list(COMPONENTS)
        return float(mean[0]), float(final[0]), [keys[j] for j in idx[0] if j >= 0]

    def cell(self, lat: float, lon: float) -> str:
        return h3.latlng_to_cell(lat, lon, self.res)

    def row(self, h3_id: str) -> int | None:
        v = np.uint64(int(h3_id, 16))
        i = int(np.searchsorted(self.sorted_ids, v))
        if i >= len(self.sorted_ids) or self.sorted_ids[i] != v:
            return None
        return i if self.order is None else int(self.order[i])

    def region_of(self, i: int) -> str | None:
        return self.region_names[self.region_code[i]]

    def raion_of(self, i: int) -> str | None:
        return self.raion_names[self.raion_code[i]]

    def near_place_of(self, i: int) -> str | None:
        return self.place_names[self.place_code[i]]

    def explanations(self, i: int) -> list[str]:
        t = self.explain_text[i].as_py()
        return t.split(" · ") if t else []

    def pick(self, lat: float, lon: float) -> tuple[str, float | None]:
        c = self.cell(lat, lon)
        i = self.row(c)
        if self.res <= AGG_RES or i is None or self.residential[i] or self.nonres[i]:
            return c, None
        rows = [r for r in (self.row(x) for x in h3.grid_disk(c, 3)) if r is not None and self.residential[r]]
        if not rows:
            return c, None
        d = meters(lat, lon, self.lat[rows], self.lon[rows])
        j = int(d.argmin())
        return (h3.int_to_str(int(self.ids[rows[j]])), float(d[j])) if d[j] <= SNAP_MAX_M else (c, None)

    def parent(self, h3_id: str) -> int | None:
        v = np.uint64(int(h3_id, 16))
        i = int(np.searchsorted(self.agg["ids"], v))
        return i if i < len(self.agg["ids"]) and self.agg["ids"][i] == v else None

    def children(self, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        a = self.agg
        n = a["n"][p]
        off = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        return a["rows"][np.repeat(a["start"][p], n) + off], np.repeat(np.arange(len(p)), n)

    def parent_scores(self, p: np.ndarray, w: dict[str, float]) -> np.ndarray:
        rows, inv = self.children(p)
        f, _ = self.final_scores(rows, w)
        return np.bincount(inv, f, len(p)) / self.agg["n"][p]

    def hex_layer(self, bbox: tuple[float, float, float, float], w: dict[str, float], zoom: float | None, limit: int) -> dict:
        minlon, minlat, maxlon, maxlat = bbox
        fine = self.agg is None or (zoom is not None and zoom >= FINE_ZOOM)
        lat, lon = (self.lat, self.lon) if fine else (self.agg["lat"], self.agg["lon"])
        ok = self.residential if fine else self.agg["n"] >= AGG_MIN_CELLS
        rows = np.flatnonzero((lon >= minlon) & (lon <= maxlon) & (lat >= minlat) & (lat <= maxlat) & ok)
        out = {"resolution": self.res if fine else AGG_RES, "count": len(rows)}
        if len(rows) > limit:
            return out
        if fine:
            ids, level, S, final = self.ids[rows], self.level[rows], self.S[rows], self.final_scores(rows, w)[0]
        else:
            ids, level, S, final = self.agg["ids"][rows], self.agg["level"][rows], self.agg["S"][rows], self.parent_scores(rows, w)
        best, worst = self.extremes(S, w)
        return {**out, "ids": ids, "final": final, "level": level, "best": best, "worst": worst}

    def nearby(self, lat: float, lon: float) -> np.ndarray:
        cells = np.sort(h3n.grid_disk(h3n.latlng_to_cell(lat, lon, AGG_RES), int(self.rc["search_ring"])))
        i = np.searchsorted(self.rv_ids, cells)
        parts = [np.arange(self.rv_start[k], self.rv_start[k + 1]) for k, c in zip(i, cells) if k < len(self.rv_ids) and self.rv_ids[k] == c]
        return np.concatenate(parts) if parts else np.array([], dtype=int)

    def load_hoods(self, path: Path) -> None:
        self.hoods = HoodIndex(path)
        p = self.places
        closed = [n[:1].isdigit() and self.hoods.drawn(n, a, o) for n, a, o in zip(p.labels, p.lat, p.lon)]
        p.extra["closed"] = closed
        self.closed = np.array(closed, dtype=bool)
        own = np.array([x in self.hoods.complexes for x in self.rv_labels.to_pylist()], dtype=bool)
        kind = self.rv_kinds.index("complex") if "complex" in self.rv_kinds else -1
        self.rv_hood = own[self.rv_label_code] & (self.rv_kind_code == kind)

    def sources_of(self, i: int) -> str:
        return CITY_BORDER.sub(CITY_BORDER_TEXT, self.sources) if self.region_of(i) == CITY else self.sources

    def locate(self, lat: float, lon: float, raion: str | None = None, region: str | None = None) -> dict:
        rc = self.rc
        band = float(rc["region_band_m"])
        pip, dist = self.regions.locate(lat, lon)
        final = pip or region
        f = self.places.find(lat, lon)
        if f is not None:
            i, hood_dist = f
            hood_region = self.places.extra["region"][i]
            src = self.places.extra["region_src"][i]
            extent = self.places.extra["extent_m"][i] or 0.0
            if hood_region and hood_region != final and hood_region in dist and CITY not in (hood_region, final):
                within = hood_dist <= extent + band
                near_border = dist[hood_region] <= band
                if within and (src == "osm" or near_border):
                    final = hood_region
        inside = self.hoods.at(lat, lon, final)
        hood, dist_m = (self.hoods.labels[inside[0]], 0.0) if inside else (None, None)
        f = None if inside else self.places.find(lat, lon, self.closed)
        if f is not None and self.places.extra["region"][f[0]] in (None, final):
            hood, dist_m = self.places.labels[f[0]], f[1]
        return {"region": final, "raion": raion if final == "Bakı" else None, "neighbourhood": hood, "neighbourhood_dist": dist_m, "inside": inside}

    def rv_label(self, i: int) -> str:
        return self.rv_labels[int(self.rv_label_code[i])].as_py()

    def reverse(self, lat: float, lon: float, raion: str | None = None, region: str | None = None) -> dict:
        rc = self.rc
        loc = self.locate(lat, lon, raion, region)
        raion, region = loc["raion"], loc["region"]
        hood_name = loc["neighbourhood"]
        hood = (hood_name, None, loc["neighbourhood_dist"]) if hood_name else None
        inside = {self.hoods.labels[k]: self.hoods.place[k] for k in loc["inside"]}
        title, base, kind, dist, beside = None, None, None, None, False
        idx = self.nearby(lat, lon)
        if len(idx):
            d = meters(lat, lon, self.rv_lat[idx], self.rv_lon[idx])
            eff = np.maximum(d - self.rv_radius[idx], 0.0)
            kinds = np.array([self.rv_kinds[k] or "" for k in self.rv_kind_code[idx]])
            named = np.isin(kinds, ["metro", "poi", "building", "complex"]) & (eff <= rc["poi_radius_m"])
            if inside and named.any():
                named &= np.array([not h or self.rv_label(k) in inside for h, k in zip(self.rv_hood[idx], idx)])
            addr = (kinds == "address") & (d <= rc["address_radius_m"])
            street = (kinds == "street") & (d <= rc["street_radius_m"])
            if named.any():
                key = np.where(named, np.round(eff / 10) * 10 - self.rv_prio[idx] * 5 + d * 1e-3, np.inf)
                j = int(key.argmin())
                title, kind, dist = self.rv_label(idx[j]), str(kinds[j]), float(eff[j])
                beside = bool(self.rv_hood[idx[j]]) and title not in inside
                if beside:
                    hood_name, hood = title, None
            elif addr.any():
                j = int(np.where(addr, d, np.inf).argmin())
                title, kind, dist = self.rv_label(idx[j]), "address", float(d[j])
            elif street.any():
                j = int(np.where(street, d, np.inf).argmin())
                base, kind, dist = self.rv_label(idx[j]), "street", float(d[j])
                title = f"{base} yaxınlığı"
        base = base or title
        if kind in ("metro", "poi", "building", "complex", "address") and dist is not None and (beside or dist > rc["near_suffix_m"]):
            title = f"{title} yaxınlığı"
        if title is None and hood:
            title, kind, dist = hood_name, "place", float(hood[2])
            base = title
        if title is None and (raion or region):
            title, kind, dist = raion or region, "raion", None
        out = {"region": region, "raion": raion, "neighbourhood": hood_name, "place": None}
        if title is None:
            return out
        sub = []
        around = next((n for n, place in inside.items() if place and n != base), None) if hood_name == base else hood_name
        for part in (around, raion, region):
            if part and part not in (title, base) and part not in sub:
                sub.append(part)
        out["place"] = {"title": str(title), "subtitle": " · ".join(sub) or None, "kind": kind,
                        "distance_m": None if dist is None else int(round(dist))}
        return out

    @staticmethod
    def matches(qn: str, norms) -> list[tuple[int, float]]:
        out = []
        for norm, score, i in process.extract(qn, norms, scorer=fuzz.WRatio, limit=300, score_cutoff=60):
            bonus = 15 if norm == qn else 8 if norm.startswith(qn) or any(t.startswith(qn) for t in norm.split()) else 0
            out.append((i, score + bonus))
        return out

    def search(self, q: str, limit: int) -> list[dict]:
        qn = normalize(q)
        if not qn:
            return []
        place_hint = False
        for suffix in self.search_cfg["place_suffixes"]:
            if qn.endswith(" " + suffix) and len(qn) > len(suffix) + 2:
                qn, place_hint = qn[: -len(suffix) - 1].strip(), True
                break
        best = {i: base for i, base in self.matches(qn, self.search_norms)}
        rest = " ".join(t for t in qn.split() if t not in CITY_WORDS)
        if rest and rest != qn:
            for i, base in self.matches(rest, self.city_norms):
                best[i] = max(best.get(i, 0.0), base + CITY_BONUS)
        if not best:
            return []
        sc, c = self.search_cfg, self.search_cols
        idx, base = np.array(list(best)), np.array(list(best.values()))
        rank = base + c["prio"][idx] * sc["prio_weight"] - np.minimum(c["center_km"][idx] * sc["km_penalty"], sc["max_km_penalty"])
        if place_hint:
            rank += sc["place_hint_bonus"] * np.array([c["kind"][i] == "place" and c["subtype"][i] != "rayon" for i in idx])
        order = np.lexsort((-c["length_m"][idx], -rank))
        metro = {normalize(c["label"][i]) for i in idx if c["kind"][i] == "metro"}
        out, seen, same = [], set(), {}
        for j in order:
            i = int(idx[j])
            label, kind = c["label"][i], c["kind"][i]
            if c["subtype"][i] == "transport" and normalize(label) in metro:
                continue
            key = (label, kind, round(float(c["lat"][i]), 3), round(float(c["lon"][i]), 3))
            if key in seen:
                continue
            seen.add(key)
            group = (label, kind, c["region"][i] == CITY)
            same[group] = same.get(group, 0) + 1
            if same[group] > MAX_SAME_LABEL:
                continue
            out.append({"label": label, "alt": c["alt"][i], "kind": kind, "subtype": c["subtype"][i], "lat": float(c["lat"][i]), "lon": float(c["lon"][i]),
                        "region": c["region"][i], "raion": c["raion"][i], "near_place": c["near_place"][i], "center_km": float(c["center_km"][i]),
                        "match_score": min(100.0, float(base[j])), "rank": float(rank[j])})
            if len(out) == limit:
                break
        return out

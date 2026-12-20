import os
from pathlib import Path

import h3
import numpy as np
import pandas as pd
import yaml
from rapidfuzz import fuzz, process

from api.text import normalize

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data" / "processed"))
CONFIG_PATH = Path(os.environ.get("CONFIG_PATH", ROOT / "pipeline" / "config.yaml"))
RES = 9

COMPONENTS = {
    "transport": ("transport_score", "Nəqliyyat"),
    "education": ("education_score", "Təhsil"),
    "daily": ("daily_score", "Gündəlik ehtiyac"),
    "green": ("green_score", "Yaşıllıq"),
    "noise": ("noise_score", "Səs-küy"),
    "heat": ("heat_score", "İstilik"),
}
MAX_SAME_LABEL = 3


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


class Store:
    def __init__(self, data_dir: Path = DATA_DIR, config_path: Path = CONFIG_PATH):
        cfg = yaml.safe_load(config_path.read_text())
        self.default_weights = {k: float(cfg["final"]["weights"][k]) for k in COMPONENTS}
        self.weakest = cfg["final"].get("weakest", {"enabled": False})
        self.cfg = cfg
        self.df = pd.read_parquet(data_dir / "06_final.parquet")
        self.idx = {h: i for i, h in enumerate(self.df["h3_id"])}
        self.S = self.df[[COMPONENTS[k][0] for k in COMPONENTS]].to_numpy(dtype=float)
        self.residential = self.df["is_residential"].to_numpy(dtype=bool)
        self.lat = self.df["lat"].to_numpy()
        self.lon = self.df["lon"].to_numpy()
        sc = cfg["search"]
        self.search_cfg = sc
        pr = sc["priority"]
        si = pd.read_parquet(data_dir / "search_index.parquet")
        si["prio"] = si["kind"].map(pr).fillna(0)
        si.loc[si["subtype"].eq("transport"), "prio"] = pr["transport"]
        si.loc[si["subtype"].eq("rayon"), "prio"] = pr["rayon"]
        si.loc[si["kind"].eq("place") & si["subtype"].isin(sc["place_types_low"]), "prio"] = pr["street"]
        c = sc["center"]
        dy = (si["lat"] - c["lat"]) * 111.32
        dx = (si["lon"] - c["lon"]) * 111.32 * np.cos(np.radians(c["lat"]))
        si["center_km"] = np.hypot(dx, dy).round(2)
        si["length_m"] = si["length_m"].fillna(0)
        self.search_df = si.reset_index(drop=True)
        self.search_norms = self.search_df["norm"].tolist()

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

    def extremes(self, rows: np.ndarray, w: dict[str, float]) -> tuple[list[str | None], list[str | None]]:
        S = self.S[rows]
        wv = np.array([w[k] for k in COMPONENTS])
        ok = ~np.isnan(S) & (wv > 0)
        keys = list(COMPONENTS)
        hi = np.where(ok, S, -np.inf).argmax(axis=1)
        lo = np.where(ok, S, np.inf).argmin(axis=1)
        any_ok = ok.any(axis=1)
        best = [keys[j] if a else None for j, a in zip(hi, any_ok)]
        worst = [keys[j] if a else None for j, a in zip(lo, any_ok)]
        return best, worst

    def breakdown(self, i: int, w: dict[str, float]) -> tuple[float, float, list[str]]:
        S = self.S[[i]]
        wv = np.array([w[k] for k in COMPONENTS])
        W = np.where(np.isnan(S), 0.0, wv)
        mean, final, idx = blend_parts(S, W, self.weakest)
        keys = list(COMPONENTS)
        return float(mean[0]), float(final[0]), [keys[j] for j in idx[0] if j >= 0]

    @staticmethod
    def cell(lat: float, lon: float) -> str:
        return h3.latlng_to_cell(lat, lon, RES)

    def row(self, h3_id: str) -> int | None:
        return self.idx.get(h3_id)

    def in_bbox(self, minlon: float, minlat: float, maxlon: float, maxlat: float) -> np.ndarray:
        m = (self.lon >= minlon) & (self.lon <= maxlon) & (self.lat >= minlat) & (self.lat <= maxlat) & self.residential
        return np.flatnonzero(m)

    def search(self, q: str, limit: int) -> list[dict]:
        qn = normalize(q)
        if not qn:
            return []
        place_hint = False
        for suffix in self.search_cfg["place_suffixes"]:
            if qn.endswith(" " + suffix) and len(qn) > len(suffix) + 2:
                qn, place_hint = qn[: -len(suffix) - 1].strip(), True
                break
        hits = process.extract(qn, self.search_norms, scorer=fuzz.WRatio, limit=300, score_cutoff=60)
        rows = []
        for norm, score, i in hits:
            bonus = 0.0
            if norm == qn:
                bonus = 15
            elif norm.startswith(qn) or any(t.startswith(qn) for t in norm.split()):
                bonus = 8
            rows.append((score, bonus, i))
        if not rows:
            return []
        sc = self.search_cfg
        cand = self.search_df.iloc[[i for _, _, i in rows]].copy()
        cand["match_score"] = [min(100.0, s + b) for s, b, _ in rows]
        penalty = np.minimum(cand["center_km"] * sc["km_penalty"], sc["max_km_penalty"])
        cand["rank"] = np.array([s + b for s, b, _ in rows]) + cand["prio"] * sc["prio_weight"] - penalty
        if place_hint:
            cand.loc[cand["kind"].eq("place") & cand["subtype"].ne("rayon"), "rank"] += sc["place_hint_bonus"]
        cand = cand.sort_values(["rank", "length_m"], ascending=[False, False])
        metro_labels = set(cand.loc[cand["kind"].eq("metro"), "label"].map(normalize))
        cand = cand[~(cand["subtype"].eq("transport") & cand["label"].map(normalize).isin(metro_labels))]
        cand["dedup"] = cand["label"].astype(str) + "|" + cand["kind"] + "|" + cand["lat"].round(3).astype(str) + "|" + cand["lon"].round(3).astype(str)
        cand = cand.drop_duplicates("dedup")
        cand = cand[cand.groupby(["label", "kind"]).cumcount() < MAX_SAME_LABEL].head(limit)
        return cand.to_dict("records")

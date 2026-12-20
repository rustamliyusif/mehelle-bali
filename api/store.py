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
KIND_PRIORITY = {"place": 4, "street": 3, "poi": 2, "address": 1}


class Store:
    def __init__(self, data_dir: Path = DATA_DIR, config_path: Path = CONFIG_PATH):
        cfg = yaml.safe_load(config_path.read_text())
        self.default_weights = {k: float(cfg["final"]["weights"][k]) for k in COMPONENTS}
        self.df = pd.read_parquet(data_dir / "06_final.parquet")
        self.idx = {h: i for i, h in enumerate(self.df["h3_id"])}
        self.S = self.df[[COMPONENTS[k][0] for k in COMPONENTS]].to_numpy(dtype=float)
        self.residential = self.df["is_residential"].to_numpy(dtype=bool)
        self.lat = self.df["lat"].to_numpy()
        self.lon = self.df["lon"].to_numpy()
        si = pd.read_parquet(data_dir / "search_index.parquet")
        si["prio"] = si["kind"].map(KIND_PRIORITY).fillna(0)
        si.loc[si["subtype"].eq("transport"), "prio"] = 3
        si.loc[si["subtype"].eq("rayon"), "prio"] = 5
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
            final = np.nansum(np.nan_to_num(S) * W, axis=1) / wsum
            eff = W / wsum[:, None] * 100
        final = np.where(self.residential[rows] & (wsum > 0), final, np.nan)
        return final, eff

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
        hits = process.extract(qn, self.search_norms, scorer=fuzz.WRatio, limit=300, score_cutoff=60)
        rows = []
        for norm, score, i in hits:
            bonus = 0.0
            if norm == qn:
                bonus = 15
            elif norm.startswith(qn) or any(t.startswith(qn) for t in norm.split()):
                bonus = 8
            rows.append((score + bonus, i))
        cand = self.search_df.iloc[[i for _, i in rows]].copy()
        cand["match_score"] = [min(100.0, s) for s, _ in rows]
        cand["rank"] = [s for s, _ in rows]
        cand = cand.sort_values(["rank", "prio", "length_m"], ascending=[False, False, False])
        cand["dedup"] = cand["label"].astype(str) + "|" + cand["kind"] + "|" + cand["lat"].round(3).astype(str) + "|" + cand["lon"].round(3).astype(str)
        cand = cand.drop_duplicates("dedup")
        cand = cand[cand.groupby(["label", "kind"]).cumcount() < MAX_SAME_LABEL].head(limit)
        return cand.to_dict("records")

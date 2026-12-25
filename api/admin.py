import json
import math
from pathlib import Path

import numpy as np

from api.places import M_PER_DEG

SAME_PLACE_DEG = 0.01


class RegionIndex:
    def __init__(self, path: Path):
        fc = json.loads(path.read_text())
        self.names: list[str] = []
        self.rings: list[list[np.ndarray]] = []
        for f in fc["features"]:
            rings = []
            for poly in f["geometry"]["coordinates"]:
                for ring in poly:
                    rings.append(np.asarray(ring, dtype=float))
            self.names.append(f["properties"]["region"])
            self.rings.append(rings)

    @staticmethod
    def inside(rings: list[np.ndarray], lon: float, lat: float) -> bool:
        inside = False
        for r in rings:
            x0, y0 = r[:-1, 0], r[:-1, 1]
            x1, y1 = r[1:, 0], r[1:, 1]
            cross = (y0 > lat) != (y1 > lat)
            with np.errstate(divide="ignore", invalid="ignore"):
                xi = x0 + (lat - y0) * (x1 - x0) / (y1 - y0)
            inside ^= bool(np.count_nonzero(cross & (lon < xi)) % 2)
        return inside

    @staticmethod
    def _edge_distance(rings: list[np.ndarray], lon: float, lat: float) -> float:
        k = math.cos(math.radians(lat))
        best = math.inf
        for r in rings:
            x = (r[:, 0] - lon) * M_PER_DEG * k
            y = (r[:, 1] - lat) * M_PER_DEG
            ax, ay, bx, by = x[:-1], y[:-1], x[1:], y[1:]
            dx, dy = bx - ax, by - ay
            ll = dx * dx + dy * dy
            with np.errstate(divide="ignore", invalid="ignore"):
                t = np.clip(np.where(ll > 0, -(ax * dx + ay * dy) / ll, 0.0), 0.0, 1.0)
            d = np.hypot(ax + t * dx, ay + t * dy)
            if len(d):
                best = min(best, float(d.min()))
        return best

    def locate(self, lat: float, lon: float) -> tuple[str | None, dict[str, float]]:
        found, dist = None, {}
        for name, rings in zip(self.names, self.rings):
            if found is None and self.inside(rings, lon, lat):
                found = name
                dist[name] = 0.0
            else:
                dist[name] = self._edge_distance(rings, lon, lat)
        return found, dist


class HoodIndex:
    def __init__(self, path: Path):
        rows = json.loads(path.read_text()) if path.exists() else []
        self.rows = rows
        self.labels = [r["label"] for r in rows]
        self.place = [r["place"] for r in rows]
        self.regions = [r["region"] for r in rows]
        self.rings = [[np.asarray(x, dtype=float) for x in r["rings"]] for r in rows]
        self.box = np.array([[*np.min([x.min(0) for x in g], 0), *np.max([x.max(0) for x in g], 0)] for g in self.rings]).reshape(-1, 4)
        self.complexes = {n for n, p in zip(self.labels, self.place) if not p}

    def _near(self, lat: float, lon: float, pad: float = 0.0) -> np.ndarray:
        b = self.box
        return np.flatnonzero((b[:, 0] - pad <= lon) & (lon <= b[:, 2] + pad) & (b[:, 1] - pad <= lat) & (lat <= b[:, 3] + pad))

    def at(self, lat: float, lon: float, region: str | None) -> list[int]:
        return [int(i) for i in self._near(lat, lon) if self.regions[i] in (None, region) and RegionIndex.inside(self.rings[i], lon, lat)]

    def drawn(self, label: str, lat: float, lon: float) -> bool:
        return any(self.labels[i] == label for i in self._near(lat, lon, SAME_PLACE_DEG))

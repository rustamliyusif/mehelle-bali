import json
import math
from pathlib import Path

import numpy as np

from api.places import M_PER_DEG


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
    def _inside(rings: list[np.ndarray], lon: float, lat: float) -> bool:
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
            if found is None and self._inside(rings, lon, lat):
                found = name
                dist[name] = 0.0
            else:
                dist[name] = self._edge_distance(rings, lon, lat)
        return found, dist

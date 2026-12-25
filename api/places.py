import math

import numpy as np

M_PER_DEG = 111_320.0


def meters(lat0: float, lon0: float, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    k = math.cos(math.radians(lat0))
    return np.hypot((lat - lat0) * M_PER_DEG, (lon - lon0) * M_PER_DEG * k)


class PlaceFinder:
    def __init__(self, labels: list[str], types: list[str], lat: np.ndarray, lon: np.ndarray, order: list[str], radius: dict[str, float],
                 extra: dict[str, list] | None = None):
        keep = [i for i, t in enumerate(types) if t in order]
        self.extra = {k: [v[i] for i in keep] for k, v in (extra or {}).items()}
        self.labels = [labels[i] for i in keep]
        self.types = [types[i] for i in keep]
        self.lat = np.asarray(lat, dtype=float)[keep]
        self.lon = np.asarray(lon, dtype=float)[keep]
        self.rank = np.array([order.index(t) for t in self.types], dtype=float)
        self.radius = np.array([float(radius[t]) for t in self.types], dtype=float)

    def find(self, lat: float, lon: float, skip: np.ndarray | None = None) -> tuple[int, float] | None:
        if not len(self.labels):
            return None
        d = meters(lat, lon, self.lat, self.lon)
        ok = d <= self.radius
        if skip is not None:
            ok &= ~skip
        if not ok.any():
            return None
        key = np.where(ok, self.rank * 1e6 + d, np.inf)
        i = int(key.argmin())
        return i, float(d[i])

    def nearest(self, lat: float, lon: float) -> tuple[str, str, float] | None:
        f = self.find(lat, lon)
        if f is None:
            return None
        i, d = f
        return self.labels[i], self.types[i], d

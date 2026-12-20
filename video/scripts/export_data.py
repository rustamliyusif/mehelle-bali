import json
import re
import math
import sys
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from api.main import app  # noqa: E402

OUT = ROOT / "video" / "src" / "data"
COMP = ["transport", "education", "daily", "green", "noise", "heat"]
LAT0, LON0 = 40.40, 49.85
KX = 111_320 * math.cos(math.radians(LAT0))
KY = 110_574


def xy(lat, lon):
    return round((lon - LON0) * KX), round(-(lat - LAT0) * KY)


def hexes(df: pd.DataFrame) -> dict:
    r = df[df["is_residential"]].reset_index(drop=True)
    cells, scores = [], []
    for h, f, *cs in zip(r["h3_id"], r["final_score"], *[r[f"{c}_score"] for c in COMP]):
        ring = [v for lat, lon in h3.cell_to_boundary(h) for v in xy(lat, lon)]
        cells.append(ring)
        scores.append([round(float(f), 1)] + [-1 if pd.isna(c) else round(float(c), 1) for c in cs])
    xs = [v for c in cells for v in c[0::2]]
    ys = [v for c in cells for v in c[1::2]]
    return {"cells": cells, "scores": scores, "ids": r["h3_id"].tolist(),
            "bbox": [min(xs), min(ys), max(xs), max(ys)]}


def boundary() -> list:
    b = gpd.read_file(ROOT / "data" / "raw" / "boundary.gpkg").to_crs(32639)
    b["geometry"] = b.geometry.simplify(60).to_crs(4326)
    out = []
    for name, g in zip(b["area"], b.geometry):
        polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
        for p in polys:
            if p.area < 1e-5:
                continue
            ring = [v for lon, lat in p.exterior.coords for v in xy(lat, lon)]
            out.append({"region": name, "ring": ring})
    return out


def tokens() -> dict:
    css = (ROOT / "web" / "src" / "styles" / "tokens.css").read_text()
    out = {}
    for theme, sel in (("light", r":root\s*\{"), ("dark", r':root\[data-theme="dark"\]\s*\{')):
        m = re.search(sel + r"(.*?)\n\}", css, re.S)
        out[theme] = {k: v.strip() for k, v in re.findall(r"--(c-[\w-]+):\s*([^;]+);", m.group(1))}
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with TestClient(app) as c:
        store = c.app.state.store
        info = c.get("/").json()
        may = c.get("/search", params={"q": "28 May", "limit": 3}).json()["results"]
        may = next(x for x in may if x["kind"] == "metro")
        s28 = c.get("/score", params={"lat": may["lat"], "lon": may["lon"]}).json()
        a = (40.40930, 49.86750)
        b = (40.45317, 49.74546)
        cmp = c.get("/compare", params={"a": f"{a[0]},{a[1]}", "b": f"{b[0]},{b[1]}"}).json()
        prof = {p["id"]: p for p in info["config"]["profiles"]}
        weights = {"balanced": info["default_weights"], "family": prof["family"]["weights"]}
        weakest = info["config"]["weakest"]
        hx = hexes(store.df)
    focus = list(xy(s28["center"]["lat"], s28["center"]["lon"]))

    keys = {"transport": ("metro", "avtobus"), "education": ("məktəb", "bağça"), "daily": ("market", "aptek", "poliklinika"),
            "green": ("park", "ndvi", "yaşıllıq"), "noise": ("səs-küy",), "heat": ("temperatur",)}

    def explain(lines, key):
        return " · ".join(x for x in lines if any(k in x.lower() for k in keys[key]))

    def card(s):
        return {"h3_id": s["h3_id"], "title": s["place"]["title"], "subtitle": s["place"].get("subtitle"),
                "final": s["final_score"], "components": [{"key": x["key"], "label": x["label"], "score": x.get("score"), "explain": explain(s["explanations"], x["key"])} for x in s["components"]],
                "explanations": s["explanations"], "point": list(xy(s["query"]["lat"], s["query"]["lon"]) if s.get("query") else focus)}

    meta = {"computed_at": info["computed_at"], "residential": len(hx["ids"]), "weights": weights, "weakest": weakest,
            "focus": focus, "card": card(s28), "compare": [card(cmp["a"]), card(cmp["b"])]}
    (OUT / "hexes.json").write_text(json.dumps(hx, separators=(",", ":")))
    (OUT / "boundary.json").write_text(json.dumps(boundary(), separators=(",", ":")))
    (OUT / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    (OUT / "tokens.json").write_text(json.dumps(tokens(), indent=1))
    for f in ("hexes.json", "boundary.json", "meta.json", "tokens.json"):
        print(f, f"{(OUT / f).stat().st_size / 1e3:.0f} KB")
    print(meta["card"]["title"], meta["card"]["final"], [x["title"] for x in meta["compare"]], weakest)


if __name__ == "__main__":
    main()

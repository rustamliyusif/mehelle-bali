import csv
import io
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import geopandas as gpd
import pandas as pd
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "enrich"
DIR = SRC / "opendata"
PRIVATE = re.compile(r"direktor|SAA|əlaqə|telefon|poçt|e-?mail", re.I)


def table(slug: str, i: int = 0) -> pd.DataFrame:
    text = (DIR / f"{slug}__{i}.csv").read_text("utf-8-sig", errors="replace")
    sep = ";" if text.split("\n", 1)[0].count(";") > text.split("\n", 1)[0].count(",") else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=sep))
    head = [h.strip() or f"_{k}" for k, h in enumerate(rows[0])]
    d = pd.DataFrame([r[: len(head)] + [""] * (len(head) - len(r)) for r in rows[1:] if any(x.strip() for x in r)], columns=head)
    return d[[c for c in d.columns if not PRIVATE.search(c)]]


def kml(slug: str) -> gpd.GeoDataFrame:
    with zipfile.ZipFile(DIR / f"{slug}__0.kmz") as z:
        root = ElementTree.fromstring(z.read(next(n for n in z.namelist() if n.lower().endswith(".kml"))))
    tag = lambda e: e.tag.rsplit("}", 1)[-1]
    rows = []
    for pm in (e for e in root.iter() if tag(e) == "Placemark"):
        name = next(((e.text or "").strip() for e in pm if tag(e) == "name"), "")
        info = next(((e.text or "") for e in pm if tag(e) == "description"), "")
        cells = [re.sub(r"<[^>]+>|&nbsp;", " ", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", info, re.S)]
        for g in (e for e in pm.iter() if tag(e) in ("LineString", "Point")):
            c = next((e.text or "") for e in g if tag(e) == "coordinates")
            pts = [tuple(map(float, p.split(",")[:2])) for p in c.split()]
            if pts:
                rows.append({"name": name, "info": " | ".join(x for x in cells if x)[:400], "geometry": Point(pts[0]) if tag(g) == "Point" or len(pts) < 2 else LineString(pts)})
    return gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)


def main():
    out = SRC / "official"
    out.mkdir(exist_ok=True)
    for f in sorted(DIR.glob("*__*.csv")):
        slug, i = f.stem.rsplit("__", 1)
        d = table(slug, int(i))
        d.to_csv(out / f"{f.stem}.csv", index=False)
        print(f.stem, len(d), list(d.columns), flush=True)
    for f in sorted(DIR.glob("*.kmz")):
        g = kml(f.stem.rsplit("__", 1)[0])
        g["geometry"] = g.geometry.simplify(0.00005)
        g.to_parquet(out / f"{f.stem}.parquet", compression="zstd")
        print(f.stem, len(g), json.dumps(g.drop(columns="geometry").head(2).to_dict("records"), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()

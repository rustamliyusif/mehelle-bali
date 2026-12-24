import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)

spec = importlib.util.spec_from_file_location("fetch", ROOT / "pipeline" / "01_fetch_osm.py")
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)

LABELS = {
    "metro": "Metro stansiyası", "metro_entrance": "Metro girişi", "bus_stop": "Avtobus dayanacağı",
    "school": "Məktəb", "kindergarten": "Bağça", "market": "Market", "pharmacy": "Aptek",
    "clinic": "Poliklinika / xəstəxana", "park": "Park / bağ", "green_area": "Yaşıl sahə",
    "building": "Bina", "road": "Yol seqmenti", "railway": "Dəmiryolu / relsli xətt",
    "residential": "Yaşayış sahəsi (landuse)",
    "landuse_nonres": "Qeyri-yaşayış landuse",
}
POINT_CATS = ["metro", "bus_stop", "school", "kindergarten", "market", "pharmacy", "clinic", "park"]


def empty_pct(gdf: pd.DataFrame, tag: str) -> float:
    if gdf.empty:
        return float("nan")
    if tag not in gdf.columns:
        return 100.0
    s = gdf[tag]
    filled = s.notna() & s.astype(str).str.strip().ne("")
    return round(100 * (1 - filled.mean()), 1)


def fmt(v):
    return "—" if pd.isna(v) else f"{v:.1f}%"


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    boundary = gpd.read_file(RAW / "boundary.gpkg")
    area_km2 = meta["area_km2"]
    src, gb = meta["source"], meta["boundary"]

    data = {c: gpd.read_parquet(RAW / f"{c}.parquet") for c in fetch.CATEGORIES}
    L = []
    L.append(f"# 01 — OSM data auditi ({' + '.join(meta['areas'])})\n")
    kind = "Overpass API" if src["kind"] == "overpass" else ".pbf extract"
    L.append(f"- OSM mənbəyi: {kind}, {src['name']} (`{src['url']}`), OSMnx {meta['osmnx']}")
    if src.get("data_timestamp"):
        L.append(f"- OSM data tarixi (fayl Last-Modified): {src['data_timestamp']}")
    L.append(f"- Çəkilmə tarixi (UTC): {meta['fetched_at']}")
    L.append(f"- Sərhəd mənbəyi: {gb['name']} ({gb['boundaryID']}, il {gb['boundaryYear']}, build {gb['buildDate']}), "
             f"vahidlər: {', '.join(gb['units'])}; ilkin mənbə: {gb['boundarySource']}; lisenziya: {gb['license']}; "
             f"commit `{gb['commit'][:10]}`, `{gb['url']}`")
    L.append(f"- Ərazi: {', '.join(meta['areas'])} — {area_km2:,.0f} km²")
    L.append("- Lisenziya: OSM datası ODbL, © OpenStreetMap contributors; sərhəd geoBoundaries, CC BY-SA 3.0")
    for n in meta.get("notes", []):
        L.append(f"- Qeyd: {n}")
    L.append("- Xam fayllar: `data/raw/*.parquet`, `data/raw/boundary.gpkg`, `data/raw/geoboundaries/` (gitə düşmür)\n")

    L.append("## 1. Kateqoriyalar üzrə say\n")
    L.append("| Kateqoriya | OSM tag-ları | Say | Nöqtə | Poliqon | Xətt | 1 km²-ə düşən |")
    L.append("|---|---|---:|---:|---:|---:|---:|")
    for c, gdf in data.items():
        gt = gdf.geom_type.value_counts() if not gdf.empty else pd.Series(dtype=int)
        pts = int(gt.get("Point", 0))
        polys = int(gt.get("Polygon", 0) + gt.get("MultiPolygon", 0))
        lines = int(gt.get("LineString", 0) + gt.get("MultiLineString", 0))
        tags = "; ".join(f"`{k}={'*' if v is True else '|'.join(v) if isinstance(v, list) else v}`"
                         for k, v in fetch.CATEGORIES[c].items())
        L.append(f"| {LABELS[c]} | {tags} | {len(gdf):,} | {pts:,} | {polys:,} | {lines:,} | {len(gdf)/area_km2:.2f} |")

    road = data["road"]
    if not road.empty:
        r = road.to_crs(32639)
        r["km"] = r.length / 1000
        L.append("\n### Yol şəbəkəsi `highway` tipinə görə\n")
        L.append("| highway | Seqment | Uzunluq, km |")
        L.append("|---|---:|---:|")
        g = r.groupby("highway").agg(n=("km", "size"), km=("km", "sum")).sort_values("km", ascending=False)
        for h, row in g.iterrows():
            L.append(f"| {h} | {int(row.n):,} | {row.km:,.0f} |")

    L.append("\n## 2. Boş tag faizi\n")
    L.append("Hər hüceyrə: həmin kateqoriyada tag-ı boş olan obyektlərin faizi (yüksək = zəif data).\n")
    for c, gdf in data.items():
        tags = fetch.AUDIT_TAGS[c]
        L.append(f"**{LABELS[c]}** ({len(gdf):,}): " + ", ".join(f"`{t}` {fmt(empty_pct(gdf, t))}" for t in tags))
        L.append("")

    L.append("## 3. Ərazi üzrə örtük\n")
    b = boundary.to_crs(32639)
    b["km2"] = b.area / 1e6
    b = b.to_crs(4326)
    cols = POINT_CATS + ["building"]
    table = b[["area", "km2"]].copy()
    for c in cols:
        gdf = data[c]
        if gdf.empty:
            table[c] = 0
            continue
        pts = gpd.GeoDataFrame(geometry=gdf.to_crs(32639).geometry.representative_point().to_crs(4326), crs=4326)
        j = gpd.sjoin(pts, b[["geometry"]], predicate="within")
        table[c] = j.groupby("index_right").size().reindex(b.index, fill_value=0)
    L.append("| Ərazi | km² | " + " | ".join(LABELS[c] for c in cols) + " |")
    L.append("|---|---:|" + "---:|" * len(cols))
    for _, row in table.iterrows():
        L.append(f"| {row['area']} | {row.km2:,.0f} | " + " | ".join(f"{int(row[c]):,}" for c in cols) + " |")

    head = "## 4. Nəticələr və boşluqlar\n"
    out = DOCS / "01-data-audit.md"
    prev = out.read_text().split(head, 1)[1].strip() if out.exists() and head in out.read_text() else ""
    L.append("\n" + head)
    L.append(prev or "<!-- FINDINGS -->")
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

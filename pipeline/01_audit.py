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
    districts = gpd.read_file(RAW / "districts.gpkg")
    area_km2 = meta["area_km2"]

    data = {c: gpd.read_parquet(RAW / f"{c}.parquet") for c in fetch.CATEGORIES}
    L = []
    L.append("# 01 — OSM data auditi (Bakı + Abşeron)\n")
    kind = "Overpass API" if meta.get("source_kind", "overpass") == "overpass" else ".pbf extract"
    L.append(f"- Mənbə: OpenStreetMap, {kind} (`{meta['source']}`), OSMnx {meta['osmnx']}")
    if meta.get("data_timestamp"):
        L.append(f"- Data tarixi (fayl Last-Modified): {meta['data_timestamp']}")
    L.append(f"- Çəkilmə tarixi (UTC): {meta['fetched_at']}")
    L.append(f"- Ərazi: {', '.join(meta['areas'])} — {area_km2:,.0f} km²; sərhədi tam olan inzibati rayon sayı: {meta['districts']}")
    L.append("- Lisenziya: ODbL, © OpenStreetMap contributors")
    for n in meta.get("notes", []):
        L.append(f"- Qeyd: {n}")
    L.append("- Xam fayllar: `data/raw/*.parquet`, `data/raw/boundary.gpkg`, `data/raw/districts.gpkg` (gitə düşmür)\n")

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

    if not districts.empty:
        L.append("## 3. Rayonlar üzrə örtük (məkan boşluqları)\n")
        d = districts.to_crs(32639)
        d["km2"] = d.area / 1e6
        d = d.to_crs(4326)
        table = d[["name", "km2"]].copy()
        for c in POINT_CATS:
            gdf = data[c]
            if gdf.empty:
                table[c] = 0
                continue
            pts = gdf.copy()
            pts["geometry"] = pts.to_crs(32639).geometry.representative_point().to_crs(4326)
            j = gpd.sjoin(pts[["geometry"]], d[["geometry"]], predicate="within")
            table[c] = j.groupby("index_right").size().reindex(d.index, fill_value=0)
        b = data["building"]
        if not b.empty:
            bp = gpd.GeoDataFrame(geometry=b.to_crs(32639).geometry.representative_point().to_crs(4326), crs=4326)
            j = gpd.sjoin(bp, d[["geometry"]], predicate="within")
            table["building"] = j.groupby("index_right").size().reindex(d.index, fill_value=0)
        table = table.sort_values("km2", ascending=False)
        cols = [c for c in POINT_CATS + ["building"] if c in table.columns]
        L.append("| Rayon | km² | " + " | ".join(LABELS[c] for c in cols) + " |")
        L.append("|---|---:|" + "---:|" * len(cols))
        for _, row in table.iterrows():
            L.append(f"| {row['name']} | {row.km2:,.0f} | " + " | ".join(f"{int(row[c]):,}" for c in cols) + " |")
        zero = {LABELS[c]: table.loc[table[c] == 0, "name"].tolist() for c in cols}
        zero = {k: v for k, v in zero.items() if v}
        if zero:
            L.append("\nObyekti olmayan rayonlar:\n")
            for k, v in zero.items():
                L.append(f"- {k}: {', '.join(map(str, v))}")

    head = "## 4. Nəticələr və boşluqlar\n"
    out = DOCS / "01-data-audit.md"
    prev = out.read_text().split(head, 1)[1].strip() if out.exists() and head in out.read_text() else ""
    L.append("\n" + head)
    L.append(prev or "<!-- FINDINGS -->")
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

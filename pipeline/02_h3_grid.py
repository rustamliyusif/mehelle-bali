import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import h3
import pandas as pd
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gridlib import RES, cell_km2

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
OUT.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("fetch", ROOT / "pipeline" / "01_fetch_osm.py")
fetch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fetch)

UTM = 32639
BAKU_RAIONS = ["Binəqədi rayonu", "Qaradağ rayonu", "Xətai rayonu", "Xəzər rayonu", "Nərimanov rayonu",
               "Nəsimi rayonu", "Nizami rayonu", "Pirallahı rayonu", "Sabunçu rayonu", "Səbail rayonu",
               "Suraxanı rayonu", "Yasamal rayonu"]


def data_extent(meta: dict):
    src = meta["source"]
    if src["kind"] != "pbf":
        return None, "tam sərhəd (Overpass)"
    for s in fetch.PBF_SOURCES:
        if s["url"] == src["url"]:
            if s["poly"] is None:
                return None, f"tam sərhəd ({s['name']})"
            poly = fetch.read_poly(fetch.PBF_DIR / s["poly"].rsplit("/", 1)[1])
            return poly, f"{s['name']} kəsiyi"
    return None, "tam sərhəd"


def osm_raions(meta: dict):
    src = meta["source"]
    if src["kind"] != "pbf":
        return gpd.GeoDataFrame(columns=["name", "geometry"], geometry="geometry", crs=4326), []
    import osmium
    from osmium.geom import WKBFactory
    from shapely import wkb

    path = fetch.PBF_DIR / src["url"].rsplit("/", 1)[1]
    fab = WKBFactory()
    rels, polys = set(), []

    def is_raion(t):
        return t.get("boundary") == "administrative" and (t.get("name") or "") in BAKU_RAIONS

    class H(osmium.SimpleHandler):
        def relation(self, r):
            if is_raion(r.tags):
                rels.add(r.tags.get("name"))

        def area(self, a):
            if a.from_way() or not is_raion(a.tags):
                return
            try:
                polys.append({"name": a.tags.get("name"), "geometry": wkb.loads(fab.create_multipolygon(a), hex=True)})
            except Exception:
                pass

    H().apply_file(str(path), locations=True, idx="flex_mem")
    gdf = gpd.GeoDataFrame(polys, geometry="geometry", crs=4326) if polys else \
        gpd.GeoDataFrame(columns=["name", "geometry"], geometry="geometry", crs=4326)
    return gdf, sorted(rels)


def build_cells(area, extent) -> list[str]:
    shape = h3.geo_to_h3shape(area.buffer(0.01).__geo_interface__)
    cells = h3.h3shape_to_cells_experimental(shape, RES, contain="overlap")
    keep = []
    for c in cells:
        lat, lon = h3.cell_to_latlng(c)
        if not area.contains(Point(lon, lat)):
            continue
        if extent is not None and not extent.contains(cell_polygon(c)):
            continue
        keep.append(c)
    return keep


def cell_polygon(c: str) -> Polygon:
    return Polygon([(lon, lat) for lat, lon in h3.cell_to_boundary(c)])


def km2(geom) -> float:
    return float(gpd.GeoSeries([geom], crs=4326).to_crs(UTM).area.iloc[0] / 1e6)


def main():
    meta = json.loads((RAW / "meta.json").read_text())
    boundary = gpd.read_file(RAW / "boundary.gpkg").to_crs(4326)
    extent, extent_label = data_extent(meta)
    full = unary_union(boundary.geometry)
    covered = full if extent is None else full.intersection(extent)

    cells = build_cells(covered, extent)
    grid = gpd.GeoDataFrame({"h3_id": cells}, geometry=[cell_polygon(c) for c in cells], crs=4326)
    centers = [h3.cell_to_latlng(c) for c in cells]
    grid["lat"] = [p[0] for p in centers]
    grid["lon"] = [p[1] for p in centers]
    cpts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(grid.lon, grid.lat), crs=4326)

    areas = fetch.region_polygons(boundary)
    j = gpd.sjoin(cpts, areas[["area", "geometry"]], predicate="within")
    grid["region"] = j.groupby(level=0)["area"].first().reindex(grid.index)
    lost = grid["region"].isna()
    if lost.any():
        near = gpd.sjoin_nearest(cpts[lost].to_crs(UTM), areas[["area", "geometry"]].to_crs(UTM))
        grid.loc[lost, "region"] = near.groupby(level=0)["area"].first()

    raions, raions_in_pbf = osm_raions(meta)
    grid["raion"] = None
    if not raions.empty:
        jr = gpd.sjoin(cpts, raions[["name", "geometry"]], predicate="within")
        grid["raion"] = jr.groupby(level=0)["name"].first().reindex(grid.index)

    grid = grid.sort_values("h3_id").reset_index(drop=True)
    pd.DataFrame(grid[["h3_id", "lat", "lon", "region", "raion"]]).to_parquet(OUT / "h3_grid.parquet", index=False, compression="zstd")
    if not raions.empty:
        raions.to_file(OUT / "raions_osm.gpkg", driver="GPKG")

    hex_km2 = cell_km2(grid)
    gmeta = {"built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "resolution": RES,
             "extent": extent_label, "extent_bounds": list(extent.bounds) if extent is not None else None,
             "osm_source": meta["source"], "boundary_source": meta["boundary"]["name"],
             "cells": len(grid), "hex_km2_mean": hex_km2,
             "boundary_km2": km2(full), "covered_km2": km2(covered)}
    (OUT / "h3_grid_meta.json").write_text(json.dumps(gmeta, ensure_ascii=False, indent=2))

    L = [f"# 02 — H3 grid (resolution {RES})\n"]
    L.append(f"- Qurulma tarixi (UTC): {gmeta['built_at']}")
    L.append(f"- Sərhəd: `data/raw/boundary.gpkg` ({meta['boundary']['name']}: {', '.join(meta['boundary']['units'])})")
    L.append(f"- Data əhatəsi: {extent_label}" + (f" — bounds {', '.join(f'{v:.2f}' for v in extent.bounds)}" if extent is not None else ""))
    L.append(f"- OSM mənbəyi: {meta['source']['name']} ({meta['source'].get('data_timestamp') or meta['fetched_at']})")
    L.append(f"- Hexagon sayı: **{len(grid):,}**; orta hexagon sahəsi {hex_km2:.4f} km² (kənar ~{h3.average_hexagon_edge_length(RES, 'km') * 1000:.0f} m)")
    L.append("- Seçim qaydası: hexagon mərkəzi sərhədin içində olmalı, poliqonu isə data kəsiyinin içində tam yerləşməlidir. Kəsikdən kənara çıxan hexagon qoyulmur.")
    L.append("- Çıxış: `data/processed/h3_grid.parquet` (`h3_id`, `lat`, `lon`, `region`, `raion`; poliqon `h3_id`-dən bərpa olunur, `pipeline/gridlib.py`), `data/processed/h3_grid_meta.json`\n")

    L.append("## 1. Əhatə olunan ərazi\n")
    L.append("| Ərazi | Sərhəd sahəsi, km² | Data ilə əhatə, km² | Əhatə % | Hexagon | Hexagon sahəsi, km² |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for _, r in areas.iterrows():
        cov = r.geometry if extent is None else r.geometry.intersection(extent)
        g = grid[grid["region"] == r["area"]]
        total, c_km2 = km2(r.geometry), km2(cov)
        L.append(f"| {r['area']} | {total:,.0f} | {c_km2:,.0f} | {100 * c_km2 / total:.1f} | {len(g):,} | {len(g) * hex_km2:,.0f} |")
    L.append(f"| **Cəmi** | {gmeta['boundary_km2']:,.0f} | {gmeta['covered_km2']:,.0f} | "
             f"{100 * gmeta['covered_km2'] / gmeta['boundary_km2']:.1f} | {len(grid):,} | {len(grid) * hex_km2:,.0f} |")
    L.append("\nCədvəldəki sahələrə dəniz də daxildir, çünki geoBoundaries sərhədi sahil xəttini kobud keçir.\n")

    L.append("## 2. Bakı rayonları\n")
    L.append("Rayon sərhədləri geoBoundaries-də yoxdur (AZE üçün yalnız ADM0–ADM2 var). Ona görə rayonlar OSM-in "
             "`boundary=administrative` relation-larından götürülüb. Kəsikdə relation-u yarımçıq olan rayonların sahəsi hesablana bilmir.\n")
    L.append("| Rayon | Status | Rayon sahəsi, km² | Data ilə əhatə % | Hexagon |")
    L.append("|---|---|---:|---:|---:|")
    full_names = set(raions["name"]) if not raions.empty else set()
    for name in BAKU_RAIONS:
        if name in full_names:
            geom = unary_union(raions.loc[raions["name"] == name, "geometry"])
            a = km2(geom)
            cov = km2(geom if extent is None else geom.intersection(extent))
            n = int((grid["raion"] == name).sum())
            L.append(f"| {name} | poliqon tamdır | {a:,.0f} | {100 * cov / a:.1f} | {n:,} |")
        elif name in raions_in_pbf:
            L.append(f"| {name} | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |")
        else:
            L.append(f"| {name} | kəsikdə yoxdur | — | — | — |")
    un = grid[grid["raion"].isna()].groupby("region").size()
    L.append(f"\nRayonu təyin olunmayan hexagonlar: {int(un.sum()):,} ("
             + ", ".join(f"{k}: {int(v):,}" for k, v in un.items()) + ").\n")

    mism = grid[grid["raion"].notna() & grid["region"].ne("Bakı")].groupby("raion").size()
    if not mism.empty:
        L.append("Mənbələr arasında uyğunsuzluq: OSM-ə görə Bakı rayonuna aid olan, amma geoBoundaries-ə görə Bakıdan kənara düşən hexagonlar: "
                 + ", ".join(f"{k} {int(v):,}" for k, v in mism.items())
                 + ". `region` sütunu geoBoundaries-ə, `raion` sütunu OSM-ə əsaslanır.\n")

    L.append("## 3. Tam sərhədə genişləndirmə\n")
    L.append("- Grid `data/raw/meta.json`-dakı OSM mənbəyindən qurulur. Overpass və ya Geofabrik işləyəndə "
             "`01_fetch_osm.py` onları avtomatik seçir. Bu halda kəsik məhdudiyyəti götürülür və `02_h3_grid.py` "
             "bütün sərhəd üçün grid qurur.")
    L.append("- H3 ID-ləri qlobal və sabitdir: indiki hexagonlar genişlənmiş griddə eyni ID ilə qalır, yalnız yeniləri əlavə olunur. "
             "Sonrakı mərhələlərdə hesablanmış nəticələr `h3_id` ilə birləşdirilə bilər.")
    L.append("- Ardıcıllıq: `uv run python pipeline/01_fetch_osm.py && uv run python pipeline/01_audit.py && uv run python pipeline/02_h3_grid.py`")
    (DOCS / "02-h3-grid.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

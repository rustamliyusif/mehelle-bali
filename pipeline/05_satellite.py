import calendar
import json
from datetime import date, datetime, timezone
from pathlib import Path

import dask
import geopandas as gpd
import numpy as np
import odc.stac
import pandas as pd
import planetary_computer as pc
import pystac_client
import rasterio
import yaml
from rasterio.features import rasterize

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
OUT = ROOT / "data" / "processed"
DOCS = ROOT / "docs"
INTERIM.mkdir(parents=True, exist_ok=True)
UTM = 32639
CHUNK = 1024

CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
SAT = CFG["satellite"]


def summers(today: date | None = None) -> list[tuple[str, str]]:
    today = today or date.today()
    m0, m1 = SAT["months"]
    end_day = calendar.monthrange(today.year, m1)[1]
    last = today.year if today >= date(today.year, m1, end_day) else today.year - 1
    return [(f"{y}-{m0:02d}-01", f"{y}-{m1:02d}-{calendar.monthrange(y, m1)[1]}")
            for y in range(last - SAT["n_summers"] + 1, last + 1)]


def search(collection: str, bbox, query: dict):
    cat = pystac_client.Client.open(SAT["stac_url"], modifier=pc.sign_inplace)
    items = []
    for a, b in summers():
        items += list(cat.search(collections=[collection], bbox=bbox, datetime=f"{a}/{b}", query=query).items())
    return items


def write_tif(path: Path, arr: np.ndarray, geobox) -> None:
    with rasterio.open(path, "w", driver="GTiff", height=arr.shape[0], width=arr.shape[1], count=1,
                       dtype="float32", crs=f"EPSG:{UTM}", transform=geobox.transform, nodata=np.nan,
                       compress="deflate", tiled=True) as dst:
        dst.write(arr.astype("float32"), 1)


def read_tif(path: Path):
    with rasterio.open(path) as src:
        return src.read(1), src.transform


def ndvi_composite(bbox):
    path = INTERIM / "ndvi_median.tif"
    meta_path = INTERIM / "ndvi_median.json"
    if path.exists() and meta_path.exists():
        arr, tr = read_tif(path)
        return arr, tr, json.loads(meta_path.read_text())
    items = search(SAT["ndvi"]["collection"], bbox, {"eo:cloud_cover": {"lte": SAT["max_cloud"]}})
    baselines = sorted({i.properties.get("s2:processing_baseline", "00.00") for i in items})
    if any(b < "04.00" for b in baselines):
        raise SystemExit(f"mixed processing baselines: {baselines}")
    ds = odc.stac.load(items, bands=["B04", "B08"], bbox=bbox, crs=f"EPSG:{UTM}",
                       resolution=SAT["ndvi"]["resolution_m"], groupby="solar_day",
                       chunks={"x": CHUNK, "y": CHUNK})
    red = ds.B04.where(ds.B04 > 0).astype("float32") - 1000
    nir = ds.B08.where(ds.B08 > 0).astype("float32") - 1000
    red, nir = red.clip(min=0), nir.clip(min=0)
    ndvi = ((nir - red) / (nir + red)).where((nir + red) > 0)
    med = ndvi.chunk({"time": -1}).median("time", skipna=True)
    with dask.config.set(scheduler="threads", num_workers=4):
        arr = med.compute().values
    meta = {"items": len(items), "dates": int(ds.sizes["time"]), "tiles": sorted({i.properties.get("s2:mgrs_tile") for i in items}),
            "baselines": baselines, "first": str(min(i.datetime for i in items).date()), "last": str(max(i.datetime for i in items).date())}
    write_tif(path, arr, ds.odc.geobox)
    meta_path.write_text(json.dumps(meta, indent=2))
    return arr, ds.odc.geobox.transform, meta


def lst_composite(bbox):
    path = INTERIM / "lst_median.tif"
    meta_path = INTERIM / "lst_median.json"
    if path.exists() and meta_path.exists():
        arr, tr = read_tif(path)
        return arr, tr, json.loads(meta_path.read_text())
    lc = SAT["lst"]
    items = search(lc["collection"], bbox, {"eo:cloud_cover": {"lte": SAT["max_cloud"]}, "platform": {"in": lc["platforms"]}})
    band = items[0].assets[lc["asset"]].extra_fields["raster:bands"][0]
    scale, offset = band["scale"], band["offset"]
    ds = odc.stac.load(items, bands=[lc["asset"]], bbox=bbox, crs=f"EPSG:{UTM}", resolution=lc["resolution_m"],
                       groupby="solar_day", chunks={"x": CHUNK, "y": CHUNK})
    raw = ds[lc["asset"]]
    k = raw.where(raw > 0).astype("float32") * scale + offset
    med = (k - 273.15).chunk({"time": -1}).median("time", skipna=True)
    with dask.config.set(scheduler="threads", num_workers=4):
        arr = med.compute().values
    meta = {"items": len(items), "dates": int(ds.sizes["time"]),
            "paths": sorted({f"{i.properties.get('landsat:wrs_path')}/{i.properties.get('landsat:wrs_row')}" for i in items}),
            "platforms": sorted({i.properties.get("platform") for i in items}), "scale": scale, "offset": offset,
            "first": str(min(i.datetime for i in items).date()), "last": str(max(i.datetime for i in items).date())}
    write_tif(path, arr, ds.odc.geobox)
    meta_path.write_text(json.dumps(meta, indent=2))
    return arr, ds.odc.geobox.transform, meta


def hex_means(grid_utm: gpd.GeoDataFrame, arr: np.ndarray, transform):
    labels = rasterize(((g, i + 1) for i, g in enumerate(grid_utm.geometry)), out_shape=arr.shape,
                       transform=transform, fill=0, dtype="int32", all_touched=False)
    ok = np.isfinite(arr) & (labels > 0)
    n = len(grid_utm) + 1
    s = np.bincount(labels[ok], weights=arr[ok], minlength=n)
    c = np.bincount(labels[ok], minlength=n)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = s / c
    return mean[1:], c[1:]


def lin(v: pd.Series, zero: float, full: float) -> pd.Series:
    return ((v - zero) / (full - zero)).clip(0, 1) * 100


def main():
    grid = gpd.read_parquet(OUT / "h3_grid.parquet")
    scores = pd.read_parquet(OUT / "04_scores.parquet")
    b = grid.total_bounds
    bbox = [float(b[0]) - 0.01, float(b[1]) - 0.01, float(b[2]) + 0.01, float(b[3]) + 0.01]
    gu = grid.to_crs(UTM)

    print("NDVI composite ...", flush=True)
    ndvi, ndvi_tr, ndvi_meta = ndvi_composite(bbox)
    print("LST composite ...", flush=True)
    lst, lst_tr, lst_meta = lst_composite(bbox)

    ndvi_mean, ndvi_px = hex_means(gu, ndvi, ndvi_tr)
    lst_mean, lst_px = hex_means(gu, lst, lst_tr)

    out = pd.DataFrame({"h3_id": grid["h3_id"], "ndvi_mean": np.round(ndvi_mean, 3), "ndvi_px": ndvi_px,
                        "lst_c_mean": np.round(lst_mean, 2), "lst_px": lst_px})
    out = out.merge(scores[["h3_id", "is_residential", "green_score"]].rename(columns={"green_score": "park_score"}), on="h3_id")
    sc = SAT["scores"]
    res = out["is_residential"]
    out["ndvi_score"] = lin(out["ndvi_mean"], sc["ndvi"]["zero"], sc["ndvi"]["full"]).where(res)
    gw = sc["green_weights"]
    out["green_score"] = ((out["park_score"] * gw["park"] + out["ndvi_score"] * gw["ndvi"]) / sum(gw.values())).where(res)
    out["heat_score"] = lin(out["lst_c_mean"], sc["lst"]["zero_c"], sc["lst"]["full_c"]).where(res)
    for c in ["ndvi_score", "green_score", "heat_score"]:
        out[c] = out[c].round(1)
    out.to_parquet(OUT / "05_satellite.parquet", index=False)
    write_doc(grid, out, ndvi_meta, lst_meta)


def write_doc(grid, out, nm, lm):
    sc = SAT["scores"]
    L = ["# 05 — Peyk qatları: NDVI və LST\n"]
    L.append(f"- Hesablama tarixi (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    L.append(f"- Mənbə: Microsoft Planetary Computer STAC API (`{SAT['stac_url']}`), `pystac-client` + `planetary-computer` (anonim SAS token), yükləmə `odc-stac`")
    L.append(f"- Dövr: son {SAT['n_summers']} yay, " + ", ".join(f"{a} – {b}" for a, b in summers()) + f"; səhnə buludluluğu ≤{SAT['max_cloud']}%")
    L.append("- Ara rasterlər: `data/interim/ndvi_median.tif`, `data/interim/lst_median.tif` (EPSG:32639)")
    L.append("- Çıxış: `data/processed/05_satellite.parquet`\n")

    L.append("## 1. Metod\n")
    L.append(f"**NDVI (Sentinel-2 L2A, {SAT['ndvi']['resolution_m']} m).** {nm['items']} səhnə ({nm['first']} – {nm['last']}), MGRS kafelləri {', '.join(nm['tiles'])}. "
             f"Eyni günün kafelləri `groupby=solar_day` ilə birləşdirilib, nəticədə {nm['dates']} tarix alınıb. "
             f"Processing baseline {', '.join(nm['baselines'])} olduğu üçün DN-dən 1000 ofseti çıxılıb. `DN=0` nodata sayılıb. "
             "Sonra `NDVI = (B08 − B04) / (B08 + B04)` hesablanıb və hər piksel üçün tarixlər üzrə median götürülüb. "
             "Piksel səviyyəsində bulud maskası (SCL) tətbiq olunmayıb: səhnə səviyyəsində ≤10% süzgəci və median kifayət hesab olunub.\n")
    L.append(f"**LST (Landsat Collection 2 Level-2 `ST_B10`, {SAT['lst']['resolution_m']} m).** {lm['items']} səhnə ({lm['first']} – {lm['last']}), "
             f"{', '.join(lm['platforms'])}, WRS {', '.join(lm['paths'])}, {lm['dates']} tarix. "
             f"Planetary Computer-də bu bant `{SAT['lst']['asset']}` adlanır. Çevirmə: `K = DN × {lm['scale']} + {lm['offset']}`, `°C = K − 273.15`, `DN=0` nodata. "
             "Tarixlər üzrə median götürülüb. Bu, havanın deyil, **səth** temperaturudur, günortaya yaxın çəkiliş vaxtında (təxminən 11:00 yerli vaxt) ölçülür.\n")
    L.append("**Hexagonlara aqreqasiya.** Hexagon poliqonları raster şəbəkəsinə rasterizasiya olunub: mərkəzi hexagonun içində olan piksellər o hexagona aid sayılır. "
             "Hər hexagon üçün etibarlı piksellərin ortalaması götürülüb (`ndvi_px`, `lst_px`: piksel sayı).\n")
    L.append("**Ballar** (yalnız yaşayış hexagonları, qalanlarında `null`):\n")
    gw = sc["green_weights"]
    L.append(f"- NDVI balı: NDVI ≤{sc['ndvi']['zero']} → 0, ≥{sc['ndvi']['full']} → 100, aralıqda xətti.")
    L.append(f"- Yaşıllıq balı (`green_score`): park balı × {gw['park']} + NDVI balı × {gw['ndvi']}. Park balı 4-cü mərhələdən (`04_scores.green_score`) gəlir və burada `park_score` adlanır. "
             "Yekun bal üçün `05_satellite.green_score` istifadə olunmalıdır.")
    L.append(f"- İstilik balı (`heat_score`): LST ≤{sc['lst']['full_c']}°C → 100, ≥{sc['lst']['zero_c']}°C → 0, aralıqda xətti. "
             f"Hədlərin mənbəyi: {sc['lst'].get('basis', 'config.yaml')}. Hədlər sabitdir və yenidən hesablamada dəyişmir.")
    L.append("- Hədlər `pipeline/config.yaml`-da `satellite.scores` bölməsindədir.\n")

    r = out[out["is_residential"]]
    L.append("## 2. Paylanma\n")
    L.append("| Göstərici | Hexagonlar | Orta | p10 | p25 | Median | p75 | p90 |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|")
    for label, v in [("NDVI", out["ndvi_mean"]), ("NDVI", r["ndvi_mean"]), ("LST, °C", out["lst_c_mean"]), ("LST, °C", r["lst_c_mean"]),
                     ("NDVI balı", r["ndvi_score"]), ("Yaşıllıq balı (park + NDVI)", r["green_score"]), ("İstilik balı", r["heat_score"])]:
        scope = "yaşayış" if v.index.equals(r.index) else "hamısı"
        q = v.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
        nd = 3 if label == "NDVI" else 1
        L.append(f"| {label} | {scope} | {v.mean():.{nd}f} | " + " | ".join(f"{x:.{nd}f}" for x in q) + " |")
    L.append(f"\nNDVI-si olmayan hexagon: {int(out['ndvi_mean'].isna().sum())}, LST-si olmayan: {int(out['lst_c_mean'].isna().sum())}. "
             f"Bir hexagona orta hesabla {out['ndvi_px'].mean():.0f} NDVI pikseli və {out['lst_px'].mean():.0f} LST pikseli düşür.\n")
    miss = out[out["lst_c_mean"].isna()]
    if len(miss):
        mg = grid.loc[grid["h3_id"].isin(miss["h3_id"])]
        L.append(f"**LST boşluğu.** {len(miss):,} hexagonda (onlardan {int(miss['is_residential'].sum()):,}-i yaşayış hexagonudur) LST yoxdur. "
                 f"Bunlar kəsiyin qərb hissəsindədir (uzunluq {mg['lon'].min():.2f}–{mg['lon'].max():.2f}): Masazır, Xırdalan və Binəqədinin qərbi. "
                 "Səbəb mənbədədir: həm 166, həm 167 path-ında `ST_B10` və emissivlik (`ST_EMIS`) bandları bu ərazidə nodata-dır, "
                 "eyni səhnənin optik bandları isə tamdır. Landsat ST məhsulu emissivliyi ASTER GED-dən götürür, ona görə ən ehtimal olunan səbəb ASTER GED-də bu ərazinin boş olmasıdır. "
                 "Bu hexagonlarda `heat_score` `null` saxlanılır. Yekun balda istilik komponenti bu hexagonlar üçün çəkilərdən çıxarılmalıdır.\n")

    g = grid[["h3_id", "region", "raion"]].merge(out, on="h3_id")
    L.append("## 3. Rayonlar üzrə NDVI və LST\n")
    L.append("Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.\n")
    L.append("| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) | Yaşıllıq balı median | İstilik balı median |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    groups = list(g[g["raion"].notna()].groupby("raion")) + [(f"*{k} (bütün)*", v) for k, v in g.groupby("region")]
    for name, grp in groups:
        rr = grp[grp["is_residential"]]
        L.append(f"| {name} | {len(grp):,} | {len(rr):,} | {grp['ndvi_mean'].mean():.3f} | {rr['ndvi_mean'].mean():.3f} | "
                 f"{grp['lst_c_mean'].mean():.1f} | {rr['lst_c_mean'].mean():.1f} | {rr['lst_c_mean'].quantile(0.9):.1f} | "
                 f"{rr['green_score'].median():.0f} | {rr['heat_score'].median():.0f} |")

    L.append("\n## 4. Məhdudiyyətlər\n")
    L.append("- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.")
    L.append("- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.")
    L.append("- Landsat-ın `ST_B10` məhsulu 100 m-lik termal bantdan 30 m-ə yenidən nümunələnib, ona görə kiçik detallar hamarlanır.")
    (DOCS / "05-satellite.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()

# 02 — H3 grid (resolution 9)

- Qurulma tarixi (UTC): 2026-12-19T14:13:09+00:00
- Sərhəd: `data/raw/boundary.gpkg` (geoBoundaries gbOpen AZE ADM2: Absheron District, Baku City)
- Data əhatəsi: BBBike Baku extract kəsiyi — bounds 49.47, 40.19, 50.40, 40.68
- OSM mənbəyi: BBBike Baku extract (Sat, 12 Dec 2026 16:53:23 GMT)
- Hexagon sayı: **18,121**; orta hexagon sahəsi 0.112 km² (kənar ~201 m)
- Seçim qaydası: hexagon mərkəzi sərhədin içində olmalı, poliqonu isə data kəsiyinin içində tam yerləşməlidir. Kəsikdən kənara çıxan hexagon qoyulmur.
- Çıxış: `data/processed/h3_grid.parquet` (`h3_id`, `lat`, `lon`, `region`, `raion`, `geometry`), `data/processed/h3_grid_meta.json`

## 1. Əhatə olunan ərazi

| Ərazi | Sərhəd sahəsi, km² | Data ilə əhatə, km² | Əhatə % | Hexagon | Hexagon sahəsi, km² |
|---|---:|---:|---:|---:|---:|
| Abşeron rayonu | 1,915 | 451 | 23.5 | 4,018 | 449 |
| Bakı | 2,113 | 1,584 | 75.0 | 14,103 | 1,576 |
| **Cəmi** | 4,027 | 2,034 | 50.5 | 18,121 | 2,025 |

Cədvəldəki sahələrə dəniz də daxildir, çünki geoBoundaries sərhədi sahil xəttini kobud keçir.

## 2. Bakı rayonları

Rayon sərhədləri geoBoundaries-də yoxdur (AZE üçün yalnız ADM0–ADM2 var). Ona görə rayonlar OSM-in `boundary=administrative` relation-larından götürülüb. Kəsikdə relation-u yarımçıq olan rayonların sahəsi hesablana bilmir.

| Rayon | Status | Rayon sahəsi, km² | Data ilə əhatə % | Hexagon |
|---|---|---:|---:|---:|
| Binəqədi rayonu | poliqon tamdır | 101 | 100.0 | 910 |
| Qaradağ rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Xətai rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Xəzər rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Nərimanov rayonu | poliqon tamdır | 21 | 100.0 | 192 |
| Nəsimi rayonu | poliqon tamdır | 15 | 100.0 | 96 |
| Nizami rayonu | poliqon tamdır | 20 | 100.0 | 178 |
| Pirallahı rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Sabunçu rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Səbail rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Suraxanı rayonu | relation kəsikdə yarımçıqdır, əhatə hesablanmır | — | — | — |
| Yasamal rayonu | poliqon tamdır | 16 | 100.0 | 141 |

Rayonu təyin olunmayan hexagonlar: 16,604 (Abşeron rayonu: 3,969, Bakı: 12,635).

Mənbələr arasında uyğunsuzluq: OSM-ə görə Bakı rayonuna aid olan, amma geoBoundaries-ə görə Bakıdan kənara düşən hexagonlar: Binəqədi rayonu 49. `region` sütunu geoBoundaries-ə, `raion` sütunu OSM-ə əsaslanır.

## 3. Tam sərhədə genişləndirmə

- Grid `data/raw/meta.json`-dakı OSM mənbəyindən qurulur. Overpass və ya Geofabrik işləyəndə `01_fetch_osm.py` onları avtomatik seçir. Bu halda kəsik məhdudiyyəti götürülür və `02_h3_grid.py` bütün sərhəd üçün grid qurur.
- H3 ID-ləri qlobal və sabitdir: indiki hexagonlar genişlənmiş griddə eyni ID ilə qalır, yalnız yeniləri əlavə olunur. Sonrakı mərhələlərdə hesablanmış nəticələr `h3_id` ilə birləşdirilə bilər.
- Ardıcıllıq: `uv run python pipeline/01_fetch_osm.py && uv run python pipeline/01_audit.py && uv run python pipeline/02_h3_grid.py`

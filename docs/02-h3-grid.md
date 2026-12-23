# 02 — H3 grid (resolution 10)

- Qurulma tarixi (UTC): 2026-12-23T20:38:23+00:00
- Sərhəd: `data/raw/boundary.gpkg` (geoBoundaries gbOpen AZE ADM2: Absheron District, Baku City)
- Data əhatəsi: tam sərhəd (Geofabrik azerbaijan-latest)
- OSM mənbəyi: Geofabrik azerbaijan-latest (Wed, 23 Dec 2026 00:22:15 GMT)
- Hexagon sayı: **253,197**; orta hexagon sahəsi 0.0159 km² (kənar ~76 m)
- Seçim qaydası: hexagon mərkəzi sərhədin içində olmalı, poliqonu isə data kəsiyinin içində tam yerləşməlidir. Kəsikdən kənara çıxan hexagon qoyulmur.
- Çıxış: `data/processed/h3_grid.parquet` (`h3_id`, `lat`, `lon`, `region`, `raion`; poliqon `h3_id`-dən bərpa olunur, `pipeline/gridlib.py`), `data/processed/h3_grid_meta.json`

## 1. Əhatə olunan ərazi

| Ərazi | Sərhəd sahəsi, km² | Data ilə əhatə, km² | Əhatə % | Hexagon | Hexagon sahəsi, km² |
|---|---:|---:|---:|---:|---:|
| Abşeron rayonu | 1,915 | 1,915 | 100.0 | 120,652 | 1,919 |
| Bakı | 2,113 | 2,113 | 100.0 | 132,545 | 2,108 |
| **Cəmi** | 4,027 | 4,027 | 100.0 | 253,197 | 4,027 |

Cədvəldəki sahələrə dəniz də daxildir, çünki geoBoundaries sərhədi sahil xəttini kobud keçir.

## 2. Bakı rayonları

Rayon sərhədləri geoBoundaries-də yoxdur (AZE üçün yalnız ADM0–ADM2 var). Ona görə rayonlar OSM-in `boundary=administrative` relation-larından götürülüb. Kəsikdə relation-u yarımçıq olan rayonların sahəsi hesablana bilmir.

| Rayon | Status | Rayon sahəsi, km² | Data ilə əhatə % | Hexagon |
|---|---|---:|---:|---:|
| Binəqədi rayonu | poliqon tamdır | 101 | 100.0 | 6,352 |
| Qaradağ rayonu | poliqon tamdır | 4,040 | 100.0 | 66,275 |
| Xətai rayonu | poliqon tamdır | 354 | 100.0 | 2,262 |
| Xəzər rayonu | poliqon tamdır | 1,233 | 100.0 | 20,817 |
| Nərimanov rayonu | poliqon tamdır | 21 | 100.0 | 1,347 |
| Nəsimi rayonu | poliqon tamdır | 15 | 100.0 | 644 |
| Nizami rayonu | poliqon tamdır | 111 | 100.0 | 1,245 |
| Pirallahı rayonu | poliqon tamdır | 4,095 | 100.0 | 6,160 |
| Sabunçu rayonu | poliqon tamdır | 883 | 100.0 | 14,355 |
| Səbail rayonu | poliqon tamdır | 295 | 100.0 | 2,278 |
| Suraxanı rayonu | poliqon tamdır | 399 | 100.0 | 8,347 |
| Yasamal rayonu | poliqon tamdır | 16 | 100.0 | 1,007 |

Rayonu təyin olunmayan hexagonlar: 122,108 (Abşeron rayonu: 116,057, Bakı: 6,051).

Mənbələr arasında uyğunsuzluq: OSM-ə görə Bakı rayonuna aid olan, amma geoBoundaries-ə görə Bakıdan kənara düşən hexagonlar: Binəqədi rayonu 336, Qaradağ rayonu 4,240, Sabunçu rayonu 19. `region` sütunu geoBoundaries-ə, `raion` sütunu OSM-ə əsaslanır.

## 3. Tam sərhədə genişləndirmə

- Grid `data/raw/meta.json`-dakı OSM mənbəyindən qurulur. Overpass və ya Geofabrik işləyəndə `01_fetch_osm.py` onları avtomatik seçir. Bu halda kəsik məhdudiyyəti götürülür və `02_h3_grid.py` bütün sərhəd üçün grid qurur.
- H3 ID-ləri qlobal və sabitdir: indiki hexagonlar genişlənmiş griddə eyni ID ilə qalır, yalnız yeniləri əlavə olunur. Sonrakı mərhələlərdə hesablanmış nəticələr `h3_id` ilə birləşdirilə bilər.
- Ardıcıllıq: `uv run python pipeline/01_fetch_osm.py && uv run python pipeline/01_audit.py && uv run python pipeline/02_h3_grid.py`

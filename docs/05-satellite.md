# 05 — Peyk qatları: NDVI və LST

- Hesablama tarixi (UTC): 2026-12-22T19:38:03+00:00
- Mənbə: Microsoft Planetary Computer STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`), `pystac-client` + `planetary-computer` (anonim SAS token), yükləmə `odc-stac`
- Dövr: son 2 yay, 2025-06-01 – 2025-08-31, 2026-06-01 – 2026-08-31; səhnə buludluluğu Sentinel-2 üçün <20%, Landsat üçün <10%, hər kafel üçün ən təmiz 24 (Sentinel-2) və ən çox 40 (Landsat) tarix
- Emal: 10×10 km kafellər (EPSG:32639), hər kafel ayrıca yüklənir, median hesablanır və diskə yazılır (`data/interim/satellite/{ndvi,lst}/*.tif`), sonra hexagon cəmləri kafellər üzrə birləşdirilir. Dask: 4 thread, chunk 1024
- Hexagon nəticəsi `data/interim/satellite/hex.parquet`-da cache olunur. Sərhəd, grid, yay mövsümləri və peyk konfiqurasiyası dəyişməyibsə, yenidən hesablanmır
- Çıxış: `data/processed/05_satellite.parquet`

## 1. Metod

**NDVI (Sentinel-2 L2A, 10 m).** 259 namizəd səhnədən 158-i istifadə olunub (2025-06-01 – 2026-08-27), MGRS kafelləri 39SUD, 39TUE, 39TUF, 39TVE, 39TVF. Yalnız B04, B08 və SCL bantları oxunur. Eyni günün səhnələri `groupby=solar_day` ilə birləşdirilib, hər emal kafelində 24–24 tarix var. Processing baseline 05.11, 05.12 olduğu üçün DN-dən 1000 ofseti çıxılıb. `DN=0` nodata sayılıb. SCL ilə piksel maskası: 0, 1, 3, 8, 9, 10 sinifləri (nodata, saturasiya, bulud kölgəsi, bulud, sirr) atılır. Sonra `NDVI = (B08 − B04) / (B08 + B04)` hesablanıb (məxrəc 0 olanda NaN) və hər piksel üçün tarixlər üzrə median götürülüb.

**LST (Landsat Collection 2 Level-2 `ST_B10`, 30 m).** 67 namizəddən 33 səhnə (2025-06-02 – 2026-08-25), landsat-8, landsat-9, WRS 166/032, 166/033, 167/032, hər emal kafelində 8–24 tarix. Piksel səviyyəsində bulud maskası tətbiq olunmur: istilik balının sabit hədləri bu metodla kalibrasiya olunub, maska LST medianını təxminən +0.1 °C dəyişir. Planetary Computer-də bu bant `lwir11` adlanır. Çevirmə: `K = DN × 0.00341802 + 149`, `°C = K − 273.15`, `DN=0` nodata. Tarixlər üzrə median götürülüb. Bu, havanın deyil, **səth** temperaturudur, günortaya yaxın çəkiliş vaxtında (təxminən 11:00 yerli vaxt) ölçülür.

**Hexagonlara aqreqasiya.** Hexagon poliqonları raster şəbəkəsinə rasterizasiya olunub: mərkəzi hexagonun içində olan piksellər o hexagona aid sayılır. Hər hexagon üçün etibarlı piksellərin ortalaması götürülüb (`ndvi_px`, `lst_px`: piksel sayı).

**Ballar** (yalnız yaşayış hexagonları, qalanlarında `null`):

- NDVI balı: NDVI ≤0.05 → 0, ≥0.4 → 100, aralıqda xətti.
- Yaşıllıq balı (`green_score`): park balı × 0.6 + NDVI balı × 0.4. Park balı 4-cü mərhələdən (`04_scores.green_score`) gəlir və burada `park_score` adlanır. Yekun bal üçün `05_satellite.green_score` istifadə olunmalıdır.
- İstilik balı (`heat_score`): LST ≤39.6°C → 100, ≥46.13°C → 0, aralıqda xətti. Hədlərin mənbəyi: yaşayış hexagonlarında LST p5 (100) və p95 (0), 2025–2026 yayları, n=6763, 2026-12-19 tarixində sabitlənib. Hədlər sabitdir və yenidən hesablamada dəyişmir.
- Hədlər `pipeline/config.yaml`-da `satellite.scores` bölməsindədir.

## 2. Paylanma

| Göstərici | Hexagonlar | Orta | p10 | p25 | Median | p75 | p90 |
|---|---|---:|---:|---:|---:|---:|---:|
| NDVI | hamısı | 0.147 | 0.071 | 0.099 | 0.141 | 0.188 | 0.245 |
| NDVI | yaşayış | 0.213 | 0.125 | 0.167 | 0.210 | 0.256 | 0.305 |
| LST, °C | hamısı | 45.5 | 40.1 | 42.6 | 46.0 | 49.6 | 51.6 |
| LST, °C | yaşayış | 42.8 | 40.5 | 41.6 | 42.7 | 44.0 | 45.6 |
| NDVI balı | yaşayış | 46.6 | 21.4 | 33.4 | 45.7 | 58.9 | 72.9 |
| Yaşıllıq balı (park + NDVI) | yaşayış | 30.3 | 12.1 | 18.1 | 26.5 | 39.0 | 54.3 |
| İstilik balı | yaşayış | 50.2 | 8.7 | 32.3 | 52.1 | 69.2 | 85.5 |

NDVI-si olmayan hexagon: 0, LST-si olmayan: 12868. Bir hexagona orta hesabla 1113 NDVI pikseli və 74 LST pikseli düşür.

**LST boşluğu.** 12,868 hexagonda (onlardan 950-i yaşayış hexagonudur) LST yoxdur. Bunlar kəsiyin qərb hissəsindədir (uzunluq 49.02–49.78): Masazır, Xırdalan və Binəqədinin qərbi. Səbəb mənbədədir: həm 166, həm 167 path-ında `ST_B10` və emissivlik (`ST_EMIS`) bandları bu ərazidə nodata-dır, eyni səhnənin optik bandları isə tamdır. Landsat ST məhsulu emissivliyi ASTER GED-dən götürür, ona görə ən ehtimal olunan səbəb ASTER GED-də bu ərazinin boş olmasıdır. Bu hexagonlarda `heat_score` `null` saxlanılır. Yekun balda istilik komponenti bu hexagonlar üçün çəkilərdən çıxarılmalıdır.

## 3. Rayonlar üzrə NDVI və LST

Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.

| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) | Yaşıllıq balı median | İstilik balı median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 609 | 0.187 | 0.196 | 41.9 | 42.8 | 44.7 | 22 | 48 |
| Nizami rayonu | 178 | 126 | 0.194 | 0.216 | 42.6 | 42.3 | 44.5 | 47 | 63 |
| Nərimanov rayonu | 192 | 127 | 0.186 | 0.210 | 41.8 | 41.4 | 44.1 | 43 | 72 |
| Nəsimi rayonu | 96 | 91 | 0.204 | 0.208 | 41.3 | 41.2 | 43.4 | 52 | 73 |
| Pirallahı rayonu | 873 | 156 | 0.099 | 0.206 | 41.5 | 44.7 | 47.2 | 32 | 22 |
| Qaradağ rayonu | 9,468 | 683 | 0.103 | 0.147 | 45.7 | 44.9 | 48.1 | 14 | 9 |
| Sabunçu rayonu | 2,053 | 1,606 | 0.231 | 0.247 | 41.8 | 42.2 | 44.2 | 31 | 59 |
| Suraxanı rayonu | 1,193 | 686 | 0.207 | 0.206 | 42.9 | 42.6 | 44.3 | 24 | 54 |
| Səbail rayonu | 327 | 235 | 0.125 | 0.169 | 41.4 | 42.9 | 45.7 | 33 | 39 |
| Xətai rayonu | 318 | 229 | 0.167 | 0.207 | 41.2 | 42.0 | 43.8 | 42 | 62 |
| Xəzər rayonu | 2,972 | 1,620 | 0.217 | 0.226 | 44.0 | 43.4 | 46.4 | 28 | 44 |
| Yasamal rayonu | 141 | 119 | 0.202 | 0.197 | 41.8 | 42.1 | 44.0 | 42 | 62 |
| *Abşeron rayonu (bütün)* | 17,246 | 1,234 | 0.140 | 0.199 | 48.6 | 42.6 | 45.6 | 21 | 54 |
| *Bakı (bütün)* | 18,917 | 6,705 | 0.153 | 0.215 | 43.5 | 42.8 | 45.6 | 28 | 52 |

## 4. Məhdudiyyətlər

- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.
- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.
- Landsat-ın `ST_B10` məhsulu 100 m-lik termal bantdan 30 m-ə yenidən nümunələnib, ona görə kiçik detallar hamarlanır.

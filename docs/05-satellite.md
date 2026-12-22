# 05 — Peyk qatları: NDVI və LST

- Hesablama tarixi (UTC): 2026-12-22T17:52:56+00:00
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
| NDVI | yaşayış | 0.217 | 0.135 | 0.173 | 0.213 | 0.258 | 0.306 |
| LST, °C | hamısı | 45.5 | 40.1 | 42.6 | 46.0 | 49.6 | 51.6 |
| LST, °C | yaşayış | 42.8 | 40.7 | 41.6 | 42.7 | 43.9 | 45.5 |
| NDVI balı | yaşayış | 47.7 | 24.3 | 35.1 | 46.6 | 59.4 | 73.1 |
| Yaşıllıq balı (park + NDVI) | yaşayış | 31.1 | 13.7 | 19.0 | 27.3 | 39.6 | 54.6 |
| İstilik balı | yaşayış | 50.6 | 10.1 | 34.2 | 52.5 | 68.9 | 83.3 |

NDVI-si olmayan hexagon: 0, LST-si olmayan: 12868. Bir hexagona orta hesabla 1113 NDVI pikseli və 74 LST pikseli düşür.

**LST boşluğu.** 12,868 hexagonda (onlardan 795-i yaşayış hexagonudur) LST yoxdur. Bunlar kəsiyin qərb hissəsindədir (uzunluq 49.02–49.78): Masazır, Xırdalan və Binəqədinin qərbi. Səbəb mənbədədir: həm 166, həm 167 path-ında `ST_B10` və emissivlik (`ST_EMIS`) bandları bu ərazidə nodata-dır, eyni səhnənin optik bandları isə tamdır. Landsat ST məhsulu emissivliyi ASTER GED-dən götürür, ona görə ən ehtimal olunan səbəb ASTER GED-də bu ərazinin boş olmasıdır. Bu hexagonlarda `heat_score` `null` saxlanılır. Yekun balda istilik komponenti bu hexagonlar üçün çəkilərdən çıxarılmalıdır.

## 3. Rayonlar üzrə NDVI və LST

Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.

| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) | Yaşıllıq balı median | İstilik balı median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 562 | 0.187 | 0.196 | 41.9 | 42.9 | 44.8 | 22 | 48 |
| Nizami rayonu | 178 | 110 | 0.194 | 0.219 | 42.6 | 42.2 | 44.5 | 48 | 66 |
| Nərimanov rayonu | 192 | 106 | 0.186 | 0.209 | 41.8 | 41.7 | 44.1 | 45 | 72 |
| Nəsimi rayonu | 96 | 88 | 0.204 | 0.211 | 41.3 | 41.4 | 43.4 | 52 | 72 |
| Pirallahı rayonu | 873 | 128 | 0.099 | 0.218 | 41.5 | 44.9 | 47.1 | 33 | 21 |
| Qaradağ rayonu | 9,468 | 535 | 0.103 | 0.154 | 45.7 | 45.1 | 47.8 | 16 | 9 |
| Sabunçu rayonu | 2,053 | 1,535 | 0.231 | 0.250 | 41.8 | 42.2 | 44.1 | 31 | 60 |
| Suraxanı rayonu | 1,193 | 620 | 0.207 | 0.208 | 42.9 | 42.5 | 44.1 | 25 | 55 |
| Səbail rayonu | 327 | 195 | 0.125 | 0.186 | 41.4 | 43.3 | 45.8 | 34 | 37 |
| Xətai rayonu | 318 | 219 | 0.167 | 0.211 | 41.2 | 42.1 | 43.8 | 43 | 61 |
| Xəzər rayonu | 2,972 | 1,458 | 0.217 | 0.227 | 44.0 | 43.4 | 46.4 | 28 | 45 |
| Yasamal rayonu | 141 | 117 | 0.202 | 0.194 | 41.8 | 42.1 | 44.0 | 42 | 62 |
| *Abşeron rayonu (bütün)* | 17,246 | 1,105 | 0.140 | 0.201 | 48.6 | 42.5 | 45.3 | 21 | 55 |
| *Bakı (bütün)* | 18,917 | 6,076 | 0.153 | 0.220 | 43.5 | 42.8 | 45.5 | 29 | 52 |

## 4. Məhdudiyyətlər

- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.
- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.
- Landsat-ın `ST_B10` məhsulu 100 m-lik termal bantdan 30 m-ə yenidən nümunələnib, ona görə kiçik detallar hamarlanır.

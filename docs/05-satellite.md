# 05 — Peyk qatları: NDVI və LST

- Hesablama tarixi (UTC): 2026-12-22T17:02:57+00:00
- Mənbə: Microsoft Planetary Computer STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`), `pystac-client` + `planetary-computer` (anonim SAS token), yükləmə `odc-stac`
- Dövr: son 2 yay, 2025-06-01 – 2025-08-31, 2026-06-01 – 2026-08-31; səhnə buludluluğu Sentinel-2 üçün <20%, Landsat üçün <10%, hər kafel üçün ən təmiz 24 (Sentinel-2) və ən çox 40 (Landsat) tarix
- Emal: 10×10 km kafellər (EPSG:32639), hər kafel ayrıca yüklənir, median hesablanır və diskə yazılır (`data/interim/satellite/{ndvi,lst}/*.tif`), sonra hexagon cəmləri kafellər üzrə birləşdirilir. Dask: 4 thread, chunk 1024
- Hexagon nəticəsi `data/interim/satellite/hex.parquet`-da cache olunur. Sərhəd, grid, yay mövsümləri və peyk konfiqurasiyası dəyişməyibsə, yenidən hesablanmır
- Çıxış: `data/processed/05_satellite.parquet`

## 1. Metod

**NDVI (Sentinel-2 L2A, 10 m).** 169 namizəd səhnədən 129-i istifadə olunub (2025-06-01 – 2026-08-27), MGRS kafelləri 39TUE, 39TUF, 39TVE, 39TVF. Yalnız B04, B08 və SCL bantları oxunur. Eyni günün səhnələri `groupby=solar_day` ilə birləşdirilib, hər emal kafelində 24–24 tarix var. Processing baseline 05.11, 05.12 olduğu üçün DN-dən 1000 ofseti çıxılıb. `DN=0` nodata sayılıb. SCL ilə piksel maskası: 0, 1, 3, 8, 9, 10 sinifləri (nodata, saturasiya, bulud kölgəsi, bulud, sirr) atılır. Sonra `NDVI = (B08 − B04) / (B08 + B04)` hesablanıb (məxrəc 0 olanda NaN) və hər piksel üçün tarixlər üzrə median götürülüb.

**LST (Landsat Collection 2 Level-2 `ST_B10`, 30 m).** 21 namizəddən 21 səhnə (2025-06-02 – 2026-08-17), landsat-8, landsat-9, WRS 166/032, 167/032, hər emal kafelində 13–21 tarix. Piksel səviyyəsində bulud maskası tətbiq olunmur: istilik balının sabit hədləri bu metodla kalibrasiya olunub, maska LST medianını təxminən +0.1 °C dəyişir. Planetary Computer-də bu bant `lwir11` adlanır. Çevirmə: `K = DN × 0.00341802 + 149`, `°C = K − 273.15`, `DN=0` nodata. Tarixlər üzrə median götürülüb. Bu, havanın deyil, **səth** temperaturudur, günortaya yaxın çəkiliş vaxtında (təxminən 11:00 yerli vaxt) ölçülür.

**Hexagonlara aqreqasiya.** Hexagon poliqonları raster şəbəkəsinə rasterizasiya olunub: mərkəzi hexagonun içində olan piksellər o hexagona aid sayılır. Hər hexagon üçün etibarlı piksellərin ortalaması götürülüb (`ndvi_px`, `lst_px`: piksel sayı).

**Ballar** (yalnız yaşayış hexagonları, qalanlarında `null`):

- NDVI balı: NDVI ≤0.05 → 0, ≥0.4 → 100, aralıqda xətti.
- Yaşıllıq balı (`green_score`): park balı × 0.6 + NDVI balı × 0.4. Park balı 4-cü mərhələdən (`04_scores.green_score`) gəlir və burada `park_score` adlanır. Yekun bal üçün `05_satellite.green_score` istifadə olunmalıdır.
- İstilik balı (`heat_score`): LST ≤39.6°C → 100, ≥46.13°C → 0, aralıqda xətti. Hədlərin mənbəyi: yaşayış hexagonlarında LST p5 (100) və p95 (0), 2025–2026 yayları, n=6763, 2026-12-19 tarixində sabitlənib. Hədlər sabitdir və yenidən hesablamada dəyişmir.
- Hədlər `pipeline/config.yaml`-da `satellite.scores` bölməsindədir.

## 2. Paylanma

| Göstərici | Hexagonlar | Orta | p10 | p25 | Median | p75 | p90 |
|---|---|---:|---:|---:|---:|---:|---:|
| NDVI | hamısı | 0.169 | 0.070 | 0.107 | 0.168 | 0.226 | 0.288 |
| NDVI | yaşayış | 0.219 | 0.137 | 0.175 | 0.215 | 0.260 | 0.308 |
| LST, °C | hamısı | 42.2 | 36.5 | 41.3 | 42.9 | 44.6 | 46.4 |
| LST, °C | yaşayış | 42.6 | 40.6 | 41.6 | 42.6 | 43.7 | 45.1 |
| NDVI balı | yaşayış | 48.3 | 24.9 | 35.7 | 47.1 | 60.0 | 73.7 |
| Yaşıllıq balı (park + NDVI) | yaşayış | 31.7 | 14.2 | 19.6 | 28.0 | 40.2 | 55.4 |
| İstilik balı | yaşayış | 52.3 | 15.9 | 36.6 | 53.8 | 69.7 | 83.9 |

NDVI-si olmayan hexagon: 0, LST-si olmayan: 6141. Bir hexagona orta hesabla 1117 NDVI pikseli və 76 LST pikseli düşür.

**LST boşluğu.** 6,141 hexagonda (onlardan 759-i yaşayış hexagonudur) LST yoxdur. Bunlar kəsiyin qərb hissəsindədir (uzunluq 49.47–49.78): Masazır, Xırdalan və Binəqədinin qərbi. Səbəb mənbədədir: həm 166, həm 167 path-ında `ST_B10` və emissivlik (`ST_EMIS`) bandları bu ərazidə nodata-dır, eyni səhnənin optik bandları isə tamdır. Landsat ST məhsulu emissivliyi ASTER GED-dən götürür, ona görə ən ehtimal olunan səbəb ASTER GED-də bu ərazinin boş olmasıdır. Bu hexagonlarda `heat_score` `null` saxlanılır. Yekun balda istilik komponenti bu hexagonlar üçün çəkilərdən çıxarılmalıdır.

## 3. Rayonlar üzrə NDVI və LST

Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.

| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) | Yaşıllıq balı median | İstilik balı median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 562 | 0.187 | 0.196 | 41.9 | 42.9 | 44.8 | 22 | 48 |
| Nizami rayonu | 178 | 110 | 0.194 | 0.219 | 42.6 | 42.2 | 44.5 | 48 | 66 |
| Nərimanov rayonu | 192 | 106 | 0.186 | 0.209 | 41.8 | 41.7 | 44.1 | 45 | 72 |
| Nəsimi rayonu | 96 | 88 | 0.204 | 0.211 | 41.3 | 41.4 | 43.4 | 52 | 72 |
| Yasamal rayonu | 141 | 117 | 0.202 | 0.194 | 41.8 | 42.1 | 44.0 | 42 | 62 |
| *Abşeron rayonu (bütün)* | 4,018 | 1,095 | 0.152 | 0.201 | 40.5 | 42.4 | 45.0 | 21 | 55 |
| *Bakı (bütün)* | 14,103 | 5,798 | 0.174 | 0.222 | 42.5 | 42.7 | 45.1 | 30 | 54 |

## 4. Məhdudiyyətlər

- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.
- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.
- Landsat-ın `ST_B10` məhsulu 100 m-lik termal bantdan 30 m-ə yenidən nümunələnib, ona görə kiçik detallar hamarlanır.

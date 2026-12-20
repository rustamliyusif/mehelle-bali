# 05 — Peyk qatları: NDVI və LST

- Hesablama tarixi (UTC): 2026-12-19T14:48:24+00:00
- Mənbə: Microsoft Planetary Computer STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`), `pystac-client` + `planetary-computer` (anonim SAS token), yükləmə `odc-stac`
- Dövr: son 2 yay, 2025-06-01 – 2025-08-31, 2026-06-01 – 2026-08-31; səhnə buludluluğu ≤10%
- Ara rasterlər: `data/interim/ndvi_median.tif`, `data/interim/lst_median.tif` (EPSG:32639)
- Çıxış: `data/processed/05_satellite.parquet`

## 1. Metod

**NDVI (Sentinel-2 L2A, 10 m).** 139 səhnə (2025-06-01 – 2026-08-27), MGRS kafelləri 39TUE, 39TUF, 39TVE, 39TVF. Eyni günün kafelləri `groupby=solar_day` ilə birləşdirilib, nəticədə 50 tarix alınıb. Processing baseline 05.11, 05.12 olduğu üçün DN-dən 1000 ofseti çıxılıb. `DN=0` nodata sayılıb. Sonra `NDVI = (B08 − B04) / (B08 + B04)` hesablanıb və hər piksel üçün tarixlər üzrə median götürülüb. Piksel səviyyəsində bulud maskası (SCL) tətbiq olunmayıb: səhnə səviyyəsində ≤10% süzgəci və median kifayət hesab olunub.

**LST (Landsat Collection 2 Level-2 `ST_B10`, 30 m).** 21 səhnə (2025-06-02 – 2026-08-17), landsat-8, landsat-9, WRS 166/032, 167/032, 21 tarix. Planetary Computer-də bu bant `lwir11` adlanır. Çevirmə: `K = DN × 0.00341802 + 149`, `°C = K − 273.15`, `DN=0` nodata. Tarixlər üzrə median götürülüb. Bu, havanın deyil, **səth** temperaturudur, günortaya yaxın çəkiliş vaxtında (təxminən 11:00 yerli vaxt) ölçülür.

**Hexagonlara aqreqasiya.** Hexagon poliqonları raster şəbəkəsinə rasterizasiya olunub: mərkəzi hexagonun içində olan piksellər o hexagona aid sayılır. Hər hexagon üçün etibarlı piksellərin ortalaması götürülüb (`ndvi_px`, `lst_px`: piksel sayı).

**Ballar** (yalnız yaşayış hexagonları, qalanlarında `null`):

- NDVI balı: NDVI ≤0.05 → 0, ≥0.4 → 100, aralıqda xətti.
- Yaşıllıq balı (`green_score`): park balı × 0.6 + NDVI balı × 0.4. Park balı 4-cü mərhələdən (`04_scores.green_score`) gəlir və burada `park_score` adlanır. Yekun bal üçün `05_satellite.green_score` istifadə olunmalıdır.
- İstilik balı (`heat_score`): LST ≤39.6°C → 100, ≥46.13°C → 0, aralıqda xətti. Hədlərin mənbəyi: yaşayış hexagonlarında LST p5 (100) və p95 (0), 2025–2026 yayları, n=6763, 2026-12-19 tarixində sabitlənib. Hədlər sabitdir və yenidən hesablamada dəyişmir.
- Hədlər `pipeline/config.yaml`-da `satellite.scores` bölməsindədir.

## 2. Paylanma

| Göstərici | Hexagonlar | Orta | p10 | p25 | Median | p75 | p90 |
|---|---|---:|---:|---:|---:|---:|---:|
| NDVI | hamısı | 0.168 | 0.069 | 0.107 | 0.167 | 0.224 | 0.284 |
| NDVI | yaşayış | 0.212 | 0.126 | 0.169 | 0.209 | 0.253 | 0.301 |
| LST, °C | hamısı | 42.2 | 36.5 | 41.3 | 42.9 | 44.6 | 46.4 |
| LST, °C | yaşayış | 42.7 | 40.6 | 41.6 | 42.7 | 43.8 | 45.2 |
| NDVI balı | yaşayış | 46.4 | 21.7 | 34.0 | 45.4 | 58.0 | 71.7 |
| Yaşıllıq balı (park + NDVI) | yaşayış | 38.5 | 12.1 | 17.6 | 30.4 | 60.5 | 77.1 |
| İstilik balı | yaşayış | 51.6 | 13.8 | 35.1 | 52.7 | 69.5 | 84.8 |

NDVI-si olmayan hexagon: 0, LST-si olmayan: 6141. Bir hexagona orta hesabla 1117 NDVI pikseli və 76 LST pikseli düşür.

**LST boşluğu.** 6,141 hexagonda (onlardan 875-i yaşayış hexagonudur) LST yoxdur. Bunlar kəsiyin qərb hissəsindədir (uzunluq 49.47–49.78): Masazır, Xırdalan və Binəqədinin qərbi. Səbəb mənbədədir: həm 166, həm 167 path-ında `ST_B10` və emissivlik (`ST_EMIS`) bandları bu ərazidə nodata-dır, eyni səhnənin optik bandları isə tamdır. Landsat ST məhsulu emissivliyi ASTER GED-dən götürür, ona görə ən ehtimal olunan səbəb ASTER GED-də bu ərazinin boş olmasıdır. Bu hexagonlarda `heat_score` `null` saxlanılır. Yekun balda istilik komponenti bu hexagonlar üçün çəkilərdən çıxarılmalıdır.

## 3. Rayonlar üzrə NDVI və LST

Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.

| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) | Yaşıllıq balı median | İstilik balı median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 614 | 0.188 | 0.194 | 41.9 | 43.0 | 44.9 | 21 | 46 |
| Nizami rayonu | 178 | 144 | 0.191 | 0.202 | 42.6 | 42.4 | 44.5 | 68 | 61 |
| Nərimanov rayonu | 192 | 140 | 0.184 | 0.188 | 41.8 | 42.2 | 44.6 | 65 | 63 |
| Nəsimi rayonu | 96 | 92 | 0.203 | 0.208 | 41.3 | 41.6 | 44.0 | 74 | 71 |
| Yasamal rayonu | 141 | 128 | 0.202 | 0.198 | 41.8 | 41.9 | 44.0 | 68 | 63 |
| *Abşeron rayonu (bütün)* | 4,018 | 1,203 | 0.153 | 0.200 | 40.5 | 42.3 | 45.2 | 20 | 55 |
| *Bakı (bütün)* | 14,103 | 6,435 | 0.172 | 0.215 | 42.5 | 42.7 | 45.2 | 34 | 52 |

## 4. Məhdudiyyətlər

- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.
- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.
- Landsat-ın `ST_B10` məhsulu 100 m-lik termal bantdan 30 m-ə yenidən nümunələnib, ona görə kiçik detallar hamarlanır.

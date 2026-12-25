# 05 — Peyk qatları: NDVI və LST

- Hesablama tarixi (UTC): 2026-12-25T09:30:00+00:00
- Mənbə: Microsoft Planetary Computer STAC API (`https://planetarycomputer.microsoft.com/api/stac/v1`), `pystac-client` + `planetary-computer` (anonim SAS token), yükləmə `odc-stac`
- Dövr: son 2 yay, 2025-06-01 – 2025-08-31, 2026-06-01 – 2026-08-31; səhnə buludluluğu Sentinel-2 üçün <20%, Landsat üçün <10%, hər kafel üçün ən təmiz 24 (Sentinel-2) və ən çox 40 (Landsat) tarix
- Emal: 10×10 km kafellər (EPSG:32639), hər kafel ayrıca yüklənir, median hesablanır və diskə yazılır (`data/interim/satellite/{ndvi,lst}/*.tif`), sonra hexagon cəmləri kafellər üzrə birləşdirilir. Dask: 4 thread, chunk 1024
- Hexagon nəticəsi (res 10) `data/interim/satellite/hex.parquet`-da cache olunur, H3 resolution cache açarına daxildir. Sərhəd, grid, yay mövsümləri və peyk konfiqurasiyası dəyişməyibsə, yenidən hesablanmır
- Çıxış: `data/processed/05_satellite.parquet`

## 1. Metod

**NDVI (Sentinel-2 L2A, 10 m).** 259 namizəd səhnədən 158-i istifadə olunub (2025-06-01 – 2026-08-27), MGRS kafelləri 39SUD, 39TUE, 39TUF, 39TVE, 39TVF. Yalnız B04, B08 və SCL bantları oxunur. Eyni günün səhnələri `groupby=solar_day` ilə birləşdirilib, hər emal kafelində 24–24 tarix var. Processing baseline 05.11, 05.12 olduğu üçün DN-dən 1000 ofseti çıxılıb. `DN=0` nodata sayılıb. SCL ilə piksel maskası: 0, 1, 3, 8, 9, 10 sinifləri (nodata, saturasiya, bulud kölgəsi, bulud, sirr) atılır. Sonra `NDVI = (B08 − B04) / (B08 + B04)` hesablanıb (məxrəc 0 olanda NaN) və hər piksel üçün tarixlər üzrə median götürülüb.

**LST (Landsat Collection 2 Level-2 `ST_B10`, 30 m).** 67 namizəddən 33 səhnə (2025-06-02 – 2026-08-25), landsat-8, landsat-9, WRS 166/032, 166/033, 167/032, hər emal kafelində 8–24 tarix. Piksel səviyyəsində bulud maskası tətbiq olunmur: istilik balının sabit hədləri bu metodla kalibrasiya olunub, maska LST medianını təxminən +0.1 °C dəyişir. Planetary Computer-də bu bant `lwir11` adlanır. Çevirmə: `K = DN × 0.00341802 + 149`, `°C = K − 273.15`, `DN=0` nodata. Tarixlər üzrə median götürülüb. Bu, havanın deyil, **səth** temperaturudur, günortaya yaxın çəkiliş vaxtında (təxminən 11:00 yerli vaxt) ölçülür.

**Hexagonlara aqreqasiya.** Hexagon poliqonları raster şəbəkəsinə rasterizasiya olunub: mərkəzi hexagonun içində olan piksellər o hexagona aid sayılır. Hər hexagon üçün etibarlı piksellərin ortalaması götürülüb (`ndvi_px`, `lst_px`: piksel sayı).

**Ballar** burada hesablanmır. `05_satellite.parquet` hexagonun öz NDVI və LST ortalamasını saxlayır, qonşuluq ortalaması və ballar cache-dən sonra, 06-da qurulur (06-final, "Peyk balları").

## 2. Paylanma

| Göstərici | Hexagonlar | Orta | p10 | p25 | Median | p75 | p90 |
|---|---|---:|---:|---:|---:|---:|---:|
| NDVI | hamısı | 0.148 | 0.063 | 0.095 | 0.141 | 0.191 | 0.255 |
| NDVI | yaşayış | 0.219 | 0.118 | 0.165 | 0.213 | 0.269 | 0.326 |
| LST, °C | hamısı | 45.8 | 41.4 | 43.5 | 46.1 | 48.6 | 51.0 |
| LST, °C | yaşayış | 43.0 | 40.8 | 41.8 | 42.9 | 44.1 | 45.5 |

NDVI-si olmayan hexagon: 0, LST-si olmayan: 28474. Bir hexagona orta hesabla 159 NDVI pikseli və 10 LST pikseli düşür.

**LST boşluğunun doldurulması.** Şəhərin qərbində ASTER GED emissivliyi boşdur, USGS orada `ST_B10` hesablamır. 78,687 hexagonda (yaşayış: 9,259) temperatur eyni Landsat səhnələrinin termal radiansından (`ST_TRAD`, `ST_ATRAN`, `ST_URAD`, `ST_DRAD`) hesablanıb (27 tarixin medianı). Emissivlik NDVI və qırmızı bantdan təxmin edilir: reqressiya rəsmi emissivliyin olduğu piksellərdə qurulur. Yoxlama: rəsmi LST-si olan 41,144 yaşayış hexagonunda (qurulmada iştirak etməyən zolaqlarla) orta fərq 0.35 °C, 95%-də 0.94 °C-dən azdır; 0.124 °C sistematik fərq çıxılıb. Boşluğa bitişik bir halqada (3,871 hexagon, yaşayış 937) rəsmi dəyər də etibarsızdır (docs/23-heat-check.md), ona görə o zolaq da eyni üsulla hesablanır. Sərhəddə qonşu yaşayış hexagonlarının fərqi 0.72 °C (işarəli +0.13 °C), rəsmi datanın içində 0.74 °C-dir. Belə hexagonlar `lst_filled=true` ilə işarələnir və saytda istilik "təxmini" yazılır.

**Sumqayıt.** Eyni üsul ayrıca hesablanıb: 4,497 hexagon (yaşayış 2,221), ondan boşluğun kənar halqası 600 (yaşayış 366). Rəsmi LST-si olan 1,299 yaşayış hexagonunda orta fərq 0.52 °C, 95%-də 1.25 °C-dən azdır. Sənaye zonası üzrə yoxlama: docs/26-sumqayit.md.

## 3. Rayonlar üzrə NDVI və LST

Rayonlar 02-h3-grid-də olduğu kimidir: OSM-də poliqonu tam olan 5 rayon, üstəgəl geoBoundaries-ə görə Bakı və Abşeron.

| Ərazi | Hexagon | Yaşayış hexagonu | NDVI orta (hamısı) | NDVI orta (yaşayış) | LST orta °C (hamısı) | LST orta °C (yaşayış) | LST p90 °C (yaşayış) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 6,352 | 4,009 | 0.187 | 0.196 | 42.5 | 43.0 | 44.8 |
| Nizami rayonu | 1,245 | 998 | 0.194 | 0.209 | 42.5 | 42.4 | 44.6 |
| Nərimanov rayonu | 1,347 | 1,076 | 0.186 | 0.188 | 41.8 | 42.2 | 44.8 |
| Nəsimi rayonu | 644 | 610 | 0.205 | 0.209 | 41.3 | 41.4 | 43.8 |
| Pirallahı rayonu | 6,160 | 786 | 0.100 | 0.223 | 41.5 | 44.6 | 47.1 |
| Qaradağ rayonu | 66,275 | 3,101 | 0.104 | 0.161 | 46.2 | 45.2 | 47.4 |
| Sabunçu rayonu | 14,355 | 10,207 | 0.232 | 0.253 | 41.8 | 42.2 | 44.2 |
| Suraxanı rayonu | 8,347 | 3,957 | 0.207 | 0.207 | 42.9 | 42.5 | 44.1 |
| Səbail rayonu | 2,278 | 1,442 | 0.126 | 0.181 | 41.5 | 43.2 | 45.8 |
| Xətai rayonu | 2,262 | 1,628 | 0.164 | 0.204 | 41.2 | 42.2 | 44.0 |
| Xəzər rayonu | 20,817 | 9,825 | 0.218 | 0.231 | 44.0 | 43.3 | 46.1 |
| Yasamal rayonu | 1,007 | 871 | 0.203 | 0.203 | 41.8 | 42.1 | 44.4 |
| *Abşeron rayonu (bütün)* | 119,695 | 6,862 | 0.139 | 0.205 | 48.0 | 43.5 | 46.0 |
| *Bakı (bütün)* | 132,542 | 41,361 | 0.154 | 0.221 | 44.3 | 42.9 | 45.4 |
| *Sumqayıt (bütün)* | 7,135 | 3,304 | 0.191 | 0.223 | 43.8 | 43.1 | 44.8 |

## 4. Məhdudiyyətlər

- Sahil hexagonlarına dəniz pikselləri də düşür: suyun NDVI-si mənfi, LST-si aşağıdır. Ona görə sahil hexagonlarında yaşıllıq aşağı, istilik balı isə yüksək çıxa bilər.
- LST səth temperaturudur: asfalt, dam və çılpaq torpaq havadan xeyli isti olur. Mütləq rəqəmlər hava temperaturu ilə müqayisə edilməməlidir.
- **Termal dəqiqlik.** Landsat-ın termal bandı 100 m-lik ölçmədir, `ST_B10` məhsulu onu 30 m-ə yenidən nümunələyir. Res 10 hexagonuna orta hesabla 10 belə piksel düşür, amma bunlar cəmi 1–2 müstəqil termal ölçmədir. Ona görə tək hexagonun LST-si bir isti damı tuta bilər. İstilik balı 06-da hexagon və qonşularının ortalamasından hesablanır.

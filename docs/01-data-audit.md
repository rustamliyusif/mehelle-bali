# 01 — OSM data auditi (Bakı + Abşeron)

- OSM mənbəyi: .pbf extract, Geofabrik azerbaijan-latest (`https://download.geofabrik.de/asia/azerbaijan-latest.osm.pbf`), OSMnx 2.2.0
- OSM data tarixi (fayl Last-Modified): Tue, 22 Dec 2026 00:11:50 GMT
- Çəkilmə tarixi (UTC): 2026-12-22T19:30:53+00:00
- Sərhəd mənbəyi: geoBoundaries gbOpen AZE ADM2 (AZE-ADM2-54616110, il 2020, build Dec 12, 2023), vahidlər: Absheron District, Baku City; ilkin mənbə: Wikipedia; lisenziya: Creative Commons Attribution-ShareAlike 3.0 Unported; commit `8ce2700661`, `https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/8ce2700661a28ee944350e2b329bbabb58d2ff83/releaseData/gbOpen/AZE/ADM2/geoBoundaries-AZE-ADM2.geojson`
- Ərazi: Abşeron rayonu, Bakı — 4,027 km²
- Lisenziya: OSM datası ODbL, © OpenStreetMap contributors; sərhəd geoBoundaries, CC BY-SA 3.0
- Xam fayllar: `data/raw/*.parquet`, `data/raw/boundary.gpkg`, `data/raw/geoboundaries/` (gitə düşmür)

## 1. Kateqoriyalar üzrə say

| Kateqoriya | OSM tag-ları | Say | Nöqtə | Poliqon | Xətt | 1 km²-ə düşən |
|---|---|---:|---:|---:|---:|---:|
| Metro stansiyası | `railway=station`; `station=subway` | 34 | 34 | 0 | 0 | 0.01 |
| Metro girişi | `railway=subway_entrance` | 110 | 110 | 0 | 0 | 0.03 |
| Avtobus dayanacağı | `highway=bus_stop` | 1,886 | 1,886 | 0 | 0 | 0.47 |
| Məktəb | `amenity=school` | 658 | 294 | 364 | 0 | 0.16 |
| Bağça | `amenity=kindergarten` | 423 | 209 | 214 | 0 | 0.11 |
| Market | `shop=supermarket|convenience|greengrocer|grocery` | 4,032 | 3,967 | 65 | 0 | 1.00 |
| Aptek | `amenity=pharmacy` | 583 | 577 | 6 | 0 | 0.14 |
| Poliklinika / xəstəxana | `amenity=clinic|hospital|doctors`; `healthcare=clinic|hospital|centre` | 822 | 652 | 170 | 0 | 0.20 |
| Park / bağ | `leisure=park|garden` | 1,544 | 8 | 1,536 | 0 | 0.38 |
| Yaşıl sahə | `landuse=grass|forest|recreation_ground|meadow`; `natural=wood|scrub` | 6,210 | 1 | 6,209 | 0 | 1.54 |
| Bina | `building=*` | 39,744 | 0 | 39,744 | 0 | 9.87 |
| Yol seqmenti | `highway=motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|pedestrian|footway|path|steps|cycleway|track` | 97,410 | 0 | 0 | 97,410 | 24.19 |
| Dəmiryolu / relsli xətt | `railway=rail|light_rail|subway|tram` | 1,132 | 0 | 0 | 1,132 | 0.28 |
| Yaşayış sahəsi (landuse) | `landuse=residential` | 824 | 284 | 538 | 2 | 0.20 |
| Qeyri-yaşayış landuse | `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` | 2,097 | 130 | 1,967 | 0 | 0.52 |

### Yol şəbəkəsi `highway` tipinə görə

| highway | Seqment | Uzunluq, km |
|---|---:|---:|
| living_street | 41,466 | 7,304 |
| service | 27,441 | 4,024 |
| track | 2,244 | 1,406 |
| residential | 3,811 | 1,167 |
| tertiary | 3,153 | 715 |
| footway | 9,170 | 701 |
| secondary | 3,022 | 496 |
| primary | 2,291 | 458 |
| unclassified | 1,280 | 429 |
| trunk | 637 | 352 |
| motorway | 232 | 266 |
| path | 419 | 72 |
| cycleway | 219 | 54 |
| motorway_link | 154 | 44 |
| trunk_link | 217 | 38 |
| primary_link | 319 | 33 |
| secondary_link | 353 | 30 |
| pedestrian | 119 | 23 |
| steps | 763 | 13 |
| tertiary_link | 100 | 7 |

## 2. Boş tag faizi

Hər hüceyrə: həmin kateqoriyada tag-ı boş olan obyektlərin faizi (yüksək = zəif data).

**Metro stansiyası** (34): `name` 0.0%, `name:az` 79.4%, `name:en` 38.2%, `operator` 88.2%, `wheelchair` 91.2%

**Metro girişi** (110): `name` 93.6%, `ref` 14.5%, `wheelchair` 80.0%

**Avtobus dayanacağı** (1,886): `name` 6.0%, `name:az` 99.4%, `route_ref` 99.4%, `shelter` 83.4%, `bench` 86.5%

**Məktəb** (658): `name` 15.7%, `name:az` 94.1%, `addr:street` 85.3%, `addr:housenumber` 91.2%, `isced:level` 100.0%, `operator` 98.8%

**Bağça** (423): `name` 14.9%, `name:az` 99.3%, `addr:street` 87.5%, `addr:housenumber` 94.6%, `operator` 98.6%, `opening_hours` 97.4%

**Market** (4,032): `name` 13.6%, `brand` 97.0%, `addr:street` 57.1%, `addr:housenumber` 96.7%, `opening_hours` 84.4%

**Aptek** (583): `name` 25.7%, `brand` 100.0%, `addr:street` 59.3%, `addr:housenumber` 92.8%, `opening_hours` 88.9%, `dispensing` 94.9%

**Poliklinika / xəstəxana** (822): `name` 25.8%, `name:az` 96.2%, `addr:street` 77.5%, `addr:housenumber` 87.2%, `opening_hours` 93.4%, `healthcare` 18.9%

**Park / bağ** (1,544): `name` 85.3%, `name:az` 98.6%, `access` 99.6%, `opening_hours` 99.4%

**Yaşıl sahə** (6,210): `name` 98.8%, `access` 100.0%

**Bina** (39,744): `building:levels` 33.8%, `height` 97.2%, `addr:street` 88.7%, `addr:housenumber` 88.6%, `name` 95.9%, `start_date` 100.0%

**Yol seqmenti** (97,410): `name` 83.8%, `maxspeed` 29.9%, `lanes` 96.9%, `surface` 92.6%, `lit` 99.3%, `oneway` 89.6%, `sidewalk` 99.8%

**Dəmiryolu / relsli xətt** (1,132): `name` 96.1%, `usage` 67.6%, `electrified` 58.9%, `maxspeed` 92.1%

**Yaşayış sahəsi (landuse)** (824): `name` 31.9%, `residential` 61.8%

**Qeyri-yaşayış landuse** (2,097): `name` 65.2%, `landuse` 0.0%

## 3. Ərazi üzrə örtük

| Ərazi | km² | Metro stansiyası | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Bina |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Abşeron rayonu | 1,915 | 0 | 97 | 66 | 47 | 602 | 90 | 37 | 130 | 3,636 |
| Bakı | 2,113 | 34 | 1,789 | 592 | 376 | 3,430 | 493 | 785 | 1,409 | 36,070 |

## 4. Nəticələr və boşluqlar

### Mənbə və ərazi
- **Sərhəd:** Bakı və Abşeron rayonunun xarici sərhədi geoBoundaries `gbOpen/AZE/ADM2` faylından götürülüb ("Baku City" 2,113 km², "Absheron District" 1,915 km²). ADM1 istifadə olunmadı, çünki geoBoundaries-də AZE ADM1 yalnız iki vahiddən ibarətdir: "Contiguous Azerbaijan" və Naxçıvan. Bu sərhəd Wikipedia xəritəsindən rəqəmsallaşdırılıb (orta hesabla 139 təpə nöqtəsi) və 2020-ci ilə aiddir, ona görə sahil xətti və rayon kənarları kobuddur. Lisenziyası CC BY-SA 3.0-dır: atribusiya və eyni lisenziya ilə paylaşma tələb olunur. Fayl commit-ə bağlanıb və sha256 ilə yoxlanılır.
- **OSM datası:** `overpass-api.de` və Geofabrik bu mühitdən əlçatan olmadı, çünki proksi tunelində bağlantı kəsilir. `overpass.kumi.systems` və `overpass.private.coffee` baza xətası və 429 qaytardı. Data BBBike-ın Baku kəsiyindən (12.12.2026) götürülüb və geoBoundaries sərhədi ilə kəsilib. Sumqayıt və sərhəddən kənar obyektlər çıxarılıb.
- **Əhatə boşluğu:** BBBike kəsiyi düzbucaqlıdır (49.47–50.40 E, 40.19–40.68 N) və sərhəd daxilindəki ərazinin yalnız **50.5%-ni** əhatə edir: Bakının 75.0%-ni, Abşeron rayonunun isə 23.5%-ni. Pirallahı, Qaradağın cənub-qərb hissəsi və Abşeron rayonunun qərb hissəsi kəsikdən kənarda qalır. Bu hissələrdə OSM obyekti olmadığı üçün "1 km²-ə düşən" sütunu və Abşeron sətri real sıxlığı göstərmir. **2-ci mərhələdən əvvəl** Overpass və ya Geofabrik bərpa olunanda `01_fetch_osm.py` yenidən işlədilməlidir, skript əvvəlcə onları yoxlayır.

### Kateqoriyalar
- **Metro:** datada 34 obyekt var, bunlardan 27-si işləyən stansiyadır. 5-i tikilməkdə olan stansiyadır (`construction=*`: Y14, Y15, Y16, Məhəmməd Hadi, 20 Sentyabr). Dərnəgül deposu da `construction=yes` ilə işarələnib. "28 May 2-ci çıxış" stansiya kimi səhv işarələnmiş girişdir. Memar Əcəmi iki platforma ilə iki dəfə keçir. Nəqliyyat balında `construction` olanlar çıxarılmalı, eyni adlı stansiyalar birləşdirilməlidir.
- **Metro girişləri:** 107, `ref` 84% doludur.
- **Avtobus dayanacağı:** 1,841, adların 94%-i var. `route_ref` 99.4% boşdur, yəni marşrut məlumatı OSM-dən çıxmır. MVP-də yalnız məsafə istifadə olunacaq.
- **Məktəb / bağça:** 646 / 416. 80 məktəb və 30 bağça həm nöqtə, həm poliqon kimi işarələnib, saymadan əvvəl dublikat silinməlidir. `isced:level` 100% boşdur, ibtidai və orta məktəbi ayırmaq mümkün deyil.
- **Market:** 3,977, əsasən `convenience`. `brand` 97% boşdur. Supermarket ilə kiçik dükanı ayırmaq üçün `shop` tipinə çəki vermək lazımdır.
- **Aptek / poliklinika:** 579 / 814. Səhiyyəyə `doctors` (fərdi həkim kabineti) də daxildir, bunun çəkisi aşağı olmalıdır.
- **Park / yaşıl sahə:** 1,507 park və bağ (85%-i adsız; çoxu həyət bağçası ola bilər) və 6,121 yaşıl sahə poliqonu. Sahəyə görə hədd qoymaq lazımdır və nəticə NDVI ilə yoxlanmalıdır (5-ci mərhələ).
- **Binalar:** 38,728, bu şəhər üçün aşağı örtükdür. `building:levels` 66% doludur, `height` 97% boşdur. Əhali üçün WorldPop və ya Kontur lazımdır.
- **Yollar:** 94,661 seqment. `living_street` uzunluğa görə birincidir (7,058 km), yəni həyət və qəsəbə küçələri kütləvi şəkildə belə işarələnib. Səs-küy proksisi `motorway/trunk/primary/secondary` üzərində qurulduğu üçün buna təsir etmir. `sidewalk` 99.8% boşdur.
- **Dəmiryolu:** 950 seqment, rels, metro və tramvay birlikdə. Səs-küy üçün `railway=rail` ayrıca süzülməlidir.

### Növbəti addım üçün tələblər
1. Tam OSM əhatəsi: Overpass və ya Geofabrik bərpa olunanda `01_fetch_osm.py` və `01_audit.py` yenidən işlədilməlidir.
2. Metro üçün `construction` süzgəci və eyni adlı stansiyaların birləşdirilməsi.
3. POI kateqoriyalarında nöqtə və poliqon dublikatlarının silinməsi.

# 01 — OSM data auditi (Abşeron rayonu + Bakı + Sumqayıt)

- OSM mənbəyi: .pbf extract, Geofabrik azerbaijan-latest (`https://download.geofabrik.de/asia/azerbaijan-latest.osm.pbf`), OSMnx 2.2.0
- OSM data tarixi (fayl Last-Modified): Wed, 23 Dec 2026 00:22:15 GMT
- Çəkilmə tarixi (UTC): 2026-12-25T09:23:30+00:00
- Sərhəd mənbəyi: geoBoundaries gbOpen AZE ADM2 (AZE-ADM2-54616110, il 2020, build Dec 12, 2023), vahidlər: Absheron District, Baku City, Sumqayit City; ilkin mənbə: Wikipedia; lisenziya: Creative Commons Attribution-ShareAlike 3.0 Unported; commit `8ce2700661`, `https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/8ce2700661a28ee944350e2b329bbabb58d2ff83/releaseData/gbOpen/AZE/ADM2/geoBoundaries-AZE-ADM2.geojson`
- Ərazi: Abşeron rayonu, Bakı, Sumqayıt — 4,126 km²
- Lisenziya: OSM datası ODbL, © OpenStreetMap contributors; sərhəd geoBoundaries, CC BY-SA 3.0
- Xam fayllar: `data/raw/*.parquet`, `data/raw/boundary.gpkg`, `data/raw/geoboundaries/` (gitə düşmür)

## 1. Kateqoriyalar üzrə say

| Kateqoriya | OSM tag-ları | Say | Nöqtə | Poliqon | Xətt | 1 km²-ə düşən |
|---|---|---:|---:|---:|---:|---:|
| Metro stansiyası | `railway=station`; `station=subway` | 34 | 34 | 0 | 0 | 0.01 |
| Metro girişi | `railway=subway_entrance` | 110 | 110 | 0 | 0 | 0.03 |
| Avtobus dayanacağı | `highway=bus_stop` | 2,102 | 2,102 | 0 | 0 | 0.51 |
| Məktəb | `amenity=school` | 723 | 343 | 380 | 0 | 0.18 |
| Bağça | `amenity=kindergarten` | 461 | 238 | 223 | 0 | 0.11 |
| Market | `shop=supermarket|convenience|greengrocer|grocery` | 4,295 | 4,227 | 68 | 0 | 1.04 |
| Aptek | `amenity=pharmacy` | 640 | 633 | 7 | 0 | 0.16 |
| Poliklinika / xəstəxana | `amenity=clinic|hospital|doctors`; `healthcare=clinic|hospital|centre` | 884 | 705 | 179 | 0 | 0.21 |
| Park / bağ | `leisure=park|garden` | 1,734 | 8 | 1,726 | 0 | 0.42 |
| Yaşıl sahə | `landuse=grass|forest|recreation_ground|meadow`; `natural=wood|scrub` | 8,052 | 1 | 8,051 | 0 | 1.95 |
| Bina | `building=*` | 48,018 | 0 | 48,018 | 0 | 11.64 |
| Yol seqmenti | `highway=motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|pedestrian|footway|path|steps|cycleway|track` | 104,842 | 0 | 0 | 104,842 | 25.41 |
| Dəmiryolu / relsli xətt | `railway=rail|light_rail|subway|tram` | 1,360 | 0 | 0 | 1,360 | 0.33 |
| Yaşayış sahəsi (landuse) | `landuse=residential` | 933 | 298 | 631 | 4 | 0.23 |
| Qeyri-yaşayış landuse | `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` | 2,385 | 165 | 2,220 | 0 | 0.58 |

### Yol şəbəkəsi `highway` tipinə görə

| highway | Seqment | Uzunluq, km |
|---|---:|---:|
| living_street | 43,840 | 7,714 |
| service | 30,175 | 4,472 |
| track | 2,399 | 1,458 |
| residential | 4,138 | 1,259 |
| tertiary | 3,422 | 761 |
| footway | 9,725 | 754 |
| secondary | 3,324 | 529 |
| primary | 2,523 | 500 |
| unclassified | 1,411 | 467 |
| trunk | 840 | 406 |
| motorway | 247 | 307 |
| path | 437 | 72 |
| cycleway | 220 | 56 |
| motorway_link | 159 | 45 |
| trunk_link | 259 | 42 |
| primary_link | 337 | 35 |
| secondary_link | 366 | 30 |
| pedestrian | 123 | 24 |
| steps | 786 | 13 |
| tertiary_link | 111 | 7 |

## 2. Boş tag faizi

Hər hüceyrə: həmin kateqoriyada tag-ı boş olan obyektlərin faizi (yüksək = zəif data).

**Metro stansiyası** (34): `name` 0.0%, `name:az` 79.4%, `name:en` 38.2%, `operator` 88.2%, `wheelchair` 91.2%

**Metro girişi** (110): `name` 93.6%, `ref` 14.5%, `wheelchair` 80.0%

**Avtobus dayanacağı** (2,102): `name` 5.6%, `name:az` 99.4%, `route_ref` 99.5%, `shelter` 85.1%, `bench` 87.9%

**Məktəb** (723): `name` 14.8%, `name:az` 92.5%, `addr:street` 86.3%, `addr:housenumber` 92.0%, `isced:level` 100.0%, `operator` 98.9%

**Bağça** (461): `name` 13.9%, `name:az` 97.4%, `addr:street` 88.5%, `addr:housenumber` 95.0%, `operator` 98.7%, `opening_hours` 97.6%

**Market** (4,295): `name` 13.3%, `brand` 97.2%, `addr:street` 58.9%, `addr:housenumber` 96.9%, `opening_hours` 84.7%

**Aptek** (640): `name` 25.8%, `brand` 100.0%, `addr:street` 61.7%, `addr:housenumber` 92.8%, `opening_hours` 89.4%, `dispensing` 91.6%

**Poliklinika / xəstəxana** (884): `name` 24.8%, `name:az` 94.6%, `addr:street` 78.5%, `addr:housenumber` 87.9%, `opening_hours` 93.4%, `healthcare` 24.5%

**Park / bağ** (1,734): `name` 86.0%, `name:az` 98.7%, `access` 99.7%, `opening_hours` 99.4%

**Yaşıl sahə** (8,052): `name` 99.0%, `access` 100.0%

**Bina** (48,018): `building:levels` 37.2%, `height` 91.5%, `addr:street` 87.6%, `addr:housenumber` 88.0%, `name` 96.3%, `start_date` 100.0%

**Yol seqmenti** (104,842): `name` 83.6%, `maxspeed` 29.8%, `lanes` 96.7%, `surface` 92.1%, `lit` 99.3%, `oneway` 89.4%, `sidewalk` 99.8%

**Dəmiryolu / relsli xətt** (1,360): `name` 96.7%, `usage` 71.7%, `electrified` 59.4%, `maxspeed` 93.5%

**Yaşayış sahəsi (landuse)** (933): `name` 30.9%, `residential` 65.6%

**Qeyri-yaşayış landuse** (2,385): `name` 65.7%, `landuse` 0.0%

## 3. Ərazi üzrə örtük

| Ərazi | km² | Metro stansiyası | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Bina |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Abşeron rayonu | 1,915 | 0 | 97 | 66 | 47 | 602 | 90 | 37 | 130 | 3,636 |
| Bakı | 2,113 | 34 | 1,833 | 592 | 376 | 3,430 | 493 | 785 | 1,409 | 36,070 |
| Sumqayıt | 99 | 0 | 172 | 65 | 38 | 263 | 57 | 62 | 189 | 8,206 |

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

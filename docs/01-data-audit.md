# 01 — OSM data auditi (Bakı + Abşeron)

- OSM mənbəyi: .pbf extract, BBBike Baku extract (`https://download.bbbike.org/osm/bbbike/Baku/Baku.osm.pbf`), OSMnx 2.2.0
- OSM data tarixi (fayl Last-Modified): Sat, 12 Dec 2026 16:53:23 GMT
- Çəkilmə tarixi (UTC): 2026-12-19T14:12:57+00:00
- Sərhəd mənbəyi: geoBoundaries gbOpen AZE ADM2 (AZE-ADM2-54616110, il 2020, build Dec 12, 2023), vahidlər: Absheron District, Baku City; ilkin mənbə: Wikipedia; lisenziya: Creative Commons Attribution-ShareAlike 3.0 Unported; commit `8ce2700661`, `https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/8ce2700661a28ee944350e2b329bbabb58d2ff83/releaseData/gbOpen/AZE/ADM2/geoBoundaries-AZE-ADM2.geojson`
- Ərazi: Abşeron rayonu, Bakı — 4,027 km²
- Lisenziya: OSM datası ODbL, © OpenStreetMap contributors; sərhəd geoBoundaries, CC BY-SA 3.0
- Qeyd: BBBike Baku extract kəsiyi (49.47, 40.19, 50.40, 40.68) sərhəd daxilindəki ərazinin yalnız 50.5%-ni əhatə edir; qalan hissədə OSM obyektləri yoxdur
- Xam fayllar: `data/raw/*.parquet`, `data/raw/boundary.gpkg`, `data/raw/geoboundaries/` (gitə düşmür)

## 1. Kateqoriyalar üzrə say

| Kateqoriya | OSM tag-ları | Say | Nöqtə | Poliqon | Xətt | 1 km²-ə düşən |
|---|---|---:|---:|---:|---:|---:|
| Metro stansiyası | `railway=station`; `station=subway` | 34 | 34 | 0 | 0 | 0.01 |
| Metro girişi | `railway=subway_entrance` | 107 | 107 | 0 | 0 | 0.03 |
| Avtobus dayanacağı | `highway=bus_stop` | 1,841 | 1,841 | 0 | 0 | 0.46 |
| Məktəb | `amenity=school` | 646 | 292 | 354 | 0 | 0.16 |
| Bağça | `amenity=kindergarten` | 416 | 208 | 208 | 0 | 0.10 |
| Market | `shop=supermarket|convenience|greengrocer|grocery` | 3,977 | 3,912 | 65 | 0 | 0.99 |
| Aptek | `amenity=pharmacy` | 579 | 573 | 6 | 0 | 0.14 |
| Poliklinika / xəstəxana | `amenity=clinic|hospital|doctors`; `healthcare=clinic|hospital|centre` | 814 | 653 | 161 | 0 | 0.20 |
| Park / bağ | `leisure=park|garden` | 1,507 | 8 | 1,499 | 0 | 0.37 |
| Yaşıl sahə | `landuse=grass|forest|recreation_ground|meadow`; `natural=wood|scrub` | 6,121 | 1 | 6,120 | 0 | 1.52 |
| Bina | `building=*` | 38,728 | 0 | 38,728 | 0 | 9.62 |
| Yol seqmenti | `highway=motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|pedestrian|footway|path|steps|cycleway|track` | 94,661 | 0 | 0 | 94,661 | 23.51 |
| Dəmiryolu / relsli xətt | `railway=rail|light_rail|subway|tram` | 950 | 0 | 0 | 950 | 0.24 |
| Yaşayış sahəsi (landuse) | `landuse=residential` | 811 | 284 | 525 | 2 | 0.20 |
| Qeyri-yaşayış landuse | `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` | 1,950 | 130 | 1,820 | 0 | 0.48 |

### Yol şəbəkəsi `highway` tipinə görə

| highway | Seqment | Uzunluq, km |
|---|---:|---:|
| living_street | 40,266 | 7,058 |
| service | 26,815 | 3,786 |
| residential | 3,756 | 1,123 |
| track | 2,000 | 983 |
| footway | 9,059 | 692 |
| tertiary | 2,961 | 649 |
| secondary | 2,869 | 492 |
| primary | 2,283 | 458 |
| unclassified | 1,225 | 408 |
| trunk | 633 | 323 |
| motorway | 193 | 171 |
| cycleway | 219 | 54 |
| path | 398 | 53 |
| trunk_link | 214 | 37 |
| motorway_link | 132 | 37 |
| primary_link | 319 | 33 |
| secondary_link | 352 | 30 |
| pedestrian | 119 | 23 |
| steps | 750 | 13 |
| tertiary_link | 98 | 7 |

## 2. Boş tag faizi

Hər hüceyrə: həmin kateqoriyada tag-ı boş olan obyektlərin faizi (yüksək = zəif data).

**Metro stansiyası** (34): `name` 0.0%, `name:az` 79.4%, `name:en` 41.2%, `operator` 88.2%, `wheelchair` 91.2%

**Metro girişi** (107): `name` 93.5%, `ref` 15.9%, `wheelchair` 83.2%

**Avtobus dayanacağı** (1,841): `name` 6.0%, `name:az` 99.3%, `route_ref` 99.4%, `shelter` 83.8%, `bench` 86.2%

**Məktəb** (646): `name` 15.8%, `name:az` 94.0%, `addr:street` 85.0%, `addr:housenumber` 91.0%, `isced:level` 100.0%, `operator` 98.8%

**Bağça** (416): `name` 15.1%, `name:az` 99.3%, `addr:street` 87.3%, `addr:housenumber` 94.5%, `operator` 98.6%, `opening_hours` 97.4%

**Market** (3,977): `name` 13.5%, `brand` 97.0%, `addr:street` 56.5%, `addr:housenumber` 96.6%, `opening_hours` 84.3%

**Aptek** (579): `name` 25.7%, `brand` 100.0%, `addr:street` 59.1%, `addr:housenumber` 92.7%, `opening_hours` 88.8%, `dispensing` 94.8%

**Poliklinika / xəstəxana** (814): `name` 26.2%, `name:az` 96.2%, `addr:street` 77.1%, `addr:housenumber` 87.1%, `opening_hours` 93.4%, `healthcare` 17.8%

**Park / bağ** (1,507): `name` 85.2%, `name:az` 98.5%, `access` 99.6%, `opening_hours` 99.3%

**Yaşıl sahə** (6,121): `name` 98.8%, `access` 100.0%

**Bina** (38,728): `building:levels` 33.9%, `height` 97.1%, `addr:street` 88.4%, `addr:housenumber` 88.4%, `name` 95.8%, `start_date` 100.0%

**Yol seqmenti** (94,661): `name` 83.7%, `maxspeed` 29.6%, `lanes` 96.9%, `surface` 92.5%, `lit` 99.3%, `oneway` 89.5%, `sidewalk` 99.8%

**Dəmiryolu / relsli xətt** (950): `name` 95.5%, `usage` 66.3%, `electrified` 56.0%, `maxspeed` 93.2%

**Yaşayış sahəsi (landuse)** (811): `name` 32.3%, `residential` 61.2%

**Qeyri-yaşayış landuse** (1,950): `name` 64.8%, `landuse` 0.0%

## 3. Ərazi üzrə örtük

| Ərazi | km² | Metro stansiyası | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Bina |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Abşeron rayonu | 1,915 | 0 | 97 | 65 | 47 | 602 | 90 | 36 | 128 | 3,572 |
| Bakı | 2,113 | 34 | 1,744 | 581 | 369 | 3,375 | 489 | 778 | 1,374 | 35,118 |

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

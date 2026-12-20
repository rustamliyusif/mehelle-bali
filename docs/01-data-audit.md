# 01 — OSM data auditi (Bakı + Abşeron)

- Mənbə: OpenStreetMap, .pbf extract (`BBBike Baku extract — https://download.bbbike.org/osm/bbbike/Baku/Baku.osm.pbf`), OSMnx 2.2.0
- Data tarixi (fayl Last-Modified): Sat, 12 Dec 2026 16:53:23 GMT
- Çəkilmə tarixi (UTC): 2026-12-19T13:05:39+00:00
- Ərazi: BBBike Baku extract (kəsik çoxbucaqlısı) — 4,291 km²; sərhədi tam olan inzibati rayon sayı: 5
- Lisenziya: ODbL, © OpenStreetMap contributors
- Qeyd: admin_level=4 sərhədləri .pbf-də yoxdur; ərazi kimi kəsiyin .poly çoxbucaqlısı götürülüb (bounds (49.47, 40.19, 50.4, 40.68)), dəniz sahəsi də daxildir
- Qeyd: sərhədi kəsikdə yarımçıq olduğu üçün poliqonu yığılmayan rayonlar: Pirallahı rayonu, Sabunçu rayonu, Suraxanı rayonu, Səbail rayonu, Xətai rayonu, Xəzər rayonu
- Xam fayllar: `data/raw/*.parquet`, `data/raw/boundary.gpkg`, `data/raw/districts.gpkg` (gitə düşmür)

## 1. Kateqoriyalar üzrə say

| Kateqoriya | OSM tag-ları | Say | Nöqtə | Poliqon | Xətt | 1 km²-ə düşən |
|---|---|---:|---:|---:|---:|---:|
| Metro stansiyası | `railway=station`; `station=subway` | 34 | 34 | 0 | 0 | 0.01 |
| Metro girişi | `railway=subway_entrance` | 107 | 107 | 0 | 0 | 0.02 |
| Avtobus dayanacağı | `highway=bus_stop` | 2,013 | 2,013 | 0 | 0 | 0.47 |
| Məktəb | `amenity=school` | 711 | 341 | 370 | 0 | 0.17 |
| Bağça | `amenity=kindergarten` | 454 | 237 | 217 | 0 | 0.11 |
| Market | `shop=supermarket|convenience|greengrocer|grocery` | 4,242 | 4,174 | 68 | 0 | 0.99 |
| Aptek | `amenity=pharmacy` | 636 | 629 | 7 | 0 | 0.15 |
| Poliklinika / xəstəxana | `amenity=clinic|hospital|doctors`; `healthcare=clinic|hospital|centre` | 876 | 706 | 170 | 0 | 0.20 |
| Park / bağ | `leisure=park|garden` | 1,706 | 8 | 1,698 | 0 | 0.40 |
| Yaşıl sahə | `landuse=grass|forest|recreation_ground|meadow`; `natural=wood|scrub` | 7,983 | 1 | 7,982 | 0 | 1.86 |
| Bina | `building=*` | 47,031 | 0 | 47,031 | 0 | 10.96 |
| Yol seqmenti | `highway=motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link|pedestrian|footway|path|steps|cycleway|track` | 102,078 | 0 | 0 | 102,078 | 23.79 |
| Dəmiryolu / relsli xətt | `railway=rail|light_rail|subway|tram` | 1,171 | 0 | 0 | 1,171 | 0.27 |

### Yol şəbəkəsi `highway` tipinə görə

| highway | Seqment | Uzunluq, km |
|---|---:|---:|
| living_street | 42,549 | 7,420 |
| service | 29,694 | 4,273 |
| residential | 4,098 | 1,217 |
| track | 2,143 | 1,029 |
| footway | 9,663 | 747 |
| tertiary | 3,199 | 695 |
| secondary | 3,171 | 525 |
| primary | 2,452 | 503 |
| unclassified | 1,355 | 442 |
| trunk | 810 | 360 |
| motorway | 193 | 171 |
| path | 429 | 59 |
| cycleway | 219 | 54 |
| trunk_link | 232 | 40 |
| motorway_link | 132 | 37 |
| primary_link | 337 | 35 |
| pedestrian | 154 | 30 |
| secondary_link | 365 | 30 |
| steps | 773 | 13 |
| tertiary_link | 110 | 7 |

## 2. Boş tag faizi

Hər hüceyrə: həmin kateqoriyada tag-ı boş olan obyektlərin faizi (yüksək = zəif data).

**Metro stansiyası** (34): `name` 0.0%, `name:az` 79.4%, `name:en` 41.2%, `operator` 88.2%, `wheelchair` 91.2%

**Metro girişi** (107): `name` 93.5%, `ref` 15.9%, `wheelchair` 83.2%

**Avtobus dayanacağı** (2,013): `name` 5.8%, `name:az` 99.4%, `route_ref` 99.5%, `shelter` 85.1%, `bench` 87.4%

**Məktəb** (711): `name` 14.9%, `name:az` 92.4%, `addr:street` 86.1%, `addr:housenumber` 91.8%, `isced:level` 100.0%, `operator` 98.9%

**Bağça** (454): `name` 14.1%, `name:az` 97.4%, `addr:street` 88.3%, `addr:housenumber` 94.9%, `operator` 98.7%, `opening_hours` 97.6%

**Market** (4,242): `name` 13.2%, `brand` 97.2%, `addr:street` 58.4%, `addr:housenumber` 96.8%, `opening_hours` 84.6%

**Aptek** (636): `name` 25.8%, `brand` 100.0%, `addr:street` 61.5%, `addr:housenumber` 92.8%, `opening_hours` 89.3%, `dispensing` 91.5%

**Poliklinika / xəstəxana** (876): `name` 25.1%, `name:az` 94.5%, `addr:street` 78.2%, `addr:housenumber` 87.8%, `opening_hours` 93.4%, `healthcare` 23.6%

**Park / bağ** (1,706): `name` 85.9%, `name:az` 98.7%, `access` 99.6%, `opening_hours` 99.4%

**Yaşıl sahə** (7,983): `name` 99.0%, `access` 100.0%

**Bina** (47,031): `building:levels` 37.2%, `height` 91.3%, `addr:street` 87.3%, `addr:housenumber` 87.8%, `name` 96.2%, `start_date` 100.0%

**Yol seqmenti** (102,078): `name` 83.6%, `maxspeed` 29.7%, `lanes` 96.8%, `surface` 92.0%, `lit` 99.3%, `oneway` 89.4%, `sidewalk` 99.8%

**Dəmiryolu / relsli xətt** (1,171): `name` 96.2%, `usage` 71.6%, `electrified` 57.0%, `maxspeed` 94.8%

## 3. Rayonlar üzrə örtük (məkan boşluqları)

| Rayon | km² | Metro stansiyası | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Bina |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 101 | 6 | 277 | 67 | 41 | 447 | 69 | 74 | 129 | 3,654 |
| Nərimanov rayonu | 21 | 4 | 157 | 35 | 16 | 118 | 50 | 101 | 99 | 2,534 |
| Nizami rayonu | 20 | 4 | 157 | 45 | 26 | 128 | 19 | 43 | 94 | 1,631 |
| Yasamal rayonu | 16 | 4 | 196 | 38 | 10 | 180 | 42 | 120 | 97 | 2,599 |
| Nəsimi rayonu | 15 | 7 | 151 | 47 | 27 | 141 | 47 | 103 | 79 | 1,994 |

## 4. Nəticələr və boşluqlar

### Mənbə və ərazi
- Overpass (`overpass-api.de`) və Geofabrik bu mühitdən əlçatan olmadı (proksi tunelində bağlantı kəsildi). `overpass.kumi.systems` və `overpass.private.coffee` əvvəlcə baza xətası (`osm3s_osm_base` yoxdur), sonra 429 qaytardı. Data BBBike-ın Baku kəsiyindən götürülüb.
- BBBike kəsiyi düzbucaqlıdır (49.47–50.40 E, 40.19–40.68 N). Pirallahı adası, Qaradağ rayonunun cənub-qərb hissəsi və Abşeron rayonunun qərb kənarı kəsikdən kənarda qalır. Ərazinin xeyli hissəsi dənizdir və Sumqayıt da düzbucaqlının içindədir, ona görə "1 km²-ə düşən" sütunu yalnız müqayisə üçündür.
- Kəsikdə Bakı və Abşeron üçün `admin_level=4` sərhədi yoxdur. Bakı rayonlarının çoxu `admin_level=8` ilə işarələnib (Yasamal `7`), yəni OSM-də səviyyələr qarışıqdır. 12 rayondan yalnız 5-i tam poliqon kimi yığılır: Binəqədi, Nərimanov, Nizami, Yasamal, Nəsimi. Altısı yarımçıqdır (bax yuxarıdakı qeyd), Qaradağ isə ümumiyyətlə yoxdur. **2-ci mərhələdən (H3 grid) əvvəl tam Bakı + Abşeron sərhədi lazımdır**: Overpass bərpa olunanda və ya Geofabrik-in tam `azerbaijan-latest.osm.pbf` faylından. Skript Overpass-ı, sonra Geofabrik-i avtomatik yoxlayır.

### Kateqoriyalar
- **Metro:** 34 obyekt var, amma bunlardan 27-si işləyən stansiyadır. 5-i tikilməkdə olan stansiyadır (`construction=*`: Y14, Y15, Y16, Məhəmməd Hadi, 20 Sentyabr). Dərnəgül deposu da `construction=yes` ilə işarələnib. "28 May 2-ci çıxış" stansiya kimi səhv işarələnmiş girişdir. Memar Əcəmi iki platforma ilə iki dəfə keçir. Nəqliyyat balında `construction` olanlar çıxarılmalı, eyni adlı stansiyalar birləşdirilməlidir.
- **Metro girişləri:** 107. `ref` 84% doludur, giriş səviyyəsində marşrut üçün yararlıdır.
- **Avtobus dayanacağı:** 2,013, adların 94%-i var. `route_ref` 99.5% boşdur, yəni dayanacaqdan hansı marşrutların keçdiyi OSM-dən çıxmır. MVP-də yalnız məsafə istifadə olunacaq.
- **Məktəb / bağça:** 711 / 454. 83 məktəb və 30 bağça həm nöqtə, həm poliqon kimi işarələnib (nöqtə eyni kateqoriyalı poliqonun içindədir). Saymadan əvvəl dublikat silinməlidir. `isced:level` 100% boşdur, ibtidai və orta məktəbi ayırmaq mümkün deyil.
- **Market:** 4,242, əsasən `convenience`. `brand` 97% boşdur. Böyük supermarket ilə kiçik dükanı ayırmaq üçün `shop` tipinə çəki vermək lazımdır.
- **Aptek / poliklinika:** 636 / 876. Səhiyyə kateqoriyasına `doctors` (fərdi həkim kabineti) də daxildir, bunun çəkisi aşağı olmalıdır.
- **Park / yaşıl sahə:** 1,706 park və bağ (85.9%-i adsız; çoxu həyət bağçası ola bilər) və 7,983 yaşıl sahə poliqonu. Yaşıllıq komponentində sahəyə görə hədd qoymaq lazımdır və NDVI ilə yoxlanmalıdır (5-ci mərhələ).
- **Binalar:** cəmi 47,031. Bu, şəhər üçün aşağı örtükdür (məsələn, Binəqədi rayonunda 101 km²-ə 3,654 bina düşür). `building:levels` 63% doludur, `height` isə 91% boşdur. Əhali üçün WorldPop və ya Kontur lazımdır, bina sayı əhali proksisi kimi etibarlı deyil.
- **Yollar:** 102,078 seqment. `living_street` uzunluğa görə birincidir (7,420 km). Bu, OSM Bakıda həyət və qəsəbə küçələrinin kütləvi şəkildə `living_street` kimi işarələndiyini göstərir. Səs-küy proksisi `motorway/trunk/primary/secondary` üzərində qurulduğu üçün buna təsir etmir. Piyada şəbəkəsində bütün tiplər saxlanılmalıdır. `sidewalk` 99.8% boşdur.
- **Dəmiryolu:** 1,171 seqment, rels, metro və tramvay birlikdə. Səs-küy üçün `railway=rail` ayrıca süzülməlidir.

### Növbəti addım üçün tələblər
1. Tam sərhəd: Overpass və ya Geofabrik bərpa olunanda `01_fetch_osm.py` yenidən işlədilməlidir, skript əvvəlcə onları yoxlayır.
2. Metro üçün `construction` süzgəci və eyni adlı stansiyaların birləşdirilməsi.
3. Məktəb, bağça və digər POI kateqoriyalarında nöqtə və poliqon dublikatlarının silinməsi.

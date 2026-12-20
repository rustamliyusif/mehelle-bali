# 03 — Piyada əlçatanlığı (multi-source Dijkstra)

- Hesablama tarixi (UTC): 2026-12-20T11:29:58+00:00
- OSM mənbəyi: BBBike Baku extract (Sat, 12 Dec 2026 16:53:23 GMT)
- Grid: `data/processed/h3_grid.parquet`, 18,121 hexagon (res 9)
- Çıxış: `data/processed/03_access.parquet` (`h3_id` ilə grid-ə birləşir)

## 1. Metod

1. **Şəbəkə:** `Baku.osm.pbf`-dən OSMnx `walk` filtri ilə seçilmiş yollar, `ox.graph_from_xml(bidirectional=True, simplify=True, retain_all=False)`. Filtr OSMnx-in `walk` şəbəkə tipindən götürülüb:

   `["highway"]["area"!~"yes"]["access"!~"private"]["highway"!~"abandoned|bus_guideway|construction|cycleway|motor|no|planned|platform|proposed|raceway|razed|rest_area|services"]["foot"!~"no"]["service"!~"private"]["sidewalk"!~"separate"]["sidewalk:both"!~"separate"]["sidewalk:left"!~"separate"]["sidewalk:right"!~"separate"]`

   Nəticədə ən böyük əlaqəli komponent saxlanılıb: 166,838 node, 205,824 kənar, 16,854 km. Şəbəkə yönsüzdür, çünki piyada üçün birtərəfli hərəkət nəzərə alınmır.
2. **Vaxt:** kənar çəkisi `uzunluq / 80 m/dəq` (4.8 km/s). Yamac, svetofor və keçid gözləmələri nəzərə alınmır.
3. **Obyektlərin şəbəkəyə bağlanması:**
   - Nöqtə obyekt ən yaxın node-a bağlanır.
   - Poliqon obyekt (park, məktəb həyəti və s.) 20 m buferi daxilindəki bütün node-lara bağlanır. Belə node yoxdursa, daxili nöqtəyə ən yaxın node götürülür. Bu, böyük parkların girişini təqribən verir.
   - Eyni kateqoriyalı poliqonun içindəki nöqtə dublikat sayılıb çıxarılır.
   - Şəbəkədən 500 m-dən uzaq olan obyektlər istifadə olunmur.
   - Metroda `construction=*` olanlar və "çıxış" adlı səhv işarələnmiş giriş çıxarılıb. Eyni adlı stansiyalar (məsələn, Memar Əcəmi) bir obyekt sayılır.
4. **Ən yaxın obyekt:** hər kateqoriya üçün bütün mənbə node-larından bir multi-source Dijkstra (`scipy.sparse.csgraph.dijkstra`, `min_only=True`, limit 60 dəq). Hexagon mərkəzi ən yaxın node-a bağlanır və nəticəyə mərkəzdən o node-a qədər düz xətt üzrə yol vaxtı (`snap_m / 80`) əlavə olunur. 60 dəqiqədən uzaq olanlar `NaN` yazılır.
5. **5/10/15 dəqiqədə obyekt sayı:** hər obyekt üçün öz node-larından 15 dəqiqə limitli Dijkstra işlədilir və obyekt həddə çatdığı hexagon node-larında sayılır. Sayda bağlanma məsafəsi nəzərə alınmır: hədd hexagonun node-unda yoxlanır.
6. **Sütunlar:** `h3_id`, `snap_m` (mərkəzdən node-a, m), sonra hər kateqoriya üçün `{cat}_min`, `{cat}_n5`, `{cat}_n10`, `{cat}_n15`.

## 2. İstifadə olunan obyektlər

| Kateqoriya | Xam | Dublikat (poliqon içində nöqtə) | Çıxarılan (metro: tikinti/giriş; park: sahə həddi) | Şəbəkədən uzaq | İstifadə olunan |
|---|---:|---:|---:|---:|---:|
| Metro | 34 | 0 | 7 | 0 | 26 |
| Avtobus dayanacağı | 1,841 | 0 | — | 6 | 1,835 |
| Məktəb | 646 | 80 | — | 0 | 566 |
| Bağça | 416 | 30 | — | 0 | 386 |
| Market | 3,977 | 22 | — | 0 | 3,955 |
| Aptek | 579 | 1 | — | 0 | 578 |
| Poliklinika / xəstəxana | 814 | 87 | — | 3 | 724 |
| Park / bağ | 1,507 | 1 | — | 5 | 1,501 |
| Park ≥0.5 ha | 1,507 | 0 | 993 | 0 | 514 |

Metroda 34 xam obyektdən 6-sı `construction=*` (5 tikilən stansiya və Dərnəgül deposu), 1-i səhv işarələnmiş girişdir. Qalan 27 nöqtədən Memar Əcəminin iki platforması bir obyektə birləşir, nəticədə 26 unikal stansiya qalır.

Hexagon mərkəzindən ən yaxın node-a məsafə: median 155 m, p90 1219 m. 37.9% hexagon node-dan 300 m-dən uzaqdır: bunlar dəniz sahili, boş torpaq və ya OSM-də yolu olmayan sahələrdir.

## 3. Nümunə statistika (bütün hexagonlar)

Faizlər bütün hexagonlara görədir, boş torpaq və sahil hexagonları da daxildir. Kvantillər `NaN` olmayan hexagonlar üzrə hesablanıb.

| Kateqoriya | Ən yaxın, median dəq | p25 | p75 | p90 | ≤5 dəq % | ≤10 dəq % | ≤15 dəq % | 15 dəqiqədə orta say | >60 dəq / NaN % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 28.2 | 16.0 | 44.4 | 53.5 | 0.2 | 1.0 | 2.2 | 0.03 | 90.0 |
| Avtobus dayanacağı | 23.0 | 10.8 | 39.7 | 54.3 | 7.2 | 15.5 | 23.0 | 2.04 | 33.1 |
| Məktəb | 23.8 | 12.6 | 38.7 | 52.8 | 5.1 | 13.8 | 22.5 | 0.66 | 26.4 |
| Bağça | 27.3 | 15.4 | 42.7 | 54.8 | 2.9 | 9.1 | 15.9 | 0.44 | 34.1 |
| Market | 15.6 | 6.8 | 30.2 | 48.2 | 13.7 | 27.3 | 37.3 | 4.57 | 23.4 |
| Aptek | 26.2 | 14.1 | 40.5 | 52.4 | 3.5 | 10.2 | 16.9 | 0.70 | 37.2 |
| Poliklinika / xəstəxana | 27.2 | 14.9 | 42.1 | 54.0 | 4.0 | 10.1 | 16.8 | 0.83 | 34.1 |
| Park / bağ | 19.9 | 9.9 | 34.3 | 50.5 | 9.1 | 19.4 | 29.6 | 1.78 | 23.7 |
| Park ≥0.5 ha | 24.8 | 13.0 | 40.1 | 53.8 | 5.6 | 12.9 | 20.5 | 0.65 | 31.1 |

### Rayonlar üzrə median dəqiqə (poliqonu tam olan OSM rayonları)

| Rayon | Hexagon | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 32.6 | 12.0 | 15.3 | 20.3 | 7.7 | 17.9 | 19.8 | 15.6 | 24.7 |
| Nizami rayonu | 178 | 20.8 | 5.1 | 9.7 | 14.8 | 7.3 | 13.1 | 9.5 | 5.4 | 8.4 |
| Nərimanov rayonu | 192 | 18.6 | 5.0 | 9.8 | 17.2 | 7.4 | 13.3 | 9.8 | 5.7 | 7.9 |
| Nəsimi rayonu | 96 | 11.9 | 2.8 | 4.9 | 8.8 | 3.5 | 5.0 | 3.7 | 3.1 | 4.9 |
| Yasamal rayonu | 141 | 15.7 | 3.8 | 7.6 | 11.4 | 4.0 | 7.3 | 5.2 | 4.3 | 7.7 |
| *Abşeron rayonu (bütün)* | 4,018 | 51.3 | 25.1 | 29.0 | 32.1 | 23.3 | 27.8 | 31.8 | 26.4 | 32.9 |
| *Bakı (bütün)* | 14,103 | 27.8 | 22.3 | 22.7 | 26.1 | 14.1 | 25.9 | 25.9 | 18.1 | 22.7 |

### Nümunə nöqtələr

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon. Hücrələrdə: ən yaxına dəqiqə / 15 dəqiqədə say.

| Yer | h3_id | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---|---|---|---|---|---|---|---|---|---|
| 28 May m/st | `892ce581893ffff` | 4.2 / 3 | 2.2 / 47 | 3.9 / 15 | 10.0 / 3 | 2.2 / 56 | 2.2 / 16 | 3.3 / 42 | 2.0 / 36 | 2.8 / 11 |
| Koroğlu m/st | `892ce58e58bffff` | 8.9 / 1 | 2.1 / 23 | 13.6 / 1 | 14.8 / 1 | 6.1 / 3 | 10.1 / 1 | 13.9 / 1 | 1.6 / 5 | 1.6 / 2 |
| Əhmədli m/st | `892ce58e3c7ffff` | 5.0 / 2 | 2.7 / 28 | 7.0 / 9 | 7.1 / 7 | 4.7 / 41 | 7.8 / 1 | 4.4 / 9 | 0.8 / 12 | 2.7 / 4 |
| Nəriman Nərimanov m/st | `892ce580a53ffff` | 3.2 / 1 | 2.4 / 41 | 5.6 / 8 | 5.3 / 6 | 2.3 / 43 | 3.4 / 22 | 4.1 / 35 | 0.3 / 23 | 0.3 / 7 |
| İçərişəhər m/st | `892ce581e97ffff` | 3.7 / 1 | 2.6 / 31 | 2.7 / 10 | 13.8 / 1 | 2.5 / 27 | 2.7 / 9 | 0.6 / 23 | 0.3 / 38 | 0.3 / 21 |
| Avtovağzal m/st | `892ce58054fffff` | 1.5 / 1 | 3.7 / 25 | 5.6 / 1 | 6.9 / 1 | 5.5 / 17 | 5.8 / 7 | 6.3 / 3 | 0.2 / 4 | 0.2 / 2 |
| Binəqədi qəs. | `892ce582b87ffff` | — / 0 | 1.8 / 14 | 3.8 / 5 | 5.4 / 1 | 1.8 / 49 | 3.3 / 7 | 12.2 / 2 | 8.0 / 3 | 8.0 / 1 |
| Masazır qəs. | `892ce5821b3ffff` | — / 0 | 15.7 / 0 | 10.1 / 2 | 6.2 / 3 | 1.7 / 33 | 11.8 / 1 | 6.9 / 1 | 10.1 / 1 | 23.8 / 0 |
| Mərdəkan qəs. | `892ce5baacbffff` | — / 0 | 11.7 / 4 | 3.4 / 4 | 10.6 / 2 | 1.7 / 27 | 7.5 / 5 | 4.3 / 14 | 2.0 / 20 | 2.0 / 5 |
| Bilgəh qəs. | `892ce5b320fffff` | — / 0 | 2.6 / 2 | 16.5 / 0 | 16.0 / 0 | 2.6 / 5 | 4.8 / 1 | 10.6 / 1 | 5.3 / 3 | 5.3 / 3 |
| Buzovna qəs. | `892ce5ba1bbffff` | — / 0 | 3.3 / 8 | 1.3 / 6 | 0.1 / 4 | 2.0 / 35 | 3.5 / 11 | 4.5 / 4 | 1.4 / 13 | 1.4 / 11 |
| Zabrat qəs. | `892ce58425bffff` | — / 0 | 2.5 / 14 | 3.9 / 3 | 7.5 / 1 | 2.1 / 32 | 4.5 / 4 | 7.8 / 2 | 2.4 / 6 | 2.5 / 2 |

## 4. Məhdudiyyətlər

- Data BBBike kəsiyi ilə məhdudlaşır. Kəsik sərhədinə yaxın hexagonlarda kəsikdən kənardakı obyektlər görünmür, ona görə vaxt bir qədər çox çıxa bilər.
- OSM-də `sidewalk` demək olar ki, yoxdur (99.8% boş). Şəbəkə yol oxları üzərində qurulub, səki və yeraltı keçidlər ayrıca modelləşdirilməyib.
- Obyektin node-a bağlanma məsafəsi vaxta əlavə olunmur, yalnız hexagon tərəfindəki bağlanma məsafəsi əlavə olunur. Şəbəkədən uzaq obyektlərdə vaxt bir qədər az çıxa bilər.
- Metro stansiyası nöqtəsi platformanın mərkəzidir, girişlər istifadə olunmayıb. Ona görə real vaxt bir neçə dəqiqə fərqlənə bilər.
- Ən yaxın metronun adı (`metro_name`) Dijkstra-nın sələf massivindən tapılır: hexagonun node-una ən qısa yolun başladığı stansiya. Bir node-a bir neçə stansiya bağlanıbsa, adlar ` / ` ilə birləşdirilir.
- `park` kateqoriyasına kiçik həyət bağçaları da daxildir (01-data-audit). `park_large` yalnız sahəsi ≥0.5 ha olan poliqonları saxlayır, bal 4-cü mərhələdə buna görə hesablanır.

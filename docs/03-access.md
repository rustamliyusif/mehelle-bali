# 03 — Piyada əlçatanlığı (multi-source Dijkstra)

- Hesablama tarixi (UTC): 2026-12-22T17:52:17+00:00
- OSM mənbəyi: Geofabrik azerbaijan-latest (Tue, 22 Dec 2026 00:11:50 GMT)
- Grid: `data/processed/h3_grid.parquet`, 36,163 hexagon (res 9)
- Çıxış: `data/processed/03_access.parquet` (`h3_id` ilə grid-ə birləşir)

## 1. Metod

1. **Şəbəkə:** `azerbaijan-latest.osm.pbf`-dən OSMnx `walk` filtri ilə seçilmiş yollar, `ox.graph_from_xml(bidirectional=True, simplify=True, retain_all=False)`. Filtr OSMnx-in `walk` şəbəkə tipindən götürülüb:

   `["highway"]["area"!~"yes"]["access"!~"private"]["highway"!~"abandoned|bus_guideway|construction|cycleway|motor|no|planned|platform|proposed|raceway|razed|rest_area|services"]["foot"!~"no"]["service"!~"private"]["sidewalk"!~"separate"]["sidewalk:both"!~"separate"]["sidewalk:left"!~"separate"]["sidewalk:right"!~"separate"]`

   Nəticədə ən böyük əlaqəli komponent saxlanılıb: 612,503 node, 729,503 kənar, 121,846 km. Şəbəkə yönsüzdür, çünki piyada üçün birtərəfli hərəkət nəzərə alınmır.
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
| Avtobus dayanacağı | 1,886 | 0 | — | 13 | 1,873 |
| Məktəb | 658 | 81 | — | 2 | 575 |
| Bağça | 423 | 30 | — | 1 | 392 |
| Market | 4,032 | 22 | — | 9 | 4,001 |
| Aptek | 583 | 1 | — | 1 | 581 |
| Poliklinika / xəstəxana | 822 | 88 | — | 7 | 727 |
| Park / bağ | 1,544 | 1 | — | 17 | 1,526 |
| Park ≥0.5 ha | 1,544 | 0 | 1020 | 3 | 521 |

Metroda 34 xam obyektdən 6-sı `construction=*` (5 tikilən stansiya və Dərnəgül deposu), 1-i səhv işarələnmiş girişdir. Qalan 27 nöqtədən Memar Əcəminin iki platforması bir obyektə birləşir, nəticədə 26 unikal stansiya qalır.

Hexagon mərkəzindən ən yaxın node-a məsafə: median 797 m, p90 4744 m. 66.1% hexagon node-dan 300 m-dən uzaqdır: bunlar dəniz sahili, boş torpaq və ya OSM-də yolu olmayan sahələrdir.

## 3. Nümunə statistika (bütün hexagonlar)

Faizlər bütün hexagonlara görədir, boş torpaq və sahil hexagonları da daxildir. Kvantillər `NaN` olmayan hexagonlar üzrə hesablanıb.

| Kateqoriya | Ən yaxın, median dəq | p25 | p75 | p90 | ≤5 dəq % | ≤10 dəq % | ≤15 dəq % | 15 dəqiqədə orta say | >60 dəq / NaN % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 28.2 | 16.0 | 44.4 | 53.5 | 0.1 | 0.5 | 1.1 | 0.01 | 95.0 |
| Avtobus dayanacağı | 24.0 | 11.4 | 41.3 | 55.4 | 3.8 | 8.2 | 12.3 | 1.06 | 62.7 |
| Məktəb | 27.1 | 14.2 | 44.7 | 62.5 | 2.6 | 7.1 | 11.8 | 0.34 | 55.8 |
| Bağça | 28.4 | 15.9 | 44.4 | 57.1 | 1.5 | 4.6 | 8.2 | 0.23 | 64.6 |
| Market | 17.0 | 7.3 | 33.8 | 52.0 | 7.0 | 14.1 | 19.4 | 2.33 | 57.5 |
| Aptek | 26.9 | 14.5 | 41.5 | 54.2 | 1.8 | 5.2 | 8.6 | 0.35 | 67.1 |
| Poliklinika / xəstəxana | 29.8 | 16.0 | 46.5 | 59.4 | 2.0 | 5.2 | 8.6 | 0.42 | 62.8 |
| Park / bağ | 21.6 | 10.7 | 37.9 | 55.1 | 4.7 | 10.1 | 15.5 | 0.92 | 56.5 |
| Park ≥0.5 ha | 26.2 | 13.7 | 42.1 | 56.6 | 2.9 | 6.7 | 10.7 | 0.33 | 61.8 |

### Rayonlar üzrə median dəqiqə (poliqonu tam olan OSM rayonları)

| Rayon | Hexagon | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 32.6 | 12.0 | 15.3 | 20.3 | 7.7 | 17.9 | 19.8 | 15.6 | 24.7 |
| Nizami rayonu | 178 | 20.8 | 5.1 | 9.7 | 14.8 | 7.3 | 13.1 | 9.5 | 5.4 | 8.4 |
| Nərimanov rayonu | 192 | 18.6 | 5.0 | 9.8 | 17.2 | 7.4 | 13.3 | 9.8 | 5.7 | 7.9 |
| Nəsimi rayonu | 96 | 11.9 | 2.8 | 4.9 | 8.8 | 3.5 | 5.0 | 3.7 | 3.1 | 4.9 |
| Pirallahı rayonu | 873 | nan | 38.1 | 23.8 | 26.3 | 18.7 | 26.9 | 21.3 | 17.2 | 20.7 |
| Qaradağ rayonu | 9,468 | 52.0 | 35.2 | 40.5 | 42.5 | 37.0 | 42.1 | 41.2 | 36.7 | 39.7 |
| Sabunçu rayonu | 2,053 | 43.7 | 23.7 | 19.4 | 25.4 | 11.3 | 22.3 | 22.4 | 15.9 | 20.4 |
| Suraxanı rayonu | 1,193 | 49.8 | 19.5 | 20.8 | 23.4 | 11.5 | 25.1 | 27.4 | 19.8 | 27.1 |
| Səbail rayonu | 327 | 36.6 | 9.5 | 14.6 | 18.7 | 11.4 | 18.1 | 16.2 | 8.4 | 10.7 |
| Xətai rayonu | 318 | 31.2 | 5.5 | 9.7 | 15.1 | 6.3 | 18.1 | 11.3 | 6.7 | 8.9 |
| Xəzər rayonu | 2,972 | nan | 30.8 | 27.7 | 30.1 | 18.1 | 32.9 | 33.1 | 22.1 | 25.0 |
| Yasamal rayonu | 141 | 15.7 | 3.8 | 7.6 | 11.4 | 4.0 | 7.3 | 5.2 | 4.3 | 7.7 |
| *Abşeron rayonu (bütün)* | 17,246 | 51.3 | 26.4 | 38.9 | 32.1 | 24.3 | 27.8 | 39.8 | 27.5 | 34.0 |
| *Bakı (bütün)* | 18,917 | 27.8 | 23.4 | 24.5 | 27.5 | 15.6 | 26.7 | 26.7 | 20.2 | 24.4 |

### Nümunə nöqtələr

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon. Hücrələrdə: ən yaxına dəqiqə / 15 dəqiqədə say.

| Yer | h3_id | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---|---|---|---|---|---|---|---|---|---|
| 28 May m/st | `892ce581893ffff` | 4.2 / 3 | 2.2 / 47 | 3.9 / 15 | 10.0 / 3 | 2.2 / 56 | 2.2 / 16 | 3.3 / 42 | 2.0 / 36 | 2.8 / 11 |
| Koroğlu m/st | `892ce58e58bffff` | 8.9 / 1 | 2.1 / 24 | 13.6 / 1 | 14.8 / 1 | 6.1 / 3 | 10.1 / 1 | 13.9 / 1 | 1.6 / 5 | 1.6 / 2 |
| Əhmədli m/st | `892ce58e3c7ffff` | 5.0 / 2 | 2.7 / 28 | 7.0 / 9 | 7.1 / 7 | 4.7 / 41 | 7.8 / 1 | 4.4 / 9 | 0.8 / 12 | 2.7 / 4 |
| Nəriman Nərimanov m/st | `892ce580a53ffff` | 3.2 / 1 | 2.4 / 41 | 5.6 / 8 | 5.3 / 6 | 2.3 / 43 | 3.4 / 22 | 4.1 / 35 | 0.3 / 23 | 0.3 / 7 |
| İçərişəhər m/st | `892ce581e97ffff` | 3.8 / 1 | 2.6 / 31 | 2.7 / 10 | 13.8 / 1 | 2.5 / 27 | 2.7 / 9 | 0.6 / 23 | 0.3 / 38 | 0.3 / 21 |
| Avtovağzal m/st | `892ce58054fffff` | 1.5 / 1 | 3.7 / 26 | 5.6 / 1 | 6.9 / 1 | 5.5 / 17 | 5.8 / 7 | 6.3 / 3 | 0.2 / 4 | 0.2 / 2 |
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

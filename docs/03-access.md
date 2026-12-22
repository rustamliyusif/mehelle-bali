# 03 — Piyada əlçatanlığı (multi-source Dijkstra)

- Hesablama tarixi (UTC): 2026-12-22T19:37:06+00:00
- OSM mənbəyi: Geofabrik azerbaijan-latest (Tue, 22 Dec 2026 00:11:50 GMT)
- Grid: `data/processed/h3_grid.parquet`, 36,163 hexagon (res 9)
- Çıxış: `data/processed/03_access.parquet` (`h3_id` ilə grid-ə birləşir)

## 1. Metod

1. **Şəbəkə:** `azerbaijan-latest.osm.pbf`-dən OSMnx `walk` filtri ilə seçilmiş yollar (sərhəd + 0.05° bufer), osmium ilə birbaşa `scipy.sparse` CSR qrafına çevrilib (node indeksi int32, çəki float32), ən böyük əlaqəli komponent saxlanılıb. Hexagon və obyektlər OSMnx `simplify` qaydası ilə seçilən node-lara (kəsişmə və dalan nöqtələri) bağlanır. Filtr OSMnx-in `walk` şəbəkə tipindən götürülüb:

   `["highway"]["area"!~"yes"]["access"!~"private"]["highway"!~"abandoned|bus_guideway|construction|cycleway|motor|no|planned|platform|proposed|raceway|razed|rest_area|services"]["foot"!~"no"]["service"!~"private"]["sidewalk"!~"separate"]["sidewalk:both"!~"separate"]["sidewalk:left"!~"separate"]["sidewalk:right"!~"separate"]`

   Nəticədə ən böyük əlaqəli komponent saxlanılıb: 677,352 node, 723,230 kənar, 23,260 km. Şəbəkə yönsüzdür, çünki piyada üçün birtərəfli hərəkət nəzərə alınmır.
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

Obyektlər `data/raw/poi/*.parquet`-dən oxunur: OSM üstəgəl OSM-də olmayan Overture Maps POI-ləri (`01b_overture.py`, docs/11-overture.md).

| Kateqoriya | Xam | o cümlədən Overture | Dublikat (poliqon içində nöqtə) | Çıxarılan (metro: tikinti/giriş; park: sahə həddi) | Şəbəkədən uzaq | İstifadə olunan | o cümlədən Overture |
|---|---:|---:|---:|---:|---:|---:|---:|
| Metro | 34 | 0 | 0 | 7 | 0 | 26 | 0 |
| Avtobus dayanacağı | 1,888 | 2 | 0 | — | 13 | 1,875 | 2 |
| Məktəb | 846 | 188 | 88 | — | 4 | 754 | 179 |
| Bağça | 493 | 70 | 30 | — | 1 | 462 | 70 |
| Market | 4,095 | 63 | 23 | — | 9 | 4,063 | 62 |
| Aptek | 609 | 26 | 1 | — | 1 | 607 | 26 |
| Poliklinika / xəstəxana | 1,052 | 230 | 98 | — | 7 | 947 | 220 |
| Park / bağ | 1,628 | 84 | 26 | — | 17 | 1,585 | 59 |
| Park ≥0.5 ha | 1,628 | 84 | 0 | 1104 | 3 | 521 | 0 |

Hexagon mərkəzindən ən yaxın node-a məsafə: median 797 m, p90 4744 m. 66.1% hexagon node-dan 300 m-dən uzaqdır: bunlar dəniz sahili, boş torpaq və ya OSM-də yolu olmayan sahələrdir.

## 3. Nümunə statistika (bütün hexagonlar)

Faizlər bütün hexagonlara görədir, boş torpaq və sahil hexagonları da daxildir. Kvantillər `NaN` olmayan hexagonlar üzrə hesablanıb.

| Kateqoriya | Ən yaxın, median dəq | p25 | p75 | p90 | ≤5 dəq % | ≤10 dəq % | ≤15 dəq % | 15 dəqiqədə orta say | >60 dəq / NaN % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 28.2 | 16.0 | 44.4 | 53.5 | 0.1 | 0.5 | 1.1 | 0.01 | 95.0 |
| Avtobus dayanacağı | 24.0 | 11.4 | 41.3 | 55.4 | 3.8 | 8.2 | 12.3 | 1.06 | 62.7 |
| Məktəb | 26.7 | 13.8 | 44.7 | 62.4 | 3.0 | 7.7 | 12.4 | 0.44 | 55.2 |
| Bağça | 28.4 | 15.6 | 44.7 | 57.6 | 1.7 | 5.0 | 8.6 | 0.26 | 63.8 |
| Market | 17.1 | 7.3 | 33.8 | 52.0 | 7.0 | 14.1 | 19.4 | 2.37 | 57.4 |
| Aptek | 26.7 | 14.3 | 41.5 | 54.2 | 1.8 | 5.2 | 8.7 | 0.37 | 67.1 |
| Poliklinika / xəstəxana | 29.0 | 15.5 | 45.9 | 59.3 | 2.2 | 5.5 | 9.0 | 0.54 | 62.5 |
| Park / bağ | 21.6 | 10.6 | 37.7 | 54.9 | 4.8 | 10.2 | 15.6 | 0.95 | 56.3 |
| Park ≥0.5 ha | 26.2 | 13.7 | 42.1 | 56.6 | 2.9 | 6.7 | 10.7 | 0.33 | 61.8 |

### Rayonlar üzrə median dəqiqə (poliqonu tam olan OSM rayonları)

| Rayon | Hexagon | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 910 | 32.6 | 12.0 | 14.5 | 19.8 | 7.7 | 17.8 | 18.4 | 15.6 | 24.7 |
| Nizami rayonu | 178 | 20.8 | 5.1 | 8.6 | 11.6 | 7.3 | 11.4 | 9.0 | 5.2 | 8.4 |
| Nərimanov rayonu | 192 | 18.6 | 5.0 | 8.7 | 14.9 | 7.2 | 11.4 | 7.8 | 5.5 | 7.9 |
| Nəsimi rayonu | 96 | 11.9 | 2.8 | 4.5 | 5.9 | 3.5 | 5.0 | 3.3 | 2.9 | 4.9 |
| Pirallahı rayonu | 873 | nan | 38.1 | 22.7 | 26.3 | 18.7 | 26.9 | 21.3 | 16.9 | 20.7 |
| Qaradağ rayonu | 9,468 | 52.0 | 35.2 | 40.4 | 42.0 | 36.8 | 42.1 | 41.2 | 36.8 | 39.7 |
| Sabunçu rayonu | 2,053 | 43.7 | 23.7 | 18.9 | 24.9 | 11.3 | 22.3 | 22.1 | 15.7 | 20.4 |
| Suraxanı rayonu | 1,193 | 49.8 | 19.5 | 20.0 | 23.4 | 11.5 | 25.1 | 27.6 | 19.0 | 27.1 |
| Səbail rayonu | 327 | 36.6 | 9.5 | 14.2 | 17.4 | 11.4 | 18.1 | 15.4 | 8.1 | 10.7 |
| Xətai rayonu | 318 | 31.2 | 5.5 | 9.1 | 15.1 | 6.3 | 16.9 | 10.3 | 6.4 | 8.9 |
| Xəzər rayonu | 2,972 | nan | 30.8 | 27.6 | 29.4 | 18.1 | 32.9 | 32.5 | 22.1 | 25.0 |
| Yasamal rayonu | 141 | 15.7 | 3.8 | 6.0 | 9.0 | 3.9 | 7.3 | 4.9 | 4.2 | 7.7 |
| *Abşeron rayonu (bütün)* | 17,246 | 51.3 | 26.4 | 38.8 | 33.7 | 24.3 | 27.8 | 39.1 | 27.5 | 34.0 |
| *Bakı (bütün)* | 18,917 | 27.8 | 23.4 | 23.9 | 27.1 | 15.6 | 26.5 | 26.3 | 20.2 | 24.4 |

### Nümunə nöqtələr

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon. Hücrələrdə: ən yaxına dəqiqə / 15 dəqiqədə say.

| Yer | h3_id | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---|---|---|---|---|---|---|---|---|---|
| 28 May m/st | `892ce581893ffff` | 4.2 / 3 | 2.2 / 47 | 3.9 / 20 | 10.0 / 6 | 2.2 / 63 | 2.2 / 19 | 3.3 / 50 | 2.0 / 40 | 2.8 / 11 |
| Koroğlu m/st | `892ce58e58bffff` | 8.9 / 1 | 2.1 / 24 | 13.6 / 2 | 14.8 / 1 | 6.1 / 3 | 10.1 / 1 | 13.9 / 1 | 1.6 / 5 | 1.6 / 2 |
| Əhmədli m/st | `892ce58e3c7ffff` | 5.0 / 2 | 2.7 / 28 | 4.4 / 15 | 7.1 / 11 | 4.7 / 43 | 7.8 / 1 | 4.4 / 13 | 0.8 / 12 | 2.7 / 4 |
| Nəriman Nərimanov m/st | `892ce580a53ffff` | 3.2 / 1 | 2.4 / 41 | 5.6 / 11 | 5.3 / 7 | 2.3 / 46 | 3.1 / 25 | 3.0 / 48 | 0.3 / 25 | 0.3 / 7 |
| İçərişəhər m/st | `892ce581e97ffff` | 3.8 / 1 | 2.6 / 31 | 2.7 / 15 | 6.6 / 3 | 2.5 / 28 | 2.7 / 10 | 0.6 / 32 | 0.3 / 44 | 0.3 / 21 |
| Avtovağzal m/st | `892ce58054fffff` | 1.5 / 1 | 3.7 / 27 | 5.6 / 1 | 6.9 / 1 | 5.5 / 17 | 5.8 / 7 | 6.3 / 4 | 0.2 / 4 | 0.2 / 2 |
| Binəqədi qəs. | `892ce582b87ffff` | — / 0 | 1.8 / 14 | 3.8 / 6 | 5.4 / 1 | 1.8 / 50 | 3.3 / 7 | 12.2 / 3 | 8.0 / 3 | 8.0 / 1 |
| Masazır qəs. | `892ce5821b3ffff` | — / 0 | 15.7 / 0 | 9.7 / 5 | 6.2 / 3 | 1.7 / 33 | 11.8 / 1 | 6.9 / 1 | 10.1 / 1 | 23.8 / 0 |
| Mərdəkan qəs. | `892ce5baacbffff` | — / 0 | 11.7 / 4 | 3.4 / 4 | 10.6 / 2 | 1.7 / 27 | 7.5 / 5 | 4.3 / 14 | 2.0 / 20 | 2.0 / 5 |
| Bilgəh qəs. | `892ce5b320fffff` | — / 0 | 2.6 / 2 | 16.5 / 0 | 16.0 / 0 | 2.6 / 5 | 4.8 / 1 | 10.6 / 1 | 5.3 / 3 | 5.3 / 3 |
| Buzovna qəs. | `892ce5ba1bbffff` | — / 0 | 3.3 / 8 | 1.3 / 7 | 0.1 / 4 | 2.0 / 35 | 3.5 / 11 | 4.5 / 4 | 1.4 / 13 | 1.4 / 11 |
| Zabrat qəs. | `892ce58425bffff` | — / 0 | 2.5 / 14 | 3.9 / 3 | 7.5 / 1 | 2.1 / 32 | 4.5 / 4 | 5.9 / 3 | 2.4 / 8 | 2.5 / 2 |

## 4. Məhdudiyyətlər

- OSM-də `sidewalk` demək olar ki, yoxdur (99.8% boş). Şəbəkə yol oxları üzərində qurulub, səki və yeraltı keçidlər ayrıca modelləşdirilməyib.
- Obyektin node-a bağlanma məsafəsi vaxta əlavə olunmur, yalnız hexagon tərəfindəki bağlanma məsafəsi əlavə olunur. Şəbəkədən uzaq obyektlərdə vaxt bir qədər az çıxa bilər.
- Metro stansiyası nöqtəsi platformanın mərkəzidir, girişlər istifadə olunmayıb. Ona görə real vaxt bir neçə dəqiqə fərqlənə bilər.
- Ən yaxın metronun adı (`metro_name`) Dijkstra-nın sələf massivindən tapılır: hexagonun node-una ən qısa yolun başladığı stansiya. Bir node-a bir neçə stansiya bağlanıbsa, adlar ` / ` ilə birləşdirilir.
- `park` kateqoriyasına kiçik həyət bağçaları da daxildir (01-data-audit). `park_large` yalnız sahəsi ≥0.5 ha olan poliqonları saxlayır, bal 4-cü mərhələdə buna görə hesablanır.

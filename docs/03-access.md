# 03 — Piyada əlçatanlığı (multi-source Dijkstra)

- Hesablama tarixi (UTC): 2026-12-22T21:03:39+00:00
- OSM mənbəyi: Geofabrik azerbaijan-latest (Tue, 22 Dec 2026 00:11:50 GMT)
- Grid: `data/processed/h3_grid.parquet`, 253,197 hexagon (res 10)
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

Hexagon mərkəzindən ən yaxın node-a məsafə: median 796 m, p90 4751 m. 66.1% hexagon node-dan 300 m-dən uzaqdır: bunlar dəniz sahili, boş torpaq və ya OSM-də yolu olmayan sahələrdir.

## 3. Nümunə statistika (bütün hexagonlar)

Faizlər bütün hexagonlara görədir, boş torpaq və sahil hexagonları da daxildir. Kvantillər `NaN` olmayan hexagonlar üzrə hesablanıb.

| Kateqoriya | Ən yaxın, median dəq | p25 | p75 | p90 | ≤5 dəq % | ≤10 dəq % | ≤15 dəq % | 15 dəqiqədə orta say | >60 dəq / NaN % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 28.4 | 16.0 | 44.6 | 53.8 | 0.1 | 0.5 | 1.1 | 0.01 | 95.0 |
| Avtobus dayanacağı | 24.0 | 11.4 | 41.4 | 55.5 | 3.7 | 8.2 | 12.3 | 1.06 | 62.7 |
| Məktəb | 26.7 | 13.7 | 44.7 | 62.4 | 3.0 | 7.7 | 12.4 | 0.44 | 55.2 |
| Bağça | 28.4 | 15.7 | 44.8 | 57.6 | 1.7 | 5.0 | 8.6 | 0.26 | 63.8 |
| Market | 17.1 | 7.3 | 33.9 | 52.1 | 7.2 | 14.2 | 19.5 | 2.37 | 57.3 |
| Aptek | 26.7 | 14.3 | 41.5 | 54.2 | 1.8 | 5.2 | 8.8 | 0.37 | 67.0 |
| Poliklinika / xəstəxana | 29.0 | 15.6 | 45.9 | 59.3 | 2.2 | 5.4 | 9.0 | 0.54 | 62.5 |
| Park / bağ | 21.6 | 10.7 | 37.8 | 55.0 | 4.8 | 10.3 | 15.7 | 0.95 | 56.2 |
| Park ≥0.5 ha | 26.1 | 13.7 | 42.2 | 56.6 | 2.9 | 6.6 | 10.7 | 0.33 | 61.7 |

### Rayonlar üzrə median dəqiqə (poliqonu tam olan OSM rayonları)

| Rayon | Hexagon | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 6,352 | 32.8 | 11.9 | 14.3 | 19.6 | 7.9 | 17.8 | 18.4 | 15.6 | 24.7 |
| Nizami rayonu | 1,245 | 20.4 | 5.0 | 8.7 | 12.2 | 7.5 | 11.5 | 9.2 | 5.2 | 8.8 |
| Nərimanov rayonu | 1,347 | 18.2 | 5.3 | 8.8 | 14.8 | 7.6 | 12.1 | 8.2 | 5.4 | 8.2 |
| Nəsimi rayonu | 644 | 12.2 | 3.0 | 4.5 | 6.0 | 3.2 | 4.9 | 3.1 | 3.2 | 4.5 |
| Pirallahı rayonu | 6,160 | nan | 38.7 | 23.6 | 26.6 | 18.8 | 26.9 | 19.9 | 17.0 | 20.3 |
| Qaradağ rayonu | 66,275 | 48.2 | 35.1 | 40.5 | 41.9 | 36.8 | 42.1 | 41.2 | 36.7 | 39.6 |
| Sabunçu rayonu | 14,355 | 43.5 | 23.9 | 18.9 | 25.0 | 11.1 | 22.4 | 22.4 | 15.8 | 20.4 |
| Suraxanı rayonu | 8,347 | 50.2 | 19.6 | 19.9 | 23.6 | 11.6 | 24.6 | 27.2 | 19.2 | 27.1 |
| Səbail rayonu | 2,278 | 37.2 | 9.1 | 14.6 | 17.8 | 11.1 | 18.8 | 15.5 | 8.3 | 10.6 |
| Xətai rayonu | 2,262 | 31.1 | 5.2 | 8.9 | 14.9 | 5.9 | 16.1 | 10.1 | 6.3 | 8.7 |
| Xəzər rayonu | 20,817 | nan | 30.7 | 27.5 | 29.5 | 17.9 | 33.0 | 32.5 | 21.9 | 24.9 |
| Yasamal rayonu | 1,007 | 15.8 | 3.6 | 6.0 | 9.3 | 4.2 | 7.3 | 4.9 | 4.3 | 7.7 |
| *Abşeron rayonu (bütün)* | 120,652 | 52.1 | 26.6 | 38.7 | 33.7 | 24.4 | 27.6 | 39.2 | 27.5 | 34.0 |
| *Bakı (bütün)* | 132,545 | 27.8 | 23.3 | 23.9 | 27.2 | 15.7 | 26.5 | 26.3 | 20.1 | 24.3 |

### Nümunə nöqtələr

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon. Hücrələrdə: ən yaxına dəqiqə / 15 dəqiqədə say.

| Yer | h3_id | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---|---|---|---|---|---|---|---|---|---|
| 28 May m/st | `8a2ce581892ffff` | 0.8 / 2 | 0.7 / 47 | 5.6 / 17 | 9.6 / 7 | 3.0 / 52 | 3.7 / 16 | 3.3 / 43 | 2.7 / 31 | 3.3 / 10 |
| Koroğlu m/st | `8a2ce58e58affff` | 10.5 / 1 | 2.7 / 22 | 13.3 / 1 | 21.5 / 0 | 5.3 / 1 | 2.7 / 1 | 14.7 / 1 | 2.2 / 6 | 2.2 / 2 |
| Əhmədli m/st | `8a2ce58e3c5ffff` | 3.7 / 1 | 3.7 / 23 | 7.2 / 13 | 2.2 / 10 | 1.1 / 35 | 7.2 / 1 | 4.2 / 12 | 2.1 / 13 | 2.1 / 4 |
| Nəriman Nərimanov m/st | `8a2ce580a52ffff` | 1.7 / 1 | 1.4 / 39 | 5.4 / 11 | 5.4 / 8 | 2.3 / 43 | 0.8 / 26 | 2.7 / 51 | 0.9 / 18 | 0.9 / 6 |
| İçərişəhər m/st | `8a2ce581e94ffff` | 0.3 / 1 | 0.6 / 28 | 1.0 / 18 | 4.9 / 2 | 1.0 / 29 | 0.8 / 13 | 3.9 / 28 | 1.9 / 53 | 3.4 / 20 |
| Avtovağzal m/st | `8a2ce58054c7fff` | 1.5 / 1 | 3.7 / 27 | 5.6 / 1 | 6.9 / 1 | 5.5 / 17 | 5.8 / 7 | 6.3 / 4 | 0.2 / 4 | 0.2 / 2 |
| Binəqədi qəs. | `8a2ce582b857fff` | — / 0 | 0.4 / 15 | 2.3 / 6 | 3.9 / 1 | 0.4 / 50 | 1.8 / 8 | 10.8 / 2 | 9.0 / 3 | 9.1 / 1 |
| Masazır qəs. | `8a2ce5821b0ffff` | — / 0 | 17.9 / 0 | 6.3 / 3 | 2.4 / 2 | 0.6 / 29 | 16.0 / 0 | 9.1 / 1 | 14.2 / 1 | 26.0 / 0 |
| Mərdəkan qəs. | `8a2ce5baaca7fff` | — / 0 | 14.2 / 1 | 0.8 / 4 | 7.0 / 1 | 5.1 / 21 | 12.5 / 3 | 3.0 / 12 | 6.9 / 16 | 6.9 / 3 |
| Bilgəh qəs. | `8a2ce5b320cffff` | — / 0 | 6.3 / 2 | 16.9 / 0 | 16.4 / 0 | 6.1 / 5 | 5.2 / 1 | 6.9 / 1 | 5.7 / 4 | 5.7 / 4 |
| Buzovna qəs. | `8a2ce5ba1baffff` | — / 0 | 5.9 / 7 | 3.9 / 6 | 4.4 / 3 | 2.6 / 33 | 4.8 / 10 | 4.8 / 5 | 4.7 / 13 | 5.2 / 11 |
| Zabrat qəs. | `8a2ce584258ffff` | — / 0 | 0.9 / 13 | 5.5 / 2 | 9.0 / 1 | 1.2 / 28 | 4.1 / 4 | 4.8 / 3 | 0.3 / 9 | 0.3 / 2 |

## 4. Məhdudiyyətlər

- OSM-də `sidewalk` demək olar ki, yoxdur (99.8% boş). Şəbəkə yol oxları üzərində qurulub, səki və yeraltı keçidlər ayrıca modelləşdirilməyib.
- Obyektin node-a bağlanma məsafəsi vaxta əlavə olunmur, yalnız hexagon tərəfindəki bağlanma məsafəsi əlavə olunur. Şəbəkədən uzaq obyektlərdə vaxt bir qədər az çıxa bilər.
- Metro stansiyası nöqtəsi platformanın mərkəzidir, girişlər istifadə olunmayıb. Ona görə real vaxt bir neçə dəqiqə fərqlənə bilər.
- Ən yaxın metronun adı (`metro_name`) Dijkstra-nın sələf massivindən tapılır: hexagonun node-una ən qısa yolun başladığı stansiya. Bir node-a bir neçə stansiya bağlanıbsa, adlar ` / ` ilə birləşdirilir.
- `park` kateqoriyasına kiçik həyət bağçaları da daxildir (01-data-audit). `park_large` yalnız sahəsi ≥0.5 ha olan poliqonları saxlayır, bal 4-cü mərhələdə buna görə hesablanır.

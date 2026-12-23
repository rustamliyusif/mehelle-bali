# 03 — Piyada əlçatanlığı (multi-source Dijkstra)

- Hesablama tarixi (UTC): 2026-12-23T20:02:10+00:00
- OSM mənbəyi: Geofabrik azerbaijan-latest (Wed, 23 Dec 2026 00:22:15 GMT)
- Grid: `data/processed/h3_grid.parquet`, 253,197 hexagon (res 10)
- Çıxış: `data/processed/03_access.parquet` (`h3_id` ilə grid-ə birləşir)

## 1. Metod

1. **Şəbəkə:** `azerbaijan-latest.osm.pbf`-dən OSMnx `walk` filtri ilə seçilmiş yollar (sərhəd + 0.05° bufer), osmium ilə birbaşa `scipy.sparse` CSR qrafına çevrilib (node indeksi int32, çəki float32), ən böyük əlaqəli komponent saxlanılıb. Hexagon və obyektlər OSMnx `simplify` qaydası ilə seçilən node-lara (kəsişmə və dalan nöqtələri) bağlanır. Filtr OSMnx-in `walk` şəbəkə tipindən götürülüb:

   `["highway"]["area"!~"yes"]["access"!~"private"]["highway"!~"abandoned|bus_guideway|construction|cycleway|motor|no|planned|platform|proposed|raceway|razed|rest_area|services"]["foot"!~"no"]["service"!~"private"]["sidewalk"!~"separate"]["sidewalk:both"!~"separate"]["sidewalk:left"!~"separate"]["sidewalk:right"!~"separate"]`

   Nəticədə ən böyük əlaqəli komponent saxlanılıb: 677,384 node, 723,269 kənar, 23,260 km. Şəbəkə yönsüzdür, çünki piyada üçün birtərəfli hərəkət nəzərə alınmır.
2. **Vaxt:** düz yolda kənar çəkisi `uzunluq / 80 m/dəq` (4.8 km/s). Svetofor və keçid gözləmələri nəzərə alınmır.
   **Yoxuş:** hər parçanın vaxtı Tobler funksiyası ilə yamaca görə düzəldilir, gediş və qayıdışın ortası götürülür. Relyef Copernicus DEM GLO-90-dır. SRTM 30 m ilə yoxlama: metroya vaxt hexagonların 99.94%-ində 1 dəqiqədən az fərqlənir (maks. 1.6 dəq).
3. **Obyektlərin şəbəkəyə bağlanması:**
   - Nöqtə obyekt ən yaxın node-a bağlanır.
   - Poliqon obyekt (park, məktəb həyəti və s.) 20 m buferi daxilindəki bütün node-lara bağlanır. Belə node yoxdursa, daxili nöqtəyə ən yaxın node götürülür. Bu, böyük parkların girişini təqribən verir.
   - Eyni kateqoriyalı poliqonun içindəki nöqtə dublikat sayılıb çıxarılır.
   - Şəbəkədən 500 m-dən uzaq olan obyektlər istifadə olunmur.
   - Metroya vaxt stansiyanın işləyən girişlərindən hesablanır (`pipeline/metro.py`): 109 giriş, 26 stansiya. Bağlı, tikilən və ya işləməyən stansiyaya aid 1 giriş çıxarılıb (n3761662562 Avtovağzal). Girişi olmayan stansiyada mərkəz nöqtəsi qalır (belə stansiya yoxdur). Siyahı: `data/processed/metro_points.parquet`.
   - Tikilən stansiyalar çıxarılıb. Eyni adlı stansiyalar (məsələn, Memar Əcəmi) bir obyekt sayılır.
4. **Ən yaxın obyekt:** hər kateqoriya üçün bütün mənbə node-larından bir multi-source Dijkstra (`scipy.sparse.csgraph.dijkstra`, `min_only=True`, limit 60 dəq). Hexagon mərkəzi ən yaxın node-a bağlanır və nəticəyə mərkəzdən o node-a qədər düz xətt üzrə yol vaxtı (`snap_m / 80`) əlavə olunur. 60 dəqiqədən uzaq olanlar `NaN` yazılır.
5. **5/10/15 dəqiqədə obyekt sayı:** hər obyekt üçün öz node-larından 15 dəqiqə limitli Dijkstra işlədilir və obyekt həddə çatdığı hexagon node-larında sayılır. Sayda bağlanma məsafəsi nəzərə alınmır: hədd hexagonun node-unda yoxlanır.
6. **Sütunlar:** `h3_id`, `snap_m` (mərkəzdən node-a, m), sonra hər kateqoriya üçün `{cat}_min`, `{cat}_n5`, `{cat}_n10`, `{cat}_n15`.

## 2. İstifadə olunan obyektlər

Obyektlər `data/raw/poi/*.parquet`-dən oxunur: OSM üstəgəl OSM-də olmayan Overture Maps POI-ləri (`01b_overture.py`, docs/11-overture.md) və yoxlanmış əlavə obyektlər (`22_enrich_poi.py`, docs/18-bal-yenilenmesi.md).

| Kateqoriya | Xam | o cümlədən Overture | Dublikat (poliqon içində nöqtə) | Çıxarılan (metro: tikinti/giriş; park: sahə həddi) | Şəbəkədən uzaq | İstifadə olunan | o cümlədən Overture | o cümlədən əlavə mənbələr |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 34 | 0 | 0 | 7 | 0 | 26 | 0 | 0 |
| Avtobus dayanacağı | 1,937 | 2 | 0 | — | 13 | 1,924 | 2 | 5 |
| Məktəb | 833 | 182 | 86 | — | 4 | 743 | 173 | 13 |
| Bağça | 571 | 70 | 32 | — | 1 | 538 | 70 | 83 |
| Market | 4,155 | 63 | 24 | — | 9 | 4,122 | 62 | 59 |
| Aptek | 625 | 26 | 1 | — | 1 | 623 | 26 | 14 |
| Poliklinika / xəstəxana | 1,088 | 230 | 100 | — | 7 | 981 | 220 | 34 |
| Park / bağ | 1,641 | 84 | 30 | — | 17 | 1,594 | 59 | 9 |
| Park ≥0.5 ha | 1,641 | 84 | 0 | 1117 | 3 | 521 | 0 | 0 |

Hexagon mərkəzindən ən yaxın node-a məsafə: median 796 m, p90 4751 m. 66.1% hexagon node-dan 300 m-dən uzaqdır: bunlar dəniz sahili, boş torpaq və ya OSM-də yolu olmayan sahələrdir.

## 3. Nümunə statistika (bütün hexagonlar)

Faizlər bütün hexagonlara görədir, boş torpaq və sahil hexagonları da daxildir. Kvantillər `NaN` olmayan hexagonlar üzrə hesablanıb.

| Kateqoriya | Ən yaxın, median dəq | p25 | p75 | p90 | ≤5 dəq % | ≤10 dəq % | ≤15 dəq % | 15 dəqiqədə orta say | >60 dəq / NaN % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 27.1 | 14.3 | 43.7 | 53.6 | 0.2 | 0.7 | 1.3 | 0.02 | 95.0 |
| Avtobus dayanacağı | 23.5 | 11.2 | 41.0 | 55.3 | 3.8 | 8.3 | 12.4 | 1.06 | 62.9 |
| Məktəb | 27.0 | 13.9 | 44.9 | 62.6 | 2.9 | 7.5 | 12.2 | 0.42 | 55.2 |
| Bağça | 28.5 | 15.8 | 45.1 | 57.7 | 1.8 | 5.1 | 8.6 | 0.30 | 63.2 |
| Market | 17.2 | 7.4 | 33.9 | 52.1 | 7.1 | 14.0 | 19.3 | 2.35 | 57.5 |
| Aptek | 26.8 | 14.3 | 41.6 | 54.1 | 1.9 | 5.2 | 8.7 | 0.37 | 67.2 |
| Poliklinika / xəstəxana | 29.1 | 15.7 | 45.7 | 59.3 | 2.2 | 5.4 | 8.9 | 0.54 | 62.4 |
| Park / bağ | 21.7 | 10.7 | 38.1 | 55.2 | 4.8 | 10.2 | 15.6 | 0.93 | 56.3 |
| Park ≥0.5 ha | 26.2 | 13.7 | 42.3 | 56.7 | 2.9 | 6.6 | 10.6 | 0.33 | 61.9 |

### Rayonlar üzrə median dəqiqə (poliqonu tam olan OSM rayonları)

| Rayon | Hexagon | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 6,352 | 31.1 | 12.0 | 14.8 | 19.8 | 8.0 | 18.0 | 18.6 | 15.9 | 25.0 |
| Nizami rayonu | 1,245 | 18.0 | 5.1 | 9.1 | 11.9 | 7.5 | 11.5 | 9.2 | 5.3 | 8.9 |
| Nərimanov rayonu | 1,347 | 16.3 | 5.3 | 8.8 | 10.0 | 7.6 | 11.9 | 8.3 | 5.3 | 8.2 |
| Nəsimi rayonu | 644 | 10.6 | 3.0 | 4.3 | 5.0 | 3.1 | 4.9 | 3.1 | 3.2 | 4.6 |
| Pirallahı rayonu | 6,160 | nan | 38.9 | 23.6 | 26.7 | 18.9 | 26.9 | 19.9 | 17.1 | 20.5 |
| Qaradağ rayonu | 66,275 | 48.2 | 35.1 | 40.8 | 42.3 | 36.7 | 42.5 | 41.7 | 37.1 | 39.7 |
| Sabunçu rayonu | 14,355 | 42.0 | 21.1 | 19.0 | 25.1 | 11.2 | 22.5 | 22.4 | 15.7 | 20.5 |
| Suraxanı rayonu | 8,347 | 50.1 | 19.7 | 20.0 | 23.8 | 11.7 | 24.7 | 27.4 | 19.2 | 27.2 |
| Səbail rayonu | 2,278 | 39.1 | 9.7 | 15.0 | 17.9 | 11.5 | 19.1 | 16.2 | 8.4 | 11.1 |
| Xətai rayonu | 2,262 | 30.3 | 5.3 | 9.0 | 13.4 | 5.8 | 16.4 | 10.3 | 6.4 | 8.9 |
| Xəzər rayonu | 20,817 | nan | 30.7 | 27.6 | 30.9 | 18.0 | 32.9 | 32.6 | 22.0 | 24.9 |
| Yasamal rayonu | 1,007 | 14.4 | 3.7 | 6.3 | 8.5 | 4.2 | 7.4 | 4.9 | 4.5 | 7.9 |
| *Abşeron rayonu (bütün)* | 120,652 | 49.2 | 26.8 | 39.1 | 33.9 | 24.6 | 27.8 | 39.6 | 27.7 | 34.3 |
| *Bakı (bütün)* | 132,545 | 26.6 | 22.7 | 24.1 | 27.3 | 15.8 | 26.6 | 26.3 | 20.2 | 24.3 |

### Nümunə nöqtələr

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon. Hücrələrdə: ən yaxına dəqiqə / 15 dəqiqədə say.

| Yer | h3_id | Metro | Avtobus dayanacağı | Məktəb | Bağça | Market | Aptek | Poliklinika / xəstəxana | Park / bağ | Park ≥0.5 ha |
|---|---|---|---|---|---|---|---|---|---|---|
| 28 May m/st | `8a2ce581892ffff` | 0.3 / 2 | 0.7 / 47 | 5.7 / 19 | 7.7 / 12 | 3.1 / 53 | 3.8 / 17 | 3.5 / 44 | 2.7 / 29 | 3.3 / 10 |
| Koroğlu m/st | `8a2ce58e58affff` | 0.5 / 1 | 2.7 / 23 | 20.3 / 0 | 21.6 / 0 | 5.3 / 2 | 2.7 / 1 | 14.7 / 1 | 2.2 / 6 | 2.2 / 2 |
| Əhmədli m/st | `8a2ce58e3c5ffff` | 1.8 / 1 | 3.7 / 23 | 7.3 / 13 | 2.3 / 10 | 1.1 / 36 | 7.3 / 2 | 4.2 / 12 | 2.1 / 13 | 2.1 / 4 |
| Nəriman Nərimanov m/st | `8a2ce580a52ffff` | 1.2 / 1 | 1.5 / 39 | 5.4 / 14 | 4.2 / 16 | 2.3 / 47 | 0.8 / 27 | 2.7 / 55 | 0.9 / 19 | 0.9 / 6 |
| İçərişəhər m/st | `8a2ce581e94ffff` | 0.1 / 1 | 0.6 / 26 | 1.0 / 14 | 1.0 / 4 | 1.0 / 28 | 0.8 / 14 | 4.0 / 30 | 2.0 / 49 | 3.5 / 19 |
| Avtovağzal m/st | `8a2ce58054c7fff` | 0.9 / 1 | 3.7 / 28 | 6.0 / 1 | 7.0 / 1 | 5.6 / 17 | 5.8 / 7 | 6.3 / 4 | 0.2 / 4 | 0.2 / 2 |
| Binəqədi qəs. | `8a2ce582b857fff` | — / 0 | 0.4 / 15 | 2.3 / 6 | 3.9 / 1 | 0.4 / 49 | 1.8 / 9 | 10.8 / 3 | 9.1 / 3 | 9.1 / 1 |
| Masazır qəs. | `8a2ce5821b0ffff` | — / 0 | 18.7 / 0 | 6.5 / 3 | 2.5 / 2 | 0.6 / 27 | 16.4 / 0 | 9.4 / 1 | 14.7 / 1 | 26.8 / 0 |
| Mərdəkan qəs. | `8a2ce5baaca7fff` | — / 0 | 14.3 / 1 | 0.8 / 4 | 7.0 / 2 | 5.1 / 21 | 12.5 / 3 | 3.0 / 12 | 7.0 / 16 | 7.0 / 3 |
| Bilgəh qəs. | `8a2ce5b320cffff` | — / 0 | 6.3 / 2 | 17.1 / 0 | 16.6 / 0 | 6.1 / 5 | 5.3 / 1 | 6.9 / 1 | 5.8 / 4 | 5.8 / 4 |
| Buzovna qəs. | `8a2ce5ba1baffff` | — / 0 | 5.9 / 6 | 3.9 / 5 | 4.4 / 3 | 2.6 / 31 | 4.8 / 10 | 4.8 / 5 | 4.8 / 13 | 5.3 / 11 |
| Zabrat qəs. | `8a2ce584258ffff` | — / 0 | 0.9 / 13 | 5.5 / 2 | 9.0 / 1 | 1.2 / 28 | 4.1 / 4 | 4.8 / 3 | 0.3 / 9 | 0.3 / 2 |

## 4. Məhdudiyyətlər

- OSM-də `sidewalk` demək olar ki, yoxdur (99.8% boş). Şəbəkə yol oxları üzərində qurulub, səki və yeraltı keçidlər ayrıca modelləşdirilməyib.
- Obyektin node-a bağlanma məsafəsi vaxta əlavə olunmur, yalnız hexagon tərəfindəki bağlanma məsafəsi əlavə olunur. Şəbəkədən uzaq obyektlərdə vaxt bir qədər az çıxa bilər.
- Metroya vaxt girişə qədərdir. Girişdən platformaya enmə vaxtı əlavə olunmayıb.
- Ən yaxın metronun adı (`metro_name`) Dijkstra-nın sələf massivindən tapılır: hexagonun node-una ən qısa yolun başladığı stansiya. Bir node-a bir neçə stansiya bağlanıbsa, adlar ` / ` ilə birləşdirilir.
- `park` kateqoriyasına kiçik həyət bağçaları da daxildir (01-data-audit). `park_large` yalnız sahəsi ≥0.5 ha olan poliqonları saxlayır, bal 4-cü mərhələdə buna görə hesablanır.

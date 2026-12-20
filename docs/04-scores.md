# 04 — Komponent balları

- Hesablama tarixi (UTC): 2026-12-19T17:00:07+00:00
- Giriş: `data/processed/h3_grid.parquet`, `data/processed/03_access.parquet`, `data/raw/*.parquet`
- Hədlər: `pipeline/config.yaml`
- Çıxış: `data/processed/04_scores.parquet` (`h3_id` ilə birləşir)

## 1. Yaşayış maskası

1. **Əsas şərt.** Hexagonun içində ən azı **5 bina** varsa (binanın daxili nöqtəsinə görə) və ya `landuse=residential` poliqonları hexagon sahəsinin ən azı **5%**-ni örtürsə.
2. **İstisna.** `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` sahənin ≥10%-ni örtür, yaşayış landuse payından böyükdür və hexagonda heç bir yaşayış tipli bina (`building=house|apartments|residential|detached|dormitory|terrace|semidetached_house|bungalow`) yoxdursa, hexagon yaşayış sayılmır.

Qalan hexagonlarda bütün ballar `null` saxlanılır, yalnız `is_residential=false` yazılır. Bakıda binaların 70%-i `building=yes`-dir, ona görə istisna yalnız açıq yaşayış tag-ı olan binalarla ləğv olunur.

| | Hexagon | % |
|---|---:|---:|
| Bina şərti | 1,849 | 10.2 |
| landuse şərti | 6,689 | 36.9 |
| Əsas şərt (ən azı biri) | 7,245 | 40.0 |
| Qeyri-yaşayış landuse istisnası | 352 | 1.9 |
| **Yaşayış** | 6,893 | 38.0 |
| Yaşayış deyil | 11,228 | 62.0 |

Ərazi üzrə: Abşeron rayonu: 1,095 / 4,018 (27.3%); Bakı: 5,798 / 14,103 (41.1%).
OSM-də bina örtüyü zəifdir (01-data-audit), ona görə binası xəritələnməmiş real yaşayış yerləri maskadan kənarda qala bilər.

## 2. Normallaşdırma (mütləq hədlər, piecewise linear)

Vaxt balı: `t ≤ tam` → 100, `t ≥ sıfır` → 0, aralıqda xətti. 60 dəqiqədən uzaq (`NaN`) olan hexagon 0 alır.

| Komponent | Giriş | Qayda |
|---|---|---|
| Metro | `metro_min` | ≤5 dəq → 100, ≥30 dəq → 0 |
| Avtobus | `bus_stop_min` | ≤3 dəq → 100, ≥15 dəq → 0 |
| **Nəqliyyat** | metro, avtobus | max(metro, avtobus × 0.8) |
| Məktəb, bağça (hər biri) | `*_min`, `*_n15` | vaxt (≤5→100, ≥20→0) × 0.7 + 15 dəqiqədəki say (0→0, ≥3→100) × 0.3 |
| **Təhsil** | məktəb, bağça | ortalama |
| **Gündəlik ehtiyac** | `market_min`, `pharmacy_min`, `clinic_min` | hər birinin vaxt balı (≤5→100, ≥20→0), ortalama |
| **Yaşıllıq (park)** | `park_large_min` | yalnız ≥0.5 ha parklar; ≤5→100, ≥20→0 |
| **Səs-küy** | `noise_dist_m` | hexagon mərkəzindən `highway=motorway|trunk|primary` və `railway=rail|light_rail` xəttinə ən qısa düz məsafə; ≤50 m → 0, ≥300 m → 100 |

Səs-küy üçün 3,065 yol seqmenti və 767 rels seqmenti istifadə olunub, `tunnel=yes` olanlar çıxarılıb.
Nəqliyyat: metrosu olmayan ərazilər avtobusla ən çox 80 bal ala bilər. Əmsal `config.yaml`-da `scores.transport.bus_factor`-dadır.
İstilik (LST) və NDVI 5-ci mərhələdə əlavə olunacaq.

## 3. Paylanma (yalnız yaşayış hexagonları)

Yaşayış hexagonu: 6,893. Son beş sütun hər bal aralığına düşən hexagonların faizidir.

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | 24.1 | 0 | 0 | 0 | 52 | 79 | 53.0 | 0.4 | 61% | 9% | 10% | 18% | 2% |
| Təhsil | 33.4 | 0 | 0 | 26 | 62 | 86 | 31.9 | 2.9 | 46% | 16% | 12% | 12% | 14% |
| Gündəlik ehtiyac | 44.1 | 0 | 19 | 39 | 68 | 92 | 10.8 | 4.1 | 26% | 24% | 17% | 15% | 18% |
| Yaşıllıq (park) | 34.2 | 0 | 0 | 13 | 71 | 100 | 45.3 | 11.8 | 52% | 9% | 9% | 9% | 21% |
| Səs-küy | 82.4 | 15 | 86 | 100 | 100 | 100 | 6.4 | 72.4 | 11% | 5% | 4% | 4% | 76% |

### Alt ballar

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 5.9 | 0 | 0 | 0 | 0 | 9 | 89.3 | 0.4 | 91% | 2% | 3% | 3% | 2% |
| Avtobus | 29.3 | 0 | 0 | 0 | 63 | 96 | 53.3 | 8.4 | 60% | 7% | 8% | 8% | 18% |
| Məktəb | 39.3 | 0 | 0 | 36 | 77 | 96 | 35.1 | 8.4 | 46% | 6% | 12% | 15% | 20% |
| Bağça | 27.6 | 0 | 0 | 0 | 58 | 86 | 50.0 | 4.9 | 60% | 6% | 10% | 12% | 12% |
| Market | 69.4 | 0 | 45 | 85 | 100 | 100 | 11.1 | 34.6 | 16% | 7% | 10% | 13% | 54% |
| Aptek | 32.2 | 0 | 0 | 8 | 67 | 98 | 47.3 | 9.1 | 55% | 8% | 9% | 10% | 18% |
| Poliklinika | 30.7 | 0 | 0 | 1 | 64 | 99 | 49.8 | 10.0 | 57% | 8% | 8% | 9% | 18% |

### Rayonlar üzrə median bal (yaşayış hexagonları)

| Rayon | Hexagon | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 562 | 45 | 40 | 54 | 0 | 100 |
| Nizami rayonu | 110 | 77 | 87 | 84 | 91 | 97 |
| Nərimanov rayonu | 106 | 78 | 75 | 90 | 94 | 52 |
| Nəsimi rayonu | 88 | 80 | 86 | 100 | 100 | 44 |
| Yasamal rayonu | 117 | 80 | 77 | 94 | 87 | 53 |
| *Abşeron rayonu (bütün)* | 1,095 | 1 | 25 | 36 | 0 | 100 |
| *Bakı (bütün)* | 5,798 | 0 | 26 | 40 | 23 | 100 |

## 4. Nümunə ünvanlar

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.

| Yer | Koordinat | h3_id | Yaşayış | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy | İzah |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 28 May m/st | 40.3799, 49.8486 | `892ce581893ffff` | bəli | 100 | 88 | 100 | 100 | 0 | metro 4 dəq, avtobus 2 dəq, park ≥0.5 ha 3 dəq, magistral/rels 34 m |
| Nəriman Nərimanov m/st | 40.4028, 49.8706 | `892ce580a53ffff` | bəli | 100 | 98 | 100 | 100 | 100 | metro 3 dəq, avtobus 2 dəq, park ≥0.5 ha 0 dəq, magistral/rels 437 m |
| Əhmədli m/st | 40.3856, 49.9539 | `892ce58e3c7ffff` | bəli | 100 | 90 | 94 | 100 | 8 | metro 5 dəq, avtobus 3 dəq, park ≥0.5 ha 3 dəq, magistral/rels 69 m |
| Binəqədi qəs. | 40.4679, 49.8280 | `892ce582b87ffff` | bəli | 80 | 89 | 84 | 80 | 100 | metro 60+ dəq, avtobus 2 dəq, park ≥0.5 ha 8 dəq, magistral/rels 691 m |
| Mərdəkan qəs. | 40.4936, 50.1495 | `892ce5baacbffff` | bəli | 22 | 82 | 94 | 100 | 100 | metro 60+ dəq, avtobus 12 dəq, park ≥0.5 ha 2 dəq, magistral/rels 359 m |
| Masazır qəs. | 40.4719, 49.7552 | `892ce5821b3ffff` | bəli | 0 | 80 | 81 | 0 | 100 | metro 60+ dəq, avtobus 16 dəq, park ≥0.5 ha 24 dəq, magistral/rels 1008 m |

## 5. Məhdudiyyətlər

- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.
- Bal BBBike kəsiyi ilə məhdud datadan hesablanıb (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.
- Yaşıllıq hələlik yalnız parka məsafədir. NDVI ilə 500 m radiusda yaşıllıq faizi 5-ci mərhələdə əlavə olunacaq.

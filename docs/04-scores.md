# 04 — Komponent balları

- Hesablama tarixi (UTC): 2026-12-19T14:18:46+00:00
- Giriş: `data/processed/h3_grid.parquet`, `data/processed/03_access.parquet`, `data/raw/*.parquet`
- Hədlər: `pipeline/config.yaml`
- Çıxış: `data/processed/04_scores.parquet` (`h3_id` ilə birləşir)

## 1. Yaşayış maskası

Hexagonun içində ən azı **5 bina** varsa (binanın daxili nöqtəsinə görə) və ya hexagon `landuse=residential` poliqonu ilə kəsişirsə, o "yaşayış" sayılır. Qalan hexagonlarda bütün ballar `null` saxlanılır, yalnız `is_residential=false` yazılır.

| | Hexagon | % |
|---|---:|---:|
| Bina şərti | 1,849 | 10.2 |
| landuse şərti | 7,200 | 39.7 |
| Hər iki şərt | 1,411 | 7.8 |
| **Yaşayış (ən azı biri)** | 7,638 | 42.1 |
| Yaşayış deyil | 10,483 | 57.9 |

Ərazi üzrə: Abşeron rayonu: 1,203 / 4,018 (29.9%); Bakı: 6,435 / 14,103 (45.6%).
OSM-də bina örtüyü zəifdir (01-data-audit), ona görə binası xəritələnməmiş real yaşayış yerləri maskadan kənarda qala bilər.

## 2. Normallaşdırma (mütləq hədlər, piecewise linear)

Vaxt balı: `t ≤ tam` → 100, `t ≥ sıfır` → 0, aralıqda xətti. 60 dəqiqədən uzaq (`NaN`) olan hexagon 0 alır.

| Komponent | Giriş | Qayda |
|---|---|---|
| Metro | `metro_min` | ≤5 dəq → 100, ≥30 dəq → 0 |
| Avtobus | `bus_stop_min` | ≤3 dəq → 100, ≥15 dəq → 0 |
| **Nəqliyyat** | metro, avtobus | çəkili ortalama: metro 0.5, bus_stop 0.5 |
| Məktəb, bağça (hər biri) | `*_min`, `*_n15` | vaxt (≤5→100, ≥20→0) × 0.7 + 15 dəqiqədəki say (0→0, ≥3→100) × 0.3 |
| **Təhsil** | məktəb, bağça | ortalama |
| **Gündəlik ehtiyac** | `market_min`, `pharmacy_min`, `clinic_min` | hər birinin vaxt balı (≤5→100, ≥20→0), ortalama |
| **Yaşıllıq (park)** | `park_large_min` | yalnız ≥0.5 ha parklar; ≤5→100, ≥20→0 |
| **Səs-küy** | `noise_dist_m` | hexagon mərkəzindən `highway=motorway|trunk|primary` və `railway=rail|light_rail` xəttinə ən qısa düz məsafə; ≤50 m → 0, ≥300 m → 100 |

Səs-küy üçün 3,065 yol seqmenti və 767 rels seqmenti istifadə olunub, `tunnel=yes` olanlar çıxarılıb.
Nəqliyyat komponentində metro ilə avtobusun necə birləşəcəyi açıq qoyulmuşdu. Bərabər çəkili ortalama seçilib, `config.yaml`-da `scores.transport.weights` ilə dəyişmək olar.
İstilik (LST) və NDVI 5-ci mərhələdə əlavə olunacaq.

## 3. Paylanma (yalnız yaşayış hexagonları)

Yaşayış hexagonu: 7,638. Son beş sütun hər bal aralığına düşən hexagonların faizidir.

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | 17.4 | 0 | 0 | 0 | 33 | 50 | 53.4 | 0.3 | 66% | 15% | 12% | 4% | 4% |
| Təhsil | 31.8 | 0 | 0 | 23 | 59 | 85 | 33.7 | 2.6 | 48% | 16% | 12% | 12% | 13% |
| Gündəlik ehtiyac | 42.1 | 0 | 16 | 36 | 67 | 90 | 12.4 | 3.8 | 29% | 25% | 16% | 14% | 16% |
| Yaşıllıq (park) | 33.3 | 0 | 0 | 11 | 69 | 100 | 46.3 | 11.3 | 53% | 9% | 9% | 9% | 20% |
| Səs-küy | 81.5 | 13 | 80 | 100 | 100 | 100 | 6.7 | 71.3 | 12% | 5% | 4% | 4% | 75% |

### Alt ballar

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 6.0 | 0 | 0 | 0 | 0 | 12 | 89.1 | 0.5 | 91% | 2% | 3% | 3% | 2% |
| Avtobus | 28.9 | 0 | 0 | 0 | 62 | 96 | 53.7 | 8.2 | 60% | 7% | 8% | 8% | 17% |
| Məktəb | 37.6 | 0 | 0 | 32 | 74 | 94 | 37.0 | 7.8 | 48% | 6% | 12% | 15% | 19% |
| Bağça | 26.1 | 0 | 0 | 0 | 54 | 84 | 52.0 | 4.5 | 62% | 6% | 10% | 11% | 11% |
| Market | 66.7 | 0 | 39 | 82 | 100 | 100 | 12.9 | 32.0 | 18% | 7% | 10% | 13% | 51% |
| Aptek | 30.3 | 0 | 0 | 1 | 64 | 96 | 49.6 | 8.4 | 57% | 8% | 9% | 10% | 17% |
| Poliklinika | 29.3 | 0 | 0 | 0 | 61 | 98 | 51.4 | 9.3 | 59% | 8% | 8% | 8% | 17% |

### Rayonlar üzrə median bal (yaşayış hexagonları)

| Rayon | Hexagon | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 614 | 29 | 38 | 52 | 0 | 100 |
| Nizami rayonu | 144 | 65 | 75 | 69 | 81 | 81 |
| Nərimanov rayonu | 140 | 66 | 65 | 85 | 90 | 52 |
| Nəsimi rayonu | 92 | 82 | 85 | 100 | 99 | 43 |
| Yasamal rayonu | 128 | 77 | 76 | 94 | 84 | 66 |
| *Abşeron rayonu (bütün)* | 1,203 | 0 | 22 | 34 | 0 | 100 |
| *Bakı (bütün)* | 6,435 | 0 | 23 | 36 | 21 | 100 |

## 4. Nümunə ünvanlar

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.

| Yer | Koordinat | h3_id | Yaşayış | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy | İzah |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 28 May m/st | 40.3799, 49.8486 | `892ce581893ffff` | bəli | 100 | 88 | 100 | 100 | 0 | metro 4 dəq, avtobus 2 dəq, park ≥0.5 ha 3 dəq, magistral/rels 34 m |
| Nəriman Nərimanov m/st | 40.4028, 49.8706 | `892ce580a53ffff` | bəli | 100 | 98 | 100 | 100 | 100 | metro 3 dəq, avtobus 2 dəq, park ≥0.5 ha 0 dəq, magistral/rels 437 m |
| Əhmədli m/st | 40.3856, 49.9539 | `892ce58e3c7ffff` | bəli | 100 | 90 | 94 | 100 | 8 | metro 5 dəq, avtobus 3 dəq, park ≥0.5 ha 3 dəq, magistral/rels 69 m |
| Binəqədi qəs. | 40.4679, 49.8280 | `892ce582b87ffff` | bəli | 50 | 89 | 84 | 80 | 100 | metro 60+ dəq, avtobus 2 dəq, park ≥0.5 ha 8 dəq, magistral/rels 691 m |
| Mərdəkan qəs. | 40.4936, 50.1495 | `892ce5baacbffff` | bəli | 14 | 82 | 94 | 100 | 100 | metro 60+ dəq, avtobus 12 dəq, park ≥0.5 ha 2 dəq, magistral/rels 359 m |
| Masazır qəs. | 40.4719, 49.7552 | `892ce5821b3ffff` | bəli | 0 | 80 | 81 | 0 | 100 | metro 60+ dəq, avtobus 16 dəq, park ≥0.5 ha 24 dəq, magistral/rels 1008 m |

## 5. Məhdudiyyətlər

- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.
- Bal BBBike kəsiyi ilə məhdud datadan hesablanıb (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.
- Yaşıllıq hələlik yalnız parka məsafədir. NDVI ilə 500 m radiusda yaşıllıq faizi 5-ci mərhələdə əlavə olunacaq.

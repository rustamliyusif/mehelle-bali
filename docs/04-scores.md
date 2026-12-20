# 04 — Komponent balları

- Hesablama tarixi (UTC): 2026-12-19T17:31:52+00:00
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

## 2. Normallaşdırma (məsafə azalması)

9-cu mərhələdən bəri plato (≤tam → 100) yoxdur, bal piyada vaxtı ilə davamlı azalır:

```
vaxt balı = 100 × exp(−t / τ)        t: piyada dəqiqə; 60 dəqiqədən uzaq (NaN) → 0
say balı  = 100 × (1 − exp(−n / k))   n: 15 dəqiqədə əlçatan obyekt sayı
qarışıq   = vaxt × 0.6 + say × 0.4
```

| Komponent | Giriş | τ | k | Qayda |
|---|---|---:|---:|---|
| Metro | `metro_min` | 12 | — | vaxt balı |
| Avtobus | `bus_stop_min` | 6 | — | vaxt balı |
| **Nəqliyyat** | metro, avtobus | | | max(metro, avtobus × 0.8) |
| Məktəb | `school_min`, `school_n15` | 8 | 3 | qarışıq |
| Bağça | `kindergarten_min`, `kindergarten_n15` | 8 | 3 | qarışıq |
| Market | `market_min`, `market_n15` | 5 | 8 | qarışıq |
| Aptek | `pharmacy_min`, `pharmacy_n15` | 6 | 3 | qarışıq |
| Poliklinika | `clinic_min` | 10 | — | yalnız vaxt balı |
| **Təhsil** | school, kindergarten | | | ortalama |
| **Gündəlik ehtiyac** | market, pharmacy, clinic | | | ortalama |
| **Yaşıllıq (park)** | `park_large_min` | 8 | — | yalnız ≥0.5 ha parklar, vaxt balı |
| **Səs-küy** | `noise_motorway_trunk_m` | 150 m | — | `highway=motorway / trunk` xəttinə düz məsafə, `100 × (1 − exp(−d / τ))` |
|  | `noise_primary_m` | 100 m | — | `highway=primary` xəttinə düz məsafə, `100 × (1 − exp(−d / τ))` |
|  | `noise_railway_m` | 120 m | — | `railway=rail / light_rail` xəttinə düz məsafə, `100 × (1 − exp(−d / τ))` |
| | | | | səs-küy = mənbələr üzrə ən aşağı bal; `noise_source` — həmin mənbə |

Nümunə: metro 5 dəq → 66, 12 dəq → 37, 30 dəq → 8; market sayı 8 → 63, 24 → 95.

Nümunə (səs-küy): motorway_trunk 50 m → 28, 150 m → 63, 300 m → 86; primary 50 m → 39, 150 m → 78, 300 m → 95; railway 50 m → 34, 150 m → 71, 300 m → 92.


Səs-küy mənbələri: motorway_trunk 809 seqment, primary 2,256 seqment, railway 767 seqment, `tunnel=yes` olanlar çıxarılıb.
Nəqliyyat: metrosu olmayan ərazilər avtobusla ən çox 80 bal ala bilər. Əmsal `config.yaml`-da `scores.transport.bus_factor`-dadır.
İstilik (LST) və NDVI 5-ci mərhələdədir.

## 3. Paylanma (yalnız yaşayış hexagonları)

Yaşayış hexagonu: 6,893. Son beş sütun hər bal aralığına düşən hexagonların faizidir.

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | 14.8 | 0 | 0 | 5 | 24 | 46 | 14.4 | 0.0 | 72% | 15% | 10% | 4% | 0% |
| Təhsil | 21.2 | 0 | 2 | 14 | 35 | 55 | 1.8 | 0.0 | 58% | 22% | 13% | 6% | 1% |
| Gündəlik ehtiyac | 25.9 | 2 | 7 | 21 | 40 | 59 | 1.4 | 0.0 | 49% | 26% | 16% | 8% | 1% |
| Yaşıllıq (park) | 20.6 | 0 | 2 | 10 | 31 | 58 | 2.3 | 0.0 | 64% | 16% | 10% | 6% | 4% |
| Səs-küy | 87.9 | 51 | 89 | 100 | 100 | 100 | 0.0 | 39.8 | 4% | 4% | 5% | 7% | 81% |

### Alt ballar

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 3.5 | 0 | 0 | 0 | 0 | 10 | 81.7 | 0.0 | 93% | 4% | 2% | 1% | 0% |
| Avtobus | 18.0 | 0 | 0 | 7 | 29 | 56 | 13.7 | 0.0 | 68% | 14% | 10% | 6% | 2% |
| Məktəb | 25.0 | 1 | 3 | 21 | 42 | 63 | 1.6 | 0.0 | 48% | 25% | 16% | 10% | 2% |
| Bağça | 17.4 | 0 | 1 | 5 | 31 | 52 | 10.6 | 0.0 | 62% | 21% | 10% | 6% | 1% |
| Market | 37.7 | 1 | 13 | 37 | 60 | 76 | 2.3 | 0.0 | 33% | 21% | 22% | 18% | 7% |
| Aptek | 17.6 | 0 | 0 | 3 | 32 | 55 | 13.9 | 0.0 | 66% | 15% | 12% | 6% | 1% |
| Poliklinika | 22.6 | 0 | 3 | 14 | 35 | 60 | 6.1 | 0.0 | 59% | 20% | 11% | 7% | 3% |

### Rayonlar üzrə median bal (yaşayış hexagonları)

| Rayon | Hexagon | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 562 | 20 | 22 | 30 | 7 | 97 |
| Nizami rayonu | 110 | 43 | 56 | 53 | 46 | 94 |
| Nərimanov rayonu | 106 | 45 | 50 | 59 | 48 | 81 |
| Nəsimi rayonu | 88 | 53 | 57 | 71 | 56 | 75 |
| Yasamal rayonu | 117 | 54 | 48 | 62 | 42 | 82 |
| *Abşeron rayonu (bütün)* | 1,095 | 7 | 14 | 19 | 4 | 100 |
| *Bakı (bütün)* | 5,798 | 5 | 15 | 21 | 13 | 100 |

## 4. Nümunə ünvanlar

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.

| Yer | Koordinat | h3_id | Yaşayış | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy | İzah |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 28 May m/st | 40.3799, 49.8486 | `892ce581893ffff` | bəli | 70 | 60 | 77 | 70 | 29 | metro 4 dəq, avtobus 2 dəq, park ≥0.5 ha 3 dəq, magistral/rels 34 m |
| Nəriman Nərimanov m/st | 40.4028, 49.8706 | `892ce580a53ffff` | bəli | 77 | 66 | 73 | 96 | 96 | metro 3 dəq, avtobus 2 dəq, park ≥0.5 ha 0 dəq, magistral/rels 437 m |
| Əhmədli m/st | 40.3856, 49.9539 | `892ce58e3c7ffff` | bəli | 66 | 62 | 52 | 71 | 50 | metro 5 dəq, avtobus 3 dəq, park ≥0.5 ha 3 dəq, magistral/rels 69 m |
| Binəqədi qəs. | 40.4679, 49.8280 | `892ce582b87ffff` | bəli | 59 | 56 | 61 | 37 | 100 | metro 60+ dəq, avtobus 2 dəq, park ≥0.5 ha 8 dəq, magistral/rels 691 m |
| Mərdəkan qəs. | 40.4936, 50.1495 | `892ce5baacbffff` | bəli | 11 | 52 | 65 | 78 | 97 | metro 60+ dəq, avtobus 12 dəq, park ≥0.5 ha 2 dəq, magistral/rels 359 m |
| Masazır qəs. | 40.4719, 49.7552 | `892ce5821b3ffff` | bəli | 6 | 45 | 51 | 5 | 100 | metro 60+ dəq, avtobus 16 dəq, park ≥0.5 ha 24 dəq, magistral/rels 1008 m |

## 5. Məhdudiyyətlər

- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.
- Bal BBBike kəsiyi ilə məhdud datadan hesablanıb (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.
- Yaşıllıq hələlik yalnız parka məsafədir. NDVI ilə 500 m radiusda yaşıllıq faizi 5-ci mərhələdə əlavə olunacaq.

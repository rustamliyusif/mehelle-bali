# 04 — Komponent balları

- Hesablama tarixi (UTC): 2026-12-22T19:37:48+00:00
- Giriş: `data/processed/h3_grid.parquet`, `data/processed/03_access.parquet`, `data/raw/*.parquet`
- Hədlər: `pipeline/config.yaml`
- Çıxış: `data/processed/04_scores.parquet` (`h3_id` ilə birləşir)

## 1. Yaşayış maskası

1. **Əsas şərt.** Hexagonun içində ən azı **5 bina** varsa (binanın daxili nöqtəsinə görə; OSM binaları üstəgəl OSM-də olmayan Overture binaları, docs/11-overture.md) və ya `landuse=residential` poliqonları hexagon sahəsinin ən azı **5%**-ni örtürsə.
2. **İstisna.** `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` sahənin ≥10%-ni örtür, yaşayış landuse payından böyükdür və hexagonda heç bir yaşayış tipli bina (`building=house|apartments|residential|detached|dormitory|terrace|semidetached_house|bungalow`) yoxdursa, hexagon yaşayış sayılmır.

Qalan hexagonlarda bütün ballar `null` saxlanılır, yalnız `is_residential=false` yazılır. Bakıda binaların 70%-i `building=yes`-dir, ona görə istisna yalnız açıq yaşayış tag-ı olan binalarla ləğv olunur.

| | Hexagon | % |
|---|---:|---:|
| Bina şərti | 8,328 | 23.0 |
| landuse şərti | 6,977 | 19.3 |
| Əsas şərt (ən azı biri) | 9,043 | 25.0 |
| Qeyri-yaşayış landuse istisnası | 1,104 | 3.1 |
| **Yaşayış** | 7,939 | 22.0 |
| Yaşayış deyil | 28,224 | 78.0 |

Ərazi üzrə: Abşeron rayonu: 1,234 / 17,246 (7.2%); Bakı: 6,705 / 18,917 (35.4%).
Binalar: OSM 39,522, Overture-dən əlavə 505,549. OSM-də bina örtüyü zəifdir (01-data-audit), Overture (Microsoft ML Buildings) bu boşluğun bir hissəsini doldurur.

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


Səs-küy mənbələri: motorway_trunk 852 seqment, primary 2,264 seqment, railway 947 seqment, `tunnel=yes` olanlar çıxarılıb.
Nəqliyyat: metrosu olmayan ərazilər avtobusla ən çox 80 bal ala bilər. Əmsal `config.yaml`-da `scores.transport.bus_factor`-dadır.
İstilik (LST) və NDVI 5-ci mərhələdədir.

## 3. Paylanma (yalnız yaşayış hexagonları)

Yaşayış hexagonu: 7,939. Son beş sütun hər bal aralığına düşən hexagonların faizidir.

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | 13.9 | 0 | 0 | 5 | 22 | 45 | 16.8 | 0.0 | 73% | 14% | 9% | 4% | 0% |
| Təhsil | 20.8 | 0 | 2 | 13 | 34 | 57 | 4.0 | 0.0 | 60% | 19% | 12% | 7% | 1% |
| Gündəlik ehtiyac | 23.8 | 1 | 5 | 18 | 38 | 58 | 3.7 | 0.0 | 54% | 23% | 14% | 8% | 1% |
| Yaşıllıq (park) | 19.5 | 0 | 2 | 9 | 29 | 57 | 5.4 | 0.0 | 67% | 15% | 9% | 5% | 4% |
| Səs-küy | 87.3 | 49 | 88 | 100 | 100 | 100 | 0.0 | 38.9 | 4% | 4% | 5% | 7% | 80% |

### Alt ballar

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 3.2 | 0 | 0 | 0 | 0 | 8 | 82.8 | 0.0 | 93% | 4% | 2% | 1% | 0% |
| Avtobus | 16.8 | 0 | 0 | 6 | 26 | 54 | 16.1 | 0.0 | 70% | 14% | 9% | 5% | 2% |
| Məktəb | 24.7 | 0 | 2 | 20 | 43 | 65 | 3.6 | 0.0 | 50% | 23% | 14% | 10% | 3% |
| Bağça | 16.9 | 0 | 0 | 4 | 29 | 53 | 13.6 | 0.0 | 64% | 19% | 10% | 6% | 1% |
| Market | 34.1 | 0 | 8 | 31 | 57 | 74 | 5.4 | 0.0 | 39% | 20% | 20% | 16% | 6% |
| Aptek | 15.9 | 0 | 0 | 2 | 28 | 53 | 19.0 | 0.0 | 69% | 14% | 10% | 6% | 1% |
| Poliklinika | 21.5 | 0 | 2 | 12 | 34 | 60 | 9.4 | 0.0 | 61% | 19% | 11% | 7% | 3% |

### Rayonlar üzrə median bal (yaşayış hexagonları)

| Rayon | Hexagon | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 609 | 19 | 23 | 29 | 7 | 97 |
| Nizami rayonu | 126 | 41 | 58 | 49 | 42 | 93 |
| Nərimanov rayonu | 127 | 41 | 58 | 60 | 47 | 83 |
| Nəsimi rayonu | 91 | 53 | 68 | 71 | 56 | 77 |
| Pirallahı rayonu | 156 | 0 | 2 | 3 | 18 | 100 |
| Qaradağ rayonu | 683 | 3 | 4 | 8 | 1 | 97 |
| Sabunçu rayonu | 1,606 | 2 | 11 | 16 | 10 | 100 |
| Suraxanı rayonu | 686 | 9 | 17 | 24 | 8 | 100 |
| Səbail rayonu | 235 | 20 | 19 | 20 | 27 | 97 |
| Xətai rayonu | 229 | 40 | 42 | 42 | 40 | 93 |
| Xəzər rayonu | 1,620 | 1 | 4 | 13 | 10 | 100 |
| Yasamal rayonu | 119 | 54 | 59 | 63 | 42 | 82 |
| *Abşeron rayonu (bütün)* | 1,234 | 5 | 13 | 16 | 3 | 100 |
| *Bakı (bütün)* | 6,705 | 4 | 13 | 18 | 11 | 99 |

## 4. Nümunə ünvanlar

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.

| Yer | Koordinat | h3_id | Yaşayış | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy | İzah |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 28 May m/st | 40.3799, 49.8486 | `892ce581893ffff` | bəli | 70 | 64 | 77 | 70 | 29 | metro 4 dəq, avtobus 2 dəq, park ≥0.5 ha 3 dəq, magistral/rels 34 m |
| Nəriman Nərimanov m/st | 40.4028, 49.8706 | `892ce580a53ffff` | bəli | 77 | 68 | 76 | 96 | 96 | metro 3 dəq, avtobus 2 dəq, park ≥0.5 ha 0 dəq, magistral/rels 437 m |
| Əhmədli m/st | 40.3856, 49.9539 | `892ce58e3c7ffff` | bəli | 66 | 69 | 52 | 71 | 50 | metro 5 dəq, avtobus 3 dəq, park ≥0.5 ha 3 dəq, magistral/rels 69 m |
| Binəqədi qəs. | 40.4679, 49.8280 | `892ce582b87ffff` | bəli | 59 | 57 | 61 | 37 | 100 | metro 60+ dəq, avtobus 2 dəq, park ≥0.5 ha 8 dəq, magistral/rels 691 m |
| Mərdəkan qəs. | 40.4936, 50.1495 | `892ce5baacbffff` | bəli | 11 | 52 | 65 | 78 | 97 | metro 60+ dəq, avtobus 12 dəq, park ≥0.5 ha 2 dəq, magistral/rels 359 m |
| Masazır qəs. | 40.4719, 49.7552 | `892ce5821b3ffff` | bəli | 6 | 52 | 51 | 5 | 100 | metro 60+ dəq, avtobus 16 dəq, park ≥0.5 ha 24 dəq, magistral/rels 1008 m |

## 5. Məhdudiyyətlər

- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.
- Bal BBBike kəsiyi ilə məhdud datadan hesablanıb (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.
- Yaşıllıq hələlik yalnız parka məsafədir. NDVI ilə 500 m radiusda yaşıllıq faizi 5-ci mərhələdə əlavə olunacaq.

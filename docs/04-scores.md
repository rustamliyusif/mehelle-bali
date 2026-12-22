# 04 — Komponent balları

- Hesablama tarixi (UTC): 2026-12-22T21:04:18+00:00
- Giriş: `data/processed/h3_grid.parquet`, `data/processed/03_access.parquet`, `data/raw/*.parquet`
- Hədlər: `pipeline/config.yaml`
- Çıxış: `data/processed/04_scores.parquet` (`h3_id` ilə birləşir)

## 1. Yaşayış maskası

Hədlər sahəyə görə verilib (bina/km², ha), ona görə hexagon ölçüsündən asılı deyil. Hazırkı hexagon 0.0159 km²-dir (res 10).

1. **Sıxlıq.** Hexagonda ən azı 1 bina var və 1-halqalı ətrafında (7 hexagon, 0.11 km²) ən azı **5 bina** var (45 bina/km²). Binalar: OSM üstəgəl OSM-də olmayan Overture binaları (docs/11-overture.md).
2. **Landuse.** Və ya `landuse=residential` hexagonun ən azı **0.55 ha**-nı örtür (hexagonun 35%-i).
3. **Qeyri-yaşayış istisnası.** `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` hexagonun ≥50%-ni örtür, yaşayış landuse payından böyükdür və hexagonda yaşayış tipli bina (`building=house|apartments|residential|detached|dormitory|terrace|semidetached_house|bungalow`) yoxdursa, hexagon çıxarılır.
4. **Təcrid süzgəci.** Qonşu hexagonlar klasterlərə birləşdirilir. Klaster yalnız bu şərtlərdən biri ödənəndə qalır: ≥50 bina; içində yaşayış landuse-u; ≥3 yaşayış tipli bina; OSM `place` nöqtəsindən ≤700 m məsafədə və ≥10 bina.
5. **Boşluq doldurma.** 6 qonşusundan ən azı 5-i yaşayış olan hexagon (həyət, küçə) da yaşayış sayılır, qeyri-yaşayış landuse-u üstün deyilsə.

Təcrid süzgəci 40 nümunənin peyk şəkli ilə yoxlanıb (docs/13-res10.md): kiçik, təsdiqlənməmiş klasterlər ferma, yarımstansiya, həbsxana və ya Overture-in boş torpaqda səhv tapdığı binalardır. Qalan hexagonlarda bütün ballar `null` saxlanılır, yalnız `is_residential=false` yazılır.

| | Hexagon | % |
|---|---:|---:|
| Sıxlıq şərti | 48,524 | 19.2 |
| landuse şərti | 39,120 | 15.5 |
| Əsas şərt (ən azı biri) | 52,875 | 20.9 |
| Qeyri-yaşayış landuse istisnası | 3,291 | 1.3 |
| Təcrid süzgəci ilə çıxan | 1,858 | 0.7 |
| Boşluq doldurma ilə əlavə olunan | 506 | 0.2 |
| **Yaşayış** | 48,232 | 19.0 |
| Yaşayış deyil | 204,965 | 81.0 |

Ərazi üzrə: Abşeron rayonu: 6,868 / 120,652 (5.7%); Bakı: 41,364 / 132,545 (31.2%).
Binalar: OSM 39,666, Overture-dən əlavə 506,196. OSM-də bina örtüyü zəifdir (01-data-audit), Overture (Microsoft ML Buildings) bu boşluğun bir hissəsini doldurur.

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

Yaşayış hexagonu: 48,232. Son beş sütun hər bal aralığına düşən hexagonların faizidir.

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | 15.7 | 0 | 0 | 6 | 26 | 48 | 13.8 | 0.0 | 70% | 16% | 10% | 4% | 0% |
| Təhsil | 22.9 | 1 | 2 | 16 | 38 | 60 | 1.9 | 0.0 | 56% | 21% | 13% | 8% | 2% |
| Gündəlik ehtiyac | 26.5 | 2 | 7 | 21 | 42 | 61 | 1.5 | 0.0 | 48% | 26% | 16% | 9% | 1% |
| Yaşıllıq (park) | 21.5 | 0 | 3 | 11 | 32 | 61 | 2.5 | 0.0 | 63% | 17% | 10% | 6% | 4% |
| Səs-küy | 86.9 | 49 | 86 | 99 | 100 | 100 | 0.0 | 37.2 | 4% | 4% | 5% | 8% | 79% |

### Alt ballar

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 3.9 | 0 | 0 | 0 | 0 | 14 | 79.7 | 0.0 | 92% | 5% | 2% | 1% | 0% |
| Avtobus | 18.9 | 0 | 1 | 8 | 31 | 58 | 13.0 | 0.0 | 66% | 15% | 10% | 6% | 3% |
| Məktəb | 27.1 | 1 | 3 | 22 | 47 | 67 | 1.7 | 0.0 | 45% | 24% | 16% | 11% | 3% |
| Bağça | 18.7 | 0 | 1 | 5 | 33 | 56 | 11.0 | 0.0 | 61% | 20% | 11% | 7% | 2% |
| Market | 37.7 | 1 | 12 | 37 | 61 | 76 | 2.5 | 0.0 | 33% | 20% | 21% | 19% | 7% |
| Aptek | 17.9 | 0 | 0 | 3 | 32 | 56 | 14.5 | 0.0 | 65% | 15% | 12% | 6% | 1% |
| Poliklinika | 23.9 | 1 | 4 | 15 | 38 | 63 | 6.5 | 0.0 | 57% | 20% | 12% | 8% | 4% |

### Rayonlar üzrə median bal (yaşayış hexagonları)

| Rayon | Hexagon | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 4,009 | 22 | 25 | 32 | 9 | 96 |
| Nizami rayonu | 998 | 42 | 49 | 44 | 38 | 86 |
| Nərimanov rayonu | 1,076 | 42 | 51 | 53 | 41 | 82 |
| Nəsimi rayonu | 610 | 53 | 68 | 71 | 57 | 75 |
| Pirallahı rayonu | 786 | 0 | 1 | 4 | 23 | 100 |
| Qaradağ rayonu | 3,101 | 7 | 13 | 12 | 4 | 95 |
| Sabunçu rayonu | 10,207 | 2 | 12 | 17 | 12 | 100 |
| Suraxanı rayonu | 3,957 | 12 | 23 | 30 | 10 | 100 |
| Səbail rayonu | 1,442 | 23 | 24 | 24 | 29 | 97 |
| Xətai rayonu | 1,628 | 42 | 43 | 43 | 42 | 91 |
| Xəzər rayonu | 9,825 | 1 | 6 | 15 | 13 | 100 |
| Yasamal rayonu | 871 | 50 | 58 | 63 | 42 | 80 |
| *Abşeron rayonu (bütün)* | 6,868 | 7 | 17 | 22 | 4 | 100 |
| *Bakı (bütün)* | 41,364 | 6 | 15 | 21 | 13 | 99 |

## 4. Nümunə ünvanlar

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.

| Yer | Koordinat | h3_id | Yaşayış | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy | İzah |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 28 May m/st | 40.3799, 49.8486 | `8a2ce581892ffff` | bəli | 94 | 62 | 72 | 66 | 61 | metro 1 dəq, avtobus 1 dəq, park ≥0.5 ha 3 dəq, magistral/rels 93 m |
| Nəriman Nərimanov m/st | 40.4028, 49.8706 | `8a2ce580a52ffff` | bəli | 87 | 69 | 82 | 89 | 96 | metro 2 dəq, avtobus 1 dəq, park ≥0.5 ha 1 dəq, magistral/rels 327 m |
| Əhmədli m/st | 40.3856, 49.9539 | `8a2ce58e3c5ffff` | bəli | 74 | 74 | 61 | 77 | 33 | metro 4 dəq, avtobus 4 dəq, park ≥0.5 ha 2 dəq, magistral/rels 39 m |
| Binəqədi qəs. | 40.4679, 49.8280 | `8a2ce582b857fff` | bəli | 75 | 64 | 70 | 32 | 100 | metro 60+ dəq, avtobus 0 dəq, park ≥0.5 ha 9 dəq, magistral/rels 776 m |
| Mərdəkan qəs. | 40.4936, 50.1495 | `8a2ce5baaca7fff` | bəli | 8 | 60 | 55 | 42 | 98 | metro 60+ dəq, avtobus 14 dəq, park ≥0.5 ha 7 dəq, magistral/rels 409 m |
| Masazır qəs. | 40.4719, 49.7552 | `8a2ce5821b0ffff` | bəli | 4 | 58 | 46 | 4 | 100 | metro 60+ dəq, avtobus 18 dəq, park ≥0.5 ha 26 dəq, magistral/rels 1130 m |

## 5. Məhdudiyyətlər

- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.

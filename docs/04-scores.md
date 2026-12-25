# 04 — Komponent balları

- Hesablama tarixi (UTC): 2026-12-25T11:57:08+00:00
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
| Sıxlıq şərti | 52,412 | 20.2 |
| landuse şərti | 41,678 | 16.1 |
| Əsas şərt (ən azı biri) | 56,996 | 22.0 |
| Qeyri-yaşayış landuse istisnası | 4,039 | 1.6 |
| Təcrid süzgəci ilə çıxan | 1,974 | 0.8 |
| Boşluq doldurma ilə əlavə olunan | 544 | 0.2 |
| **Yaşayış** | 51,527 | 19.9 |
| Yaşayış deyil | 207,845 | 80.1 |

Ərazi üzrə: Abşeron rayonu: 6,862 / 119,695 (5.7%); Bakı: 41,361 / 132,542 (31.2%); Sumqayıt: 3,304 / 7,135 (46.3%).
Binalar: OSM 47,900, Overture-dən əlavə 532,224. OSM-də bina örtüyü zəifdir (01-data-audit), Overture (Microsoft ML Buildings) bu boşluğun bir hissəsini doldurur.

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

Səs-küy balı hexagonun içində bərabər paylanmış 49 nöqtədə hesablanır və ortası götürülür. `noise_*_m` sütunları mərkəzdən məsafədir.

Nümunə: metro 5 dəq → 66, 12 dəq → 37, 30 dəq → 8; market sayı 8 → 63, 24 → 95.

Nümunə (səs-küy): motorway_trunk 50 m → 28, 150 m → 63, 300 m → 86; primary 50 m → 39, 150 m → 78, 300 m → 95; railway 50 m → 34, 150 m → 71, 300 m → 92.


Səs-küy mənbələri: motorway_trunk 1,070 seqment, primary 2,496 seqment, railway 1,175 seqment, `tunnel=yes` olanlar çıxarılıb.
Nəqliyyat: metrosu olmayan ərazilər avtobusla ən çox 80 bal ala bilər. Əmsal `config.yaml`-da `scores.transport.bus_factor`-dadır.
İstilik (LST) və NDVI 5-ci mərhələdədir.

## 3. Paylanma (yalnız yaşayış hexagonları)

Yaşayış hexagonu: 51,527. Son beş sütun hər bal aralığına düşən hexagonların faizidir.

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | 23.9 | 1 | 5 | 18 | 39 | 56 | 2.8 | 0.0 | 52% | 24% | 17% | 7% | 0% |
| Təhsil | 23.4 | 0 | 2 | 16 | 38 | 62 | 2.7 | 0.0 | 56% | 21% | 12% | 9% | 2% |
| Gündəlik ehtiyac | 26.5 | 1 | 7 | 21 | 42 | 61 | 1.4 | 0.0 | 48% | 25% | 16% | 9% | 1% |
| Yaşıllıq (park) | 21.3 | 0 | 2 | 11 | 32 | 61 | 3.4 | 0.0 | 64% | 17% | 10% | 6% | 4% |
| Səs-küy | 86.4 | 44 | 84 | 99 | 100 | 100 | 0.0 | 35.3 | 2% | 7% | 5% | 8% | 78% |

### Alt ballar

| Komponent | Orta | p10 | p25 | Median | p75 | p90 | =0 % | =100 % | 0–20 | 20–40 | 40–60 | 60–80 | 80–100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Metro | 4.1 | 0 | 0 | 0 | 0 | 13 | 81.1 | 0.0 | 92% | 4% | 2% | 1% | 0% |
| Avtobus | 29.1 | 1 | 6 | 23 | 48 | 68 | 2.5 | 0.0 | 47% | 22% | 16% | 11% | 5% |
| Məktəb | 27.0 | 1 | 3 | 22 | 46 | 67 | 2.4 | 0.0 | 46% | 24% | 16% | 11% | 3% |
| Bağça | 19.8 | 0 | 1 | 5 | 35 | 60 | 9.1 | 0.0 | 60% | 19% | 11% | 8% | 2% |
| Market | 37.4 | 1 | 12 | 36 | 60 | 76 | 2.5 | 0.0 | 34% | 19% | 21% | 18% | 7% |
| Aptek | 18.0 | 0 | 0 | 3 | 33 | 56 | 15.0 | 0.0 | 65% | 15% | 12% | 7% | 2% |
| Poliklinika | 24.1 | 1 | 4 | 15 | 38 | 63 | 6.3 | 0.0 | 57% | 20% | 12% | 8% | 4% |

### Rayonlar üzrə median bal (yaşayış hexagonları)

| Rayon | Hexagon | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 4,009 | 34 | 24 | 32 | 8 | 96 |
| Nizami rayonu | 998 | 48 | 49 | 44 | 38 | 85 |
| Nərimanov rayonu | 1,076 | 45 | 58 | 53 | 40 | 81 |
| Nəsimi rayonu | 610 | 54 | 73 | 71 | 56 | 75 |
| Pirallahı rayonu | 786 | 9 | 1 | 4 | 22 | 100 |
| Qaradağ rayonu | 3,101 | 18 | 13 | 12 | 4 | 95 |
| Sabunçu rayonu | 10,207 | 15 | 12 | 17 | 11 | 100 |
| Suraxanı rayonu | 3,957 | 28 | 22 | 29 | 10 | 100 |
| Səbail rayonu | 1,442 | 30 | 22 | 22 | 26 | 97 |
| Xətai rayonu | 1,628 | 45 | 44 | 42 | 41 | 91 |
| Xəzər rayonu | 9,825 | 14 | 6 | 15 | 13 | 100 |
| Yasamal rayonu | 871 | 51 | 61 | 63 | 41 | 78 |
| *Abşeron rayonu (bütün)* | 6,862 | 7 | 17 | 21 | 3 | 100 |
| *Bakı (bütün)* | 41,361 | 22 | 15 | 21 | 13 | 99 |
| *Sumqayıt (bütün)* | 3,304 | 13 | 20 | 20 | 11 | 94 |

## 4. Nümunə ünvanlar

Metro stansiyası və ya qəsəbənin OSM `place` nöqtəsinin düşdüyü hexagon.

| Yer | Koordinat | h3_id | Yaşayış | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq (park) | Səs-küy | İzah |
|---|---|---|---|---:|---:|---:|---:|---:|---|
| 28 May m/st | 40.3799, 49.8486 | `8a2ce581892ffff` | bəli | 98 | 66 | 72 | 66 | 58 | metro 0 dəq, avtobus 1 dəq, park ≥0.5 ha 3 dəq, magistral/rels 93 m |
| Nəriman Nərimanov m/st | 40.4028, 49.8706 | `8a2ce580a52ffff` | bəli | 90 | 73 | 82 | 89 | 96 | metro 1 dəq, avtobus 2 dəq, park ≥0.5 ha 1 dəq, magistral/rels 327 m |
| Əhmədli m/st | 40.3856, 49.9539 | `8a2ce58e3c5ffff` | bəli | 86 | 74 | 64 | 77 | 33 | metro 2 dəq, avtobus 4 dəq, park ≥0.5 ha 2 dəq, magistral/rels 39 m |
| Binəqədi qəs. | 40.4679, 49.8280 | `8a2ce582b857fff` | bəli | 75 | 64 | 71 | 32 | 100 | metro 60+ dəq, avtobus 0 dəq, park ≥0.5 ha 9 dəq, magistral/rels 776 m |
| Mərdəkan qəs. | 40.4936, 50.1495 | `8a2ce5baaca7fff` | bəli | 14 | 64 | 55 | 42 | 98 | metro 60+ dəq, avtobus 10 dəq, park ≥0.5 ha 7 dəq, magistral/rels 409 m |
| Masazır qəs. | 40.4719, 49.7552 | `8a2ce5821b0ffff` | bəli | 4 | 58 | 45 | 4 | 100 | metro 60+ dəq, avtobus 19 dəq, park ≥0.5 ha 27 dəq, magistral/rels 1130 m |

## 5. Məhdudiyyətlər

- Səs-küy proksisi düz məsafədir: yolun hündürlüyü, tıxac, binaların ekran effekti və hərəkət intensivliyi nəzərə alınmır.

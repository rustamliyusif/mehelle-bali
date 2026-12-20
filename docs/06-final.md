# 06 — Yekun bal və izahlar

- Hesablama tarixi (UTC): 2026-12-19T14:50:41+00:00
- Mənbələr: OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2
- Çıxış: `data/processed/06_final.parquet`; çəkilər və hədlər `pipeline/config.yaml`-da

## 1. Düstur

Bal yalnız yaşayış hexagonlarına verilir (04-scores). Default çəkilər:

| Komponent | Sütun | Çəki |
|---|---|---:|
| Nəqliyyat | `04_scores`.`transport_score` | 25 |
| Təhsil | `04_scores`.`education_score` | 20 |
| Gündəlik ehtiyac | `04_scores`.`daily_score` | 20 |
| Yaşıllıq | `05_satellite`.`green_score` | 15 |
| Səs-küy | `04_scores`.`noise_score` | 10 |
| İstilik | `05_satellite`.`heat_score` | 10 |

```
yekun = Σ (bal_i × çəki_i) / Σ çəki_i,   cəm yalnız bal_i null olmayan komponentlər üzrə
```

Bir komponent `null`-dursa (məsələn, LST yoxdur), onun çəkisi qalan komponentlərə öz çəkilərinə mütənasib paylanır. Komponent `missing_components` sütununda "data yoxdur" kimi göstərilir. `w_*` sütunları hər hexagonda faktiki istifadə olunan çəkiləri faizlə saxlayır. Çəkiləri istifadəçi dəyişəndə eyni düstur API və ya frontend-də tətbiq olunur.

Ən azı bir komponenti olmayan yaşayış hexagonu: 875 (İstilik: 875). Bu hexagonlarda çatışmayan komponentin çəkisi qalan komponentlərə paylanır.

## 2. Etibarlılıq

Hexagon və onun 1-halqalı qonşuları (cəmi 7 hexagon, təxminən 0.8 km²) üzrə OSM bina sayı və POI sayı (POI: metro, bus_stop, school, kindergarten, market, pharmacy, clinic, park):

- **high**: ≥30 bina **və** ≥10 POI
- **medium**: ≥7 bina **və ya** ≥3 POI
- **low**: qalanları

Həddlər yaşayış hexagonlarındakı paylanmaya görə seçilib: median 7 bina və 3 POI, p75 isə 30 bina və 10 POI-dir. `low` səviyyəli hexagonlarda `is_estimate=true` yazılır və bal "təxmini" kimi göstərilməlidir. Aşağı etibarlılıq yerin pis olduğunu yox, OSM-də az xəritələndiyini göstərir.

| Etibarlılıq | Yaşayış hexagonu | % | Yekun bal median |
|---|---:|---:|---:|
| high (yüksək) | 1,374 | 18.0 | 73 |
| medium (orta) | 3,378 | 44.2 | 40 |
| low (aşağı) | 2,886 | 37.8 | 23 |

## 3. Paylanma və rayonlar

Yaşayış hexagonları (7,638): orta 39.6, p10 16, p25 23, median 35, p75 53, p90 72.

| Rayon | Yaşayış hexagonu | Yekun bal median | p25 | p75 | Təxmini % | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 92 | 78 | 72 | 85 | 0 | 80 | 85 | 100 | 74 | 43 | 71 |
| Yasamal rayonu | 128 | 74 | 67 | 79 | 0 | 80 | 76 | 94 | 68 | 66 | 63 |
| Nərimanov rayonu | 140 | 71 | 46 | 78 | 0 | 77 | 65 | 85 | 65 | 52 | 63 |
| Nizami rayonu | 144 | 68 | 43 | 82 | 1 | 73 | 75 | 69 | 68 | 81 | 61 |
| Binəqədi rayonu | 614 | 44 | 31 | 61 | 22 | 45 | 38 | 52 | 21 | 100 | 46 |
| *Abşeron rayonu (bütün)* | 1,203 | 34 | 21 | 47 | 46 | 0 | 22 | 34 | 20 | 100 | 55 |
| *Bakı (bütün)* | 6,435 | 36 | 23 | 55 | 36 | 0 | 23 | 36 | 34 | 100 | 52 |

Rayon sütunu yalnız OSM-də poliqonu tam olan 5 rayon üçün doludur (02-h3-grid). Qalanları üçün aşağıdakı cədvəllərdə hexagona ən yaxın OSM yaşayış məntəqəsi (`place` nöqtəsi) və ona məsafə göstərilir. Kəsikdə cəmi 106 belə nöqtə var, mərkəzdə seyrəkdirlər, ona görə ad hexagonun yerləşdiyi məhəllə demək deyil, yalnız istiqamət üçündür.

### Ən yüksək 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892ce580a53ffff` | Nərimanov rayonu | Bakı | Dərnəgül (2.6 km) | 97.3 | high | 100 | 98 | 100 | 93 | 100 | 88 | Metroya 3 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 43 market, 22 aptek; poliklinikaya 4 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.34; Magistral yola və ya dəmiryoluna 440 m; Yay səth temperaturu 40.4°C |
| 2 | `892ce580103ffff` | Binəqədi rayonu | Bakı | 4-cü Mikrorayon (1.1 km) | 96.1 | high | 95 | 93 | 99 | 99 | 100 | 92 | Metroya 6 dəq piyada; Avtobus dayanacağına 3 dəq; 15 dəqiqədə 10 məktəb, 9 bağça; ən yaxın məktəb 8 dəq; 15 dəqiqədə 36 market, 18 aptek; poliklinikaya 6 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.39; Magistral yola və ya dəmiryoluna 1130 m; Yay səth temperaturu 40.1°C |
| 3 | `892ce580027ffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.2 km) | 94.6 | high | 88 | 100 | 100 | 89 | 100 | 93 | Metroya 8 dəq piyada; Avtobus dayanacağına 6 dəq; 15 dəqiqədə 12 məktəb, 15 bağça; ən yaxın məktəb 4 dəq; 15 dəqiqədə 43 market, 15 aptek; poliklinikaya 4 dəq; Ən yaxın böyük park (≥0.5 ha) 5 dəq; Yaşıllıq indeksi (NDVI) 0.31; Magistral yola və ya dəmiryoluna 800 m; Yay səth temperaturu 40.0°C |
| 4 | `892ce58002fffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.6 km) | 94.5 | high | 100 | 99 | 100 | 79 | 100 | 79 | Metroya 2 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 19 məktəb, 17 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 40 market, 17 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.22; Magistral yola və ya dəmiryoluna 600 m; Yay səth temperaturu 41.0°C |
| 5 | `892ce58013bffff` | Binəqədi rayonu | Bakı | Rəsulzadə (1.0 km) | 94.4 | high | 99 | 100 | 100 | 83 | 100 | 71 | Metroya 5 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 3 məktəb, 4 bağça; ən yaxın məktəb 3 dəq; 15 dəqiqədə 24 market, 8 aptek; poliklinikaya 5 dəq; Ən yaxın böyük park (≥0.5 ha) 5 dəq; Yaşıllıq indeksi (NDVI) 0.27; Magistral yola və ya dəmiryoluna 940 m; Yay səth temperaturu 41.5°C |
| 6 | `892ce580037ffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.3 km) | 93.7 | high | 80 | 100 | 98 | 95 | 100 | 99 | Metroya 16 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 12 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 43 market, 13 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.36; Magistral yola və ya dəmiryoluna 480 m; Yay səth temperaturu 39.7°C |
| 7 | `892ce580eb3ffff` | Binəqədi rayonu | Bakı | Rəsulzadə (0.9 km) | 93.5 | high | 100 | 97 | 100 | 79 | 100 | 74 | Metroya 4 dəq piyada; Avtobus dayanacağına 3 dəq; 15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 40 market, 8 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.22; Magistral yola və ya dəmiryoluna 500 m; Yay səth temperaturu 41.3°C |
| 8 | `892ce580ebbffff` | Binəqədi rayonu | Bakı | Dərnəgül (0.6 km) | 92.7 | high | 93 | 97 | 100 | 87 | 100 | 70 | Metroya 7 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 9 məktəb, 5 bağça; ən yaxın məktəb 3 dəq; 15 dəqiqədə 43 market, 9 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 5 dəq; Yaşıllıq indeksi (NDVI) 0.30; Magistral yola və ya dəmiryoluna 440 m; Yay səth temperaturu 41.6°C |
| 9 | `892ce581d27ffff` | Nərimanov rayonu | Bakı | Dərnəgül (2.6 km) | 92.7 | high | 96 | 91 | 100 | 77 | 100 | 90 | Metroya 6 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 8 məktəb, 5 bağça; ən yaxın məktəb 9 dəq; 15 dəqiqədə 39 market, 20 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 5 dəq; Yaşıllıq indeksi (NDVI) 0.20; Magistral yola və ya dəmiryoluna 450 m; Yay səth temperaturu 40.2°C |
| 10 | `892ce580a57ffff` | Nərimanov rayonu | Bakı | Dərnəgül (2.6 km) | 92.6 | high | 100 | 92 | 100 | 79 | 100 | 74 | Metroya 5 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 5 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 40 market, 20 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 4 dəq; Yaşıllıq indeksi (NDVI) 0.22; Magistral yola və ya dəmiryoluna 370 m; Yay səth temperaturu 41.3°C |

### Ən aşağı 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892c0b29923ffff` | — | Abşeron rayonu | Qobustan qəsəbəsi (0.6 km) | 0.4 | medium | 0 | 0 | 0 | 2 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 21 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 31 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 29 dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.07; Magistral yola və ya dəmiryoluna 30 m; Səth temperaturu: data yoxdur |
| 2 | `892c0b6c047ffff` | — | Bakı | Sahil (7.7 km) | 0.6 | medium | 0 | 0 | 0 | 4 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.08; Magistral yola və ya dəmiryoluna 0 m; Səth temperaturu: data yoxdur |
| 3 | `892ce59a2afffff` | — | Bakı | Şonqar (0.5 km) | 0.9 | medium | 0 | 0 | 0 | 5 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 28 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 38 dəq; Ən yaxın böyük park (≥0.5 ha) 33 dəq; Yaşıllıq indeksi (NDVI) 0.10; Magistral yola və ya dəmiryoluna 40 m; Səth temperaturu: data yoxdur |
| 4 | `892ce599543ffff` | — | Bakı | Puta (4.9 km) | 0.9 | medium | 0 | 0 | 0 | 5 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 37 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.10; Magistral yola və ya dəmiryoluna 40 m; Səth temperaturu: data yoxdur |
| 5 | `892c0b2e36fffff` | — | Abşeron rayonu | Şirvan qəsəbəsi (0.8 km) | 1.0 (təxmini) | low | 0 | 0 | 0 | 6 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.10; Magistral yola və ya dəmiryoluna 20 m; Səth temperaturu: data yoxdur |
| 6 | `892c0b2c66fffff` | — | Abşeron rayonu | Zeynalabdin Tağıyev (3.1 km) | 1.2 | medium | 0 | 0 | 0 | 7 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.11; Magistral yola və ya dəmiryoluna 20 m; Səth temperaturu: data yoxdur |
| 7 | `892ce59952bffff` | — | Bakı | Puta (3.6 km) | 1.3 | medium | 1 | 0 | 0 | 6 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 15 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.10; Magistral yola və ya dəmiryoluna 40 m; Səth temperaturu: data yoxdur |
| 8 | `892ce595463ffff` | — | Abşeron rayonu | Saray (3.1 km) | 1.3 (təxmini) | low | 0 | 0 | 0 | 8 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 30 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 40 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 32 dəq; Ən yaxın böyük park (≥0.5 ha) 44 dəq; Yaşıllıq indeksi (NDVI) 0.12; Magistral yola və ya dəmiryoluna 10 m; Yay səth temperaturu 46.5°C |
| 9 | `892ce598b33ffff` | — | Bakı | Lökbatan (2.0 km) | 1.5 | medium | 0 | 0 | 0 | 0 | 0 | 15 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 16 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 35 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 34 dəq; Ən yaxın böyük park (≥0.5 ha) 34 dəq; Yaşıllıq indeksi (NDVI) 0.05; Magistral yola və ya dəmiryoluna 10 m; Yay səth temperaturu 45.2°C |
| 10 | `892c0b2c5dbffff` | — | Abşeron rayonu | Şirvan qəsəbəsi (0.7 km) | 1.6 | medium | 0 | 0 | 0 | 9 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.13; Magistral yola və ya dəmiryoluna 10 m; Səth temperaturu: data yoxdur |

Ən aşağı 10 hexagonun 6-i yaşayış maskasına yalnız `landuse=residential` poliqonunun kənarına toxunduğu üçün düşüb, qalanlarında 5 və daha çox bina var (bunlar şose kənarındakı sənaye və ya bağ tikililəri ola bilər). Maskanın bu zəif yeri 9-cu mərhələdə (validasiya) yoxlanmalıdır: məsələn, `landuse` poliqonu ilə kəsişmə sahəsinə minimum hədd qoymaqla.

## 4. Qeydlər

- İzahlar hər hexagon üçün `explanations` (siyahı) və `explanation_text` sütunlarındadır. Dəqiqələr yuvarlaqlaşdırılıb, 60 dəqiqədən uzaq olanlar "60+ dəq" yazılır.
- Hər sətirdə `sources` (data mənbəyi və tarixi) və `computed_at` var. Bunlar CLAUDE.md-dəki "hər balın yanında mənbə və tarix" tələbi üçündür.
- Data BBBike kəsiyi ilə məhdudlaşır (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.

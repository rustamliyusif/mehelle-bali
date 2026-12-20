# 06 — Yekun bal və izahlar

- Hesablama tarixi (UTC): 2026-12-19T17:01:13+00:00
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

Ən azı bir komponenti olmayan yaşayış hexagonu: 759 (İstilik: 759). Bu hexagonlarda çatışmayan komponentin çəkisi qalan komponentlərə paylanır.

## 2. Etibarlılıq

Hexagon və onun 1-halqalı qonşuları (cəmi 7 hexagon, təxminən 0.8 km²) üzrə OSM bina sayı və POI sayı (POI: metro, bus_stop, school, kindergarten, market, pharmacy, clinic, park):

- **high**: ≥30 bina **və** ≥10 POI
- **medium**: ≥7 bina **və ya** ≥3 POI
- **low**: qalanları

Həddlər yaşayış hexagonlarındakı paylanmaya görə seçilib: median 7 bina və 3 POI, p75 isə 30 bina və 10 POI-dir. `low` səviyyəli hexagonlarda `is_estimate=true` yazılır və bal "təxmini" kimi göstərilməlidir. Aşağı etibarlılıq yerin pis olduğunu yox, OSM-də az xəritələndiyini göstərir.

| Etibarlılıq | Yaşayış hexagonu | % | Yekun bal median |
|---|---:|---:|---:|
| high (yüksək) | 1,313 | 19.0 | 73 |
| medium (orta) | 3,004 | 43.6 | 41 |
| low (aşağı) | 2,576 | 37.4 | 23 |

## 3. Paylanma və rayonlar

Yaşayış hexagonları (6,893): orta 40.8, p10 17, p25 24, median 37, p75 55, p90 73.

| Rayon | Yaşayış hexagonu | Yekun bal median | p25 | p75 | Təxmini % | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 88 | 78 | 73 | 86 | 0 | 80 | 86 | 100 | 74 | 44 | 72 |
| Nizami rayonu | 110 | 76 | 55 | 84 | 0 | 77 | 87 | 84 | 73 | 97 | 66 |
| Nərimanov rayonu | 106 | 75 | 64 | 80 | 0 | 78 | 75 | 90 | 70 | 52 | 72 |
| Yasamal rayonu | 117 | 75 | 67 | 79 | 0 | 80 | 77 | 94 | 68 | 53 | 62 |
| Binəqədi rayonu | 562 | 45 | 33 | 62 | 22 | 45 | 40 | 54 | 21 | 100 | 48 |
| *Abşeron rayonu (bütün)* | 1,095 | 36 | 22 | 48 | 46 | 1 | 25 | 36 | 20 | 100 | 55 |
| *Bakı (bütün)* | 5,798 | 37 | 24 | 57 | 36 | 0 | 26 | 40 | 35 | 100 | 54 |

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
| 8 | `892ce581d27ffff` | Nərimanov rayonu | Bakı | Dərnəgül (2.6 km) | 92.7 | high | 96 | 91 | 100 | 77 | 100 | 90 | Metroya 6 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 8 məktəb, 5 bağça; ən yaxın məktəb 9 dəq; 15 dəqiqədə 39 market, 20 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 5 dəq; Yaşıllıq indeksi (NDVI) 0.20; Magistral yola və ya dəmiryoluna 450 m; Yay səth temperaturu 40.2°C |
| 9 | `892ce580a57ffff` | Nərimanov rayonu | Bakı | Dərnəgül (2.6 km) | 92.6 | high | 100 | 92 | 100 | 79 | 100 | 74 | Metroya 5 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 5 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 40 market, 20 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 4 dəq; Yaşıllıq indeksi (NDVI) 0.22; Magistral yola və ya dəmiryoluna 370 m; Yay səth temperaturu 41.3°C |
| 10 | `892ce58e883ffff` | — | Bakı | Əmircan (0.4 km) | 92.4 | high | 80 | 100 | 100 | 92 | 100 | 86 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 5 məktəb, 7 bağça; ən yaxın məktəb 4 dəq; 15 dəqiqədə 55 market, 9 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 6 dəq; Yaşıllıq indeksi (NDVI) 0.36; Magistral yola və ya dəmiryoluna 370 m; Yay səth temperaturu 40.5°C |

### Ən aşağı 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892c0b29923ffff` | — | Abşeron rayonu | Qobustan qəsəbəsi (0.6 km) | 0.4 | medium | 0 | 0 | 0 | 2 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 21 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 31 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 29 dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.07; Magistral yola və ya dəmiryoluna 30 m; Səth temperaturu: data yoxdur |
| 2 | `892c0b2e36fffff` | — | Abşeron rayonu | Şirvan qəsəbəsi (0.8 km) | 1.0 (təxmini) | low | 0 | 0 | 0 | 6 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.10; Magistral yola və ya dəmiryoluna 20 m; Səth temperaturu: data yoxdur |
| 3 | `892ce595463ffff` | — | Abşeron rayonu | Saray (3.1 km) | 1.3 (təxmini) | low | 0 | 0 | 0 | 8 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 30 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 40 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 32 dəq; Ən yaxın böyük park (≥0.5 ha) 44 dəq; Yaşıllıq indeksi (NDVI) 0.12; Magistral yola və ya dəmiryoluna 10 m; Yay səth temperaturu 46.5°C |
| 4 | `892c0b2de0bffff` | — | Abşeron rayonu | Şəfəq qəsəbəsi (1.1 km) | 1.7 (təxmini) | low | 0 | 0 | 0 | 10 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 40 dəq; Yaşıllıq indeksi (NDVI) 0.14; Magistral yola və ya dəmiryoluna 10 m; Səth temperaturu: data yoxdur |
| 5 | `892ce590a87ffff` | — | Bakı | Aşağı Güzdək (1.5 km) | 1.8 (təxmini) | low | 0 | 0 | 0 | 12 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 36 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 29 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 24 dəq; Ən yaxın böyük park (≥0.5 ha) 26 dəq; Yaşıllıq indeksi (NDVI) 0.15; Magistral yola və ya dəmiryoluna 30 m; Yay səth temperaturu 46.4°C |
| 6 | `892ce582473ffff` | — | Bakı | Nübar (1.0 km) | 2.0 | medium | 0 | 0 | 1 | 10 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 34 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 35 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 42 dəq; Ən yaxın böyük park (≥0.5 ha) 42 dəq; Yaşıllıq indeksi (NDVI) 0.14; Magistral yola və ya dəmiryoluna 40 m; Səth temperaturu: data yoxdur |
| 7 | `892ce5b996bffff` | — | Bakı | Zirə Südçülük (1.1 km) | 2.1 (təxmini) | low | 0 | 0 | 0 | 14 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 46 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 58 dəq; Ən yaxın böyük park (≥0.5 ha) 53 dəq; Yaşıllıq indeksi (NDVI) 0.17; Magistral yola və ya dəmiryoluna 30 m; Yay səth temperaturu 47.8°C |
| 8 | `892c0b6c9abffff` | — | Bakı | Sahil (2.0 km) | 2.2 | medium | 0 | 0 | 0 | 14 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 38 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.17; Magistral yola və ya dəmiryoluna 10 m; Səth temperaturu: data yoxdur |
| 9 | `892ce59297bffff` | — | Abşeron rayonu | Ceyranbatan (2.5 km) | 2.4 (təxmini) | low | 0 | 0 | 0 | 16 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.19; Magistral yola və ya dəmiryoluna 10 m; Yay səth temperaturu 46.2°C |
| 10 | `892ce58734bffff` | — | Bakı | Yeni Balaxanı (0.9 km) | 2.6 (təxmini) | low | 0 | 0 | 0 | 4 | 7 | 14 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 46 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 38 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 44 dəq; Ən yaxın böyük park (≥0.5 ha) 43 dəq; Yaşıllıq indeksi (NDVI) 0.08; Magistral yola və ya dəmiryoluna 70 m; Yay səth temperaturu 45.2°C |

Maska 9-cu mərhələdə gücləndirilib (04-scores, 09-validation): yaşayış landuse-u hexagonun ≥5%-ni örtməli, qeyri-yaşayış landuse-u üstün olan və yaşayış binası olmayan hexagonlar çıxarılır. İndi ən aşağı 10 hexagonun 10-də nəqliyyat 0, gündəlik ehtiyac 5-dən azdır: bunlar şəhərdən uzaq, şose kənarındakı kənd və qəsəbə hissələridir. Bal həm real uzaqlığı, həm də həmin ərazilərdə OSM-də məktəb, market və dayanacaq azlığını əks etdirir.

## 4. Qeydlər

- İzahlar hər hexagon üçün `explanations` (siyahı) və `explanation_text` sütunlarındadır. Dəqiqələr yuvarlaqlaşdırılıb, 60 dəqiqədən uzaq olanlar "60+ dəq" yazılır.
- Hər sətirdə `sources` (data mənbəyi və tarixi) və `computed_at` var. Bunlar CLAUDE.md-dəki "hər balın yanında mənbə və tarix" tələbi üçündür.
- Data BBBike kəsiyi ilə məhdudlaşır (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.

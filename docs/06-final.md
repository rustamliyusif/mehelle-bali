# 06 — Yekun bal və izahlar

- Hesablama tarixi (UTC): 2026-12-19T17:22:16+00:00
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
ortalama = Σ (bal_i × çəki_i) / Σ çəki_i,   cəm yalnız bal_i null olmayan komponentlər üzrə
zəif     = ən aşağı 2 komponentin (çəkisi > 0, null deyil) sadə ortalaması
yekun    = 0.70 × ortalama + 0.30 × zəif
```

Ən zəif komponentlər əlavəsi (`final.weakest`) bir pis komponentin balı hiss olunacaq qədər aşağı salmasını təmin edir: məsələn, səs-küy 0 olsa, yekun bal ən çoxu 0.70 × ortalama + 0.15 × (ikinci ən zəif komponent) olur, halbuki adi ortalamada səs-küy yalnız 10% çəki daşıyır. `enabled: false` ilə söndürülür.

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
| high (yüksək) | 1,313 | 19.0 | 45 |
| medium (orta) | 3,004 | 43.6 | 24 |
| low (aşağı) | 2,576 | 37.4 | 15 |

## 3. Paylanma və rayonlar

Yaşayış hexagonları (6,893): orta 25.4, p10 11, p25 15, median 22, p75 32, p90 45.

| Rayon | Yaşayış hexagonu | Yekun bal median | p25 | p75 | Təxmini % | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 88 | 51 | 45 | 61 | 0 | 53 | 57 | 71 | 52 | 44 | 72 |
| Nərimanov rayonu | 106 | 48 | 37 | 53 | 0 | 45 | 50 | 59 | 45 | 52 | 72 |
| Nizami rayonu | 110 | 47 | 32 | 58 | 0 | 43 | 56 | 53 | 48 | 97 | 66 |
| Yasamal rayonu | 117 | 45 | 38 | 53 | 0 | 54 | 48 | 62 | 42 | 53 | 62 |
| Binəqədi rayonu | 562 | 27 | 19 | 36 | 22 | 20 | 22 | 30 | 22 | 100 | 48 |
| *Abşeron rayonu (bütün)* | 1,095 | 22 | 14 | 29 | 46 | 7 | 14 | 19 | 22 | 100 | 55 |
| *Bakı (bütün)* | 5,798 | 22 | 15 | 33 | 36 | 5 | 15 | 21 | 29 | 100 | 54 |

Rayon sütunu yalnız OSM-də poliqonu tam olan 5 rayon üçün doludur (02-h3-grid). Qalanları üçün aşağıdakı cədvəllərdə hexagona ən yaxın OSM yaşayış məntəqəsi (`place` nöqtəsi) və ona məsafə göstərilir. Kəsikdə cəmi 106 belə nöqtə var, mərkəzdə seyrəkdirlər, ona görə ad hexagonun yerləşdiyi məhəllə demək deyil, yalnız istiqamət üçündür.

### Ən yüksək 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892ce58002fffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.6 km) | 77.6 | high | 85 | 82 | 83 | 60 | 100 | 79 | Metroya 2 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 19 məktəb, 17 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 40 market, 17 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.22; Magistral yola və ya dəmiryoluna 600 m; Yay səth temperaturu 41.0°C |
| 2 | `892ce580147ffff` | Binəqədi rayonu | Bakı | 4-cü Mikrorayon (0.9 km) | 77.3 | high | 64 | 91 | 93 | 69 | 100 | 86 | Metroya 14 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 10 məktəb, 15 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 44 market, 21 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.31; Magistral yola və ya dəmiryoluna 1070 m; Yay səth temperaturu 40.5°C |
| 3 | `892ce580037ffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.3 km) | 76.7 | high | 71 | 75 | 71 | 81 | 100 | 99 | Metroya 16 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 12 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 43 market, 13 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.36; Magistral yola və ya dəmiryoluna 480 m; Yay səth temperaturu 39.7°C |
| 4 | `892ce580a53ffff` | Nərimanov rayonu | Bakı | Dərnəgül (2.6 km) | 76.4 | high | 77 | 66 | 73 | 90 | 100 | 88 | Metroya 3 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 43 market, 22 aptek; poliklinikaya 4 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.34; Magistral yola və ya dəmiryoluna 440 m; Yay səth temperaturu 40.4°C |
| 5 | `892ce58e1cbffff` | Nizami rayonu | Bakı | Əhmədli (2.0 km) | 75.2 | high | 71 | 67 | 76 | 90 | 97 | 82 | Metroya 16 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 15 məktəb, 5 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 49 market, 6 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.32; Magistral yola və ya dəmiryoluna 290 m; Yay səth temperaturu 40.8°C |
| 6 | `892ce58ecdbffff` | — | Bakı | Bakıxanov (0.4 km) | 75.0 | high | 66 | 85 | 83 | 68 | 100 | 84 | Metroya 34 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 15 məktəb, 11 bağça; ən yaxın məktəb 3 dəq; 15 dəqiqədə 34 market, 14 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.26; Magistral yola və ya dəmiryoluna 1440 m; Yay səth temperaturu 40.6°C |
| 7 | `892ce5801cbffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.2 km) | 74.6 | high | 66 | 81 | 83 | 77 | 100 | 70 | Metroya 14 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 12 məktəb, 14 bağça; ən yaxın məktəb 2 dəq; 15 dəqiqədə 44 market, 17 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.27; Magistral yola və ya dəmiryoluna 670 m; Yay səth temperaturu 41.6°C |
| 8 | `892ce58ecd3ffff` | — | Bakı | Bakıxanov (0.1 km) | 72.7 | high | 66 | 77 | 67 | 81 | 100 | 80 | Metroya 35 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 12 məktəb, 12 bağça; ən yaxın məktəb 3 dəq; 15 dəqiqədə 37 market, 13 aptek; poliklinikaya 5 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.30; Magistral yola və ya dəmiryoluna 1110 m; Yay səth temperaturu 40.9°C |
| 9 | `892ce580eb3ffff` | Binəqədi rayonu | Bakı | Rəsulzadə (0.9 km) | 72.2 | high | 75 | 65 | 84 | 64 | 100 | 74 | Metroya 4 dəq piyada; Avtobus dayanacağına 3 dəq; 15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 40 market, 8 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.22; Magistral yola və ya dəmiryoluna 500 m; Yay səth temperaturu 41.3°C |
| 10 | `892ce581cb7ffff` | Nəsimi rayonu | Bakı | Bakı (1.7 km) | 72.1 | high | 77 | 80 | 81 | 69 | 53 | 98 | Metroya 22 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 6 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 41 market, 21 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.31; Magistral yola və ya dəmiryoluna 180 m; Yay səth temperaturu 39.7°C |

### Ən aşağı 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892c0b2e36fffff` | — | Abşeron rayonu | Şirvan qəsəbəsi (0.8 km) | 0.7 (təxmini) | low | 0 | 0 | 0 | 6 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.10; Magistral yola və ya dəmiryoluna 20 m; Səth temperaturu: data yoxdur |
| 2 | `892c0b29923ffff` | — | Abşeron rayonu | Qobustan qəsəbəsi (0.6 km) | 1.2 | medium | 2 | 1 | 2 | 2 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 21 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 31 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 29 dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.07; Magistral yola və ya dəmiryoluna 30 m; Səth temperaturu: data yoxdur |
| 3 | `892ce595463ffff` | — | Abşeron rayonu | Saray (3.1 km) | 1.3 (təxmini) | low | 0 | 0 | 2 | 8 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 30 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 40 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 32 dəq; Ən yaxın böyük park (≥0.5 ha) 44 dəq; Yaşıllıq indeksi (NDVI) 0.12; Magistral yola və ya dəmiryoluna 10 m; Yay səth temperaturu 46.5°C |
| 4 | `892c0b2de0bffff` | — | Abşeron rayonu | Şəfəq qəsəbəsi (1.1 km) | 1.3 (təxmini) | low | 0 | 0 | 0 | 11 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 40 dəq; Yaşıllıq indeksi (NDVI) 0.14; Magistral yola və ya dəmiryoluna 10 m; Səth temperaturu: data yoxdur |
| 5 | `892ce5b996bffff` | — | Bakı | Zirə Südçülük (1.1 km) | 1.5 (təxmini) | low | 0 | 0 | 0 | 14 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 46 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 58 dəq; Ən yaxın böyük park (≥0.5 ha) 53 dəq; Yaşıllıq indeksi (NDVI) 0.17; Magistral yola və ya dəmiryoluna 30 m; Yay səth temperaturu 47.8°C |
| 6 | `892c0b6c9abffff` | — | Bakı | Sahil (2.0 km) | 1.6 | medium | 0 | 0 | 0 | 14 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 38 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.17; Magistral yola və ya dəmiryoluna 10 m; Səth temperaturu: data yoxdur |
| 7 | `892ce582473ffff` | — | Bakı | Nübar (1.0 km) | 1.6 | medium | 0 | 1 | 1 | 11 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 34 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 35 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 42 dəq; Ən yaxın böyük park (≥0.5 ha) 42 dəq; Yaşıllıq indeksi (NDVI) 0.14; Magistral yola və ya dəmiryoluna 40 m; Səth temperaturu: data yoxdur |
| 8 | `892ce59297bffff` | — | Abşeron rayonu | Ceyranbatan (2.5 km) | 1.7 (təxmini) | low | 0 | 0 | 0 | 16 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.19; Magistral yola və ya dəmiryoluna 10 m; Yay səth temperaturu 46.2°C |
| 9 | `892ce592d23ffff` | — | Abşeron rayonu | Stansiya Sumqayıt (0.9 km) | 2.0 (təxmini) | low | 0 | 0 | 0 | 17 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 44 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 40 dəq; Yaşıllıq indeksi (NDVI) 0.20; Magistral yola və ya dəmiryoluna 50 m; Səth temperaturu: data yoxdur |
| 10 | `892ce592947ffff` | — | Abşeron rayonu | Ceyranbatan (2.7 km) | 2.0 (təxmini) | low | 0 | 0 | 0 | 17 | 0 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.20; Magistral yola və ya dəmiryoluna 20 m; Səth temperaturu: data yoxdur |

Maska 9-cu mərhələdə gücləndirilib (04-scores, 09-validation): yaşayış landuse-u hexagonun ≥5%-ni örtməli, qeyri-yaşayış landuse-u üstün olan və yaşayış binası olmayan hexagonlar çıxarılır. İndi ən aşağı 10 hexagonun 6-də nəqliyyat 0, gündəlik ehtiyac 5-dən azdır: bunlar şəhərdən uzaq, şose kənarındakı kənd və qəsəbə hissələridir. Bal həm real uzaqlığı, həm də həmin ərazilərdə OSM-də məktəb, market və dayanacaq azlığını əks etdirir.

## 4. Qeydlər

- İzahlar hər hexagon üçün `explanations` (siyahı) və `explanation_text` sütunlarındadır. Dəqiqələr yuvarlaqlaşdırılıb, 60 dəqiqədən uzaq olanlar "60+ dəq" yazılır.
- Hər sətirdə `sources` (data mənbəyi və tarixi) və `computed_at` var. Bunlar CLAUDE.md-dəki "hər balın yanında mənbə və tarix" tələbi üçündür.
- Data BBBike kəsiyi ilə məhdudlaşır (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.

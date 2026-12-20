# 06 — Yekun bal və izahlar

- Hesablama tarixi (UTC): 2026-12-20T11:30:08+00:00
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
yekun    = 0.80 × ortalama + 0.20 × zəif
```

Ən zəif komponentlər əlavəsi (`final.weakest`) bir pis komponentin balı hiss olunacaq qədər aşağı salmasını təmin edir: məsələn, səs-küy 0 olsa, yekun bal ən çoxu 0.80 × ortalama + 0.10 × (ikinci ən zəif komponent) olur, halbuki adi ortalamada səs-küy yalnız 10% çəki daşıyır. `enabled: false` ilə söndürülür.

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
| high (yüksək) | 1,313 | 19.0 | 49 |
| medium (orta) | 3,004 | 43.6 | 27 |
| low (aşağı) | 2,576 | 37.4 | 17 |

## 3. Paylanma və rayonlar

Yaşayış hexagonları (6,893): orta 27.9, p10 13, p25 17, median 24, p75 35, p90 49.

| Rayon | Yaşayış hexagonu | Yekun bal median | p25 | p75 | Təxmini % | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 88 | 57 | 50 | 65 | 0 | 53 | 57 | 71 | 52 | 75 | 72 |
| Nizami rayonu | 110 | 52 | 36 | 62 | 0 | 43 | 56 | 53 | 48 | 94 | 66 |
| Nərimanov rayonu | 106 | 52 | 41 | 59 | 0 | 45 | 50 | 59 | 45 | 81 | 72 |
| Yasamal rayonu | 117 | 51 | 42 | 59 | 0 | 54 | 48 | 62 | 42 | 82 | 62 |
| Binəqədi rayonu | 562 | 29 | 21 | 39 | 22 | 20 | 22 | 30 | 22 | 97 | 48 |
| *Abşeron rayonu (bütün)* | 1,095 | 24 | 16 | 31 | 46 | 7 | 14 | 19 | 22 | 100 | 55 |
| *Bakı (bütün)* | 5,798 | 25 | 18 | 36 | 36 | 5 | 15 | 21 | 29 | 100 | 54 |

Rayon sütunu yalnız OSM-də poliqonu tam olan 5 rayon üçün doludur (02-h3-grid). Qalanları üçün aşağıdakı cədvəllərdə hexagona ən yaxın OSM yaşayış məntəqəsi (`place` nöqtəsi) və ona məsafə göstərilir. Mərkəzdə belə nöqtələr seyrəkdir, ona görə bu ad yalnız istiqamət üçündür. Hexagonu əhatə edən məhəllə/qəsəbə `neighbourhood` sütunundadır, izahda ən yaxın metronun adı (`metro_name`) göstərilir, kartdakı dəqiq yer adı isə API-də lokal reverse geocoding ilə seçilir (07-api).

### Ən yüksək 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892ce580147ffff` | Binəqədi rayonu | Bakı | 4-cü mikrorayon (0.2 km) | 78.8 | high | 64 | 91 | 93 | 69 | 100 | 86 | Nəsimi metrosuna 14 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 10 məktəb, 15 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 44 market, 21 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.31; Ən yaxın səs-küy mənbəyi: əsas küçə, 1070 m; Yay səth temperaturu 40.5°C |
| 2 | `892ce58002fffff` | Nəsimi rayonu | Bakı | 5-ci mikrorayon (0.2 km) | 78.7 | high | 85 | 82 | 83 | 60 | 99 | 79 | Memar Əcəmi metrosuna 2 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 19 məktəb, 17 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 40 market, 17 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.22; Ən yaxın səs-küy mənbəyi: magistral yol, 710 m; Yay səth temperaturu 41.0°C |
| 3 | `892ce581cb7ffff` | Nəsimi rayonu | Bakı | 1-ci Alatava (1.7 km) | 78.6 | high | 77 | 80 | 81 | 69 | 84 | 98 | Nizami metrosuna 22 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 6 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 41 market, 21 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Yaşıllıq indeksi (NDVI) 0.31; Ən yaxın səs-küy mənbəyi: əsas küçə, 180 m; Yay səth temperaturu 39.7°C |
| 4 | `892ce580037ffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.3 km) | 77.2 | high | 71 | 75 | 71 | 81 | 96 | 99 | Memar Əcəmi metrosuna 16 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 7 məktəb, 12 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 43 market, 13 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.36; Ən yaxın səs-küy mənbəyi: magistral yol, 480 m; Yay səth temperaturu 39.7°C |
| 5 | `892ce580a53ffff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (0.9 km) | 77.0 | high | 77 | 66 | 73 | 90 | 96 | 88 | Nəriman Nərimanov metrosuna 3 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 43 market, 22 aptek; poliklinikaya 4 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.34; Ən yaxın səs-küy mənbəyi: magistral yol, 480 m; Yay səth temperaturu 40.4°C |
| 6 | `892ce58ecdbffff` | — | Bakı | Bakıxanov (0.3 km) | 76.2 | high | 66 | 85 | 83 | 68 | 100 | 84 | Neftçilər metrosuna 34 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 15 məktəb, 11 bağça; ən yaxın məktəb 3 dəq; 15 dəqiqədə 34 market, 14 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Yaşıllıq indeksi (NDVI) 0.26; Ən yaxın səs-küy mənbəyi: dəmiryolu, 1440 m; Yay səth temperaturu 40.6°C |
| 7 | `892ce58e1cbffff` | Nizami rayonu | Bakı | Əhmədli (2.0 km) | 75.8 | high | 71 | 67 | 76 | 90 | 95 | 82 | Xalqlar Dostluğu metrosuna 16 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 15 məktəb, 5 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 49 market, 6 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.32; Ən yaxın səs-küy mənbəyi: əsas küçə, 290 m; Yay səth temperaturu 40.8°C |
| 8 | `892ce5801cbffff` | Nəsimi rayonu | Bakı | 4-cü Mikrorayon (0.2 km) | 75.6 | high | 66 | 81 | 83 | 77 | 99 | 70 | Memar Əcəmi metrosuna 14 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 12 məktəb, 14 bağça; ən yaxın məktəb 2 dəq; 15 dəqiqədə 44 market, 17 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.27; Ən yaxın səs-küy mənbəyi: magistral yol, 670 m; Yay səth temperaturu 41.6°C |
| 9 | `892ce580033ffff` | Nəsimi rayonu | Bakı | 5-ci mikrorayon (0.5 km) | 74.3 | high | 71 | 76 | 71 | 79 | 73 | 87 | Memar Əcəmi metrosuna 16 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 6 məktəb, 11 bağça; ən yaxın məktəb 4 dəq; 15 dəqiqədə 44 market, 11 aptek; poliklinikaya 4 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.26; Ən yaxın səs-küy mənbəyi: magistral yol, 200 m; Yay səth temperaturu 40.5°C |
| 10 | `892ce580393ffff` | Nəsimi rayonu | Bakı | 5-ci mikrorayon (0.5 km) | 73.7 | high | 64 | 73 | 80 | 81 | 90 | 73 | Memar Əcəmi metrosuna 5 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 17 məktəb, 8 bağça; ən yaxın məktəb 4 dəq; 15 dəqiqədə 29 market, 12 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Yaşıllıq indeksi (NDVI) 0.25; Ən yaxın səs-küy mənbəyi: əsas küçə, 230 m; Yay səth temperaturu 41.4°C |

### Ən aşağı 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `892ce595463ffff` | — | Abşeron rayonu | Yeni Saray (0.9 km) | 1.8 (təxmini) | low | 0 | 0 | 2 | 8 | 4 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 30 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 40 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 32 dəq; Ən yaxın böyük park (≥0.5 ha) 44 dəq; Yaşıllıq indeksi (NDVI) 0.12; Ən yaxın səs-küy mənbəyi: magistral yol, 10 m; Yay səth temperaturu 46.5°C |
| 2 | `892c0b2de0bffff` | — | Abşeron rayonu | Şəfəq qəsəbəsi (1.1 km) | 1.8 (təxmini) | low | 0 | 0 | 0 | 11 | 4 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 40 dəq; Yaşıllıq indeksi (NDVI) 0.14; Ən yaxın səs-küy mənbəyi: magistral yol, 10 m; Səth temperaturu: data yoxdur |
| 3 | `892c0b2e36fffff` | — | Abşeron rayonu | Şirvan qəsəbəsi (0.8 km) | 2.3 (təxmini) | low | 0 | 0 | 0 | 6 | 17 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.10; Ən yaxın səs-küy mənbəyi: dəmiryolu, 20 m; Səth temperaturu: data yoxdur |
| 4 | `892ce59297bffff` | — | Abşeron rayonu | Ceyranbatan (2.1 km) | 2.4 (təxmini) | low | 0 | 0 | 0 | 16 | 6 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.19; Ən yaxın səs-küy mənbəyi: dəmiryolu, 10 m; Yay səth temperaturu 46.2°C |
| 5 | `892c0b6c9abffff` | — | Bakı | Qaradağ Stansiyası (0.1 km) | 2.5 | medium | 0 | 0 | 0 | 14 | 8 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 38 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.17; Ən yaxın səs-küy mənbəyi: dəmiryolu, 10 m; Səth temperaturu: data yoxdur |
| 6 | `892c0b29923ffff` | — | Abşeron rayonu | Qobustan qəsəbəsi (0.6 km) | 3.0 | medium | 2 | 1 | 2 | 2 | 16 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 21 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 31 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 29 dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.07; Ən yaxın səs-küy mənbəyi: magistral yol, 30 m; Səth temperaturu: data yoxdur |
| 7 | `892ce5b996bffff` | — | Bakı | Zirə Südçülük (1.1 km) | 3.2 (təxmini) | low | 0 | 0 | 0 | 14 | 19 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 46 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 58 dəq; Ən yaxın böyük park (≥0.5 ha) 53 dəq; Yaşıllıq indeksi (NDVI) 0.17; Ən yaxın səs-küy mənbəyi: dəmiryolu, 30 m; Yay səth temperaturu 47.8°C |
| 8 | `892ce592947ffff` | — | Abşeron rayonu | Ceyranbatan (2.2 km) | 3.6 (təxmini) | low | 0 | 0 | 0 | 17 | 15 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Yaşıllıq indeksi (NDVI) 0.20; Ən yaxın səs-küy mənbəyi: dəmiryolu, 20 m; Səth temperaturu: data yoxdur |
| 9 | `892ce5b832bffff` | — | Bakı | Qala Bağları (0.9 km) | 3.6 (təxmini) | low | 0 | 1 | 8 | 18 | 0 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 54 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 30 dəq; 15 dəqiqədə 1 market, 0 aptek; poliklinikaya 31 dəq; Ən yaxın böyük park (≥0.5 ha) 21 dəq; Yaşıllıq indeksi (NDVI) 0.17; Ən yaxın səs-küy mənbəyi: dəmiryolu, 0 m; Yay səth temperaturu 46.6°C |
| 10 | `892ce59546bffff` | — | Abşeron rayonu | Yeni Saray (1.2 km) | 3.7 (təxmini) | low | 0 | 0 | 4 | 13 | 13 | — | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 36 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 43 dəq; 15 dəqiqədə 1 market, 0 aptek; poliklinikaya 37 dəq; Ən yaxın böyük park (≥0.5 ha) 42 dəq; Yaşıllıq indeksi (NDVI) 0.16; Ən yaxın səs-küy mənbəyi: magistral yol, 20 m; Səth temperaturu: data yoxdur |

Maska 9-cu mərhələdə gücləndirilib (04-scores, 09-validation): yaşayış landuse-u hexagonun ≥5%-ni örtməli, qeyri-yaşayış landuse-u üstün olan və yaşayış binası olmayan hexagonlar çıxarılır. İndi ən aşağı 10 hexagonun 5-də nəqliyyat 0, gündəlik ehtiyac 5-dən azdır: bunlar şəhərdən uzaq, şose kənarındakı kənd və qəsəbə hissələridir. Bal həm real uzaqlığı, həm də həmin ərazilərdə OSM-də məktəb, market və dayanacaq azlığını əks etdirir.

## 4. Qeydlər

- İzahlar hər hexagon üçün `explanations` (siyahı) və `explanation_text` sütunlarındadır. Dəqiqələr yuvarlaqlaşdırılıb, 60 dəqiqədən uzaq olanlar "60+ dəq" yazılır.
- Hər sətirdə `sources` (data mənbəyi və tarixi) və `computed_at` var. Bunlar CLAUDE.md-dəki "hər balın yanında mənbə və tarix" tələbi üçündür.
- Data BBBike kəsiyi ilə məhdudlaşır (02-h3-grid). Kəsik kənarındakı hexagonlarda ballar aşağı çıxa bilər.

# 06 — Yekun bal və izahlar

- Hesablama tarixi (UTC): 2026-12-25T00:47:32+00:00
- Mənbələr: OSM (Geofabrik azerbaijan-latest, Wed, 23 Dec 2026 00:22:15 GMT); Overture Maps 2026-12-16.0 (places CDLA-Permissive-2.0, Apache-2.0, CC0-1.0; buildings ODbL-1.0: OpenStreetMap, Microsoft); opendata.az (Elm və Təhsil Nazirliyi CC0, Ekologiya və Təbii Sərvətlər Nazirliyi CC-BY); relyef Copernicus DEM GLO-90; Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2
- Çıxış: `data/processed/06_final.parquet`; çəkilər və hədlər `pipeline/config.yaml`-da

## 1. Düstur

Bal yalnız yaşayış hexagonlarına verilir (04-scores). Default çəkilər:

| Komponent | Sütun | Çəki |
|---|---|---:|
| Nəqliyyat | `04_scores`.`transport_score` | 25 |
| Təhsil | `04_scores`.`education_score` | 20 |
| Gündəlik ehtiyac | `04_scores`.`daily_score` | 20 |
| Yaşıllıq | bu addım (aşağıda).`green_score` | 15 |
| Səs-küy | `04_scores`.`noise_score` | 10 |
| İstilik | bu addım (aşağıda).`heat_score` | 10 |

```
ortalama = Σ (bal_i × çəki_i) / Σ çəki_i,   cəm yalnız bal_i null olmayan komponentlər üzrə
zəif     = ən aşağı 2 komponentin (çəkisi > 0, null deyil) sadə ortalaması
yekun    = 0.80 × ortalama + 0.20 × zəif
```

Ən zəif komponentlər əlavəsi (`final.weakest`) bir pis komponentin balı hiss olunacaq qədər aşağı salmasını təmin edir: məsələn, səs-küy 0 olsa, yekun bal ən çoxu 0.80 × ortalama + 0.10 × (ikinci ən zəif komponent) olur, halbuki adi ortalamada səs-küy yalnız 10% çəki daşıyır. `enabled: false` ilə söndürülür.

Bir komponent `null`-dursa (məsələn, LST yoxdur), onun çəkisi qalan komponentlərə öz çəkilərinə mütənasib paylanır. Komponent `missing_components` sütununda "data yoxdur" kimi göstərilir. `w_*` sütunları hər hexagonda faktiki istifadə olunan çəkiləri faizlə saxlayır. Çəkiləri istifadəçi dəyişəndə eyni düstur API və ya frontend-də tətbiq olunur.

**Peyk balları.** `05_satellite`-in NDVI və LST-si əvvəlcə hexagon və 1-halqalı qonşuları üzrə ortalanır (7 hexagon, 0.11 km², təxminən 188 m radius). Datası olmayan qonşular hesabdan çıxarılır, öz datası olmayan hexagon isə boş qalır. Beləliklə bal bir damı yox, ətrafı göstərir.

- İstilik balı: LST ≤39.6°C → 100, ≥46.13°C → 0, aralıqda xətti. Hədlərin mənbəyi: yaşayış hexagonlarında LST p5 (100) və p95 (0), 2025–2026 yayları, n=6763, 2026-12-19 tarixində sabitlənib. Hədlər sabitdir.
- NDVI balı: NDVI ≤0.05 → 0, ≥0.4 → 100. Yaşıllıq balı = park balı × 0.6 + NDVI balı × 0.4.

Ən azı bir komponenti olmayan yaşayış hexagonu: 1,819 (İstilik: 1,819). Bu hexagonlarda çatışmayan komponentin çəkisi qalan komponentlərə paylanır.

Bal verilməyən qeyri-yaşayış hexagonu (`nonres`): 1,265. Üsul: docs/24-nonresidential.md.

İstiliyi təxmini olan yaşayış hexagonu (`heat_estimated`): 6,902. Üsul: docs/05-satellite.md.

## 2. Etibarlılıq

Hexagon və onun 4 halqalı qonşuluğu (cəmi 61 hexagon, 0.97 km²) üzrə bina sayı və POI sayı (POI: metro, bus_stop, school, kindergarten, market, pharmacy, clinic, park). Hədlər `config.yaml`-da km²-ə görə verilib, burada qonşuluğun sahəsinə vurulub:

- **high**: ≥37 bina (38.5/km²) **və** ≥12 POI (12.8/km²)
- **medium**: ≥9 bina (9/km²) **və ya** ≥4 POI (3.8/km²) (bu şərtdə yalnız OSM binaları sayılır: Overture binaları harada insan yaşadığını göstərir, POI datasının tam olduğunu yox; çox binası olub POI-si olmayan hexagon `low` qalır)
- **low**: qalanları

Həddlər res 9-dakı hədlərin (7 hexagon, 0.78 km²: 30 bina və 10 POI; 7 bina və ya 3 POI) sıxlığa çevrilmiş qarşılığıdır. `low` səviyyəli hexagonlarda `is_estimate=true` yazılır və bal "təxmini" kimi göstərilməlidir. Aşağı etibarlılıq yerin pis olduğunu yox, OSM-də az xəritələndiyini göstərir.

| Etibarlılıq | Yaşayış hexagonu | % | Yekun bal median |
|---|---:|---:|---:|
| high (yüksək) | 15,203 | 30.2 | 44 |
| medium (orta) | 18,072 | 36.0 | 25 |
| low (aşağı) | 16,987 | 33.8 | 17 |

## 3. Paylanma və rayonlar

Yaşayış hexagonları (50,262): orta 28.7, p10 13, p25 18, median 25, p75 36, p90 51.

| Rayon | Yaşayış hexagonu | Yekun bal median | p25 | p75 | Təxmini % | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 594 | 61 | 53 | 66 | 0 | 54 | 73 | 71 | 52 | 75 | 73 |
| Yasamal rayonu | 841 | 54 | 45 | 61 | 0 | 51 | 62 | 63 | 42 | 78 | 64 |
| Nərimanov rayonu | 1,040 | 49 | 26 | 60 | 1 | 43 | 60 | 54 | 38 | 81 | 60 |
| Nizami rayonu | 971 | 47 | 29 | 63 | 0 | 46 | 51 | 45 | 43 | 85 | 60 |
| Xətai rayonu | 1,578 | 45 | 34 | 58 | 2 | 43 | 44 | 43 | 42 | 91 | 59 |
| Binəqədi rayonu | 3,929 | 30 | 22 | 41 | 17 | 22 | 24 | 32 | 23 | 96 | 47 |
| Suraxanı rayonu | 3,860 | 30 | 21 | 40 | 27 | 12 | 23 | 30 | 25 | 100 | 56 |
| Səbail rayonu | 1,418 | 29 | 18 | 43 | 14 | 22 | 22 | 22 | 31 | 97 | 41 |
| Sabunçu rayonu | 9,990 | 24 | 18 | 33 | 47 | 3 | 12 | 17 | 32 | 100 | 60 |
| Xəzər rayonu | 9,615 | 21 | 16 | 28 | 45 | 1 | 6 | 16 | 29 | 100 | 47 |
| Qaradağ rayonu | 2,852 | 18 | 12 | 26 | 32 | 6 | 15 | 11 | 18 | 95 | 15 |
| Pirallahı rayonu | 783 | 16 | 14 | 27 | 50 | 0 | 1 | 4 | 35 | 100 | 24 |
| *Abşeron rayonu (bütün)* | 6,765 | 25 | 16 | 32 | 42 | 7 | 17 | 21 | 22 | 100 | 44 |
| *Bakı (bütün)* | 40,267 | 25 | 18 | 37 | 34 | 7 | 15 | 21 | 30 | 99 | 52 |
| *Sumqayıt (bütün)* | 3,230 | 27 | 14 | 41 | 13 | 13 | 21 | 21 | 28 | 94 | 50 |

Rayon sütunu yalnız OSM-də poliqonu tam olan 5 rayon üçün doludur (02-h3-grid). Qalanları üçün aşağıdakı cədvəllərdə hexagona ən yaxın OSM yaşayış məntəqəsi (`place` nöqtəsi) və ona məsafə göstərilir. Mərkəzdə belə nöqtələr seyrəkdir, ona görə bu ad yalnız istiqamət üçündür. Hexagonu əhatə edən məhəllə/qəsəbə `neighbourhood` sütunundadır, izahda ən yaxın metronun adı (`metro_name`) göstərilir, kartdakı dəqiq yer adı isə API-də lokal reverse geocoding ilə seçilir (07-api).

### Ən yüksək 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `8a2ce580a517fff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (0.8 km) | 84.4 | high | 77 | 78 | 96 | 88 | 92 | 96 | Nəriman Nərimanov metrosuna 3 dəq piyada; Avtobus dayanacağına 4 dəq; 15 dəqiqədə 13 məktəb, 13 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 45 market, 24 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.38; Ən yaxın səs-küy mənbəyi: magistral yol, 380 m; Ətrafın yay səth temperaturu 39.9°C |
| 2 | `8a2ce580a527fff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (1.1 km) | 83.2 | high | 89 | 77 | 88 | 80 | 95 | 77 | Nəriman Nərimanov metrosuna 1 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 14 məktəb, 15 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 47 market, 27 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.28; Ən yaxın səs-küy mənbəyi: əsas küçə, 310 m; Ətrafın yay səth temperaturu 41.1°C |
| 3 | `8a2ce580ac8ffff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (1.2 km) | 82.8 | high | 88 | 80 | 89 | 79 | 83 | 78 | Nəriman Nərimanov metrosuna 2 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 15 məktəb, 13 bağça; ən yaxın məktəb 4 dəq; 15 dəqiqədə 46 market, 25 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.28; Ən yaxın səs-küy mənbəyi: əsas küçə, 180 m; Ətrafın yay səth temperaturu 41.0°C |
| 4 | `8a2ce580ac9ffff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (1.1 km) | 82.4 | high | 91 | 81 | 86 | 68 | 94 | 84 | Nəriman Nərimanov metrosuna 1 dəq piyada; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 14 məktəb, 14 bağça; ən yaxın məktəb 4 dəq; 15 dəqiqədə 47 market, 24 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.27; Ən yaxın səs-küy mənbəyi: əsas küçə, 290 m; Ətrafın yay səth temperaturu 40.6°C |
| 5 | `8a2ce5966a27fff` | — | Sumqayıt | Sumqayıt (0.3 km) | 81.8 | high | 75 | 81 | 82 | 88 | 100 | 83 | Sumqayıtda metro yoxdur, bal avtobus dayanacağına görə hesablanır; Avtobus dayanacağına 1 dəq; 15 dəqiqədə 21 məktəb, 18 bağça; ən yaxın məktəb 3 dəq; 15 dəqiqədə 83 market, 20 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.32; Ən yaxın səs-küy mənbəyi: magistral yol, 1170 m; Ətrafın yay səth temperaturu 40.7°C |
| 6 | `8a2ce580a537fff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (1.0 km) | 81.7 | high | 83 | 76 | 90 | 75 | 97 | 87 | Nəriman Nərimanov metrosuna 2 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 13 məktəb, 15 bağça; ən yaxın məktəb 7 dəq; 15 dəqiqədə 47 market, 25 aptek; poliklinikaya 1 dəq; Ən yaxın böyük park (≥0.5 ha) 2 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.30; Ən yaxın səs-küy mənbəyi: magistral yol, 520 m; Ətrafın yay səth temperaturu 40.5°C |
| 7 | `8a2ce580a52ffff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (1.0 km) | 81.1 | high | 90 | 73 | 82 | 78 | 96 | 77 | Nəriman Nərimanov metrosuna 1 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 14 məktəb, 16 bağça; ən yaxın məktəb 5 dəq; 15 dəqiqədə 47 market, 27 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.26; Ən yaxın səs-küy mənbəyi: əsas küçə, 330 m; Ətrafın yay səth temperaturu 41.1°C |
| 8 | `8a2ce580a507fff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (0.9 km) | 80.9 | high | 84 | 72 | 76 | 91 | 96 | 88 | Nəriman Nərimanov metrosuna 2 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 14 məktəb, 14 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 50 market, 26 aptek; poliklinikaya 3 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.34; Ən yaxın səs-küy mənbəyi: magistral yol, 480 m; Ətrafın yay səth temperaturu 40.4°C |
| 9 | `8a2ce580a50ffff` | Nərimanov rayonu | Bakı | Montin Qəsəbəsi (0.9 km) | 80.8 | high | 89 | 70 | 76 | 88 | 95 | 88 | Nəriman Nərimanov metrosuna 1 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 14 məktəb, 14 bağça; ən yaxın məktəb 6 dəq; 15 dəqiqədə 47 market, 26 aptek; poliklinikaya 4 dəq; Ən yaxın böyük park (≥0.5 ha) 1 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.31; Ən yaxın səs-küy mənbəyi: magistral yol, 450 m; Ətrafın yay səth temperaturu 40.4°C |
| 10 | `8a2ce58002c7fff` | Nəsimi rayonu | Bakı | 5-ci mikrorayon (0.2 km) | 80.8 | high | 94 | 86 | 83 | 60 | 99 | 78 | Memar Əcəmi metrosuna 1 dəq piyada; Avtobus dayanacağına 2 dəq; 15 dəqiqədə 25 məktəb, 21 bağça; ən yaxın məktəb 1 dəq; 15 dəqiqədə 44 market, 16 aptek; poliklinikaya 2 dəq; Ən yaxın böyük park (≥0.5 ha) 3 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.22; Ən yaxın səs-küy mənbəyi: magistral yol, 710 m; Ətrafın yay səth temperaturu 41.0°C |

### Ən aşağı 10 yaşayış hexagonu

| # | h3_id | Rayon | Ərazi | Ən yaxın OSM məntəqəsi | Yekun | Etibarlılıq | Nəqliyyat | Təhsil | Gündəlik ehtiyac | Yaşıllıq | Səs-küy | İstilik | İzah |
|---:|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| 1 | `8a2ce4a454b7fff` | Qaradağ rayonu | Bakı | Ələt (0.9 km) | 2.1 (təxmini) | low | 0 | 0 | 0 | 6 | 18 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.10; Ən yaxın səs-küy mənbəyi: dəmiryolu, 10 m; Ətrafın yay səth temperaturu 48.1°C |
| 2 | `8a2c0b6c9147fff` | Qaradağ rayonu | Bakı | Qaradağ Stansiyası (0.3 km) | 2.2 (təxmini) | low | 0 | 0 | 0 | 13 | 7 | 2 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 41 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.16; Ən yaxın səs-küy mənbəyi: dəmiryolu, 10 m; Ətrafın yay səth temperaturu 46.0°C (təxmini) |
| 3 | `8a2c0b6c914ffff` | Qaradağ rayonu | Bakı | Qaradağ Stansiyası (0.2 km) | 2.4 (təxmini) | low | 0 | 0 | 0 | 11 | 5 | 7 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 39 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.15; Ən yaxın səs-küy mənbəyi: dəmiryolu, 0 m; Ətrafın yay səth temperaturu 45.7°C (təxmini) |
| 4 | `8a2c0b68918ffff` | Qaradağ rayonu | Bakı | Vəlilər (0.7 km) | 2.5 (təxmini) | low | 0 | 0 | 2 | 9 | 14 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 38 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 1 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.13; Ən yaxın səs-küy mənbəyi: magistral yol, 0 m; Ətrafın yay səth temperaturu 47.3°C |
| 5 | `8a2ce4a45487fff` | Qaradağ rayonu | Bakı | Ələt (0.7 km) | 2.6 (təxmini) | low | 0 | 0 | 0 | 10 | 17 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.14; Ən yaxın səs-küy mənbəyi: dəmiryolu, 20 m; Ətrafın yay səth temperaturu 47.8°C |
| 6 | `8a2ce4a454f7fff` | Qaradağ rayonu | Bakı | Ələt (0.7 km) | 2.7 (təxmini) | low | 0 | 0 | 0 | 14 | 14 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.17; Ən yaxın səs-küy mənbəyi: dəmiryolu, 40 m; Ətrafın yay səth temperaturu 47.9°C |
| 7 | `8a2ce5b9969ffff` | Xəzər rayonu | Bakı | Zirə Südçülük (1.1 km) | 2.8 (təxmini) | low | 0 | 0 | 0 | 13 | 14 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 44 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 40 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 55 dəq; Ən yaxın böyük park (≥0.5 ha) 51 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.17; Ən yaxın səs-küy mənbəyi: dəmiryolu, 10 m; Ətrafın yay səth temperaturu 47.4°C |
| 8 | `8a2c0b6c9adffff` | Qaradağ rayonu | Bakı | Qaradağ Stansiyası (0.4 km) | 3.0 | medium | 0 | 0 | 0 | 12 | 7 | 13 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 39 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.15; Ən yaxın səs-küy mənbəyi: dəmiryolu, 0 m; Ətrafın yay səth temperaturu 45.3°C (təxmini) |
| 9 | `8a2ce4a4548ffff` | Qaradağ rayonu | Bakı | Ələt (0.6 km) | 3.0 (təxmini) | low | 0 | 0 | 0 | 15 | 15 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 60+ dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 60+ dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.18; Ən yaxın səs-küy mənbəyi: dəmiryolu, 40 m; Ətrafın yay səth temperaturu 47.3°C |
| 10 | `8a2ce5b99637fff` | Xəzər rayonu | Bakı | Zirə Südçülük (1.4 km) | 3.1 (təxmini) | low | 0 | 0 | 0 | 15 | 15 | 0 | Metroya piyada 60 dəqiqədən çox; Avtobus dayanacağına 50 dəq; 15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 46 dəq; 15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq; Ən yaxın böyük park (≥0.5 ha) 57 dəq; Ətrafın yaşıllıq indeksi (NDVI) 0.18; Ən yaxın səs-küy mənbəyi: dəmiryolu, 0 m; Ətrafın yay səth temperaturu 47.5°C |

Maska 9-cu mərhələdə gücləndirilib (04-scores, 09-validation): yaşayış landuse-u hexagonun ≥0.55 ha-nı örtməli, qeyri-yaşayış landuse-u üstün olan və ya təcrid olunmuş kiçik bina klasterləri çıxarılır. İndi ən aşağı 10 hexagonun 5-də nəqliyyat 0, gündəlik ehtiyac 5-dən azdır: bunlar şəhərdən uzaq, şose kənarındakı kənd və qəsəbə hissələridir. Bal həm real uzaqlığı, həm də həmin ərazilərdə OSM-də məktəb, market və dayanacaq azlığını əks etdirir.

## 4. Qeydlər

- İzahlar hər hexagon üçün `explanations` (siyahı) və `explanation_text` sütunlarındadır. Dəqiqələr yuvarlaqlaşdırılıb, 60 dəqiqədən uzaq olanlar "60+ dəq" yazılır.
- Hər sətirdə `sources` (data mənbəyi və tarixi) və `computed_at` var. Bunlar CLAUDE.md-dəki "hər balın yanında mənbə və tarix" tələbi üçündür.

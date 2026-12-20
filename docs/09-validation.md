# 09 — Validasiya

- Hesablama tarixi (UTC): 2026-12-19T17:24:50+00:00
- Skript: `pipeline/09_validation.py`; çıxışlar `data/processed/09_validation.csv`, `09_validation.json`, `09_bus_whatif.csv`
- Data: `06_final.parquet` (18,121 hexagon, 6,893 yaşayış), default çəkilər Nəqliyyat 25, Təhsil 20, Gündəlik ehtiyac 20, Yaşıllıq 15, Səs-küy 10, İstilik 10

## 1. Yaşayış maskası

Maskaya iki dəyişiklik edildi (04-scores, `config.yaml` → `residential`):

1. `landuse=industrial|commercial|farmland|cemetery|military|quarry|railway` poliqonları (OSM-dən yeni `landuse_nonres` kateqoriyası, 1,950 obyekt) hexagonun ≥10%-ni örtür, yaşayış landuse payından böyükdür və hexagonda yaşayış tipli bina yoxdursa, hexagon yaşayış sayılmır.
2. `landuse=residential` şərti üçün kəsişmə kifayət deyil, poliqon hexagonun ≥5%-ni örtməlidir. Əvvəlki ən aşağı 10 siyahısında hexagonlar yaşayış poliqonunun kənarına toxunduğu üçün maskaya düşürdü (06-final).

| | Hexagon |
|---|---:|
| Əvvəlki maska (8-ci mərhələ) | 7,638 |
| `landuse=residential` yalnız kənarı ilə toxunan (<5%), binası 5-dən az | 393 |
| Qeyri-yaşayış landuse istisnası ilə çıxan | 352 |
| **Yeni maska** | 6,893 |

Yeni ən aşağı 10 yaşayış hexagonu:

| # | h3_id | Ərazi | Ən yaxın məntəqə | Yekun | Nəqliyyat | Təhsil | Gündəlik | Yaşayış landuse % | Qeyri-yaşayış % | Bina |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `892c0b2e36fffff` | Abşeron rayonu | Şirvan qəsəbəsi (0.8 km) | 0.7 | 0 | 0 | 0 | 24 | 0 | 0 |
| 2 | `892c0b29923ffff` | Abşeron rayonu | Qobustan qəsəbəsi (0.6 km) | 1.2 | 2 | 1 | 2 | 33 | 0 | 4 |
| 3 | `892c0b2de0bffff` | Abşeron rayonu | Şəfəq qəsəbəsi (1.1 km) | 1.3 | 0 | 0 | 0 | 25 | 14 | 0 |
| 4 | `892ce595463ffff` | Abşeron rayonu | Saray (3.1 km) | 1.3 | 0 | 0 | 2 | 66 | 2 | 1 |
| 5 | `892ce5b996bffff` | Bakı | Zirə Südçülük (1.1 km) | 1.5 | 0 | 0 | 0 | 28 | 0 | 0 |
| 6 | `892c0b6c9abffff` | Bakı | Sahil (2.0 km) | 1.6 | 0 | 0 | 0 | 66 | 5 | 2 |
| 7 | `892ce582473ffff` | Bakı | Nübar (1.0 km) | 1.6 | 0 | 1 | 1 | 100 | 63 | 2 |
| 8 | `892ce59297bffff` | Abşeron rayonu | Ceyranbatan (2.5 km) | 1.7 | 0 | 0 | 0 | 37 | 0 | 0 |
| 9 | `892ce592947ffff` | Abşeron rayonu | Ceyranbatan (2.7 km) | 2.0 | 0 | 0 | 0 | 25 | 0 | 0 |
| 10 | `892ce59294fffff` | Abşeron rayonu | Ceyranbatan (2.8 km) | 2.0 | 0 | 0 | 0 | 56 | 0 | 0 |

## 2. Axtarış sıralaması

Metro stansiyaları indeksə ayrıca `metro` növü kimi əlavə edildi (əvvəl yalnız girişlər POI kimi vardı). Sıralama: `uyğunluq + bonus + 4 × prioritet − min(0.4 × km, 12)`; prioritet rayon 6, metro 5, məkan 4, küçə 3, POI 2, ünvan 1; km Fəvvarələr meydanına məsafədir (07-api). Testlər: `api/tests/test_api.py::test_search_ranking`.

| Sorğu | 1-ci nəticə | 2-ci | 3-cü |
|---|---|---|---|
| Gənclik | Gənclik (metro, 4 km) | Gənclik (poi, 7 km) | Gənclik (street, 29 km) |
| 28 May | 28 May (metro, 2 km) | 28 May F (poi, 1 km) | 28 May D (poi, 2 km) |
| Nərimanov | Nərimanov rayonu (place/rayon, 5 km) | Nəriman Nərimanov (metro, 5 km) | Nərimanov küç. (street, 10 km) |
| Əhmədli | Əhmədli (metro, 10 km) | Əhmədli (place/suburb, 9 km) | Əhmədli (place/village, 9 km) |
| Xırdalan | Xırdalan (place/city, 12 km) | Xırdalan (place/city, 13 km) | Xırdalan (poi, 13 km) |
| Binəqədi qəsəbəsi | Binəqədi (place/town, 11 km) | Binəqədi (place/suburb, 11 km) | Binəqədi rayonu (place/rayon, 7 km) |

## 3. 20 tanınmış ünvan

Qruplar: **yüksək** ≥70, **orta** 45–70, **aşağı** <45. Gözlənilən qrup ünvanın ümumi təsvirinə görə öncədən yazılıb (sütun "Niyə"), sonra bal hesablanıb. Nöqtə axtarışın ilk uyğun nəticəsidir (metro stansiyası və ya OSM `place` nöqtəsi). Nöqtə yaşayış hexagonuna düşmürsə, ən yaxın yaşayış hexagonu götürülür (`k`). "Halqa" hexagon və 6 qonşusunun ortalamasıdır.

| Ünvan | Tapılan | Niyə | Gözlənilən | Bal | Halqa | Real | Uyğun | k | Nəql. | Təhs. | Gündəlik | Yaşıl. | Səs | İstilik | Etib. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 May | 28 May | mərkəz, iki xəttin qovşağı, sıx xidmət | yüksək | 49.5 | 48.0 | orta | ✗ | 0 | 70 | 60 | 77 | 54 | 0 | 62 | high |
| Fəvvarələr meydanı | Fəvvarələr Meydanı | tarixi mərkəz, metro və xidmət yaxın | yüksək | 53.3 | 47.6 | orta | ✗ | 0 | 69 | 37 | 73 | 81 | 31 | 70 | high |
| Gənclik | Gənclik | mərkəzə yaxın, metro, Gənclik parkı | yüksək | 36.5 | 44.1 | aşağı | ✗ | 0 | 69 | 29 | 51 | 39 | 0 | 69 | high |
| Nərimanov metro | Nəriman Nərimanov | sıx yaşayış, metro, Gənclik Mall | yüksək | 76.4 | 64.2 | yüksək | ✓ | 0 | 77 | 66 | 73 | 90 | 100 | 88 | high |
| Elmlər Akademiyası | Elmlər Akademiyası | Yasamal, metro, universitetlər | yüksək | 55.5 | 51.8 | orta | ✗ | 0 | 94 | 55 | 76 | 68 | 0 | 79 | high |
| İnşaatçılar | İnşaatçılar | Yasamal, metro, sıx məhəllə | yüksək | 38.7 | 45.9 | aşağı | ✗ | 0 | 60 | 51 | 58 | 16 | 100 | 8 | high |
| Memar Əcəmi | Memar Əcəmi | Nəsimi/Binəqədi sərhədi, iki xətt, bazar | yüksək | 77.6 | 68.6 | yüksək | ✓ | 0 | 85 | 82 | 83 | 60 | 100 | 79 | high |
| Nizami metro | Nizami | mərkəz, metro | yüksək | 47.2 | 47.0 | orta | ✗ | 0 | 77 | 60 | 79 | 40 | 13 | 33 | high |
| 8-ci km | 8-ci km Bazarı | sıx, amma magistral və sənaye yaxın | orta | 41.6 | 54.2 | aşağı | ✗ | 0 | 47 | 68 | 67 | 44 | 0 | 50 | high |
| Əhmədli | Əhmədli | metro var, yaşıllıq az, yay isti | orta | 48.6 | 53.0 | orta | ✓ | 0 | 66 | 62 | 52 | 61 | 8 | 75 | high |
| Həzi Aslanov | Həzi Aslanov | xəttin sonu, yeni massivlər | orta | 68.0 | 60.0 | orta | ✓ | 0 | 81 | 85 | 80 | 40 | 100 | 61 | high |
| Neftçilər | Neftçilər | metro var, sənaye zonasına yaxın | orta | 57.6 | 57.9 | orta | ✓ | 0 | 77 | 71 | 83 | 64 | 8 | 64 | high |
| Qara Qarayev | Qara Qarayev | metro, sıx sovet massivi, magistral | orta | 48.0 | 56.9 | orta | ✓ | 0 | 74 | 60 | 64 | 47 | 0 | 82 | high |
| Koroğlu | Koroğlu | metro, böyük qovşaq və magistral | orta | 35.3 | 29.2 | aşağı | ✗ | 0 | 56 | 22 | 26 | 56 | 42 | 41 | high |
| Bakmil | Bakmil | metro, amma depo və sənaye ətrafı | orta | 15.6 | 31.0 | aşağı | ✗ | 1 | 16 | 4 | 9 | 19 | 12 | 88 | medium |
| Binəqədi qəsəbəsi | Binəqədi | metrosuz qəsəbə, infrastruktur zəif | aşağı | 50.9 | 47.0 | orta | ✗ | 0 | 59 | 56 | 61 | 35 | 100 | 38 | medium |
| Sulutəpə | Sulutəpə | metrosuz, dağınıq fərdi evlər | aşağı | 27.3 | 29.5 | aşağı | ✓ | 0 | 9 | 28 | 41 | 21 | 100 | 31 | medium |
| Biləcəri | Biləcəri | metrosuz, dəmiryolu qovşağı | aşağı | 52.8 | 41.8 | orta | ✗ | 0 | 57 | 66 | 82 | 37 | 43 | 45 | high |
| Masazır | Masazır | Abşeron, metrosuz, yeni tikililər | aşağı | 27.5 | 27.9 | aşağı | ✓ | 0 | 9 | 30 | 22 | 20 | 100 | 76 | medium |
| Xırdalan | Xırdalan | şəhər, xidmət var, metro yoxdur | orta | 65.5 | 59.4 | orta | ✓ | 0 | 50 | 62 | 75 | 93 | 100 | 60 | high |

Uyğunluq: **9/20** (halqa ortalaması ilə 9/20). Gözlənilən qrupun sırası ilə bal arasında Spearman ρ = 0.30.

Uyğunsuzluqlar (avtomatik, ən güclü 3 komponent):

- **28 May** (yüksək → orta, 49.5): aşağı çəkən: Səs-küy 0, Yaşıllıq 54, Təhsil 60
- **Fəvvarələr meydanı** (yüksək → orta, 53.3): aşağı çəkən: Səs-küy 31, Təhsil 37, Nəqliyyat 69
- **Gənclik** (yüksək → aşağı, 36.5): aşağı çəkən: Səs-küy 0, Təhsil 29, Yaşıllıq 39
- **Elmlər Akademiyası** (yüksək → orta, 55.5): aşağı çəkən: Səs-küy 0, Təhsil 55, Yaşıllıq 68
- **İnşaatçılar** (yüksək → aşağı, 38.7): aşağı çəkən: İstilik 8, Yaşıllıq 16, Təhsil 51
- **Nizami metro** (yüksək → orta, 47.2): aşağı çəkən: Səs-küy 13, İstilik 33, Yaşıllıq 40
- **8-ci km** (orta → aşağı, 41.6): aşağı çəkən: Səs-küy 0, Yaşıllıq 44, Nəqliyyat 47
- **Koroğlu** (orta → aşağı, 35.3): aşağı çəkən: Təhsil 22, Gündəlik ehtiyac 26, İstilik 41
- **Bakmil** (orta → aşağı, 15.6): aşağı çəkən: Təhsil 4, Gündəlik ehtiyac 9, Səs-küy 12
- **Binəqədi qəsəbəsi** (aşağı → orta, 50.9): yuxarı çəkən: Səs-küy 100, Gündəlik ehtiyac 61, Nəqliyyat 59
- **Biləcəri** (aşağı → orta, 52.8): yuxarı çəkən: Gündəlik ehtiyac 82, Təhsil 66, Nəqliyyat 57

## 4. Avtobus əmsalı üzrə what-if

`transport = max(metro, avtobus × bus_factor)`. Hazırkı dəyər 0.8-dir (4-cü mərhələdə təsdiqlənib). Cədvəl yalnız təhlildir, config dəyişməyib.

| bus_factor | Uyğunluq | Yaşayış median | Binəqədi qəsəbəsi | Biləcəri | Xırdalan | Sulutəpə | Masazır | 8-ci km |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.8 | 9/20 | 22.0 | 50.9 | 52.9 | 65.5 | 27.3 | 27.5 | 41.6 |
| 0.6 | 9/20 | 21.4 | 48.3 | 50.3 | 61.4 | 26.7 | 26.8 | 38.7 |
| 0.5 | 9/20 | 21.1 | 47.0 | 48.0 | 59.4 | 26.7 | 26.4 | 38.7 |
| 0.0 | 11/20 | 19.4 | 34.9 | 38.4 | 49.2 | 26.7 | 24.7 | 38.7 |

## 5. Həssaslıq testi (çəki ±10)

Hər komponentin çəkisi ayrıca +10 və −10 dəyişdirilir (0-dan aşağı düşmür), qalanları default qalır. Vahidin balı onun yaşayış hexagonlarının median yekun balıdır.

### 5.1. Rayonlar (OSM-də poliqonu tam olan 5 rayon)

Baza sıralama: Nəsimi rayonu (50.7) > Nərimanov rayonu (47.7) > Nizami rayonu (47.2) > Yasamal rayonu (45.3) > Binəqədi rayonu (26.7)

| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi | Sıralama |
|---|---:|---:|---:|---:|---:|---:|---|
| Nəqliyyat | +10 | 35 | 1.00 | 0 | 0 | 1.2 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Nəqliyyat | -10 | 15 | 1.00 | 0 | 0 | 0.6 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Təhsil | +10 | 30 | 1.00 | 0 | 0 | 0.8 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Təhsil | -10 | 10 | 1.00 | 0 | 0 | 0.7 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Gündəlik ehtiyac | +10 | 30 | 1.00 | 0 | 0 | 1.4 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Gündəlik ehtiyac | -10 | 10 | 0.80 | 2 | 1 | 1.7 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Yaşıllıq | +10 | 25 | 1.00 | 0 | 0 | 0.8 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Yaşıllıq | -10 | 5 | 0.80 | 2 | 1 | 0.9 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Səs-küy | +10 | 20 | 0.80 | 2 | 1 | 3.1 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Səs-küy | -10 | 0 | 0.60 | 3 | 2 | 6.8 | Nəsimi rayonu > Yasamal rayonu > Nərimanov rayonu > Nizami rayonu > Binəqədi rayonu |
| İstilik | +10 | 20 | 1.00 | 0 | 0 | 1.1 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| İstilik | -10 | 0 | 1.00 | 0 | 0 | 1.8 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |

### 5.2. Məhəllələr (ən yaxın OSM `place` üzrə, ≥20 yaşayış hexagonu olan 89 vahid)

| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi |
|---|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | +10 | 35 | 0.96 | 63 | 7 | 2.3 |
| Nəqliyyat | -10 | 15 | 0.96 | 61 | 9 | 2.8 |
| Təhsil | +10 | 30 | 0.96 | 64 | 10 | 2.0 |
| Təhsil | -10 | 10 | 0.95 | 56 | 9 | 1.9 |
| Gündəlik ehtiyac | +10 | 30 | 0.96 | 64 | 6 | 1.4 |
| Gündəlik ehtiyac | -10 | 10 | 0.95 | 63 | 10 | 1.7 |
| Yaşıllıq | +10 | 25 | 0.95 | 60 | 8 | 1.6 |
| Yaşıllıq | -10 | 5 | 0.95 | 67 | 8 | 2.3 |
| Səs-küy | +10 | 20 | 0.93 | 72 | 17 | 5.5 |
| Səs-küy | -10 | 0 | 0.92 | 75 | 16 | 6.8 |
| İstilik | +10 | 20 | 0.92 | 67 | 12 | 4.0 |
| İstilik | -10 | 0 | 0.89 | 83 | 14 | 4.5 |

## 6. Doyma düzəlişi: əvvəl və sonra

9-cu mərhələnin ilk versiyasında nəqliyyat, təhsil və gündəlik ehtiyac xətti plato ilə hesablanırdı və mərkəzdə 100-ə doyurdu: mərkəzi məhəllələr bir-birindən ayrılmırdı. Dəyişikliklər:

1. Vaxt balı xətti plato əvəzinə məsafə azalmasıdır: `bal = 100 × exp(-t / τ)`, τ (dəq): metro 12, bus_stop 6, school 8, kindergarten 8, market 5, pharmacy 6, clinic 10, park 8.
2. Təhsil və gündəlik ehtiyacda say balı azalan gəlirlidir: `bal = 100 × (1 − exp(-n / k))`, n — 15 dəqiqədəki obyekt sayı, k: school 3, kindergarten 3, market 8, pharmacy 3. Kateqoriya balı = vaxt 60% + say 40% (poliklinika yalnız vaxtla).
3. Yekun bal = çəkili ortalama 70% + ən zəif 2 komponentin ortalaması 30% (`final.weakest.enabled: true`).
4. `bus_factor` 0.8 qalıb.

τ və k sizin verdiyiniz dəyərlərdir, tənzimlənməyib. Hədəf paylanma (p90 ≤ 85, median 40–60, 95+ alan < 1%) `reliability ∈ {high}` olan hexagonlarda, yəni OSM-in yaxşı xəritələndiyi şəhər hissəsində yoxlanır (`final.targets`, testi `test_distribution_targets`). Bütün yaşayış hexagonlarında median hədəfdən aşağıdır: onların çoxu metrodan 60+ dəqiqə uzaq qəsəbə və bağ massivləridir və bu, doğru nəticədir. Bütün yaşayış hexagonlarında median 40-a çatmaq üçün τ-nu təxminən 3.5 dəfə artırmaq lazım idi, bu da mərkəzdə doymanı qaytarardı.

### 6.1. Paylanma və hədəflər

| Model / hissə | n | p10 | p25 | median | p75 | p90 | max | ≥95 | Hədəf |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| Əvvəl, yaşayış (hamısı) | 6,893 | 16.9 | 23.9 | 36.7 | 54.8 | 73.4 | 97.3 | 0.03% | — |
| Sonra, yaşayış (hamısı) | 6,893 | 11.4 | 15.1 | 22.0 | 32.4 | 45.3 | 77.6 | 0.00% | — |
| Əvvəl, reliability high | 1,313 | 50.8 | 62.2 | 73.3 | 80.9 | 86.8 | 97.3 | 0.15% | ✗ |
| Sonra, reliability high | 1,313 | 28.5 | 36.1 | 44.8 | 54.2 | 61.5 | 77.6 | 0.00% | ✓ |

### 6.2. Histogram (yaşayış hexagonları, 10 ballıq intervallar)

| Bal | Əvvəl % | | Sonra % | | Əvvəl % (high) | Sonra % (high) |
|---|---:|:---|---:|:---|---:|---:|
| 0–10 | 1.0 | █ | 5.3 | ███ | 0.0 | 0.0 |
| 10–20 | 15.1 | ████████ | 38.2 | ███████████████████ | 0.2 | 2.1 |
| 20–30 | 21.7 | ███████████ | 27.3 | ██████████████ | 0.5 | 10.2 |
| 30–40 | 17.3 | █████████ | 14.2 | ███████ | 2.2 | 22.3 |
| 40–50 | 14.7 | ███████ | 8.1 | ████ | 6.2 | 30.5 |
| 50–60 | 9.7 | █████ | 4.5 | ██ | 12.0 | 22.5 |
| 60–70 | 8.0 | ████ | 2.0 | █ | 19.9 | 10.7 |
| 70–80 | 7.0 | ████ | 0.3 |  | 30.8 | 1.8 |
| 80–90 | 4.6 | ██ | 0.0 |  | 24.4 | 0.0 |
| 90–100 | 0.7 |  | 0.0 |  | 3.7 | 0.0 |

Hər █ yaşayış hexagonlarının 2%-idir.

### 6.3. Komponentlər: median və 95+ payı

| Komponent | Median əvvəl | Median sonra | ≥95 əvvəl | ≥95 sonra |
|---|---:|---:|---:|---:|
| Nəqliyyat | 0.0 | 5.4 | 0.8% | 0.0% |
| Təhsil | 25.8 | 14.5 | 5.4% | 0.0% |
| Gündəlik ehtiyac | 39.1 | 20.9 | 7.6% | 0.0% |
| Yaşıllıq | 31.4 | 27.6 | 0.6% | 0.1% |
| Səs-küy | 100.0 | 100.0 | 73.3% | 73.3% |
| İstilik | 53.8 | 53.8 | 5.7% | 5.7% |

Səs-küy və istilik dəyişməyib. Yaşıllıq parka məsafə hissəsində dəyişib (NDVI hissəsi eynidir).

### 6.4. Rayonlar üzrə median

| Rayon / region | Yaşayış hexagonu | Median əvvəl | Median sonra | Fərq | Yer əvvəl | Yer sonra |
|---|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 88 | 78.4 | 50.8 | -27.7 | 1 | 1 |
| Nərimanov rayonu | 106 | 74.7 | 47.7 | -27.0 | 3 | 2 |
| Nizami rayonu | 110 | 76.2 | 47.2 | -29.0 | 2 | 3 |
| Yasamal rayonu | 117 | 74.6 | 45.3 | -29.3 | 4 | 4 |
| Binəqədi rayonu | 562 | 45.1 | 26.6 | -18.5 | 5 | 5 |
| *Bakı (region)* | 5,798 | 37.0 | 22.1 | -14.9 | | |
| *Abşeron rayonu (region)* | 1,095 | 35.6 | 21.5 | -14.1 | | |

Rayonların sırası demək olar dəyişməyib (yalnız Nizami rayonu 2→3, Nərimanov rayonu 3→2). Binəqədi rayonu ilə mərkəzi rayonlar arasındakı fərq qalır, mərkəzi rayonların medianı isə 75–78-dən 45–51-ə enib.

### 6.5. Ən yüksək 10 hexagon (sonra)

| # | h3_id | Rayon / region | Ərazi | Əvvəl | Sonra | Etib. | Nəq | Təh | Gün | Yaş | Səs | İst |
|---:|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `892ce58002fffff` | Nəsimi rayonu | 4-cü Mikrorayon | 94.5 | 77.6 | high | 85 | 82 | 83 | 60 | 100 | 79 |
| 2 | `892ce580147ffff` | Binəqədi rayonu | 4-cü Mikrorayon | 92.1 | 77.3 | high | 64 | 91 | 93 | 69 | 100 | 86 |
| 3 | `892ce580037ffff` | Nəsimi rayonu | 4-cü Mikrorayon | 93.7 | 76.7 | high | 71 | 75 | 71 | 81 | 100 | 99 |
| 4 | `892ce580a53ffff` | Nərimanov rayonu | Dərnəgül | 97.3 | 76.4 | high | 77 | 66 | 73 | 90 | 100 | 88 |
| 5 | `892ce58e1cbffff` | Nizami rayonu | Əhmədli | 91.2 | 75.2 | high | 71 | 67 | 76 | 90 | 97 | 82 |
| 6 | `892ce58ecdbffff` | Bakı | Bakıxanov | 90.9 | 75.0 | high | 66 | 85 | 83 | 68 | 100 | 84 |
| 7 | `892ce5801cbffff` | Nəsimi rayonu | 4-cü Mikrorayon | 89.8 | 74.6 | high | 66 | 81 | 83 | 77 | 100 | 70 |
| 8 | `892ce58ecd3ffff` | Bakı | Bakıxanov | 91.0 | 72.7 | high | 66 | 77 | 67 | 81 | 100 | 80 |
| 9 | `892ce580eb3ffff` | Binəqədi rayonu | Rəsulzadə | 93.5 | 72.2 | high | 75 | 65 | 84 | 64 | 100 | 74 |
| 10 | `892ce581cb7ffff` | Nəsimi rayonu | Bakı | 88.3 | 72.1 | high | 77 | 80 | 81 | 69 | 53 | 98 |

### 6.6. Ən aşağı 10 hexagon (sonra)

| # | h3_id | Rayon / region | Ərazi | Əvvəl | Sonra | Etib. | Nəq | Təh | Gün | Yaş | Səs | İst |
|---:|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `892c0b2e36fffff` | Abşeron rayonu | Şirvan qəsəbəsi | 1.0 | 0.7 | low | 0 | 0 | 0 | 6 | 0 | — |
| 2 | `892c0b29923ffff` | Abşeron rayonu | Qobustan qəsəbəsi | 0.4 | 1.2 | medium | 2 | 1 | 2 | 2 | 0 | — |
| 3 | `892ce595463ffff` | Abşeron rayonu | Saray | 1.3 | 1.3 | low | 0 | 0 | 2 | 8 | 0 | 0 |
| 4 | `892c0b2de0bffff` | Abşeron rayonu | Şəfəq qəsəbəsi | 1.7 | 1.3 | low | 0 | 0 | 0 | 11 | 0 | — |
| 5 | `892ce5b996bffff` | Bakı | Zirə Südçülük | 2.1 | 1.5 | low | 0 | 0 | 0 | 14 | 0 | 0 |
| 6 | `892c0b6c9abffff` | Bakı | Sahil | 2.2 | 1.6 | medium | 0 | 0 | 0 | 14 | 0 | — |
| 7 | `892ce582473ffff` | Bakı | Nübar | 2.0 | 1.6 | medium | 0 | 1 | 1 | 11 | 0 | — |
| 8 | `892ce59297bffff` | Abşeron rayonu | Ceyranbatan | 2.4 | 1.7 | low | 0 | 0 | 0 | 16 | 0 | 0 |
| 9 | `892ce592d23ffff` | Abşeron rayonu | Stansiya Sumqayıt | 2.8 | 2.0 | low | 0 | 0 | 0 | 17 | 0 | — |
| 10 | `892ce592947ffff` | Abşeron rayonu | Ceyranbatan | 2.8 | 2.0 | low | 0 | 0 | 0 | 17 | 0 | — |

Sütunlar: Nəq — nəqliyyat, Təh — təhsil, Gün — gündəlik ehtiyac, Yaş — yaşıllıq, Səs — səs-küy, İst — istilik. Əvvəlki model fayl kimi `data/processed/06_final_before_decay.parquet`-da saxlanılıb (git-də deyil).

## 7. Sanity testləri

`api/tests/test_sanity.py` (pytest):

- `time_score = 100 × exp(-t/τ)` hər kateqoriya üçün ciddi azalır, t = τ-da 100/e-dir, null vaxt 0 verir; `count_score` 0-dan başlayır, artır və hər əlavə obyektin töhfəsi azalır;
- metro yaxınlaşdıqca `transport = max(metro, avtobus × bus_factor)` azalmır (sintetik və real 03/04 datası üzrə);
- null komponent yekun balı 0-a çəkmir: yekun bal mövcud komponentlərdən hesablanır (ən zəif iki komponent də yalnız mövcud və çəkisi > 0 olanlardan seçilir), mövcud komponentlərin min–max aralığındadır və null-u 0 saymaqdan yüksəkdir; istilik çəkisi 100 olsa belə, LST-siz hexagonların balı dəyişmir;
- bir pis komponent (səs-küy 0, qalanları 90) yekun balı adi ortalamadan ən azı 10 bal aşağı salır; `weakest.enabled: false` ilə adi ortalama qayıdır;
- yüksək etibarlı hexagonlarda paylanma hədəfləri (`final.targets`) ödənir;
- 06-dakı bütün komponent və yekun ballar, həmçinin 25 təsadüfi çəki dəsti ilə hesablanan ballar 0–100 aralığındadır, effektiv çəkilərin cəmi 100%-dir;
- yaşayış olmayan hexagonun balı yoxdur, hər yaşayış hexagonunun balı var.

## 8. Frontend düzəlişləri

- Xəritə etiketləri: hər simvol qatında `text-field = coalesce(name:az, name)` (OpenFreeMap stili default `name:en`-ə üstünlük verirdi).
- Rəng: hexagon dolğusu, kartdakı bal nişanı, komponent zolaqları, axtarış nişanları və leqenda eyni `scoreColor()` funksiyasından gəlir (`web/src/lib/colors.ts`); hexagonların rəngi JS-də hesablanıb feature-a `color` kimi yazılır.
- Çəkisi 0 olan komponent kartda `opacity: 0.4` ilə göstərilir.
- Screenshot-lar yeniləndi: `docs/08-frontend/01-desktop-card-weights.png`, `02-mobile-bottom-sheet.png`.

## 9. Nəticələr və bilinən məhdudiyyətlər

### 9.1. Əsas nəticə

- Doyma aradan qalxıb. Nəqliyyat, təhsil və gündəlik ehtiyacda 95+ alan yaşayış hexagonu 0%-dir (əvvəl 0.8%, 5.4%, 7.6%). Yekun balın maksimumu 97.3-dən 77.6-ya enib, mərkəzi rayonlar bir-birindən yenə də ayrılır (6.4).
- Yüksək etibarlı (`reliability=high`) 1,313 hexagonda hədəflər ödənir: median 44.8, p90 61.5, 95+ alan 0% (6.1).
- Bütün yaşayış hexagonlarında median 22.0-dir, yəni 40–60 hədəfindən aşağıdır. Bu, gözlənilən nəticədir. Yaşayış hexagonlarının 82%-i metrodan 60+ dəqiqə uzaqdadır, onların çoxu qəsəbə və bağ massivləridir. Bu hexagonlarda `exp(-t/τ)` nəqliyyat, təhsil və gündəlik ehtiyacı düzgün olaraq aşağı qiymətləndirir. Tənzimləmə zamanı yoxlanıb: ən zəif komponent əlavəsi olmadan median 28.1 olur. Bütün yaşayış hexagonlarında median 40 üçün τ-nu təxminən 3.5–4 dəfə artırmaq və k-nı iki dəfə azaltmaq lazım idi. Bu, mərkəzdə doymanı geri qaytarardı.
- Ən zəif iki komponent əlavəsi işləyir: magistral kənarındakı mərkəzi nöqtələr (səs-küy 0) əvvəlki 67–81 əvəzinə 36–56 alır: 28 May 79.6 → 49.5, Gənclik 66.7 → 36.5, Elmlər Akademiyası 81.1 → 55.5.

### 9.2. 20 ünvan

- Uyğunluq 9/20 oldu (əvvəl 10/20), Spearman ρ 0.30. Qrup hədləri (yüksək ≥70, orta 45–70) köhnə, doymuş paylanma üçün yazılıb. Tapşırığa uyğun olaraq τ və k bu qruplara uyğunlaşdırılmayıb.
- Uyğunsuzluqların istiqaməti dəyişib. Əvvəl hamısı "gözləntidən yüksək" idi, indi mərkəzi metro nöqtələri "yüksək" əvəzinə "orta/aşağı" çıxır. Əsas səbəb səs-küydür: 28 May, Gənclik və Elmlər Akademiyasında hexagon prospektə 50 m-dədir, səs-küy 0-dır və ən zəif iki komponentin içinə düşür. İnşaatçılarda istilik 8, yaşıllıq 16-dır.
- Metrosuz qəsəbə mərkəzləri (Binəqədi 50.9, Biləcəri 52.9) hələ də "orta" alır. Səbəb: avtobus 2–3 dəq-dir (`bus_factor` 0.8), OSM-də 15 dəqiqədə çoxlu market var və səs-küy 100-dür. `bus_factor=0` olarsa, 35–38-ə enirlər (bölmə 4).
- Sıralama ağlabatandır: Memar Əcəmi (77.6) və Nərimanov (76.4) ən yuxarıdadır, Bakmil (15.6), Sulutəpə (27.3) və Masazır (27.5) ən aşağıdadır.

### 9.3. Həssaslıq

- **Rayonlar:** ±10 çəki dəyişikliyi 12 ssenaridən 8-də sıralamanı dəyişmir. Qalanlarda yalnız bal fərqi 0.5 olan Nərimanov↔Nizami cütü yer dəyişir. Səs-küy çəkisi 0 olanda isə Yasamal 4-cüdən 2-ci yerə qalxır. Binəqədi rayonu hər ssenaridə sonuncudur, Nəsimi birincidir.
- **Məhəllələr:** Kendall τ 0.89–0.96. Ən həssas komponentlər səs-küy və istilikdir (bal dəyişməsi 6.8-ə qədər). Səs-küy çəkisi 0 olanda o, ən zəif iki komponentdən çıxır, bu da magistral kənarındakı məhəllələrin balını hiss olunacaq qədər qaldırır.

### 9.4. Görülən düzəlişlər

1. Yaşayış maskası: qeyri-yaşayış landuse istisnası, `landuse=residential` üçün 5% minimum pay (bölmə 1).
2. Axtarış: metro stansiyaları indeksdə, prioritet və mərkəzə məsafə sıralamada, "qəsəbəsi" sözü məkan işarəsi kimi (bölmə 2).
3. Doyma: məsafə azalması, azalan gəlirli say balı, ən zəif iki komponent əlavəsi (bölmə 6). `pipeline/config.yaml`: `scores.decay_tau_min`, `scores.count.k`, `scores.mix`, `final.weakest`, `final.targets`. API eyni `blend()` funksiyasından istifadə edir, ona görə istifadəçi çəkiləri dəyişəndə də əlavə tətbiq olunur.
4. Testlər: `api/tests/test_sanity.py` 11 test. Cəmi 42 test keçir.
5. Frontend: azərbaycanca etiketlər, vahid rəng funksiyası, çəkisi 0 olan komponentin solğun göstərilməsi (bölmə 8).

### 9.5. Toxunulmayanlar (qərar sizindir)

- **20 ünvanın qrup hədləri.** Yeni paylanmada "yüksək ≥70" yalnız 6.5-dəki ən yaxşı hexagonlara aiddir. Hədləri, məsələn, yüksək ≥60 və orta 35–60 etmək olar, amma bu, validasiyanı modelə uyğunlaşdırmaq olardı.
- **Səs-küy ikili paylanır.** Hexagonların 73%-i 100, qalanlarının çoxu 0 alır. Ən zəif iki komponent əlavəsi ilə səs-küy indi yekun bala çəkisindən (10%) xeyli güclü təsir edir. Səs-küyü də `exp` ilə yumşaltmaq olar.
- **`bus_factor`** 0.8 saxlanılıb (tapşırığa görə).
- **Frontend** kartı ən zəif komponent əlavəsini ayrıca izah etmir: bal dəyişib, amma kartda "bu bal ən zəif iki komponentə görə X bal aşağıdır" kimi sətir yoxdur. Bu, növbəti addım ola bilər.

### 9.6. Bilinən məhdudiyyətlər

**Data əhatəsi**

- OSM datası BBBike Baku kəsiyindən gəlir: geoBoundaries sərhədinin 50.5%-i (Bakı 75%, Abşeron 23.5%). Qərbi və şimal-qərbi Abşeron, cənub-qərb grid-də yoxdur (02-h3-grid). Overpass və Geofabrik bu mühitdən əlçatan deyil.
- Rayon sərhədləri OSM-də yalnız 5 rayon üçün tamdır (Binəqədi, Nərimanov, Nəsimi, Nizami, Yasamal). Rayon sıralaması bu 5 rayonla məhdudlaşır.
- Kəsik kənarındakı hexagonlarda obyektlər kəsikdən kənarda qala bilər, ona görə bal aşağı çıxa bilər.

**Yaşayış maskası**

- Bakıda binaların 70%-i `building=yes`-dir, yaşayış tipi məlum deyil. İstisna yalnız `house|apartments|residential|…` tag-lı binalarla ləğv olunur.
- OSM-də bina örtüyü zəifdir: binası xəritələnməmiş, `landuse=residential` poliqonu olmayan real yaşayış yerləri maskadan kənarda qalır.
- Ən aşağı ballar şose kənarındakı uzaq kənd hissələridir (Qobustan, Şirvan, Saray). Bal həm real uzaqlığı, həm də bu ərazilərdə OSM-də məktəb, market və dayanacaq azlığını əks etdirir.

**Peyk qatları**

- LST qərbdə yoxdur (lon 49.47–49.78): 759 yaşayış hexagonunda istilik balı null-dur, çəkisi digərlərinə paylanır (05-satellite).
- LST səth temperaturudur, hava temperaturu deyil. Sahil hexagonlarında dəniz pikselləri NDVI-ni aşağı, istilik balını yüksək göstərir.

**OSM boşluqları**

- Bağça, poliklinika və market xəritələnməsi qeyri-bərabərdir. Məsələn, Gənclik ətrafında 15 dəqiqədə OSM-də 0 bağça var. Mərkəzdə bu boşluqlar balı aşağı salır, yaxşı xəritələnmiş qəsəbə mərkəzlərində isə bal yüksək çıxır.
- `8-ci km` OSM-də `place` kimi yoxdur. Validasiyada "8-ci km Bazarı" POI-si götürülüb.
- Metro stansiyalarının bəzilərinin nöqtəsi platforma və ya depo üzərindədir (Bakmil). Piyada şəbəkəsində stansiyaya giriş yolu real girişdən uzun çıxa bilər.
- Səs-küy düz məsafə proksisidir: tıxac, hündürlük və binaların ekranı nəzərə alınmır. Bal 50–300 m arasında 0-dan 100-ə keçir, ona görə paylanması iki qütblüdür.

**Validasiyanın özü**

- Gözlənilən qruplar bir nəfərin ümumi təsəvvürünə əsaslanır, ölçülmüş həqiqət deyil. Növbəti addım: real istifadəçi və ya agentlik qiymətləndirməsi, mənzil qiymətləri ilə korrelyasiya.

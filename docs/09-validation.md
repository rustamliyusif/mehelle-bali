# 09 — Validasiya

- Hesablama tarixi (UTC): 2026-12-23T15:52:15+00:00
- Skript: `pipeline/09_validation.py`; çıxışlar `data/processed/09_validation.csv`, `09_validation.json`, `09_bus_whatif.csv`
- Data: `06_final.parquet` (253,197 hexagon, res 10, 48,232 yaşayış), default çəkilər Nəqliyyat 25, Təhsil 20, Gündəlik ehtiyac 20, Yaşıllıq 15, Səs-küy 10, İstilik 10

## 1. Yaşayış maskası

Qaydalar və hədlər: docs/04-scores.md (`config.yaml` → `residential`). Res 9 ilə müqayisə: docs/13-res10.md.

| | Hexagon |
|---|---:|
| Sıxlıq və ya landuse şərti | 52,875 |
| Qeyri-yaşayış landuse istisnası ilə çıxan | 3,291 |
| Təcrid süzgəci ilə çıxan | 1,858 |
| Boşluq doldurma ilə əlavə olunan | 506 |
| **Yaşayış** | 48,232 |

Yeni ən aşağı 10 yaşayış hexagonu:

| # | h3_id | Ərazi | Ən yaxın məntəqə | Yekun | Nəqliyyat | Təhsil | Gündəlik | Yaşayış landuse % | Qeyri-yaşayış % | Bina |
|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | `8a2ce4a454b7fff` | Bakı | Ələt (0.9 km) | 1.1 | 0 | 0 | 0 | 28 | 0 | 2 |
| 2 | `8a2c0b68918ffff` | Bakı | Vəlilər (0.7 km) | 1.5 | 0 | 0 | 2 | 0 | 4 | 2 |
| 3 | `8a2c0b6c914ffff` | Bakı | Qaradağ Stansiyası (0.2 km) | 1.6 | 0 | 0 | 0 | 34 | 0 | 5 |
| 4 | `8a2c0b6c9adffff` | Bakı | Qaradağ Stansiyası (0.4 km) | 1.6 | 0 | 0 | 0 | 24 | 0 | 7 |
| 5 | `8a2ce5954607fff` | Abşeron rayonu | Yeni Saray (0.9 km) | 1.7 | 0 | 0 | 2 | 56 | 0 | 0 |
| 6 | `8a2c0b2c5d87fff` | Abşeron rayonu | Şirvan qəsəbəsi (0.7 km) | 1.8 | 0 | 0 | 0 | 0 | 20 | 7 |
| 7 | `8a2c0b6c9a8ffff` | Bakı | Qaradağ Stansiyası (0.2 km) | 1.8 | 0 | 0 | 0 | 20 | 0 | 2 |
| 8 | `8a2ce5b99637fff` | Bakı | Zirə Südçülük (1.4 km) | 1.9 | 0 | 0 | 0 | 11 | 34 | 1 |
| 9 | `8a2c0b2de087fff` | Abşeron rayonu | Şəfəq qəsəbəsi (1.1 km) | 2.0 | 0 | 0 | 0 | 38 | 6 | 0 |
| 10 | `8a2c0b2e330ffff` | Abşeron rayonu | Şirvan qəsəbəsi (1.9 km) | 2.0 | 0 | 0 | 0 | 0 | 0 | 1 |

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

Qruplar: **yüksək** ≥70, **orta** 45–70, **aşağı** <45. Gözlənilən qrup ünvanın ümumi təsvirinə görə öncədən yazılıb (sütun "Niyə"), sonra bal hesablanıb. Nöqtə axtarışın ilk uyğun nəticəsidir (metro stansiyası və ya OSM `place` nöqtəsi). Nöqtə yaşayış hexagonuna düşmürsə, ən yaxın yaşayış hexagonu götürülür (`k`). "Halqa" 0.78 km²-lik qonşuluğun ortalamasıdır.

| Ünvan | Tapılan | Niyə | Gözlənilən | Bal | Halqa | Real | Uyğun | k | Nəql. | Təhs. | Gündəlik | Yaşıl. | Səs | İstilik | Etib. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 May | 28 May | mərkəz, iki xəttin qovşağı, sıx xidmət | yüksək | 65.3 | 60.4 | orta | ✗ | 0 | 94 | 66 | 72 | 48 | 61 | 52 | high |
| Fəvvarələr meydanı | Fəvvarələr Meydanı | tarixi mərkəz, metro və xidmət yaxın | yüksək | 70.0 | 60.9 | yüksək | ✓ | 0 | 47 | 83 | 81 | 79 | 85 | 74 | high |
| Gənclik | Gənclik | mərkəzə yaxın, metro, Gənclik parkı | yüksək | 52.7 | 56.6 | orta | ✗ | 0 | 90 | 63 | 64 | 40 | 10 | 50 | high |
| Nərimanov metro | Nəriman Nərimanov | sıx yaşayış, metro, Gənclik Mall | yüksək | 80.4 | 68.1 | yüksək | ✓ | 0 | 87 | 73 | 82 | 78 | 96 | 77 | high |
| Elmlər Akademiyası | Elmlər Akademiyası | Yasamal, metro, universitetlər | yüksək | 64.3 | 60.7 | orta | ✗ | 0 | 94 | 64 | 76 | 69 | 12 | 79 | high |
| İnşaatçılar | İnşaatçılar | Yasamal, metro, sıx məhəllə | yüksək | 55.8 | 52.2 | orta | ✗ | 0 | 76 | 73 | 73 | 18 | 98 | 31 | high |
| Memar Əcəmi | Memar Əcəmi | Nəsimi/Binəqədi sərhədi, iki xətt, bazar | yüksək | 72.9 | 67.6 | yüksək | ✓ | 0 | 78 | 75 | 66 | 66 | 99 | 68 | high |
| Nizami metro | Nizami | mərkəz, metro | yüksək | 54.5 | 56.8 | orta | ✗ | 0 | 92 | 71 | 79 | 38 | 0 | 48 | high |
| 8-ci km | 8-ci km Bazarı | sıx, amma magistral və sənaye yaxın | orta | 50.1 | 60.9 | orta | ✓ | 0 | 41 | 73 | 66 | 42 | 60 | 32 | high |
| Əhmədli | Əhmədli | metro var, yaşıllıq az, yay isti | orta | 62.8 | 59.7 | orta | ✓ | 0 | 74 | 74 | 64 | 64 | 33 | 78 | high |
| Həzi Aslanov | Həzi Aslanov | xəttin sonu, yeni massivlər | orta | 70.0 | 64.2 | yüksək | ✗ | 0 | 85 | 84 | 76 | 35 | 99 | 66 | high |
| Neftçilər | Neftçilər | metro var, sənaye zonasına yaxın | orta | 55.0 | 63.8 | orta | ✓ | 0 | 67 | 74 | 77 | 54 | 6 | 58 | high |
| Qara Qarayev | Qara Qarayev | metro, sıx sovet massivi, magistral | orta | 64.3 | 65.9 | orta | ✓ | 0 | 92 | 77 | 77 | 48 | 24 | 79 | high |
| Koroğlu | Koroğlu | metro, böyük qovşaq və magistral | orta | 35.3 | 36.0 | aşağı | ✗ | 0 | 51 | 13 | 34 | 46 | 48 | 43 | high |
| Bakmil | Bakmil | metro, amma depo və sənaye ətrafı | orta | 44.1 | 29.3 | aşağı | ✗ | 0 | 94 | 13 | 4 | 62 | 98 | 72 | medium |
| Binəqədi qəsəbəsi | Binəqədi | metrosuz qəsəbə, infrastruktur zəif | aşağı | 58.1 | 48.2 | orta | ✗ | 0 | 75 | 64 | 71 | 32 | 100 | 37 | high |
| Sulutəpə | Sulutəpə | metrosuz, dağınıq fərdi evlər | aşağı | 28.3 | 29.5 | aşağı | ✓ | 0 | 10 | 30 | 30 | 24 | 100 | 31 | medium |
| Biləcəri | Biləcəri | metrosuz, dəmiryolu qovşağı | aşağı | 50.6 | 44.9 | orta | ✗ | 0 | 41 | 66 | 80 | 36 | 45 | 42 | high |
| Masazır | Masazır | Abşeron, metrosuz, yeni tikililər | aşağı | 30.2 | 28.8 | aşağı | ✓ | 0 | 6 | 30 | 29 | 20 | 100 | 78 | medium |
| Xırdalan | Xırdalan | şəhər, xidmət var, metro yoxdur | orta | 70.6 | 62.6 | yüksək | ✗ | 0 | 49 | 73 | 75 | 93 | 99 | — | high |

Uyğunluq: **9/20** (halqa ortalaması ilə 9/20). Gözlənilən qrupun sırası ilə bal arasında Spearman ρ = 0.54.

### 3.1. Sıralama yoxlaması

Qrup hədləri dəyişdirilmir. Əsas yoxlama sıralamadır: "yüksək" qrupun median balı "orta"dan, "orta" isə "aşağı"dan yuxarı olmalıdır.

| Gözlənilən qrup | Ünvan | Median bal | Median halqa | Min | Maks |
|---|---:|---:|---:|---:|---:|
| yüksək | 8 | 64.8 | 60.5 | 52.7 | 80.4 |
| orta | 8 | 58.9 | 61.8 | 35.3 | 70.6 |
| aşağı | 4 | 40.4 | 37.2 | 28.3 | 58.1 |

- Hexagon balı: yüksək > orta > aşağı — **keçdi ✓**; Spearman ρ = 0.54 (p = 0.015, n = 20)
- Halqa ortalaması: yüksək > orta > aşağı — **keçmədi ✗**; Spearman ρ = 0.46 (p = 0.040)

Qrup üzrə uyğunluq (yuxarıdakı ✓/✗) yalnız məlumat üçündür: hədlər köhnə paylanmaya görə yazılıb.

Uyğunsuzluqlar (avtomatik, ən güclü 3 komponent):

- **28 May** (yüksək → orta, 65.3): aşağı çəkən: Yaşıllıq 48, İstilik 52, Səs-küy 61
- **Gənclik** (yüksək → orta, 52.7): aşağı çəkən: Səs-küy 10, Yaşıllıq 40, İstilik 50
- **Elmlər Akademiyası** (yüksək → orta, 64.3): aşağı çəkən: Səs-küy 12, Təhsil 64, Yaşıllıq 69
- **İnşaatçılar** (yüksək → orta, 55.8): aşağı çəkən: Yaşıllıq 18, İstilik 31, Təhsil 73
- **Nizami metro** (yüksək → orta, 54.5): aşağı çəkən: Səs-küy 0, Yaşıllıq 38, İstilik 48
- **Həzi Aslanov** (orta → yüksək, 70.0): yuxarı çəkən: Səs-küy 99, Nəqliyyat 85, Təhsil 84
- **Koroğlu** (orta → aşağı, 35.3): aşağı çəkən: Təhsil 13, Gündəlik ehtiyac 34, İstilik 43
- **Bakmil** (orta → aşağı, 44.1): aşağı çəkən: Gündəlik ehtiyac 4, Təhsil 13, Yaşıllıq 62
- **Binəqədi qəsəbəsi** (aşağı → orta, 58.1): yuxarı çəkən: Səs-küy 100, Nəqliyyat 75, Gündəlik ehtiyac 71
- **Biləcəri** (aşağı → orta, 50.6): yuxarı çəkən: Gündəlik ehtiyac 80, Təhsil 66, Səs-küy 45
- **Xırdalan** (orta → yüksək, 70.6): yuxarı çəkən: Səs-küy 99, Yaşıllıq 93, Gündəlik ehtiyac 75; data yoxdur: İstilik

## 4. Avtobus əmsalı üzrə what-if

`transport = max(metro, avtobus × bus_factor)`. Hazırkı dəyər 0.8-dir (4-cü mərhələdə təsdiqlənib). Cədvəl yalnız təhlildir, config dəyişməyib.

| bus_factor | Uyğunluq | Yaşayış median | Binəqədi qəsəbəsi | Biləcəri | Xırdalan | Sulutəpə | Masazır | 8-ci km |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.8 | 9/20 | 25.0 | 58.1 | 50.6 | 70.6 | 28.3 | 30.2 | 50.1 |
| 0.6 | 9/20 | 24.4 | 54.4 | 47.5 | 66.6 | 28.3 | 29.8 | 47.6 |
| 0.5 | 9/20 | 24.1 | 52.5 | 46.0 | 64.6 | 28.3 | 29.5 | 47.6 |
| 0.0 | 11/20 | 22.3 | 39.5 | 40.3 | 54.7 | 28.3 | 28.3 | 47.6 |

## 5. Həssaslıq testi (çəki ±10)

Hər komponentin çəkisi ayrıca +10 və −10 dəyişdirilir (0-dan aşağı düşmür), qalanları default qalır. Vahidin balı onun yaşayış hexagonlarının median yekun balıdır.

### 5.1. Rayonlar (OSM-də poliqonu tam olan 5 rayon)

Baza sıralama: Nəsimi rayonu (60.2) > Yasamal rayonu (53.2) > Nərimanov rayonu (48.6) > Nizami rayonu (45.5) > Xətai rayonu (44.4) > Binəqədi rayonu (29.9) > Suraxanı rayonu (29.6) > Səbail rayonu (29.3) > Sabunçu rayonu (24.5) > Xəzər rayonu (20.8) > Qaradağ rayonu (18.1) > Pirallahı rayonu (16.4)

| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi | Sıralama |
|---|---:|---:|---:|---:|---:|---:|---|
| Nəqliyyat | +10 | 35 | 0.97 | 2 | 1 | 1.6 | None |
| Nəqliyyat | -10 | 15 | 0.97 | 2 | 1 | 2.0 | None |
| Təhsil | +10 | 30 | 1.00 | 0 | 0 | 1.2 | None |
| Təhsil | -10 | 10 | 1.00 | 0 | 0 | 1.4 | None |
| Gündəlik ehtiyac | +10 | 30 | 1.00 | 0 | 0 | 1.3 | None |
| Gündəlik ehtiyac | -10 | 10 | 0.91 | 2 | 2 | 1.5 | None |
| Yaşıllıq | +10 | 25 | 0.91 | 2 | 2 | 1.2 | None |
| Yaşıllıq | -10 | 5 | 1.00 | 0 | 0 | 1.1 | None |
| Səs-küy | +10 | 20 | 0.97 | 2 | 1 | 5.5 | None |
| Səs-küy | -10 | 0 | 0.97 | 2 | 1 | 6.7 | None |
| İstilik | +10 | 20 | 0.97 | 2 | 1 | 2.7 | None |
| İstilik | -10 | 0 | 0.94 | 3 | 2 | 3.1 | None |

### 5.2. Məhəllələr (ən yaxın OSM `place` üzrə, ≥2.2 km² yaşayış sahəsi olan 114 vahid)

| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi |
|---|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | +10 | 35 | 0.96 | 85 | 12 | 2.4 |
| Nəqliyyat | -10 | 15 | 0.95 | 80 | 13 | 3.1 |
| Təhsil | +10 | 30 | 0.96 | 73 | 10 | 2.2 |
| Təhsil | -10 | 10 | 0.96 | 81 | 8 | 2.6 |
| Gündəlik ehtiyac | +10 | 30 | 0.97 | 75 | 8 | 1.5 |
| Gündəlik ehtiyac | -10 | 10 | 0.95 | 81 | 9 | 2.4 |
| Yaşıllıq | +10 | 25 | 0.95 | 81 | 11 | 2.2 |
| Yaşıllıq | -10 | 5 | 0.94 | 95 | 9 | 2.7 |
| Səs-küy | +10 | 20 | 0.93 | 98 | 15 | 6.4 |
| Səs-küy | -10 | 0 | 0.94 | 89 | 11 | 8.0 |
| İstilik | +10 | 20 | 0.92 | 92 | 14 | 4.1 |
| İstilik | -10 | 0 | 0.88 | 98 | 22 | 4.8 |

## 6. Doyma düzəlişi: əvvəl və sonra

9-cu mərhələnin ilk versiyasında nəqliyyat, təhsil və gündəlik ehtiyac xətti plato ilə hesablanırdı və mərkəzdə 100-ə doyurdu: mərkəzi məhəllələr bir-birindən ayrılmırdı. Dəyişikliklər:

1. Vaxt balı xətti plato əvəzinə məsafə azalmasıdır: `bal = 100 × exp(-t / τ)`, τ (dəq): metro 12, bus_stop 6, school 8, kindergarten 8, market 5, pharmacy 6, clinic 10, park 8.
2. Təhsil və gündəlik ehtiyacda say balı azalan gəlirlidir: `bal = 100 × (1 − exp(-n / k))`, n — 15 dəqiqədəki obyekt sayı, k: school 3, kindergarten 3, market 8, pharmacy 3. Kateqoriya balı = vaxt 60% + say 40% (poliklinika yalnız vaxtla).
3. Yekun bal = çəkili ortalama 80% + ən zəif 2 komponentin ortalaması 20% (`final.weakest.enabled: true`).
4. `bus_factor` 0.8 qalıb.
5. Səs-küy xətti 50–300 m əvəzinə `bal = 100 × (1 − exp(−d / τ))`, hər mənbə üçün ayrıca, sonra ən aşağısı götürülür. τ: motorway_trunk (highway=motorway/trunk) 150 m, primary (highway=primary) 100 m, railway (railway=rail/light_rail) 120 m. Ən zəif komponent payı 30%-dən 20%-ə endirilib.

Cədvəllərdə üç model var: **əvvəl** — xətti plato (9-cu mərhələnin ilk versiyası); **ara** — məsafə azalması, xətti səs-küy, zəif pay 30%; **sonra** — hazırkı model.

τ və k sizin verdiyiniz dəyərlərdir, tənzimlənməyib. Hədəf paylanma (p90 ≤ 85, median 40–60, 95+ alan < 1%) `reliability ∈ {high}` olan hexagonlarda, yəni OSM-in yaxşı xəritələndiyi şəhər hissəsində yoxlanır (`final.targets`, testi `test_distribution_targets`). Bütün yaşayış hexagonlarında median hədəfdən aşağıdır: onların çoxu metrodan 60+ dəqiqə uzaq qəsəbə və bağ massivləridir və bu, doğru nəticədir. Bütün yaşayış hexagonlarında median 40-a çatmaq üçün τ-nu təxminən 3.5 dəfə artırmaq lazım idi, bu da mərkəzdə doymanı qaytarardı.

### 6.1. Seçilmiş ünvanlar

| Ünvan | h3_id | Əvvəl | Ara | Sonra | Səs-küy (ara → sonra) | Zəif cərimə | Ən zəif iki komponent |
|---|---|---:|---:|---:|---|---:|---|
| 28 May | `892ce581893ffff` | 79.6 | 49.5 | 57.9 | 0 → 29 | −4.2 | Səs-küy, Yaşıllıq |
| Gənclik | `892ce581d8fffff` | 66.7 | 36.5 | 46.2 | 0 → 36 | −3.4 | Təhsil, Səs-küy |
| Nərimanov metro | `892ce580a53ffff` | 97.3 | 76.4 | 77.0 | 100 → 96 | −1.9 | Təhsil, Gündəlik ehtiyac |
| Nizami metro | `892ce581c13ffff` | 78.0 | 47.2 | 56.8 | 13 → 56 | −5.0 | İstilik, Yaşıllıq |

### 6.2. Paylanma və hədəflər

| Model / hissə | n | p10 | p25 | median | p75 | p90 | max | ≥95 | Hədəf |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| Əvvəl, yaşayış (hamısı) | 6,893 | 16.9 | 23.9 | 36.7 | 54.8 | 73.4 | 97.3 | 0.03% | — |
| Ara, yaşayış (hamısı) | 6,893 | 11.4 | 15.1 | 22.0 | 32.4 | 45.3 | 77.6 | 0.00% | — |
| Sonra, yaşayış (hamısı) | 6,893 | 13.4 | 17.3 | 24.4 | 34.9 | 48.8 | 78.8 | 0.00% | — |
| Əvvəl, reliability high | 1,313 | 50.8 | 62.2 | 73.3 | 80.9 | 86.8 | 97.3 | 0.15% | ✗ |
| Ara, reliability high | 1,313 | 28.5 | 36.1 | 44.8 | 54.2 | 61.5 | 77.6 | 0.00% | ✓ |
| Sonra, reliability high | 1,313 | 31.6 | 39.4 | 48.7 | 57.6 | 64.5 | 78.8 | 0.00% | ✓ |

### 6.3. Histogram (yaşayış hexagonları, 10 ballıq intervallar)

| Bal | Əvvəl % | | Sonra % | | Əvvəl % (high) | Sonra % (high) |
|---|---:|:---|---:|:---|---:|---:|
| 0–10 | 1.0 | █ | 1.6 | █ | 0.0 | 0.0 |
| 10–20 | 15.1 | ████████ | 33.4 | █████████████████ | 0.2 | 0.8 |
| 20–30 | 21.7 | ███████████ | 30.2 | ███████████████ | 0.5 | 6.3 |
| 30–40 | 17.3 | █████████ | 16.8 | ████████ | 2.2 | 19.0 |
| 40–50 | 14.7 | ███████ | 8.8 | ████ | 6.2 | 28.0 |
| 50–60 | 9.7 | █████ | 5.4 | ███ | 12.0 | 26.1 |
| 60–70 | 8.0 | ████ | 3.2 | ██ | 19.9 | 16.8 |
| 70–80 | 7.0 | ████ | 0.6 |  | 30.8 | 2.9 |
| 80–90 | 4.6 | ██ | 0.0 |  | 24.4 | 0.0 |
| 90–100 | 0.7 |  | 0.0 |  | 3.7 | 0.0 |

Hər █ yaşayış hexagonlarının 2%-idir.

### 6.4. Komponentlər: median və 95+ payı

| Komponent | Median əvvəl | Median sonra | ≥95 əvvəl | ≥95 sonra |
|---|---:|---:|---:|---:|
| Nəqliyyat | 0.0 | 5.4 | 0.8% | 0.0% |
| Təhsil | 25.8 | 14.5 | 5.4% | 0.0% |
| Gündəlik ehtiyac | 39.1 | 20.9 | 7.6% | 0.0% |
| Yaşıllıq | 31.4 | 27.6 | 0.6% | 0.1% |
| Səs-küy | 100.0 | 99.6 | 73.3% | 68.4% |
| İstilik | 53.8 | 53.8 | 5.7% | 5.7% |

İstilik dəyişməyib. Yaşıllıq parka məsafə hissəsində dəyişib (NDVI hissəsi eynidir). Səs-küydə ara dəyərlər (10–95) artıb, <10 alan hexagonlar azalıb; yollardan uzaq hexagonlar isə yenə 95+ alır.

### 6.5. Rayonlar üzrə median

| Rayon / region | Yaşayış hexagonu | Median əvvəl | Median sonra | Fərq | Yer əvvəl | Yer sonra |
|---|---:|---:|---:|---:|---:|---:|
| Nəsimi rayonu | 88 | 78.4 | 56.6 | -21.8 | 1 | 1 |
| Nizami rayonu | 110 | 76.2 | 52.3 | -23.9 | 2 | 2 |
| Nərimanov rayonu | 106 | 74.7 | 51.6 | -23.1 | 3 | 3 |
| Yasamal rayonu | 117 | 74.6 | 50.7 | -23.9 | 4 | 4 |
| Binəqədi rayonu | 562 | 45.1 | 29.4 | -15.7 | 5 | 5 |
| *Bakı (region)* | 5,798 | 37.0 | 24.6 | -12.4 | | |
| *Abşeron rayonu (region)* | 1,095 | 35.6 | 23.8 | -11.8 | | |

Rayonların sırası dəyişməyib. Binəqədi rayonu ilə digər rayonlar arasındakı fərq qalır, digər rayonların medianı isə 75–78-dən 51–57-ə enib.

### 6.6. Ən yüksək 10 hexagon (sonra)

| # | h3_id | Rayon / region | Ərazi | Əvvəl | Sonra | Etib. | Nəq | Təh | Gün | Yaş | Səs | İst |
|---:|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `892ce580147ffff` | Binəqədi rayonu | 4-cü Mikrorayon | 92.1 | 78.8 | high | 64 | 91 | 93 | 69 | 100 | 86 |
| 2 | `892ce58002fffff` | Nəsimi rayonu | 4-cü Mikrorayon | 94.5 | 78.7 | high | 85 | 82 | 83 | 60 | 99 | 79 |
| 3 | `892ce581cb7ffff` | Nəsimi rayonu | Bakı | 88.3 | 78.6 | high | 77 | 80 | 81 | 69 | 84 | 98 |
| 4 | `892ce580037ffff` | Nəsimi rayonu | 4-cü Mikrorayon | 93.7 | 77.2 | high | 71 | 75 | 71 | 81 | 96 | 99 |
| 5 | `892ce580a53ffff` | Nərimanov rayonu | Dərnəgül | 97.3 | 77.0 | high | 77 | 66 | 73 | 90 | 96 | 88 |
| 6 | `892ce58ecdbffff` | Bakı | Bakıxanov | 90.9 | 76.2 | high | 66 | 85 | 83 | 68 | 100 | 84 |
| 7 | `892ce58e1cbffff` | Nizami rayonu | Əhmədli | 91.2 | 75.8 | high | 71 | 67 | 76 | 90 | 95 | 82 |
| 8 | `892ce5801cbffff` | Nəsimi rayonu | 4-cü Mikrorayon | 89.8 | 75.6 | high | 66 | 81 | 83 | 77 | 99 | 70 |
| 9 | `892ce580033ffff` | Nəsimi rayonu | 4-cü Mikrorayon | 86.4 | 74.3 | high | 71 | 76 | 71 | 79 | 73 | 87 |
| 10 | `892ce580393ffff` | Nəsimi rayonu | 4-cü Mikrorayon | 91.5 | 73.7 | high | 64 | 73 | 80 | 81 | 90 | 73 |

### 6.7. Ən aşağı 10 hexagon (sonra)

| # | h3_id | Rayon / region | Ərazi | Əvvəl | Sonra | Etib. | Nəq | Təh | Gün | Yaş | Səs | İst |
|---:|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `892ce595463ffff` | Abşeron rayonu | Saray | 1.3 | 1.8 | low | 0 | 0 | 2 | 8 | 4 | 0 |
| 2 | `892c0b2de0bffff` | Abşeron rayonu | Şəfəq qəsəbəsi | 1.7 | 1.8 | low | 0 | 0 | 0 | 11 | 4 | — |
| 3 | `892c0b2e36fffff` | Abşeron rayonu | Şirvan qəsəbəsi | 1.0 | 2.3 | low | 0 | 0 | 0 | 6 | 17 | — |
| 4 | `892ce59297bffff` | Abşeron rayonu | Ceyranbatan | 2.4 | 2.4 | low | 0 | 0 | 0 | 16 | 6 | 0 |
| 5 | `892c0b6c9abffff` | Bakı | Sahil | 2.2 | 2.5 | medium | 0 | 0 | 0 | 14 | 8 | — |
| 6 | `892c0b29923ffff` | Abşeron rayonu | Qobustan qəsəbəsi | 0.4 | 3.0 | medium | 2 | 1 | 2 | 2 | 16 | — |
| 7 | `892ce5b996bffff` | Bakı | Zirə Südçülük | 2.1 | 3.2 | low | 0 | 0 | 0 | 14 | 19 | 0 |
| 8 | `892ce592947ffff` | Abşeron rayonu | Ceyranbatan | 2.8 | 3.6 | low | 0 | 0 | 0 | 17 | 15 | — |
| 9 | `892ce5b832bffff` | Bakı | Qala Bağları | 7.9 | 3.6 | low | 0 | 1 | 8 | 18 | 0 | 0 |
| 10 | `892ce59546bffff` | Abşeron rayonu | Saray | 4.7 | 3.7 | low | 0 | 0 | 4 | 13 | 13 | — |

Sütunlar: Nəq — nəqliyyat, Təh — təhsil, Gün — gündəlik ehtiyac, Yaş — yaşıllıq, Səs — səs-küy, İst — istilik. Əvvəlki modellər `data/processed/06_final_before_decay.parquet` və `data/processed/06_final_before_noise.parquet`-da saxlanılıb (git-də deyil).

## 7. Sanity testləri

`api/tests/test_sanity.py` (pytest):

- `time_score = 100 × exp(-t/τ)` hər kateqoriya üçün ciddi azalır, t = τ-da 100/e-dir, null vaxt 0 verir; `count_score` 0-dan başlayır, artır və hər əlavə obyektin töhfəsi azalır;
- metro yaxınlaşdıqca `transport = max(metro, avtobus × bus_factor)` azalmır (sintetik və real 03/04 datası üzrə);
- null komponent yekun balı 0-a çəkmir: yekun bal mövcud komponentlərdən hesablanır (ən zəif iki komponent də yalnız mövcud və çəkisi > 0 olanlardan seçilir), mövcud komponentlərin min–max aralığındadır və null-u 0 saymaqdan yüksəkdir; istilik çəkisi 100 olsa belə, LST-siz hexagonların balı dəyişmir;
- bir pis komponent (səs-küy 0, qalanları 90) yekun balı adi ortalamadan ən azı 5 bal aşağı salır (20% payda 7.2); `weakest_penalty` = çəkili ortalama − yekun bal; səs-küy mənbələr üzrə ən pis balı götürür; 20 ünvanda qrup medianları yüksək > orta > aşağı sırasındadır; `weakest.enabled: false` ilə adi ortalama qayıdır;
- yüksək etibarlı hexagonlarda paylanma hədəfləri (`final.targets`) ödənir;
- 06-dakı bütün komponent və yekun ballar, həmçinin 25 təsadüfi çəki dəsti ilə hesablanan ballar 0–100 aralığındadır, effektiv çəkilərin cəmi 100%-dir;
- yaşayış olmayan hexagonun balı yoxdur, hər yaşayış hexagonunun balı var.

## 8. Frontend düzəlişləri

- Xəritə etiketləri: hər simvol qatında `text-field = coalesce(name:az, name)` (OpenFreeMap stili default `name:en`-ə üstünlük verirdi).
- Rəng: hexagon dolğusu, kartdakı bal nişanı, komponent zolaqları, axtarış nişanları və leqenda eyni `scoreColor()` funksiyasından gəlir (`web/src/lib/colors.ts`); hexagonların rəngi JS-də hesablanıb feature-a `color` kimi yazılır.
- Çəkisi 0 olan komponent kartda `opacity: 0.4` ilə göstərilir.
- Screenshot-lar yeniləndi: `docs/08-frontend/01-desktop-card-weights.png`, `02-mobile-bottom-sheet.png`.

## 9. Nəticələr və bilinən məhdudiyyətlər

> Bu bölmə res 9 mərhələsində əl ilə yazılıb, rəqəmləri həmin versiyaya aiddir. Res 10 nəticələri: docs/13-res10.md.

### 9.1. Əsas nəticə

- İki addım atılıb. Əvvəl doyma aradan qaldırılıb, bunlar "ara" modeldir: məsafə azalması, say balı, ən zəif komponentlərin 30% payı. Sonra səs-küy `exp` ilə yumşaldılıb və zəif komponent payı 20%-ə endirilib.
- Yüksək etibarlı (`reliability=high`) 1,313 hexagonda hədəflər qalır: median 48.7, p90 64.5, 95+ alan 0% (6.2). Bütün yaşayış hexagonlarında median 24.4-dür. Səbəbi ara modeldə olduğu kimidir: hexagonların 82%-i metrodan 60+ dəqiqə uzaqdadır.
- Səs-küy artıq 0 ilə 100 arasında sərt keçid etmir. 10-dan aşağı alan yaşayış hexagonu 8.9%-dən 2.0%-ə enib, 10–95 aralığı 17.8%-dən 29.7%-ə qalxıb. Ən pis mənbə 41% hallarda magistral (motorway/trunk), 30% dəmiryolu, 29% əsas küçədir (primary).
- Prospekt kənarındakı mərkəzi nöqtələr ara modelə nisbətən 8–10 bal qalxıb: 28 May 49.5 → 57.9, Gənclik 36.5 → 46.2, Nizami metro 47.2 → 56.8. Nərimanov metro 76.4 → 77.0 olub (6.1). Zəif komponent cəriməsi yaşayış hexagonlarında median 3.6, maksimum 8.9 baldır.

### 9.2. 20 ünvan: sıralama yoxlaması

- Qrup hədləri dəyişdirilməyib. Əsas yoxlama sıralamadır (3.1). Gözlənilən qruplar üzrə hexagon balının medianı yüksək 59.8 > orta 56.7 > aşağı 41.2 sırasındadır, yəni yoxlama **keçir**. Spearman ρ = 0.39 (p = 0.085). Bunu `test_validation_group_order` testi yoxlayır.
- Halqa ortalaması ilə sıralama **keçmir**: yüksək 55.0, orta 59.8. "Orta" qrupdakı Həzi Aslanov (70.4), Neftçilər (68.3) və Əhmədlinin ətrafı mərkəzi metro nöqtələrinin ətrafından yüksəkdir. Mərkəzdə səs-küy və istilik aşağıdır: 28 May üçün səs-küy 29, İnşaatçılar üçün istilik 8.
- "Yüksək" ilə "orta" arasındakı fərq kiçikdir (3 bal). Bu sıralama 20 ünvanlıq kiçik nümunədə dayanıqlı deyil. p > 0.05 olduğuna görə ρ statistik əhəmiyyətli deyil.
- Metrosuz qəsəbə mərkəzləri (Binəqədi 53.0, Biləcəri 57.2) yenə "aşağı" gözləntisindən yüksəkdir. Səbəb avtobusun 2–3 dəq olması (`bus_factor` 0.8) və OSM-də xidmətlərin sıx olmasıdır. `bus_factor=0` olsa, 37–43-ə enirlər (bölmə 4).

### 9.3. Həssaslıq

- **Rayonlar:** ±10 çəki dəyişikliyi 12 ssenaridən 7-də sıralamanı dəyişmir. Qalan ssenarilərdə yaxın balları olan Nizami, Nərimanov və Yasamal yer dəyişir (51–52 bal). Səs-küy çəkisi 0 olanda Yasamal 4-cü yerdən 2-ci yerə qalxır. Binəqədi rayonu hər ssenaridə sonuncudur, Nəsimi birincidir.
- **Məhəllələr:** Kendall τ 0.88–0.96. Ən həssas komponentlər istilik və səs-küydür (maksimal bal dəyişməsi 7.8).

### 9.4. Görülən düzəlişlər

1. Yaşayış maskası, axtarış sıralaması (bölmə 1–2).
2. Doyma: məsafə azalması, azalan gəlirli say balı, ən zəif iki komponent əlavəsi (bölmə 6).
3. Səs-küy: hər mənbə üçün `100 × (1 − exp(−d/τ))`, τ: motorway/trunk 150 m, primary 100 m, railway 120 m. Ən aşağı bal götürülür. `04_scores`-da hər mənbəyə məsafə (`noise_<mənbə>_m`) və ən pis mənbə (`noise_source`) saxlanılır.
4. Zəif komponent payı 20%-dir (`final.weakest.share`).
5. API `weighted_mean`, `weakest_penalty`, `weakest_components` qaytarır. Kartda "Zəif komponentlərə görə −X bal (komponentlər)" sətri göstərilir. 06-da `weakest_penalty` sütunu var.
6. Testlər: 45 pytest (sanity 14), 24 e2e yoxlaması.

### 9.5. Toxunulmayanlar (qərar sizindir)

- **Halqa ortalaması ilə sıralama keçmir** (9.2). Hədəf hexagon balı üçün qoyulub, ona görə dəyişiklik etmədim.
- **Çəki panelindəki 80/20 mətni** frontend-də sabit yazılıb. Config-də `share` dəyişsə, mətni də dəyişmək lazımdır. Bunun əvəzinə payı API-nin `GET /` cavabına əlavə etmək olar.
- **`bus_factor`** 0.8 saxlanılıb.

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

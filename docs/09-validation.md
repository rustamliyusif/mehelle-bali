# 09 — Validasiya

- Hesablama tarixi (UTC): 2026-12-19T17:10:34+00:00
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
| 1 | `892c0b29923ffff` | Abşeron rayonu | Qobustan qəsəbəsi (0.6 km) | 0.4 | 0 | 0 | 0 | 33 | 0 | 4 |
| 2 | `892c0b2e36fffff` | Abşeron rayonu | Şirvan qəsəbəsi (0.8 km) | 1.0 | 0 | 0 | 0 | 24 | 0 | 0 |
| 3 | `892ce595463ffff` | Abşeron rayonu | Saray (3.1 km) | 1.3 | 0 | 0 | 0 | 66 | 2 | 1 |
| 4 | `892c0b2de0bffff` | Abşeron rayonu | Şəfəq qəsəbəsi (1.1 km) | 1.7 | 0 | 0 | 0 | 25 | 14 | 0 |
| 5 | `892ce590a87ffff` | Bakı | Aşağı Güzdək (1.5 km) | 1.8 | 0 | 0 | 0 | 29 | 0 | 0 |
| 6 | `892ce582473ffff` | Bakı | Nübar (1.0 km) | 2.0 | 0 | 0 | 1 | 100 | 63 | 2 |
| 7 | `892ce5b996bffff` | Bakı | Zirə Südçülük (1.1 km) | 2.1 | 0 | 0 | 0 | 28 | 0 | 0 |
| 8 | `892c0b6c9abffff` | Bakı | Sahil (2.0 km) | 2.2 | 0 | 0 | 0 | 66 | 5 | 2 |
| 9 | `892ce59297bffff` | Abşeron rayonu | Ceyranbatan (2.5 km) | 2.4 | 0 | 0 | 0 | 37 | 0 | 0 |
| 10 | `892ce58734bffff` | Bakı | Yeni Balaxanı (0.9 km) | 2.6 | 0 | 0 | 0 | 5 | 4 | 0 |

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
| 28 May | 28 May | mərkəz, iki xəttin qovşağı, sıx xidmət | yüksək | 79.6 | 77.7 | yüksək | ✓ | 0 | 100 | 88 | 100 | 71 | 0 | 62 | high |
| Fəvvarələr meydanı | Fəvvarələr Meydanı | tarixi mərkəz, metro və xidmət yaxın | yüksək | 73.5 | 71.0 | yüksək | ✓ | 0 | 86 | 49 | 100 | 82 | 31 | 70 | high |
| Gənclik | Gənclik | mərkəzə yaxın, metro, Gənclik parkı | yüksək | 66.7 | 73.9 | orta | ✗ | 0 | 100 | 49 | 76 | 66 | 0 | 69 | high |
| Nərimanov metro | Nəriman Nərimanov | sıx yaşayış, metro, Gənclik Mall | yüksək | 97.3 | 89.5 | yüksək | ✓ | 0 | 100 | 98 | 100 | 93 | 100 | 88 | high |
| Elmlər Akademiyası | Elmlər Akademiyası | Yasamal, metro, universitetlər | yüksək | 81.1 | 80.9 | yüksək | ✓ | 0 | 100 | 82 | 100 | 78 | 0 | 79 | high |
| İnşaatçılar | İnşaatçılar | Yasamal, metro, sıx məhəllə | yüksək | 74.6 | 75.5 | yüksək | ✓ | 0 | 95 | 84 | 92 | 32 | 100 | 8 | high |
| Memar Əcəmi | Memar Əcəmi | Nəsimi/Binəqədi sərhədi, iki xətt, bazar | yüksək | 94.5 | 92.0 | yüksək | ✓ | 0 | 100 | 99 | 100 | 79 | 100 | 79 | high |
| Nizami metro | Nizami | mərkəz, metro | yüksək | 78.0 | 76.0 | yüksək | ✓ | 0 | 100 | 91 | 100 | 68 | 13 | 33 | high |
| 8-ci km | 8-ci km Bazarı | sıx, amma magistral və sənaye yaxın | orta | 73.7 | 80.8 | yüksək | ✗ | 0 | 79 | 95 | 98 | 69 | 0 | 50 | high |
| Əhmədli | Əhmədli | metro var, yaşıllıq az, yay isti | orta | 81.8 | 81.2 | yüksək | ✗ | 0 | 100 | 90 | 94 | 78 | 8 | 75 | high |
| Həzi Aslanov | Həzi Aslanov | xəttin sonu, yeni massivlər | orta | 91.3 | 86.6 | yüksək | ✗ | 0 | 100 | 100 | 100 | 68 | 100 | 61 | high |
| Neftçilər | Neftçilər | metro var, sənaye zonasına yaxın | orta | 79.9 | 84.6 | yüksək | ✗ | 0 | 87 | 96 | 100 | 79 | 8 | 64 | high |
| Qara Qarayev | Qara Qarayev | metro, sıx sovet massivi, magistral | orta | 81.3 | 85.6 | yüksək | ✗ | 0 | 100 | 87 | 98 | 73 | 0 | 82 | high |
| Koroğlu | Koroğlu | metro, böyük qovşaq və magistral | orta | 60.1 | 51.7 | orta | ✓ | 0 | 84 | 37 | 66 | 66 | 42 | 41 | high |
| Bakmil | Bakmil | metro, amma depo və sənaye ətrafı | orta | 26.3 | 54.3 | aşağı | ✗ | 1 | 32 | 6 | 12 | 30 | 12 | 88 | medium |
| Binəqədi qəsəbəsi | Binəqədi | metrosuz qəsəbə, infrastruktur zəif | aşağı | 77.6 | 72.3 | yüksək | ✗ | 0 | 80 | 89 | 84 | 61 | 100 | 38 | medium |
| Sulutəpə | Sulutəpə | metrosuz, dağınıq fərdi evlər | aşağı | 44.4 | 45.1 | aşağı | ✓ | 0 | 13 | 50 | 69 | 28 | 100 | 31 | medium |
| Biləcəri | Biləcəri | metrosuz, dəmiryolu qovşağı | aşağı | 77.5 | 69.9 | yüksək | ✗ | 0 | 80 | 98 | 100 | 61 | 43 | 45 | high |
| Masazır | Masazır | Abşeron, metrosuz, yeni tikililər | aşağı | 39.4 | 42.3 | aşağı | ✓ | 0 | 11 | 46 | 35 | 19 | 100 | 76 | medium |
| Xırdalan | Xırdalan | şəhər, xidmət var, metro yoxdur | orta | 87.9 | 85.2 | yüksək | ✗ | 0 | 80 | 92 | 96 | 94 | 100 | 60 | high |

Uyğunluq: **10/20** (halqa ortalaması ilə 11/20). Gözlənilən qrupun sırası ilə bal arasında Spearman ρ = 0.32.

Uyğunsuzluqlar (avtomatik, ən güclü 3 komponent):

- **Gənclik** (yüksək → orta, 66.7): aşağı çəkən: Səs-küy 0, Təhsil 49, Yaşıllıq 66
- **8-ci km** (orta → yüksək, 73.7): yuxarı çəkən: Gündəlik ehtiyac 98, Təhsil 95, Nəqliyyat 79
- **Əhmədli** (orta → yüksək, 81.8): yuxarı çəkən: Nəqliyyat 100, Gündəlik ehtiyac 94, Təhsil 90
- **Həzi Aslanov** (orta → yüksək, 91.3): yuxarı çəkən: Nəqliyyat 100, Təhsil 100, Gündəlik ehtiyac 100
- **Neftçilər** (orta → yüksək, 79.9): yuxarı çəkən: Gündəlik ehtiyac 100, Təhsil 96, Nəqliyyat 87
- **Qara Qarayev** (orta → yüksək, 81.3): yuxarı çəkən: Nəqliyyat 100, Gündəlik ehtiyac 98, Təhsil 87
- **Bakmil** (orta → aşağı, 26.3): aşağı çəkən: Təhsil 6, Səs-küy 12, Gündəlik ehtiyac 12
- **Binəqədi qəsəbəsi** (aşağı → yüksək, 77.6): yuxarı çəkən: Səs-küy 100, Təhsil 89, Gündəlik ehtiyac 84
- **Biləcəri** (aşağı → yüksək, 77.5): yuxarı çəkən: Gündəlik ehtiyac 100, Təhsil 98, Nəqliyyat 80
- **Xırdalan** (orta → yüksək, 87.9): yuxarı çəkən: Səs-küy 100, Gündəlik ehtiyac 96, Yaşıllıq 94

## 4. Avtobus əmsalı üzrə what-if

`transport = max(metro, avtobus × bus_factor)`. Hazırkı dəyər 0.8-dir (4-cü mərhələdə təsdiqlənib). Cədvəl yalnız təhlildir, config dəyişməyib.

| bus_factor | Uyğunluq | Yaşayış median | Binəqədi qəsəbəsi | Biləcəri | Xırdalan | Sulutəpə | Masazır | 8-ci km |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.8 | 10/20 | 36.7 | 77.6 | 77.5 | 87.9 | 44.4 | 39.4 | 73.7 |
| 0.6 | 10/20 | 35.8 | 72.6 | 72.5 | 82.9 | 43.6 | 38.7 | 71.9 |
| 0.5 | 10/20 | 35.2 | 70.1 | 70.0 | 80.4 | 43.2 | 38.3 | 71.9 |
| 0.0 | 11/20 | 32.5 | 57.6 | 57.5 | 67.9 | 41.1 | 36.5 | 71.9 |

## 5. Həssaslıq testi (çəki ±10)

Hər komponentin çəkisi ayrıca +10 və −10 dəyişdirilir (0-dan aşağı düşmür), qalanları default qalır. Vahidin balı onun yaşayış hexagonlarının median yekun balıdır.

### 5.1. Rayonlar (OSM-də poliqonu tam olan 5 rayon)

Baza sıralama: Nəsimi rayonu (78.4) > Nizami rayonu (76.2) > Nərimanov rayonu (74.6) > Yasamal rayonu (74.6) > Binəqədi rayonu (45.1)

| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi | Sıralama |
|---|---:|---:|---:|---:|---:|---:|---|
| Nəqliyyat | +10 | 35 | 1.00 | 0 | 0 | 0.8 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Nəqliyyat | -10 | 15 | 1.00 | 0 | 0 | 0.8 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Təhsil | +10 | 30 | 1.00 | 0 | 0 | 1.1 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Təhsil | -10 | 10 | 0.80 | 2 | 1 | 1.9 | Nəsimi rayonu > Nərimanov rayonu > Nizami rayonu > Yasamal rayonu > Binəqədi rayonu |
| Gündəlik ehtiyac | +10 | 30 | 0.80 | 2 | 1 | 2.1 | Nəsimi rayonu > Nizami rayonu > Yasamal rayonu > Nərimanov rayonu > Binəqədi rayonu |
| Gündəlik ehtiyac | -10 | 10 | 1.00 | 0 | 0 | 2.2 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Yaşıllıq | +10 | 25 | 1.00 | 0 | 0 | 1.9 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Yaşıllıq | -10 | 5 | 1.00 | 0 | 0 | 2.1 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Səs-küy | +10 | 20 | 1.00 | 0 | 0 | 3.3 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| Səs-küy | -10 | 0 | 1.00 | 0 | 0 | 4.2 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| İstilik | +10 | 20 | 1.00 | 0 | 0 | 1.8 | Nəsimi rayonu > Nizami rayonu > Nərimanov rayonu > Yasamal rayonu > Binəqədi rayonu |
| İstilik | -10 | 0 | 0.80 | 2 | 1 | 1.7 | Nəsimi rayonu > Nizami rayonu > Yasamal rayonu > Nərimanov rayonu > Binəqədi rayonu |

### 5.2. Məhəllələr (ən yaxın OSM `place` üzrə, ≥20 yaşayış hexagonu olan 89 vahid)

| Komponent | Δ | Yeni çəki | Kendall τ | Yeri dəyişən vahid | Maks. yer sürüşməsi | Maks. bal dəyişməsi |
|---|---:|---:|---:|---:|---:|---:|
| Nəqliyyat | +10 | 35 | 0.94 | 58 | 8 | 5.4 |
| Nəqliyyat | -10 | 15 | 0.94 | 68 | 12 | 5.6 |
| Təhsil | +10 | 30 | 0.96 | 63 | 9 | 3.3 |
| Təhsil | -10 | 10 | 0.94 | 65 | 11 | 4.2 |
| Gündəlik ehtiyac | +10 | 30 | 0.96 | 50 | 8 | 3.0 |
| Gündəlik ehtiyac | -10 | 10 | 0.95 | 72 | 10 | 3.7 |
| Yaşıllıq | +10 | 25 | 0.94 | 69 | 9 | 5.0 |
| Yaşıllıq | -10 | 5 | 0.93 | 74 | 9 | 5.0 |
| Səs-küy | +10 | 20 | 0.94 | 74 | 17 | 7.9 |
| Səs-küy | -10 | 0 | 0.94 | 69 | 9 | 9.6 |
| İstilik | +10 | 20 | 0.93 | 71 | 9 | 4.7 |
| İstilik | -10 | 0 | 0.92 | 73 | 8 | 4.9 |

## 6. Sanity testləri

`api/tests/test_sanity.py` (pytest):

- `time_score` piyada vaxtı artdıqca azalır və ya sabit qalır; metro yaxınlaşdıqca `transport = max(metro, avtobus × 0.8)` azalmır (sintetik və real 03/04 datası üzrə);
- null komponent yekun balı 0-a çəkmir: yekun bal yalnız mövcud komponentlərin çəkili ortalamasıdır, mövcud komponentlərin min–max aralığındadır və null-u 0 saymaqdan yüksəkdir; istilik çəkisi 100 olsa belə, LST-siz hexagonların balı dəyişmir;
- 06-dakı bütün komponent və yekun ballar, həmçinin 25 təsadüfi çəki dəsti ilə hesablanan ballar 0–100 aralığındadır, effektiv çəkilərin cəmi 100%-dir;
- yaşayış olmayan hexagonun balı yoxdur, hər yaşayış hexagonunun balı var.

## 7. Frontend düzəlişləri

- Xəritə etiketləri: hər simvol qatında `text-field = coalesce(name:az, name)` (OpenFreeMap stili default `name:en`-ə üstünlük verirdi).
- Rəng: hexagon dolğusu, kartdakı bal nişanı, komponent zolaqları, axtarış nişanları və leqenda eyni `scoreColor()` funksiyasından gəlir (`web/src/lib/colors.ts`); hexagonların rəngi JS-də hesablanıb feature-a `color` kimi yazılır.
- Çəkisi 0 olan komponent kartda `opacity: 0.4` ilə göstərilir.
- Screenshot-lar yeniləndi: `docs/08-frontend/01-desktop-card-weights.png`, `02-mobile-bottom-sheet.png`.

## 8. Nəticələr və bilinən məhdudiyyətlər

### 8.1. Əsas nəticə

Model **nisbi sıralamada** ağlabatandır, amma **mütləq qruplarda** gözləntidən sistemli şəkildə yüksəkdir.

- Sıralama düzgündür: Nərimanov metro (97) > Binəqədi qəsəbəsi (78) > Sulutəpə (44) > Masazır (39). Mərkəzdə ən aşağı ballar magistral kənarındakı nöqtələrdir: Gənclik (67), Koroğlu (60). Rayonlar arasında ən böyük fərq Binəqədi rayonu ilə (median 45) mərkəzi rayonlar (75–78) arasındadır.
- Yaşayış hexagonlarının medianı 36.7-dir, ≥70 bal alanlar yalnız 12%-dir. 20 ünvanın 15-i metro stansiyası, şəhərin ən yaxşı xidmət olunan nöqtələri və ya sıx qəsəbə mərkəzidir. Ona görə şəhər miqyasında onların hamısı yuxarı 15%-ə düşür. "Orta" gözləntisi ilə yazılan 7 metro ətrafı nöqtədən (6 stansiya və 8-ci km) 5-i "yüksək" çıxdı.
- Spearman ρ = 0.32 aşağıdır, çünki 3 qrup arasında çoxlu bərabər rütbə var və uyğunsuzluqların çoxu eyni istiqamətdədir (gözləntidən yüksək).

### 8.2. Uyğunsuzluqların komponent səviyyəsində izahı

| Ünvan | Nə oldu | Səbəb |
|---|---|---|
| Əhmədli, Həzi Aslanov, Neftçilər, Qara Qarayev, 8-ci km | orta → yüksək | Nəqliyyat, təhsil və gündəlik ehtiyac 87–100 arasında doyur. Metro ≤5 dəq, 15 dəqiqədə 3+ məktəb, market/aptek/poliklinika ≤5 dəq olanda bal 100-dür, ondan sonra fərq yaranmır. Bu üç komponent çəkinin 65%-idir. Gözləntidəki mənfi cəhətləri (magistral, sənaye, isti) yalnız səs-küy və istilik tutur (cəmi 20%). Səs-küy Əhmədli, Neftçilər, Qara Qarayev və 8-ci km-də 0–8-dir, amma yekunu 80-dən aşağı sala bilmir. |
| Binəqədi qəsəbəsi, Biləcəri | aşağı → yüksək | Avtobus dayanacağı 2 dəq olduğu üçün nəqliyyat 80 alır (`bus_factor` 0.8). OSM-də 15 dəqiqədə 49–63 market, 5–6 məktəb var: hər iki qəsəbənin mərkəzi real olaraq xidmətlə doludur. `bus_factor=0` olsa belə bal 57-yə enir və "orta" qalır. Deməli əsas səbəb avtobus deyil, təhsil və gündəlik ehtiyacın doymasıdır. Gözləntimiz qəsəbənin bütövünə aiddir, bal isə `place` nöqtəsinin, yəni qəsəbə mərkəzinin hexagonudur. |
| Xırdalan | orta → yüksək | Şəhər mərkəzi: 101 market, 15 bağça, park 1 dəq, magistraldan 520 m. Metro yoxdur, amma avtobus 3 dəq (80). Bal əlçatanlığı düzgün əks etdirir; "orta" gözləntisi metrosuzluğa əsaslanırdı. |
| Gənclik | yüksək → orta (halqa 74 ilə yüksək) | Hexagon Atatürk prospektinə 50 m-dədir (səs-küy 0). Təhsil 49-dur: OSM-də 15 dəqiqədə 0 bağça var. Bu, real boşluqdan çox OSM boşluğudur. Qonşu hexagonlarla ortalama 74 verir. |
| Bakmil | orta → aşağı (halqa 54 ilə orta) | Stansiya nöqtəsi depo ərazisindədir, ən yaxın yaşayış hexagonu (k=1) dəmiryoluna 80 m-dədir. Piyada şəbəkəsində stansiyaya yol depo çəpərinin arxasından keçir: "metroya 22 dəq". 15 dəqiqədə 0 məktəb, 0 market var. Tək hexagonun balı nöqtənin seçiminə çox həssasdır. |

### 8.3. Həssaslıq

- **Rayonlar:** ±10 çəki dəyişikliyi 12 ssenaridən 9-da sıralamanı dəyişmir. Qalan 3-də yalnız qonşu iki rayon yer dəyişir (Kendall τ 0.8): Nizami↔Nərimanov və Nərimanov↔Yasamal. Nərimanov və Yasamal baza ssenaridə eyni medianı alır (74.6), yəni bu dəyişikliklər faktiki bərabərlikdən gəlir. Binəqədi rayonu hər ssenaridə sonuncudur, Nəsimi birincidir. Median balların maksimal dəyişməsi 4.2-dir.
- **Məhəllələr (89 vahid):** Kendall τ 0.92–0.96, Spearman ≥0.99. Vahidlərin 56–83%-i ən azı bir yer dəyişir, amma maksimal sürüşmə 8–17 yerdir. Ən həssas komponent səs-küydür (+10-da 17 yer, bal dəyişməsi 9.6-ya qədər): səs-küy balı ya 0, ya 100 olur, paylanması iki qütblüdür.
- Nəticə: ±10 çəki dəyişikliyi böyük vahidlərin sıralamasını demək olar dəyişmir. İstifadəçi slayderləri ilə məhəllə səviyyəsində isə sıralama hiss olunan dərəcədə dəyişə bilir, bu da gözlənilən davranışdır.

### 8.4. Görülən düzəlişlər

1. Yaşayış maskası: qeyri-yaşayış landuse istisnası, `landuse=residential` üçün 5% minimum pay (bölmə 1). 04, 05, 06 və 07 yenidən işlədilib, `06_final.parquet` və `search_index.parquet` yenilənib.
2. Axtarış: metro stansiyaları indeksdə, prioritet və mərkəzə məsafə sıralamada, "qəsəbəsi" sözü məkan işarəsi kimi (bölmə 2).
3. Sanity testləri: `api/tests/test_sanity.py`, 7 test. Axtarış sıralaması üçün 6 test. Cəmi 38 test keçir.
4. Frontend: azərbaycanca etiketlər, vahid rəng funksiyası, çəkisi 0 olan komponentin solğun göstərilməsi (bölmə 7).

### 8.5. Toxunulmayanlar (qərar sizindir)

- **Doyma.** Nəqliyyat, təhsil və gündəlik ehtiyac hədləri (metro ≤5 dəq, ≤5 dəq market və s.) mərkəzdə tez 100-ə çatır, ona görə mərkəzi məhəllələr bir-birindən zəif ayrılır. Variantlar: hədləri sərtləşdirmək (məsələn, gündəlik ehtiyacı say əsaslı etmək), percentile normallaşdırma, ya da səs-küy və istiliyin çəkisini artırmaq.
- **`bus_factor`.** 0.8 metrosuz qəsəbələrə 80 nəqliyyat balı verir. 0.5 olsa, Binəqədi qəsəbəsi 77.6 → 70.1, Xırdalan 87.9 → 80.4 olur. Bu dəyişiklik 4-cü mərhələdəki qərarınızı dəyişdirəcəyi üçün etmədim.
- **Tək hexagon və halqa.** Halqa ortalaması 20 ünvanın 11-ində gözləntiyə uyğun gəlir (tək hexagonda 10). Kartda halqa ortalamasını əlavə göstərmək Bakmil və Gənclik kimi kənar halları yumşaldar.

### 8.6. Bilinən məhdudiyyətlər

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

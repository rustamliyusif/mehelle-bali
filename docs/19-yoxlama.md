# 19 — Köhnə linklər, Maştağa dayanacaqları və üç ünvan

Yoxlama tarixi: 23 dekabr 2026. Mənbə: Geofabrik OSM faylları (22 dekabr 00:11 və 23 dekabr 00:22 GMT) və OSM API. Rəqəmlər `osm-check` workflow-undan götürülüb. 2 və 3-cü bölmələr yalnız hesabatdır, bal, çəki və data dəyişməyib.

## 1. Köhnə linklər

Köhnə səhifələr 31 may 2026 tarixli OSM nüsxəsindən, yeniləri 23 dekabr faylından qurulub. Bu aralıqda OSM-də adlar dəyişib (məsələn «AAAF Park \ Xırdalan» → «AAAF Park»). OSM ID və sərhəd hər 9 ərazidə eynidir.

| Köhnə ünvan | Yeni ünvan | OSM ID | Sərhəd kəsişməsi |
|---|---|---|---|
| 2-ci-sovxoz-kurdexani | 2-ci-sovxoz | w185580061 | 100% |
| 28-ci-mehelle-xirdalan | 28-ci-mehelle | w1177961069 | 100% |
| aaaf-park-xirdalan | aaaf-park | w294494901 | 100% |
| bayil-qesebesi | bayil | w358732513 | 100% |
| massiv-1-qobustan | massiv-1 | w1222076701 | 100% |
| massiv-3-qobustan | massiv-3 | w358288982 | 100% |
| nubar-sanqacal | nubar-sengecal | w1220347330 | 100% |
| qusculuq-xirdalan | qusculuq | w1174380827 | 100% |
| sikak-mehellesi-pirsagi | sikak-mehellesi | w1072079141 | 100% |

## 2. Maştağa dayanacaqları

- `highway=bus_stop`: 1 886 → 1 930. Əlavə 44, silinən 0, 20 m-dən çox köçən 0.
- Maştağa ərazisində: 1 → 34.
- 44 dayanacağın hamısını bir istifadəçi (A) 22 dekabrda 16:52–19:58 UTC arasında 4 changeset ilə əlavə edib. Changeset-lərdə mənbə yazılmayıb.
- Eyni yerdə təkrar yoxdur. 30 m-dən yaxın 6 cütün hamısının arasından yol keçir, yəni yolun iki tərəfidir.
- 1 bal köhnə data boşluğundandır, hesablama xətası deyil. Hexagon 8a2ce5848c97fff üçün ən yaxın dayanacaq 28,4 dəqiqə idi: 0,8 × 100 × e^(−28,4/6) = 0,7. İndi 0,1 dəqiqədir: 78,7.
- Dayanacaqların yerində olub-olmadığı yoxlanmayıb.

| Changeset | Vaxt (UTC) | Dayanacaq | Şərh |
|---|---|---|---|
| 193649629 | 22.12.2026 16:52 | 17 | bus stops for 131 |
| 193653865 | 22.12.2026 18:27 | 1 | bus stops for 131 |
| 193656838 | 22.12.2026 19:45 | 13 | bus stops in Mashtaga |
| 193657316 | 22.12.2026 19:58 | 13 | bus stops in Mashtaga |

30 m-dən yaxın cütlər:

| OSM ID | OSM ID | Məsafə, m |
|---|---|---|
| 14512601151 | 14512601152 | 29,6 |
| 14512601153 | 14512601154 | 28,2 |
| 14512601162 | 14512601163 | 25,2 |
| 14512966265 | 14513034786 | 29,2 |
| 14512966270 | 14513034781 | 26,0 |
| 14512966271 | 14513034789 | 26,9 |

Əlavə olunan 44 dayanacaq:

| OSM ID | Ad | Koordinat | Ərazi | Tarix (UTC) | Changeset |
|---|---|---|---|---|---|
| n14512601147 | Zabrat-Maştağa şosesi 285 | 40.5225516, 49.9900125 | Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601148 | Zabrat-Maştağa şosesi 466 | 40.5226495, 49.9910617 | Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601149 | Zabrat-Maştağa şosesi 384 | 40.5200829, 49.9865583 | Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601150 | 17 saylı notariat ofisi | 40.5198714, 49.9861174 | Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601151 | Zabrat-Maştağa şosesi 153 | 40.516023, 49.983015 | Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601152 | Zabrat-Maştağa şosesi 292 | 40.5160733, 49.9833586 | Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512811489 | Maştağa dairәsi | 40.5236404, 49.9931107 | Maştağa | 2026-12-22 18:27 | 193653865 |
| n14512966261 | Abşeron küçəsi 802 | 40.5224465, 50.0318693 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966262 | Abşeron küçəsi 856 | 40.5231571, 50.0291777 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966263 | Abşeron küçəsi 922 | 40.5237837, 50.0252485 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966264 | 128 nömrəli tam orta mәktәb | 40.5261616, 50.016965 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966265 | 39 saylı poçt şöbəsi | 40.5296402, 50.0102929 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966266 | Maştağa parkı | 40.5322206, 50.0047521 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966267 | Cümə Məscidi | 40.5336741, 50.0009059 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966268 | Axund Mirzə Əbdülkərim küçəsi 9 | 40.5316378, 49.9976261 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966269 | Maştağa bələdiyyəsi | 40.5288802, 49.9983886 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966270 | Heybət Heybətov küçəsi 55 | 40.5264514, 49.9967777 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966271 | Abşeron küçəsi 946 | 40.52454, 50.0210815 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966272 | Əhmədağa Əhmədov küçəsi 131 | 40.5276046, 50.0141283 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14512966273 | İmam Sadiq adına Cümə Məscidi | 40.5337521, 50.0039978 | Maştağa | 2026-12-22 19:45 | 193656838 |
| n14513034780 | Maştağa dairәsi | 40.5245299, 49.9952095 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034781 | Heybət Heybətov küçəsi 22 | 40.5262174, 49.9967643 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034782 | Heybət Heybətov küçəsi 179 | 40.5293114, 49.9995693 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034783 | Maştağa bələdiyyəsi | 40.5285605, 49.9983485 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034784 | 108 saylı məktəb | 40.5307858, 50.0028368 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034785 | 7 nömrəli Birləşmiş Şəhər Xəstəxanası | 40.530379, 50.0053396 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034786 | 39 saylı poçt şöbəsi | 40.5293945, 50.0104174 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034787 | Əhmədağa Əhmədov küçəsi 182 | 40.5273411, 50.0143409 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034788 | 128 nömrəli tam orta mәktәb | 40.5256723, 50.0174761 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034789 | Abşeron küçəsi 597 | 40.5243089, 50.0209845 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034790 | Abşeron küçəsi 489 | 40.5228568, 50.0296265 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034791 | Abşeron küçəsi 463 | 40.5220485, 50.0325501 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14513034792 | Abşeron küçəsi 533 | 40.5234931, 50.0257073 | Maştağa | 2026-12-22 19:58 | 193657316 |
| n14512601153 | Zabrat-Maştağa şosesi 262 | 40.5120424, 49.9794401 | Subtropik Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601155 | Zabrat-Maştağa şosesi 198 | 40.507256, 49.9752921 | Subtropik Maştağa | 2026-12-22 16:52 | 193649629 |
| n14512601160 | Zabrat-Maştağa şosesi 40 | 40.4932209, 49.9567218 | Zabrat | 2026-12-22 16:52 | 193649629 |
| n14512601161 | Zabrat-Maştağa şosesi 25 | 40.4940034, 49.9575779 | Zabrat | 2026-12-22 16:52 | 193649629 |
| n14512601154 | Zabrat-Maştağa şosesi 133 | 40.5122504, 49.9792494 | — | 2026-12-22 16:52 | 193649629 |
| n14512601156 | Maştağa Olimpiya İdman Kompleksi | 40.5035773, 49.972519 | — | 2026-12-22 16:52 | 193649629 |
| n14512601157 | Maştağa Olimpiya İdman Kompleksi | 40.5027167, 49.971507 | — | 2026-12-22 16:52 | 193649629 |
| n14512601158 | Dövlət Gömrük Komitəsinin Akademiyası | 40.4997545, 49.9689188 | — | 2026-12-22 16:52 | 193649629 |
| n14512601159 | Dövlət Gömrük Komitəsinin Akademiyası | 40.4998315, 49.96946 | — | 2026-12-22 16:52 | 193649629 |
| n14512601162 | BDYPİ Müayinə Mərkəzi | 40.4971393, 49.9638317 | — | 2026-12-22 16:52 | 193649629 |
| n14512601163 | BDYPİ Müayinə Mərkəzi | 40.4970262, 49.9640895 | — | 2026-12-22 16:52 | 193649629 |

## 3. Üç ünvan

| | Gənclik | Koroğlu | Xırdalan |
|---|---|---|---|
| Nöqtə | 40.399879, 49.850956 (metro stansiyası) | 40.420864, 49.918094 (metro stansiyası) | 40.453171, 49.745458 (OSM şəhər nöqtəsi) |
| Hexagon | 8a2ce581dbb7fff | 8a2ce58e58affff | 8a2ce5820347fff |
| Nöqtədən hexagon mərkəzinə | 58 m | 64 m | 49 m |
| Nəqliyyat | 89,7 | 51,0 | 49,3 |
| Təhsil | 63,0 | 13,4 | 72,7 |
| Gündəlik ehtiyac | 63,8 | 34,1 | 75,3 |
| Yaşıllıq | 40,1 | 46,0 | 92,7 |
| Səs-küy | 9,5 | 48,0 | 98,6 |
| İstilik | 49,5 | 42,6 | data yoxdur |
| Çəkili orta | 59,7 | 38,2 | 73,0 |
| Yekun bal (ən zəif iki komponentin cəriməsi ilə) | 52,7 | 35,3 | 70,6 |
| Ətrafdakı 3 halqanın ortası | 55,9 | 36,8 | 65,6 |

### Gənclik

| Kateqoriya | Ən yaxın obyekt | ID | Piyada | Düz xətt |
|---|---|---|---|---|
| Metro | Gənclik | node/11622641264 | 1,3 dəq | 58 m |
| Dayanacaq | Gənclik NMM | node/12041283170 | 0,7 dəq | 112 m |
| Məktəb | 200 saylı məktəb | way/747273100 | 6,6 dəq | 412 m |
| Bağça | “Kəpənək” uşaq bağçası | overture/d567265f-035b-46cb-9554-f251658b4e31 | 5,4 dəq | 315 m |
| Market | Bravo | node/4373255089 | 1,1 dəq | 86 m |
| Aptek | adsız | node/4971325336 | 7,8 dəq | 343 m |
| Poliklinika | 18 Nömrəli Şəhər Poliklinikası | overture/15d6e516-645f-45d0-8103-b0137125842b | 5,9 dəq | 174 m |
| Park | adsız | way/401557781 | 2,9 dəq | 237 m |
| Böyük park | Atatürk Parkı | way/287048577 | 4,4 dəq | 116 m |

Səbəb çəkilər və cərimədir. Hexagon mərkəzi OSM-də `primary` tipli küçədən 10 m aralıdır, səs-küy 9,5-dir. Yaşıllıq da zəifdir (NDVI 0,012). Zəif iki komponentin cəriməsi 7 bal aparır. Metro marşrutu düzgündür.

### Koroğlu

| Kateqoriya | Ən yaxın obyekt | ID | Piyada | Düz xətt |
|---|---|---|---|---|
| Metro | Koroğlu | node/670220312 | 10,5 dəq | 64 m |
| Dayanacaq | Airport express | node/4163810489 | 2,7 dəq | 161 m |
| Məktəb | Professional Hospitality Services School | overture/074d18f9-0308-4510-a535-084e1e8e9569 | 13,3 dəq | 890 m |
| Bağça | Günəş Uşaq Bağçası / Qara Qarayev | node/9893978517 | 21,6 dəq | 698 m |
| Market | Bravo Hipermarket Koroğlu | way/504192993 | 5,3 dəq | 312 m |
| Aptek | Zeytun Aptek | node/9762445129 | 2,7 dəq | 218 m |
| Poliklinika | DIN 2-ci Poliklinikası | node/11002239440 | 14,7 dəq | 736 m |
| Park | Alov Parkı | way/337131929 | 2,2 dəq | 161 m |
| Böyük park | Alov Parkı | way/337131929 | 2,2 dəq | 161 m |

Bir səbəb piyada marşrutudur. Stansiya nöqtəsi 40,7 m aralıdakı şəbəkə nöqtəsinə bağlanır, 64 m əvəzinə 824 m yol alınır. Ən yaxın girişə 0,5 dəqiqədir. Girişlər istifadə olunsa, yekun bal 35,3 → 44,2 olar. Qalan hissə real zəiflikdir: məktəb 13,3, bağça 21,6 dəqiqədir. Data qeydi: ən yaxın «məktəb» adına görə ümumtəhsil məktəbi deyil (Professional Hospitality Services School, Overture). Növbəti məktəb, 12 saylı orta məktəb, 20,3 dəqiqədir.

### Xırdalan

| Kateqoriya | Ən yaxın obyekt | ID | Piyada | Düz xətt |
|---|---|---|---|---|
| Metro | 60 dəqiqədə yoxdur, ən yaxını Xocəsən | — | — | 4550 m |
| Dayanacaq | adsız | node/5300885021 | 2,9 dəq | 167 m |
| Məktəb | Xırdalan B.Y Ceferov adına 3 saylı orta məktəb | enriched/0fb1ba0a-2eb4-4680-85e5-9257513cc5c1 | 4,0 dəq | 220 m |
| Bağça | Uşaq Qayğı Mərkəzi | node/10974848933 | 4,8 dəq | 251 m |
| Market | Ruzi Market | node/10984554050 | 1,1 dəq | 106 m |
| Aptek | Dokta Aptek | node/10984554060 | 1,6 dəq | 121 m |
| Poliklinika | Uşaq Poliklinikası | node/4464608790 | 6,6 dəq | 392 m |
| Park | Heydər Əliyev Parkı | way/174749642 | 0,2 dəq | 0 m |
| Böyük park | Heydər Əliyev Parkı | way/174749642 | 0,2 dəq | 0 m |

Bal əsasən real obyektlərə görə yüksəkdir: 15 dəqiqədə 102 market və 33 aptek var, park yanındadır. İstilik datası boşdur və çəkisi qalan komponentlərə paylanır. İstilik 30, 50 və ya 70 olsaydı, yekun 62,9, 66,5 və ya 70,1 olardı.

### Metro girişləri

Hazırkı hesab yalnız stansiyanın mərkəz nöqtəsindən istifadə edir, girişlər nəzərə alınmır. OSM-də 109 giriş var: 55-i piyada şəbəkəsinin üzərindədir, 71-i 10 m-dən yaxındır, 9-u 25 m-dən uzaqdır.

Girişlər istifadə olunsa (fərziyyə): 60 dəqiqə içində metrosu olan 9 618 yaşayış hexagonundan 2 944-ü metroya ən azı 2 dəqiqə yaxınlaşar, 59-u ən azı 2 dəqiqə uzaqlaşar. Yekun bal 989 hexagonda 1-dən çox artar, 80-də 5-dən çox artar, 33-də 1-dən çox azalar. Ən böyük artım 12,9-dur.

| Stansiya | Giriş sayı | Stansiyadan şəbəkəyə, m | Hexagondan indi, dəq | Girişlərlə, dəq |
|---|---|---|---|---|
| Şah İsmayıl Xətai | 2 | 5,7 | 2,4 | 1,9 |
| Nizami | 1 | 2,3 | 1,0 | 1,1 |
| Elmlər Akademiyası | 7 | 18,5 | 0,8 | 0,8 |
| İnşaatçılar | 4 | 44,6 | 9,6 | 0,3 |
| Nəsimi | 4 | 54,1 | 4,0 | 1,6 |
| Bakmil | 2 | 31,9 | 0,8 | 0,8 |
| Koroğlu | 7 | 40,7 | 10,5 | 0,5 |
| Qara Qarayev | 6 | 47,6 | 1,0 | 0,7 |
| Neftçilər | 6 | 74,0 | 8,6 | 1,1 |
| Xalqlar Dostluğu | 4 | 12,3 | 0,5 | 0,5 |
| Əhmədli | 4 | 38,2 | 3,7 | 1,8 |
| Həzi Aslanov | 4 | 8,4 | 1,9 | 3,1 |
| Azadlıq prospekti | 4 | 34,2 | 1,3 | 1,3 |
| Dərnəgül | 4 | 33,3 | 3,9 | 2,6 |
| 20 Yanvar | 6 | 28,6 | 0,9 | 1,5 |
| Cəfər Cabbarlı | 3 | 9,4 | 0,8 | 0,3 |
| Ulduz | 5 | 14,0 | 10,2 | 8,8 |
| Memar Əcəmi | 8 | 8,3 | 3,0 | 1,5 |
| Avtovağzal | 7 | 25,3 | 1,5 | 0,9 |
| 28 May | 2 | 0,0 | 0,8 | 0,3 |
| 8 Noyabr | 4 | 25,0 | 3,8 | 1,5 |
| Nəriman Nərimanov | 5 | 14,5 | 1,7 | 1,2 |
| Gənclik | 6 | 12,1 | 1,3 | 1,3 |
| Sahil | 2 | 45,4 | 1,5 | 1,5 |
| İçərişəhər | 1 | 0,9 | 0,3 | 0,1 |
| Xocəsən | 1 | 78,9 | 3,6 | 8,3 |

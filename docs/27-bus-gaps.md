# 27 — Avtobus boşluqları (diaqnostika)

AYNA-nın rəsmi marşrut xətləri keçən, amma piyada məsafədə OpenStreetMap dayanacağı olmayan yaşayış hexagonları. Bal, düstur və sayt dəyişməyib.

## Lisenziya

- [Avtobusların hərəkət trayektoriyası](https://opendata.az/dataset/avtobuslarin-hereket-trayektoriyasi) (AYNA): **CC0** (`cc-zero`, Creative Commons CCZero), 2026-12-25-də portalda yoxlanıb.
- [BakuBus dayanacaq koordinatları](https://opendata.az/dataset/bakubus-mmc-ye-mexsus-avtobus-marsrutlari-uzre-dayanacaqlarin-cografi-koordinatlari): portalda **"Lisenziya göstərilməyib"** (`notspecified`), 2026-12-25-də yoxlanıb. Fayl yüklənməyib.
- map.ayna.gov.az-dan və başqa repolardan heç nə götürülməyib.

## KMZ-də nə var

- Fayl: mövcud pipeline nüsxəsi, 5.3 MB; içində doc.kml (15.7 MB), FE96888F9B054EF9800AB7BE2910B7BF.xsl (0.0 MB).
- 243 Placemark, 270 xətt, 239 fərqli marşrut adı, cəmi 8 947 km.
- Dayanacaq nöqtəsi: yoxdur. Portaldakı təsvirdə "dayanacaqlar" sözü keçsə də, faylda yalnız xətlər var.
- Bütövlükdə ərazidən kənarda qalan marşrut: 0. Ərazidən kənar uzunluq: 24 km.

| Region | Keçən marşrut | Xətlərin uzunluğu, km |
|---|---:|---:|
| Bakı | 235 | 7 886 |
| Abşeron rayonu | 51 | 822 |
| Sumqayıt | 17 | 214 |

Bir marşrut bir neçə regiondan keçə bilər. Uzunluq xətlərin cəmidir: eyni küçədən keçən marşrutlar ayrıca sayılır.

## Üsul

- Hexagonun mərkəzi istənilən AYNA xəttindən düz xətlə ən çox 150 m uzaqdadır.
- OSM dayanacağına (`highway=bus_stop`, 2 102 dənə) piyada yol 600 m-dən uzundur. Yol balda istifadə olunan OSM piyada qrafı ilə, yoxuş nəzərə alınmadan ölçülür.
- "600 m-də heç yoxdur": düz xətlə də 600 m-də dayanacaq yoxdur. Qalanında dayanacaq yaxındır, amma yol dolanır.
- "Magistral": hexagona ən yaxın xətt nöqtəsi OSM-də motorway və ya trunk yolundadır (25 m). Avtobus orada dayanmaya bilər.
- OSM tarixi: Wed, 23 Dec 2026 00:22:15 GMT. Yaşayış hexagonları saytdakı ilə eynidir.

## Nəticəni necə oxumaq

- Bu siyahı OSM-də dayanacağın yazılmadığını göstərir. Orada həqiqətən dayanacaq olub-olmadığını xətt sübut etmir: yerində və ya lisenziyalı dayanacaq siyahısı ilə yoxlanmalıdır.
- Magistral boyu hexagonlar ən zəif namizədlərdir, avtobus oradan dayanmadan keçə bilər.
- Məhəllə adı ən yaxın addır, rəsmi sərhəd deyil. Böyük boşluq marşrut boyu bir neçə məhəlləni birləşdirə bilər.

## Region üzrə

| Region | Yaşayış hexagonu | Xəttə ≤150 m | Boşluq | Xəttə yaxınların payı | 600 m-də heç yoxdur | Magistral |
|---|---:|---:|---:|---:|---:|---:|
| Bakı | 40 267 | 14 176 | 6 538 | 46.1% | 5 057 | 721 |
| Abşeron rayonu | 6 765 | 1 942 | 1 233 | 63.5% | 975 | 146 |
| Sumqayıt | 3 230 | 563 | 223 | 39.6% | 173 | 44 |
| **Cəmi** | 50 262 | 16 681 | 7 994 | 47.9% | 6 205 | 911 |

## Ən böyük 20 boşluq

Bitişik boşluq hexagonları bir boşluq sayılır, cəmi 474 boşluq var. Məsafələr hexagonların medianıdır. Koordinat boşluğun ortasına ən yaxın hexagonun mərkəzidir.

| # | Məhəllə | Rayon | Hexagon | Koordinat | Dayanacağa yol, m | Düz xətlə, m | 600 m-də heç yoxdur | Magistral | Marşrutlar |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Mehdiabad (+12 məhəllə) | Abşeron rayonu | 610 | 40.54229, 49.83740 | 2 493 | 1 872 | 594 | 0 | 536, 108A, 134, 592, 145 və daha 8 |
| 2 | Nardaran (+7 məhəllə) | Sabunçu rayonu | 460 | 40.56472, 49.98481 | 2 656 | 1 662 | 438 | 206 | 177, 144, 150E, M9, 189 və daha 2 |
| 3 | Binə Sovxoz (+3 məhəllə) | Suraxanı rayonu | 390 | 40.42854, 50.10184 | 1 899 | 1 433 | 383 | 0 | 110, 190, 160, 340, 182 və daha 3 |
| 4 | Mərdəkan (+6 məhəllə) | Xəzər rayonu | 354 | 40.50162, 50.13295 | 1 481 | 1 067 | 296 | 77 | 112, 141, 340, 150E, 144 və daha 10 |
| 5 | Ramana Südçülük (+3 məhəllə) | Sabunçu rayonu | 217 | 40.48753, 49.98523 | 2 406 | 1 823 | 214 | 0 | 163, 166, 1666, 162 |
| 6 | Albalılıq (+4 məhəllə) | Xəzər rayonu | 216 | 40.52485, 50.05843 | 2 104 | 1 619 | 201 | 2 | 107, 186 |
| 7 | Məmmədli (+5 məhəllə) | Sabunçu rayonu | 203 | 40.51070, 49.93294 | 2 048 | 1 663 | 190 | 0 | 185, 537, 173A, 173B, 217 və daha 2 |
| 8 | Türkan (+1 məhəllə) | Xəzər rayonu | 201 | 40.36573, 50.20670 | 5 213 | 4 099 | 201 | 0 | 215, 101, 210T, 210 |
| 9 | Hövsan (+2 məhəllə) | Suraxanı rayonu | 187 | 40.37678, 50.09735 | 1 603 | 1 349 | 174 | 0 | 212, 210, 215, 210T, 200 və daha 2 |
| 10 | Binə Atçılıq | Xəzər rayonu | 184 | 40.48411, 50.06662 | 3 076 | 2 466 | 180 | 0 | 169, 160A, 168 |
| 11 | Hökməli (+5 məhəllə) | Abşeron rayonu | 174 | 40.43387, 49.72585 | 1 363 | 1 055 | 154 | 17 | 140A, 553, 567, 156, 155 və daha 6 |
| 12 | Masazır | Abşeron rayonu | 149 | 40.47499, 49.75903 | 1 379 | 1 017 | 133 | 0 | 569, 535, 525, 506 |
| 13 | Mərdəkan (+2 məhəllə) | Xəzər rayonu | 124 | 40.47129, 50.14812 | 1 415 | 951 | 93 | 0 | 101, 141E, 182, 112 |
| 14 | Saray (+2 məhəllə) | Abşeron rayonu | 115 | 40.52389, 49.70327 | 1 858 | 1 457 | 100 | 33 | 503, 523, 501, 500, 502 və daha 8 |
| 15 | (adsız) (+5 məhəllə) | Bakı | 107 | 40.45610, 49.78417 | 1 014 | 709 | 75 | 0 | 142, 137, 134, 592, 176 |
| 16 | Xocəsən (+1 məhəllə) | Binəqədi rayonu | 95 | 40.41613, 49.76911 | 1 221 | 845 | 84 | 0 | 158, 102, 117, 130, 176 və daha 6 |
| 17 | Müşfiqabad (+1 məhəllə) | Binəqədi rayonu | 91 | 40.46756, 49.62662 | 915 | 696 | 61 | 38 | 555, 557, 115, 114B, 114A və daha 2 |
| 18 | Zirə | Xəzər rayonu | 87 | 40.37346, 50.28689 | 5 054 | 4 029 | 87 | 0 | 187, 180, 446 |
| 19 | Qobu (+4 məhəllə) | Abşeron rayonu | 86 | 40.41112, 49.69516 | 1 423 | 1 220 | 84 | 0 | 553, 567 |
| 20 | Şüvəlan (+2 məhəllə) | Xəzər rayonu | 80 | 40.48692, 50.19756 | 1 364 | 995 | 73 | 0 | 112, 140, 146, 144, 446 |

## Məhəllə üzrə

Boşluğu olan 237 məhəllə. "Xəttə yaxın" və "Cəmi" həmin məhəllənin yaşayış hexagonlarıdır.

| Məhəllə | Rayon | Boşluq | Xəttə yaxın | Cəmi | 600 m-də heç yoxdur | Magistral | Dayanacağa yol, m | Koordinat |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Hövsan | Suraxanı rayonu | 239 | 355 | 813 | 182 | 0 | 1 249 | 40.37478, 50.08737 |
| (adsız) | Bakı | 232 | 273 | 962 | 180 | 28 | 1 282 | 40.45177, 49.72686 |
| Mərdəkan | Xəzər rayonu | 231 | 328 | 1160 | 193 | 0 | 1 537 | 40.49458, 50.15141 |
| Maştağa | Sabunçu rayonu | 214 | 361 | 1349 | 182 | 0 | 1 295 | 40.53749, 50.00603 |
| Masazır | Abşeron rayonu | 210 | 348 | 886 | 168 | 12 | 1 204 | 40.47499, 49.75903 |
| Türkan | Xəzər rayonu | 195 | 195 | 1105 | 195 | 0 | 5 149 | 40.36573, 50.20670 |
| Binə Atçılıq | Xəzər rayonu | 186 | 204 | 665 | 180 | 0 | 3 067 | 40.48335, 50.06790 |
| Buzovna | Xəzər rayonu | 172 | 244 | 929 | 132 | 82 | 1 458 | 40.51111, 50.10373 |
| Biləcəri | Binəqədi rayonu | 160 | 399 | 812 | 102 | 1 | 931 | 40.44224, 49.80306 |
| Binə | Xəzər rayonu | 154 | 185 | 634 | 128 | 22 | 1 874 | 40.44921, 50.08948 |
| Binə Sovxoz | Suraxanı rayonu | 151 | 170 | 613 | 145 | 0 | 1 571 | 40.41613, 50.10704 |
| Nardaran | Sabunçu rayonu | 146 | 158 | 750 | 142 | 31 | 2 452 | 40.56518, 49.98626 |
| Şüvəlan | Xəzər rayonu | 138 | 182 | 678 | 128 | 0 | 1 645 | 40.49014, 50.18551 |
| Qobu | Abşeron rayonu | 134 | 266 | 861 | 117 | 0 | 1 226 | 40.40825, 49.70446 |
| Ramana Südçülük | Sabunçu rayonu | 134 | 135 | 345 | 134 | 0 | 2 506 | 40.48309, 49.98600 |
| Ləhiş bağları | Sabunçu rayonu | 128 | 128 | 787 | 124 | 102 | 5 076 | 40.57078, 49.95232 |
| Mehdiabad | Abşeron rayonu | 126 | 138 | 506 | 109 | 0 | 1 629 | 40.49626, 49.85471 |
| Pirşağı | Sabunçu rayonu | 126 | 142 | 650 | 104 | 29 | 1 870 | 40.56498, 49.89737 |
| Albalılıq | Xəzər rayonu | 125 | 125 | 354 | 125 | 0 | 2 426 | 40.52501, 50.06262 |
| Saray | Abşeron rayonu | 124 | 215 | 572 | 89 | 17 | 969 | 40.53082, 49.71389 |
| Zabrat | Sabunçu rayonu | 117 | 201 | 579 | 86 | 0 | 1 156 | 40.48254, 49.94016 |
| Lökbatan | Qaradağ rayonu | 104 | 222 | 431 | 65 | 0 | 985 | 40.33021, 49.73134 |
| Bakıxanov | Sabunçu rayonu | 97 | 326 | 528 | 24 | 0 | 758 | 40.42455, 49.95296 |
| Goradil | Bakı | 89 | 89 | 399 | 89 | 0 | 3 555 | 40.54246, 49.84158 |
| Sulutəpə | Binəqədi rayonu | 89 | 146 | 334 | 68 | 7 | 1 199 | 40.42744, 49.76786 |
| Bilgəh | Sabunçu rayonu | 88 | 204 | 910 | 58 | 54 | 1 011 | 40.58152, 50.04134 |
| Sarı Qaya | Sabunçu rayonu | 87 | 91 | 226 | 85 | 0 | 2 213 | 40.56356, 49.79036 |
| Zirə | Xəzər rayonu | 87 | 87 | 705 | 87 | 0 | 5 054 | 40.37346, 50.28689 |
| Fatmayı bağları | Sabunçu rayonu | 86 | 88 | 369 | 84 | 0 | 3 023 | 40.56084, 49.84408 |
| Məmmədli | Sabunçu rayonu | 85 | 85 | 207 | 85 | 0 | 2 706 | 40.51546, 49.94053 |
| (adsız) | Abşeron rayonu | 84 | 121 | 472 | 64 | 30 | 1 371 | 40.50603, 49.75351 |
| Binəqədi | Binəqədi rayonu | 84 | 307 | 667 | 40 | 0 | 786 | 40.46343, 49.82531 |
| Hökməli | Abşeron rayonu | 84 | 94 | 381 | 81 | 0 | 1 564 | 40.43294, 49.72296 |
| Sabunçu | Sabunçu rayonu | 84 | 268 | 456 | 44 | 12 | 858 | 40.44902, 49.94525 |
| Xocəsən | Binəqədi rayonu | 83 | 101 | 184 | 68 | 0 | 1 083 | 40.41199, 49.76717 |
| Binə Sovxoz | Xəzər rayonu | 82 | 82 | 259 | 82 | 0 | 1 984 | 40.42410, 50.12480 |
| Novxanı | Abşeron rayonu | 75 | 109 | 556 | 66 | 0 | 1 230 | 40.52651, 49.78813 |
| Digah | Abşeron rayonu | 73 | 91 | 423 | 67 | 0 | 1 681 | 40.49338, 49.86402 |
| Qala 2 | Xəzər rayonu | 73 | 94 | 247 | 35 | 18 | 1 315 | 40.46301, 50.12196 |
| Müşfiqabad | Binəqədi rayonu | 72 | 117 | 185 | 43 | 16 | 868 | 40.46587, 49.62501 |
| Yeni Saray | Abşeron rayonu | 71 | 71 | 488 | 67 | 58 | 2 770 | 40.51693, 49.72173 |
| (adsız) | Qaradağ rayonu | 69 | 82 | 397 | 59 | 12 | 5 651 | 40.30238, 49.64485 |
| Subtropik Maştağa | Sabunçu rayonu | 69 | 95 | 379 | 66 | 0 | 2 309 | 40.49964, 49.99384 |
| Pirallahı | Pirallahı rayonu | 67 | 67 | 232 | 67 | 0 | >6 000 | 40.45969, 50.33405 |
| Hacı Zeynalabdin | Sumqayıt | 66 | 74 | 388 | 56 | 0 | 2 032 | 40.61468, 49.56293 |
| Əmircan | Suraxanı rayonu | 58 | 131 | 200 | 21 | 0 | 747 | 40.42062, 49.98844 |
| Goradil bağları | Sabunçu rayonu | 55 | 55 | 113 | 55 | 0 | 4 694 | 40.55861, 49.81881 |
| Ramana | Sabunçu rayonu | 55 | 104 | 418 | 27 | 0 | 841 | 40.46457, 49.99037 |
| Kürdəxanı | Sabunçu rayonu | 49 | 130 | 397 | 37 | 6 | 1 392 | 40.54039, 49.92314 |
| Xaşaxuna | Xəzər rayonu | 49 | 54 | 394 | 37 | 0 | 1 709 | 40.42685, 50.21124 |
| Savalan qəsəbəsi | Sabunçu rayonu | 47 | 82 | 377 | 27 | 0 | 929 | 40.51445, 49.96675 |
| Şağan | Xəzər rayonu | 46 | 60 | 175 | 39 | 10 | 1 190 | 40.49411, 50.12773 |
| Məhəmmədli | Abşeron rayonu | 44 | 65 | 331 | 38 | 1 | 1 207 | 40.50697, 49.91024 |
| (adsız) | Xəzər rayonu | 43 | 48 | 341 | 30 | 3 | 1 684 | 40.46250, 50.05388 |
| Quşçuluq | Abşeron rayonu | 43 | 87 | 137 | 22 | 1 | 839 | 40.46739, 49.73172 |
| Qala | Xəzər rayonu | 41 | 41 | 201 | 41 | 0 | 2 765 | 40.44601, 50.16814 |
| (adsız) | Binəqədi rayonu | 40 | 93 | 191 | 32 | 18 | 997 | 40.44168, 49.72828 |
| Balaxanı | Sabunçu rayonu | 40 | 75 | 172 | 30 | 0 | 946 | 40.46169, 49.92620 |
| Yeni Balaxanı | Sabunçu rayonu | 40 | 46 | 141 | 33 | 0 | 1 144 | 40.47514, 49.91696 |
| Üzümçülük Türkan | Xəzər rayonu | 40 | 57 | 153 | 30 | 0 | 1 125 | 40.36897, 50.15031 |
| Bülbülə | Suraxanı rayonu | 37 | 128 | 268 | 2 | 17 | 775 | 40.43775, 49.97973 |
| Fatmayı | Abşeron rayonu | 37 | 37 | 127 | 37 | 0 | 3 119 | 40.52319, 49.84728 |
| Novxanı bağları | Bakı | 37 | 44 | 365 | 32 | 0 | 1 247 | 40.57172, 49.76095 |
| Stansiya Sumqayıt | Sumqayıt | 37 | 37 | 90 | 37 | 17 | 2 694 | 40.55514, 49.61465 |
| 28 May Qəsəbəsi | Abşeron rayonu | 36 | 52 | 111 | 15 | 16 | 832 | 40.46107, 49.64650 |
| Zığ | Suraxanı rayonu | 36 | 71 | 171 | 20 | 11 | 910 | 40.36444, 49.98483 |
| Maştağa | Xəzər rayonu | 35 | 66 | 202 | 30 | 0 | 994 | 40.53049, 50.03561 |
| Rəsulzadə qəsəbəsi | Nərimanov rayonu | 34 | 76 | 114 | 21 | 0 | 1 067 | 40.42697, 49.86882 |
| Sulutəpə Yeni Massiv | Abşeron rayonu | 33 | 33 | 70 | 33 | 0 | 1 458 | 40.43150, 49.74766 |
| Şüvəlan Şimal Qres | Xəzər rayonu | 33 | 43 | 454 | 29 | 0 | 1 346 | 40.49520, 50.20152 |
| Ceyranbatan | Abşeron rayonu | 32 | 60 | 226 | 14 | 6 | 844 | 40.54265, 49.65592 |
| Dədə Qorqud | Suraxanı rayonu | 32 | 37 | 122 | 28 | 1 | 1 360 | 40.38592, 50.02658 |
| Suraxanı | Suraxanı rayonu | 32 | 119 | 204 | 18 | 0 | 866 | 40.41330, 50.00960 |
| Bayıl | Səbail rayonu | 30 | 159 | 317 | 19 | 1 | 953 | 40.34439, 49.82303 |
| Korgöz | Abşeron rayonu | 30 | 30 | 88 | 30 | 0 | >6 000 | 40.30596, 49.62326 |
| Yeni Ceyranbatan | Abşeron rayonu | 30 | 45 | 100 | 9 | 1 | 1 142 | 40.54672, 49.67585 |
| (adsız) | Sabunçu rayonu | 29 | 42 | 77 | 26 | 2 | 1 992 | 40.56620, 49.84620 |
| Yeni Sumqayıt qəsəbəsi | Sumqayıt | 29 | 38 | 134 | 23 | 17 | 1 153 | 40.56377, 49.62687 |
| Yeni Suraxanı | Suraxanı rayonu | 28 | 89 | 228 | 11 | 0 | 809 | 40.43124, 50.03288 |
| Aşağı Güzdək | Abşeron rayonu | 26 | 26 | 148 | 26 | 3 | 3 046 | 40.47645, 49.66513 |
| Badamdar | Səbail rayonu | 26 | 81 | 217 | 14 | 2 | 1 128 | 40.33411, 49.80920 |
| Badamdar Massiv 3 \ Dağ Massivi | Səbail rayonu | 25 | 38 | 186 | 19 | 0 | 1 007 | 40.32905, 49.80438 |
| Güzdək | Abşeron rayonu | 25 | 47 | 101 | 18 | 0 | 991 | 40.37069, 49.67874 |
| Puta | Qaradağ rayonu | 25 | 25 | 87 | 25 | 0 | 4 390 | 40.29922, 49.65685 |
| Yeni Ramana | Suraxanı rayonu | 25 | 82 | 322 | 18 | 5 | 852 | 40.44636, 50.00310 |
| Ələt | Qaradağ rayonu | 25 | 25 | 217 | 0 | 0 | 6 661 | 39.95136, 49.40295 |
| Müşfiqabad | Bakı | 24 | 28 | 127 | 20 | 20 | 961 | 40.46895, 49.63095 |
| Qızıldaş | Abşeron rayonu | 24 | 24 | 96 | 24 | 0 | >6 000 | 40.30540, 49.59975 |
| Səngəçal | Qaradağ rayonu | 24 | 47 | 93 | 6 | 1 | 809 | 40.16885, 49.46367 |
| (adsız) | Nərimanov rayonu | 23 | 297 | 522 | 3 | 4 | 712 | 40.42305, 49.89321 |
| Yeni Ramana \ Sabunçu | Sabunçu rayonu | 23 | 36 | 71 | 5 | 5 | 1 017 | 40.44249, 49.97623 |
| Zığ | Xətai rayonu | 23 | 136 | 226 | 6 | 9 | 768 | 40.35234, 49.97624 |
| Əhmədli | Xətai rayonu | 23 | 200 | 328 | 12 | 0 | 883 | 40.38565, 49.94484 |
| Şirvan qəsəbəsi | Sumqayıt | 22 | 22 | 77 | 22 | 2 | 4 249 | 40.63415, 49.54331 |
| Şəfəq | Abşeron rayonu | 21 | 21 | 42 | 21 | 0 | 5 889 | 40.55759, 49.58590 |
| AAAF Park | Abşeron rayonu | 20 | 40 | 104 | 11 | 0 | 943 | 40.46000, 49.71966 |
| Binə | Suraxanı rayonu | 20 | 20 | 165 | 20 | 0 | 2 610 | 40.43956, 50.09229 |
| Böyükşor Qəsəbəsi | Binəqədi rayonu | 20 | 27 | 94 | 17 | 0 | 1 052 | 40.44025, 49.85540 |
| Goradil | Sabunçu rayonu | 20 | 20 | 33 | 20 | 0 | 4 323 | 40.56507, 49.82801 |
| Ümid | Qaradağ rayonu | 20 | 48 | 74 | 15 | 2 | 1 160 | 40.20485, 49.52055 |
| Binəqədi | Bakı | 19 | 19 | 47 | 19 | 0 | 1 382 | 40.46011, 49.79302 |
| Dübəndi | Pirallahı rayonu | 19 | 24 | 322 | 18 | 0 | 2 247 | 40.41023, 50.29218 |
| Qobustan | Qaradağ rayonu | 19 | 53 | 343 | 10 | 16 | 960 | 40.07475, 49.41181 |
| Bahar Qəsəbəsi | Suraxanı rayonu | 18 | 18 | 58 | 11 | 0 | 937 | 40.36617, 50.03076 |
| Zəfəran Qəsəbəsi | Xəzər rayonu | 18 | 18 | 53 | 18 | 11 | 2 494 | 40.53974, 50.08691 |
| Badamdar | Qaradağ rayonu | 17 | 19 | 40 | 16 | 6 | 1 397 | 40.33709, 49.78198 |
| Köhnə Corat | Sumqayıt | 17 | 17 | 87 | 16 | 0 | 1 356 | 40.57534, 49.71014 |
| Qum Adası Qəsəbəsi | Suraxanı rayonu | 17 | 17 | 52 | 17 | 0 | 2 406 | 40.34518, 50.00154 |
| Yeni Kürdəxanı | Bakı | 16 | 16 | 39 | 16 | 0 | 2 870 | 40.50931, 49.92859 |
| Qala Bağları | Xəzər rayonu | 15 | 15 | 209 | 15 | 0 | 3 556 | 40.45689, 50.17663 |
| Rəsulzadə | Binəqədi rayonu | 15 | 45 | 82 | 15 | 0 | 1 361 | 40.44002, 49.82906 |
| Xəyal Adası Villalar \ Hövsan | Suraxanı rayonu | 15 | 21 | 112 | 10 | 3 | 1 514 | 40.39637, 50.08901 |
| Şağan San Siti \ Shagan Sun City | Xəzər rayonu | 15 | 18 | 30 | 13 | 14 | 1 026 | 40.48277, 50.11780 |
| Gürgan | Pirallahı rayonu | 14 | 15 | 93 | 13 | 0 | 1 984 | 40.39945, 50.33229 |
| Nübar | Abşeron rayonu | 14 | 23 | 83 | 10 | 2 | 1 025 | 40.44451, 49.70791 |
| Rəsulzadə qəsəbəsi | Binəqədi rayonu | 14 | 64 | 182 | 11 | 0 | 1 022 | 40.43592, 49.83820 |
| Çiçək qəsəbəsi | Binəqədi rayonu | 14 | 28 | 37 | 3 | 2 | 858 | 40.43762, 49.74848 |
| Corat | Sumqayıt | 13 | 25 | 48 | 4 | 0 | 977 | 40.57416, 49.72108 |
| Dübəndi | Xəzər rayonu | 13 | 13 | 30 | 13 | 0 | 1 324 | 40.40394, 50.29821 |
| Bakı Cənub Qapısı YK | Qaradağ rayonu | 12 | 20 | 36 | 7 | 0 | 1 148 | 40.31113, 49.74121 |
| Bibiheybət | Səbail rayonu | 12 | 38 | 151 | 1 | 10 | 819 | 40.30860, 49.82095 |
| Həzi Aslanov Qəsəbəsi \ Elektrotok | Xətai rayonu | 12 | 66 | 117 | 4 | 0 | 724 | 40.37660, 49.93114 |
| (adsız) | Suraxanı rayonu | 11 | 11 | 22 | 11 | 1 | 2 661 | 40.35345, 50.01653 |
| Lökbatan | Bakı | 11 | 11 | 25 | 11 | 0 | 1 937 | 40.35683, 49.73766 |
| Şikak məhəlləsi | Sabunçu rayonu | 11 | 16 | 22 | 4 | 0 | 795 | 40.55806, 49.88671 |
| Əhmədli | Nizami rayonu | 11 | 137 | 220 | 0 | 0 | 698 | 40.39987, 49.93434 |
| (adsız) | Sumqayıt | 10 | 53 | 453 | 7 | 6 | 2 016 | 40.57549, 49.64504 |
| (adsız) | Səbail rayonu | 10 | 79 | 110 | 3 | 6 | 777 | 40.30356, 49.76504 |
| (adsız) | Xətai rayonu | 10 | 198 | 329 | 0 | 9 | 762 | 40.35934, 49.94676 |
| 2593-cü Məhəllə | Nizami rayonu | 10 | 17 | 29 | 4 | 0 | 873 | 40.42543, 49.93369 |
| See Breeze Şəhərciyi | Sabunçu rayonu | 10 | 10 | 49 | 10 | 10 | 4 489 | 40.58970, 49.98966 |
| Yeni Günəşli Yaylası | Suraxanı rayonu | 10 | 24 | 53 | 4 | 0 | 787 | 40.37990, 49.98558 |
| Çinar 2016 MTK | Sumqayıt | 10 | 25 | 41 | 1 | 0 | 723 | 40.58229, 49.69167 |
| Şəfəq qəsəbəsi | Abşeron rayonu | 10 | 10 | 13 | 10 | 10 | 3 701 | 40.56255, 49.59763 |
| Gülçülük Şüvəlan | Xəzər rayonu | 9 | 9 | 78 | 9 | 0 | 1 489 | 40.47819, 50.19215 |
| Şuşa qəsəbəsi \ Kürdəxanı | Sabunçu rayonu | 9 | 30 | 124 | 4 | 2 | 754 | 40.54564, 49.88085 |
| Şıxov Sədərək | Səbail rayonu | 9 | 9 | 19 | 9 | 3 | 1 084 | 40.31262, 49.77868 |
| Dərnəgül | Nərimanov rayonu | 8 | 83 | 111 | 0 | 0 | 713 | 40.41211, 49.86264 |
| Oğlandərə | Abşeron rayonu | 8 | 8 | 12 | 8 | 0 | 2 386 | 40.35963, 49.66622 |
| Yeni Kürdəxanı | Sabunçu rayonu | 8 | 8 | 22 | 8 | 0 | 1 925 | 40.50506, 49.94465 |
| (adsız) | Nizami rayonu | 7 | 163 | 245 | 0 | 2 | 777 | 40.40091, 49.91925 |
| 20-ci Sahə | Səbail rayonu | 7 | 57 | 99 | 0 | 0 | 1 118 | 40.32342, 49.81605 |
| 2593-cü Məhəllə | Sabunçu rayonu | 7 | 7 | 10 | 6 | 0 | 1 020 | 40.42605, 49.93932 |
| Pirəkəşkül | Abşeron rayonu | 7 | 7 | 75 | 6 | 7 | 960 | 40.47859, 49.59904 |
| Qaraçuxur | Suraxanı rayonu | 7 | 153 | 287 | 0 | 0 | 656 | 40.39367, 49.98472 |
| Villa Butik Paradis | Bakı | 7 | 60 | 98 | 0 | 6 | 718 | 40.43800, 49.76790 |
| Çiçək qəsəbəsi | Bakı | 7 | 11 | 24 | 1 | 2 | 723 | 40.43927, 49.73902 |
| Şıxlar | Qaradağ rayonu | 7 | 13 | 117 | 0 | 7 | 732 | 40.02632, 49.42482 |
| (adsız) | Yasamal rayonu | 6 | 182 | 223 | 4 | 1 | 1 241 | 40.36207, 49.79778 |
| Bakıxanov | Nizami rayonu | 6 | 164 | 234 | 0 | 0 | 736 | 40.42208, 49.94154 |
| Park Yasamal YK | Yasamal rayonu | 6 | 59 | 90 | 0 | 6 | 1 371 | 40.37001, 49.79332 |
| Qaradağ Stansiyası | Qaradağ rayonu | 6 | 17 | 30 | 0 | 6 | 3 084 | 40.24245, 49.59701 |
| Zirə Südçülük | Xəzər rayonu | 6 | 13 | 81 | 2 | 0 | 791 | 40.42316, 50.23293 |
| 28-ci Məhəllə | Abşeron rayonu | 5 | 12 | 20 | 1 | 0 | 742 | 40.45962, 49.74036 |
| AB yaşayış massivi | Suraxanı rayonu | 5 | 15 | 16 | 0 | 0 | 755 | 40.37743, 49.97417 |
| Badamdar | Yasamal rayonu | 5 | 9 | 12 | 3 | 0 | 883 | 40.35535, 49.80240 |
| Badamdar Massiv 2 | Səbail rayonu | 5 | 28 | 78 | 2 | 0 | 925 | 40.33457, 49.81065 |
| Corat bağları | Sumqayıt | 5 | 9 | 124 | 0 | 0 | 750 | 40.57357, 49.72654 |
| Gürgan | Xəzər rayonu | 5 | 6 | 75 | 1 | 0 | 712 | 40.39932, 50.31699 |
| Montin Qəsəbəsi | Nərimanov rayonu | 5 | 147 | 225 | 0 | 3 | 649 | 40.39010, 49.87072 |
| Motodrom YS | Binəqədi rayonu | 5 | 35 | 121 | 0 | 4 | 661 | 40.42827, 49.78873 |
| Qobu Park 3 YK | Qaradağ rayonu | 5 | 10 | 20 | 3 | 0 | 888 | 40.33792, 49.75170 |
| Vəlilər | Qaradağ rayonu | 5 | 5 | 56 | 0 | 5 | 3 144 | 40.13273, 49.44255 |
| Zeytunluq Yaşayış Sahəsi | Xətai rayonu | 5 | 51 | 69 | 2 | 3 | 799 | 40.34927, 49.97028 |
| Zəfəran Qəsəbəsi | Sabunçu rayonu | 5 | 5 | 236 | 5 | 0 | 3 752 | 40.53604, 50.06416 |
| Baş Ələt | Qaradağ rayonu | 4 | 41 | 123 | 1 | 0 | 687 | 39.97198, 49.41241 |
| Digah qəsəbəsi | Abşeron rayonu | 4 | 4 | 9 | 4 | 0 | 2 086 | 40.48312, 49.86123 |
| Gənclər Şəhərciyi | Abşeron rayonu | 4 | 8 | 12 | 1 | 0 | 706 | 40.48200, 49.84307 |
| Montin Qəsəbəsi | Xətai rayonu | 4 | 75 | 93 | 0 | 0 | 666 | 40.38765, 49.87038 |
| Saray H MTK \ Saray | Abşeron rayonu | 4 | 20 | 84 | 2 | 0 | 801 | 40.54611, 49.71040 |
| Sarı Qaya | Bakı | 4 | 4 | 4 | 4 | 0 | 1 927 | 40.55862, 49.77860 |
| Təzə Corat | Sumqayıt | 4 | 22 | 39 | 4 | 0 | 1 080 | 40.57774, 49.69938 |
| Yeni Günəşli \ AB massivi | Suraxanı rayonu | 4 | 29 | 30 | 0 | 0 | 757 | 40.37545, 49.97528 |
| Yeni Ramana Sabunçu | Sabunçu rayonu | 4 | 10 | 17 | 0 | 2 | 1 162 | 40.43882, 49.97572 |
| 24-cü Məhəllə | Abşeron rayonu | 3 | 5 | 6 | 0 | 0 | 818 | 40.45477, 49.75078 |
| 52-ci Məhəllə | Abşeron rayonu | 3 | 4 | 7 | 0 | 0 | 662 | 40.55468, 49.71154 |
| Hövsan | Xəzər rayonu | 3 | 3 | 9 | 3 | 0 | 2 225 | 40.36912, 50.13232 |
| Krisral Abşeron 1 | Abşeron rayonu | 3 | 43 | 84 | 0 | 0 | 782 | 40.46114, 49.73780 |
| Kristal Abşeron 2 | Bakı | 3 | 51 | 84 | 0 | 2 | 788 | 40.44130, 49.74897 |
| Massiv 3 | Qaradağ rayonu | 3 | 20 | 45 | 0 | 3 | 663 | 40.08836, 49.41766 |
| Qobu Village YS | Abşeron rayonu | 3 | 3 | 10 | 3 | 0 | 1 735 | 40.40221, 49.68569 |
| Sulutəpə | Bakı | 3 | 16 | 18 | 3 | 0 | 863 | 40.44889, 49.77628 |
| Yeni Günəşli \ D massivi | Suraxanı rayonu | 3 | 25 | 28 | 0 | 0 | 667 | 40.37101, 49.97605 |
| Zığ bağları yaşayış massivi | Suraxanı rayonu | 3 | 3 | 16 | 3 | 0 | 3 743 | 40.35269, 50.01781 |
| Zəfəran YK | Sabunçu rayonu | 3 | 6 | 22 | 3 | 3 | 952 | 40.57144, 50.06495 |
| Zəfəran YK | Xəzər rayonu | 3 | 8 | 19 | 2 | 3 | 799 | 40.57266, 50.06512 |
| (adsız) | Nəsimi rayonu | 2 | 317 | 393 | 0 | 0 | 714 | 40.38379, 49.85464 |
| (adsız) | Pirallahı rayonu | 2 | 2 | 12 | 2 | 0 | 2 912 | 40.41977, 50.26299 |
| 28-ci Məhəllə | Pirallahı rayonu | 2 | 2 | 4 | 2 | 0 | >6 000 | 40.45892, 50.33533 |
| 40-cı Məhəllə | Pirallahı rayonu | 2 | 2 | 5 | 2 | 0 | >6 000 | 40.44971, 50.33956 |
| 6-cı Mikrorayon | Sumqayıt | 2 | 12 | 20 | 0 | 0 | 747 | 40.57908, 49.69263 |
| 71-ci Məhəllə | Sumqayıt | 2 | 2 | 3 | 0 | 0 | 668 | 40.57803, 49.69664 |
| Atyalı | Abşeron rayonu | 2 | 30 | 145 | 1 | 0 | 1 195 | 40.44104, 49.68256 |
| Bilgəh | Xəzər rayonu | 2 | 3 | 14 | 1 | 2 | 955 | 40.58232, 50.06230 |
| Dərnəgül | Binəqədi rayonu | 2 | 112 | 140 | 0 | 0 | 899 | 40.42634, 49.86320 |
| Heybət məhəlləsi | Qaradağ rayonu | 2 | 2 | 2 | 2 | 0 | 1 670 | 40.33723, 49.77509 |
| Keşlə | Nizami rayonu | 2 | 74 | 193 | 0 | 2 | 683 | 40.40881, 49.89264 |
| Keşlə | Nərimanov rayonu | 2 | 8 | 10 | 0 | 0 | 732 | 40.40988, 49.88864 |
| Lacın qəsəbəsi | Səbail rayonu | 2 | 6 | 14 | 1 | 2 | 794 | 40.33941, 49.78919 |
| Massiv 6 | Qaradağ rayonu | 2 | 4 | 80 | 0 | 2 | 674 | 40.04795, 49.41936 |
| Panorama Villa | Səbail rayonu | 2 | 17 | 21 | 0 | 2 | 670 | 40.30623, 49.79163 |
| Qaraçuxur | Nizami rayonu | 2 | 14 | 34 | 0 | 0 | 707 | 40.40023, 49.96485 |
| Sahil | Qaradağ rayonu | 2 | 90 | 148 | 1 | 2 | 1 743 | 40.21152, 49.54480 |
| Yaşıl Dərə | Sumqayıt | 2 | 25 | 497 | 1 | 2 | 760 | 40.55286, 49.64758 |
| Yeni Yasamal | Yasamal rayonu | 2 | 64 | 78 | 0 | 0 | 645 | 40.38453, 49.79113 |
| Üzümçülük Türkan | Suraxanı rayonu | 2 | 2 | 22 | 2 | 0 | 2 656 | 40.36821, 50.12941 |
| Əliçıraq | Bakı | 2 | 2 | 7 | 2 | 0 | 1 735 | 40.48315, 49.87232 |
| 1-ci Alatava | Nərimanov rayonu | 1 | 3 | 9 | 0 | 0 | 949 | 40.40835, 49.82892 |
| 11-ci Mikrorayon | Sumqayıt | 1 | 9 | 23 | 0 | 0 | 609 | 40.56923, 49.68023 |
| 2-ci Alatava | Yasamal rayonu | 1 | 14 | 38 | 0 | 0 | 628 | 40.39829, 49.79022 |
| 2-ci Sovxoz | Sabunçu rayonu | 1 | 7 | 56 | 0 | 0 | 623 | 40.52371, 49.87092 |
| 27-ci Məhəllə | Abşeron rayonu | 1 | 9 | 11 | 0 | 0 | 613 | 40.45751, 49.74838 |
| 4-cü Mikrorayon | Binəqədi rayonu | 1 | 25 | 34 | 0 | 0 | 915 | 40.41590, 49.79397 |
| 72-ci məhəllə | Sumqayıt | 1 | 1 | 2 | 0 | 0 | 937 | 40.57727, 49.69793 |
| 74-cü məhəllə | Sumqayıt | 1 | 1 | 2 | 1 | 0 | 1 052 | 40.57651, 49.69921 |
| 75-ci məhəllə | Sumqayıt | 1 | 1 | 2 | 1 | 0 | 1 104 | 40.57698, 49.70066 |
| AB yaşayış massivi | Xətai rayonu | 1 | 10 | 10 | 0 | 0 | 787 | 40.37973, 49.97033 |
| Abşeron Gənclər Şəhərciyi | Abşeron rayonu | 1 | 3 | 7 | 0 | 1 | 1 113 | 40.47094, 49.73911 |
| Eko Park YK | Abşeron rayonu | 1 | 1 | 6 | 0 | 1 | 742 | 40.53903, 49.66652 |
| Green City Socar | Səbail rayonu | 1 | 14 | 20 | 0 | 1 | 627 | 40.30326, 49.76776 |
| Kotal | Qaradağ rayonu | 1 | 4 | 37 | 0 | 1 | 666 | 39.98976, 49.43111 |
| Kristal Abşeron 2 | Binəqədi rayonu | 1 | 3 | 3 | 0 | 1 | 749 | 40.44054, 49.75025 |
| Millionerlər məhləsi | Nəsimi rayonu | 1 | 9 | 15 | 0 | 0 | 630 | 40.39366, 49.82693 |
| Mirvari Park kompleksi | Yasamal rayonu | 1 | 106 | 136 | 0 | 0 | 611 | 40.37834, 49.81933 |
| Müşfiqabad | Qaradağ rayonu | 1 | 1 | 1 | 0 | 0 | 612 | 40.45776, 49.62532 |
| Park Yasamal YK | Qaradağ rayonu | 1 | 2 | 2 | 0 | 1 | 2 270 | 40.36954, 49.79187 |
| Pirəkəşkül Qəsəbəsi | Abşeron rayonu | 1 | 6 | 37 | 0 | 1 | 710 | 40.48040, 49.59374 |
| Ramana | Suraxanı rayonu | 1 | 1 | 4 | 0 | 0 | 627 | 40.45185, 49.98722 |
| Villa Siena | Xəzər rayonu | 1 | 1 | 10 | 0 | 1 | 2 084 | 40.50467, 50.10560 |
| Xutor \ Bakı | Nərimanov rayonu | 1 | 4 | 12 | 0 | 0 | 1 004 | 40.40928, 49.83181 |
| Yeni Günəşli \ Q massivi | Suraxanı rayonu | 1 | 11 | 15 | 0 | 0 | 636 | 40.38693, 49.97825 |
| Yeni Ramana Sabunçu | Suraxanı rayonu | 1 | 2 | 2 | 1 | 0 | 1 164 | 40.44463, 49.96820 |
| Yeni Türkan | Xəzər rayonu | 1 | 1 | 66 | 1 | 0 | 2 082 | 40.37218, 50.17156 |
| Zabrat qəsəbəsi | Sabunçu rayonu | 1 | 8 | 32 | 1 | 0 | 1 374 | 40.47186, 49.95810 |
| Zəngilan şəhərciyi, Masazır | Abşeron rayonu | 1 | 5 | 13 | 0 | 0 | 681 | 40.48470, 49.77833 |
| İçəri Şəhər | Səbail rayonu | 1 | 62 | 79 | 0 | 1 | 1 307 | 40.36017, 49.83208 |
| Şuşa Qəsəbəsi \ Ramana | Sabunçu rayonu | 1 | 3 | 12 | 1 | 0 | 2 441 | 40.47131, 49.99685 |

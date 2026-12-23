# 21 — İstilik boşluğu, məktəb siyahısı və səs-küy: hesabat

23 dekabr 2026. Yalnız hesabatdır: bal, çəki və data dəyişməyib. OSM: Geofabrik, 23 dekabr 2026 00:22 GMT. Məktəb və səs-küy rəqəmləri `pipeline/33_what_if.py`, istilik `pipeline/34_lst_gap.py` və `pipeline/35_lst_gap_report.py` ilə hesablanıb.

## 1. İstilik datası

- İstiliyi olmayan yaşayış hexagonu: 48 232-dən 6 096 (12,6%). Abşeron rayonu 4 712, Qaradağ 914, Binəqədi 420, Sabunçu 50.
- Səbəb: Landsat-ın səth temperaturu ASTER emissivlik xəritəsi ilə hesablanır. Bu xəritədə Bakının qərbində boşluq var (`emis` və `emsd` qatları boşdur), ona görə temperatur verilmir. İstilik siqnalı (`trad`) və atmosfer qatları isə oradadır. Bulud və ya kod səbəb deyil.
- Doldurma üsulu: eyni Landsat səhnələrindən temperatur istilik siqnalı ilə hesablanır, emissivlik isə NDVI və qırmızı bantdan təxmin edilir.
- Dəqiqlik: rəsmi datası olan 41 144 yaşayış hexagonunda orta fərq 0,35 °C, 95%-də 0,94 °C-dən azdır. İstilik balında orta fərq 4,0, 95%-də 11,6 baldan azdır.
- Nəticə: 6 096 hexagonun hamısı dolur. Yekun bal 2 291 hexagonda 1-dən çox artır, 1 675-də 1-dən çox azalır; 5-dən çox artan 109, 5-dən çox azalan 96. Fərq −8,4 ilə +7,2 arasındadır, orta +0,3.
- Boşluğun kənarında, datası olan 90 hexagonda da bal 1-dən çox dəyişir, çünki istilik qonşu hexagonlarla birlikdə ortalanır.
- Xırdalanın mərkəzi (8a2ce5820347fff): səth 39,7 °C, istilik balı 98,8, yekun 70,6 → 72,7.

| Ərazi | Hexagon | Səth, °C | İstilik balı | Yekun indi | Yekun dolanda | Fərq |
|---|---:|---:|---:|---:|---:|---:|
| (yalnız rayon) | 1327 | 44,2 | 30,2 | 19,8 | 20,3 | 0,5 |
| Qobu | 727 | 45,5 | 13,7 | 23,2 | 21,6 | -1,6 |
| Xırdalan | 556 | 43,9 | 33,4 | 34,4 | 33,6 | -0,8 |
| Hökməli | 430 | 43,5 | 40,8 | 17,6 | 19,2 | 1,6 |
| Masazır | 366 | 42,3 | 58,7 | 30,3 | 32,3 | 1,9 |
| Yeni Saray | 319 | 44,3 | 29,1 | 13,4 | 14,4 | 1,0 |
| Müşfiqabad | 185 | 44,1 | 31,3 | 29,8 | 29,5 | -0,3 |
| Novxanı bağları | 175 | 41,3 | 73,2 | 18,8 | 22,9 | 4,1 |
| Atyalı | 172 | 42,5 | 56,2 | 23,2 | 25,6 | 2,4 |
| 28 May qəsəbəsi | 155 | 43,9 | 34,2 | 22,7 | 23,4 | 0,7 |
| Korgöz | 137 | 45,1 | 16,6 | 20,8 | 20,0 | -0,8 |
| Sahil | 119 | 42,9 | 48,4 | 53,8 | 52,5 | -1,3 |
| Aşağı Güzdək | 115 | 44,0 | 32,0 | 21,7 | 22,2 | 0,5 |
| Qobustan qəsəbəsi | 111 | 46,0 | 3,6 | 20,3 | 17,9 | -2,4 |
| Qızıldaş | 108 | 44,2 | 29,7 | 27,2 | 26,7 | -0,5 |
| Saray bağları | 91 | 44,4 | 28,7 | 14,5 | 15,4 | 0,8 |
| Saray | 86 | 42,7 | 52,2 | 23,1 | 25,2 | 2,1 |
| Güzdək | 84 | 44,3 | 27,8 | 29,2 | 28,7 | -0,5 |
| Səngəçal | 79 | 45,7 | 7,7 | 23,5 | 21,3 | -2,1 |
| Novxanı | 76 | 42,3 | 59,3 | 22,2 | 24,9 | 2,7 |
| Puta | 71 | 43,6 | 38,3 | 23,2 | 24,1 | 0,9 |
| Nübar | 71 | 42,8 | 50,8 | 20,8 | 23,0 | 2,2 |
| Çaylı | 63 | 46,0 | 3,3 | 11,7 | 10,8 | -0,9 |
| Ümid | 52 | 44,4 | 25,9 | 27,3 | 26,4 | -1,0 |
| Corat bağları | 49 | 41,8 | 66,9 | 28,2 | 31,0 | 2,8 |
| Sevil massivi | 49 | 45,2 | 15,1 | 11,9 | 12,0 | 0,0 |
| Lökbatan | 48 | 44,2 | 31,2 | 19,5 | 20,0 | 0,5 |
| Şəfəq | 39 | 44,3 | 28,1 | 27,5 | 27,0 | -0,4 |
| Sarı Qaya | 34 | 41,0 | 77,8 | 18,4 | 22,9 | 4,5 |
| Nübar Səngəçal | 32 | 44,8 | 21,2 | 14,2 | 14,5 | 0,3 |
| Köhnə Corat | 27 | 42,5 | 55,6 | 26,6 | 28,7 | 2,1 |
| Şonqar | 24 | 45,6 | 8,3 | 9,8 | 9,5 | -0,3 |
| Pirəkəşkül | 22 | 44,2 | 29,5 | 16,8 | 17,6 | 0,8 |
| 28-ci Məhəllə | 17 | 43,7 | 37,6 | 61,8 | 57,1 | -4,7 |
| Stansiya Sumqayıt | 13 | 43,8 | 36,0 | 7,8 | 9,9 | 2,1 |
| AAAF Park | 12 | 44,1 | 31,8 | 51,1 | 47,2 | -3,9 |
| Quşçuluq | 12 | 44,4 | 26,0 | 43,9 | 41,6 | -2,4 |
| Ələt | 11 | 43,7 | 36,8 | 16,7 | 18,0 | 1,4 |
| Qobustan | 10 | 45,3 | 13,0 | 23,0 | 21,4 | -1,6 |
| Qurd Dərəsi | 9 | 42,0 | 63,7 | 18,2 | 21,5 | 3,3 |
| Çiçək qəsəbəsi | 7 | 43,4 | 41,2 | 26,9 | 27,8 | 0,9 |
| Massiv 6 | 4 | 45,3 | 12,4 | 16,8 | 16,1 | -0,7 |
| Massiv 1 | 1 | 45,8 | 5,7 | 27,7 | 24,9 | -2,8 |
| Yeni Müşfiqabad qəsəbəsi | 1 | 45,4 | 11,9 | 23,6 | 22,4 | -1,2 |

## 2. Məktəb və bağça siyahısı

Növ adla tapılıb. 771 məktəbdən 93-ü, 547 bağçadan 60-ı adsızdır, onların növünü yoxlamaq olmur. Avtoməktəb tapılmadı.

- Kurs, tədris mərkəzi, kollec və peşə məktəbi: 25 obyekt. Çıxarılsa, 8 hexagonun balı 5-dən çox dəyişir (hamısı azalır, ən çox 6,9), 575-inin balı 1-dən çox dəyişir.
- Məktəb və ya bağça olmayan başqa 14 obyekt də çıxarılsa (aptek, yataqxana, düşərgə, uşaq evi, çay bağçası), 5-dən çox dəyişən 16 hexagon olur.
- Musiqi, idman və şahmat məktəbləri də çıxarılsa, 5-dən çox dəyişən yenə 16-dır.

| Siyahı | Növ | Ad | ID | Mənbə |
|---|---|---|---|---|
| məktəb | başqa obyekt | Asudə Vaxt Mərkəzi | node/5535919321 | osm |
| məktəb | başqa obyekt | Mediline / Medilayn | node/5536666339 | osm |
| məktəb | başqa obyekt | Çingiz Mustafayev DİN Düşərgəsi | node/10722275351 | osm |
| məktəb | başqa obyekt | Aptek | node/10753752201 | osm |
| məktəb | başqa obyekt | Zeytun Aptek | node/10951959992 | osm |
| məktəb | başqa obyekt | Köhnə pioner düşərgəsi | way/1072079143 | osm |
| məktəb | başqa obyekt | Kampus Tələbə Yatağxanası | way/1080353848 | osm |
| məktəb | kollec və peşə təhsili | Şuşa Humanitar Kolleci | node/3409522230 | osm |
| məktəb | kollec və peşə təhsili | Regional peşə məktəbi \ Dərnəgül | node/4586692691 | osm |
| məktəb | kollec və peşə təhsili | 7 saylı Bakı Peşə Liseyi | node/4714122891 | osm |
| məktəb | kollec və peşə təhsili | Profi Resurs Peşə Tədris Mərkəzi | node/5217985021 | osm |
| məktəb | kollec və peşə təhsili | Sənaye və İnnovasiyalar üzrə Bakı peşə məktəbi | node/8701157817 | osm |
| məktəb | kollec və peşə təhsili | 14 saylı Bakı Peşə Liseyi | way/1218376381 | osm |
| məktəb | kollec və peşə təhsili | 16 saylı Peşə Liseyi | way/1219353850 | osm |
| məktəb | kollec və peşə təhsili | Bakı Turizm Peşə Məktəbi | overture/d83f587e-e2c3-4d72-a0ae-7c78fb9c2dcd | overture |
| məktəb | kollec və peşə təhsili | Professional Hospitality Services School | overture/074d18f9-0308-4510-a535-084e1e8e9569 | overture |
| məktəb | kollec və peşə təhsili | 5 nömreli Bakı Peşə Məktəbi | overture/73c2e36e-1182-4dad-a875-990e9d82e763 | overture |
| məktəb | kurs və tədris mərkəzi | Ulduz Hazırlıq Mərkəzi | node/4652144690 | osm |
| məktəb | kurs və tədris mərkəzi | Azəri Kursları | node/5300881324 | osm |
| məktəb | kurs və tədris mərkəzi | Hədəf Kursu | node/5302348223 | osm |
| məktəb | kurs və tədris mərkəzi | Təhsil Kuesları | node/7555742385 | osm |
| məktəb | kurs və tədris mərkəzi | Lesson Tədris Mərkəzi | node/10093299880 | osm |
| məktəb | kurs və tədris mərkəzi | Ada Tədris Mərkəzi | node/10152383168 | osm |
| məktəb | kurs və tədris mərkəzi | Zəka Kursu | node/10215480899 | osm |
| məktəb | kurs və tədris mərkəzi | "Edu Company" Təhsil Mərkəzi | way/355405218 | osm |
| məktəb | kurs və tədris mərkəzi | Eazi Start Startup School | overture/6c51aa3a-cdcc-43b4-a81a-b6b241a8fdf3 | overture |
| məktəb | kurs və tədris mərkəzi | Mini Lisey - Şagird Evi | overture/9d99516b-89e4-407b-927e-da6c2bcff512 | overture |
| məktəb | kurs və tədris mərkəzi | Lumos School of Data | overture/93219c59-0090-4a67-a1bb-99e6b47aa25e | overture |
| məktəb | kurs və tədris mərkəzi | Lumos School of Data | overture/c972b877-b4d7-4388-889d-0b139e44d926 | overture |
| məktəb | musiqi, idman, şahmat | 13 saylı Musiqi Məktəb | node/3670850153 | osm |
| məktəb | musiqi, idman, şahmat | 11 sayli İdman Məktəbi | node/6442704185 | osm |
| məktəb | musiqi, idman, şahmat | Qızıl Fırça | node/7798699485 | osm |
| məktəb | musiqi, idman, şahmat | 18 saylı İdman Məktəbi | node/10043508235 | osm |
| məktəb | musiqi, idman, şahmat | 4 nömrəli uşaq-gənclər idman-şahmat məktəbi | node/11751568572 | osm |
| məktəb | musiqi, idman, şahmat | Musiqi məktəbi №6 | way/252713211 | osm |
| məktəb | musiqi, idman, şahmat | 11 saylı Musiqi məktəbi | way/299744016 | osm |
| məktəb | musiqi, idman, şahmat | Shahmat Mektebi | overture/d7f25f58-2c01-46c3-a84c-c78ae978fa5b | overture |
| məktəb | şübhəli, çıxarılmayıb | Dəmiryol Liseyi Bakı | node/2035130632 | osm |
| məktəb | şübhəli, çıxarılmayıb | Gənc İstedadlar Liseyi | node/3409557196 | osm |
| məktəb | şübhəli, çıxarılmayıb | English School \ Hәzi Aslanov | node/9993726417 | osm |
| məktəb | şübhəli, çıxarılmayıb | Master School | overture/a83e5ceb-1a70-48d1-98f3-4a68bb31b670 | overture |
| məktəb | şübhəli, çıxarılmayıb | Genius School Yeni Yasamal | overture/e7beb209-3e3f-4cc5-836c-8a767080e06b | overture |
| məktəb | şübhəli, çıxarılmayıb | Master School Yeni Günəşli Filialı | overture/8141a981-5b2c-468d-8950-ccaae67d4a2b | overture |
| məktəb | şübhəli, çıxarılmayıb | ABC First School | overture/2d00769c-a920-4bc4-a38f-14fd57bf1083 | overture |
| məktəb | şübhəli, çıxarılmayıb | Genius Kids Montessori İnternational Preschool | overture/8b5e800a-e427-4f5e-a45d-fb06993cb5e0 | overture |
| məktəb | şübhəli, çıxarılmayıb | Emi School Baku | overture/c89b56e9-3427-46b6-84a4-d7cd9eecc89a | overture |
| məktəb | şübhəli, çıxarılmayıb | Azərbaycan Dövlət Dəmir Yolu Liseyi | overture/aa5e60a0-fda8-43a1-acae-d88fa475cafb | overture |
| məktəb | şübhəli, çıxarılmayıb | Dovlet Demir Yolu Liseyi | enriched/f5c033de-7066-4de5-9ff9-5c92f15f2a77 | overture_low |
| bağça | başqa obyekt | Uşaq Evi | node/10043347898 | osm |
| bağça | başqa obyekt | Ümid Yeri uşaq sığınacağı | node/10103692917 | osm |
| bağça | başqa obyekt | 1 saylı Uşaq Evi - Neftçilər | way/355393157 | osm |
| bağça | başqa obyekt | 3 saylı Uşaq Evi Yay Düşərgəsi | way/1071755836 | osm |
| bağça | başqa obyekt | 1 saylı Uşaq Evinin Yay Düşərgəsi | way/1152255286 | osm |
| bağça | başqa obyekt | 2 saylı Uşaq Evi | way/1185380190 | osm |
| bağça | başqa obyekt | Şərq-Qərb Çay Bağçası | enriched/f0225a7a-b09a-44c8-940c-83867d957731 | overture_low |
| bağça | kollec və peşə təhsili | İqtisad və Humanitar Kolleci Texniikum\ Xırdalan | node/4608733690 | osm |
| bağça | kurs və tədris mərkəzi | Günəş Uşaq Kursları | node/10974521434 | osm |
| bağça | kurs və tədris mərkəzi | 32 saylı Uşaq Yaradıcılıq Mərkəzi | way/1185363997 | osm |
| bağça | şübhəli, çıxarılmayıb | Sunny Uşaq Akademiyası | node/9744984655 | osm |
| bağça | şübhəli, çıxarılmayıb | QF İnkişaf Mərkəzi Xırdalan | node/13392139840 | osm |
| bağça | şübhəli, çıxarılmayıb | 2 saylı Uşaq İnkişaf Mərkəzi | way/1138136754 | osm |
| bağça | şübhəli, çıxarılmayıb | Bumblebee Preschool & Montessori | overture/acc0b5d5-4ea8-474a-b8c7-6d11cedefd63 | overture |
| bağça | şübhəli, çıxarılmayıb | Baby Step Uşaq Bağçası - İnkişaf Mərkəzi | overture/b6b8f801-1ea8-43b0-b9b5-074173f9f76a | overture |
| bağça | şübhəli, çıxarılmayıb | Uğur Böcəyi Uşaq Bağçası və İnkişaf Mərkəzi | enriched/f05ab7cf-3c96-4fc1-adc7-8c1eea348f09 | overture_low |
| bağça | şübhəli, çıxarılmayıb | Montessori Yasli • Nido • Casa dei Bambini | enriched/aa457171-abb9-43ed-baf2-bfd647d417cd | overture_low |

Birinci variantda balı ən çox dəyişən 15 hexagon:

| Hexagon | Ərazi | Təhsil | Yekun |
|---|---|---|---|
| 8a2ce580a777fff | Nərimanov rayonu | 41,6 → 13,0 | 40,7 → 33,8 |
| 8a2ce580a747fff | Nərimanov rayonu | 37,5 → 13,6 | 41,3 → 35,1 |
| 8a2ce5baa757fff | Mərdəkan | 34,0 → 5,2 | 29,6 → 23,7 |
| 8a2ce5baa627fff | Mərdəkan | 29,7 → 6,6 | 31,6 → 25,9 |
| 8a2ce582315ffff | Xırdalan | 66,2 → 35,6 | 53,8 → 48,3 |
| 8a2ce582302ffff | Xırdalan | 50,5 → 26,2 | 46,3 → 41,0 |
| 8a2ce5baa75ffff | Mərdəkan | 29,8 → 4,5 | 26,3 → 21,0 |
| 8a2ce582314ffff | Xırdalan | 46,1 → 23,4 | 43,9 → 38,8 |
| 8a2ce5823067fff | Xırdalan | 50,8 → 29,1 | 47,9 → 42,9 |
| 8a2ce5823077fff | Xırdalan | 62,8 → 37,9 | 54,0 → 49,0 |
| 8a2ce585d99ffff | Subtropik Maştağa | 69,4 → 38,4 | 34,7 → 29,7 |
| 8a2ce5baa747fff | Mərdəkan | 25,9 → 3,7 | 27,6 → 22,7 |
| 8a2ce580a70ffff | Nərimanov rayonu | 23,6 → 5,1 | 32,0 → 27,2 |
| 8a2ce5baa637fff | Mərdəkan | 32,7 → 14,2 | 35,3 → 30,5 |
| 8a2ce5baa667fff | Mərdəkan | 23,0 → 4,6 | 22,1 → 17,3 |

## 3. Səs-küy hexagon üzrə orta ilə

Hər hexagonda 49 nöqtənin səs-küy balı hesablanıb və ortası götürülüb.

- Səs-küy balı 1 946 hexagonda 5-dən çox dəyişir. Yekun bal 1 364-də 1-dən çox, 1-də 5-dən çox dəyişir. Fərq −3,1 ilə +5,2 arasındadır, orta +0,03.
- Mərkəzi yolun yanına düşən 1 957 hexagonda səs-küy balı orta hesabla 9,0 → 19,2, yekun +1,5 olur.

| Hexagon | Ərazi | Koordinat | Səs-küy indi | Orta ilə | Yekun indi | Orta ilə | Fərq |
|---|---|---|---:|---:|---:|---:|---:|
| 8a2ce581dbb7fff | Nərimanov rayonu (Gənclik) | 40.40030, 49.85135 | 9,5 | 23,5 | 52,7 | 55,2 | +2,5 |
| 8a2ce5ba116ffff | Buzovna | 40.51923, 50.10348 | 0,3 | 29,0 | 59,0 | 64,2 | +5,2 |
| 8a2ce581138ffff | Yasamal rayonu | 40.36580, 49.82040 | 0,4 | 24,9 | 52,0 | 56,4 | +4,4 |
| 8a2ce582ba0ffff | Binəqədi | 40.47081, 49.83739 | 1,7 | 24,9 | 33,9 | 38,1 | +4,2 |
| 8a2ce5b8532ffff | Mərdəkan | 40.49029, 50.14524 | 2,2 | 25,4 | 50,8 | 55,0 | +4,2 |
| 8a2ce581db87fff | Nərimanov rayonu | 40.40076, 49.85280 | 0,1 | 22,8 | 47,4 | 51,5 | +4,1 |
| 8a2ce58638d7fff | Kürdəxanı | 40.54755, 49.90886 | 0,3 | 22,8 | 34,7 | 38,7 | +4,0 |
| 8a2ce5958d97fff | Novxanı | 40.52258, 49.80146 | 0,0 | 22,5 | 19,0 | 23,0 | +4,0 |
| 8a2ce595c117fff | Novxanı | 40.53644, 49.78254 | 0,8 | 22,2 | 38,7 | 42,7 | +4,0 |
| 8a2ce595c8cffff | Novxanı | 40.54134, 49.78320 | 0,4 | 22,7 | 26,1 | 30,1 | +4,0 |
| 8a2ce581c0dffff | Nəsimi rayonu | 40.37747, 49.83857 | 2,0 | 24,3 | 53,9 | 57,9 | +4,0 |
| 8a2ce5ba1817fff | Buzovna | 40.51891, 50.09510 | 1,2 | 23,4 | 31,5 | 35,5 | +4,0 |
| 8a2ce5b8535ffff | Mərdəkan | 40.49044, 50.14943 | 2,6 | 24,7 | 45,3 | 49,3 | +4,0 |
| 8a2ce59559a7fff | Saray | 40.53285, 49.72386 | 2,5 | 24,6 | 31,8 | 35,8 | +4,0 |
| 8a2ce5818997fff | Səbail rayonu | 40.37383, 49.84914 | 2,5 | 24,5 | 55,2 | 59,2 | +4,0 |
| 8a2ce581ccaffff | Yasamal rayonu | 40.37407, 49.82428 | 0,8 | 22,8 | 51,4 | 55,4 | +4,0 |
| 8a2ce581da0ffff | Nərimanov rayonu | 40.40338, 49.85730 | 2,0 | 24,0 | 58,1 | 62,1 | +4,0 |
| 8a2ce584e26ffff | Maştağa | 40.52877, 50.01176 | 0,1 | 22,0 | 41,1 | 45,0 | +3,9 |
| 8a2ce5ba556ffff | Albalılıq | 40.51813, 50.07416 | 1,4 | 23,3 | 24,1 | 28,0 | +3,9 |
| 8a2ce5842047fff | Zabrat | 40.49422, 49.95841 | 0,1 | 22,0 | 32,4 | 36,3 | +3,9 |
| 8a2ce58239affff | Xırdalan | 40.44345, 49.75203 | 2,8 | 23,6 | 33,6 | 37,5 | +3,9 |

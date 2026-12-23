# 22 — Üç dəyişikliyin təsiri

Bu, `commit=false` sınağının nəticəsidir (run 51418865450): canlı balda tətbiq olunmayıb. Aktiv: heat_fill, poi_fixes, noise_mean. Hesablanıb: 2026-12-23T19:37 UTC. Skript: `pipeline/36_change_effect.py`.

Müqayisə: 48,232 yaşayış hexagonu. Yaşayış maskasından çıxan 0, əlavə olunan 0. Yekun balın yenidən hesablanması bazadakı balla ən çoxu 0.05 fərqlənir.

## Təsir

| Dəyişiklik | >1 artan | >1 azalan | >5 artan | >5 azalan | Dəyişən | Aralıq |
|---|---:|---:|---:|---:|---:|---|
| İstilik | 2,304 | 1,753 | 111 | 99 | 6,712 | -8.4 … +7.2 |
| Məktəb, bağça və aptek | 0 | 728 | 0 | 16 | 3,139 | -6.9 … +0.9 |
| Səs-küy | 1,226 | 137 | 1 | 0 | 11,544 | -3.1 … +5.2 |
| **Üçü birlikdə** | 3,376 | 2,622 | 128 | 123 | 18,549 | -9.0 … +8.5 |
| Digər (nəqliyyat, yaşıllıq: data yenilənməsi) | 0 | 0 | 0 | 0 | 0 | +0.0 … +0.0 |

İstilik: əvvəl boş 6,096, doldurulan 6,096, hələ boş 0. Boş olmayan, amma qonşusu dolduğu üçün istiliyi dəyişən: 856.

## Median və etibarlılıq

| Göstərici | Əvvəl | Sonra |
|---|---:|---:|
| Median bal | 25.0 | 25.1 |
| Orta bal | 28.56 | 28.57 |
| Etibarlılığı aşağı | 16,861 | 16,894 |
| Etibarlılığı orta | 16,839 | 16,830 |
| Etibarlılığı yüksək | 14,532 | 14,508 |

## 20 nəzarət ünvanı

| Ünvan | Əvvəl | Sonra | Fərq | Dəyişən komponentlər |
|---|---:|---:|---:|---|
| 28 May | 66.1 | 65.9 | -0.2 | səs-küy 61→58 |
| Fəvvarələr meydanı | 70.0 | 70.0 | +0.0 | səs-küy 85→84 |
| Gənclik | 52.7 | 55.2 | +2.5 | səs-küy 10→24 |
| Nərimanov metro | 81.1 | 81.1 | +0.0 | — |
| Elmlər Akademiyası | 64.3 | 66.1 | +1.8 | səs-küy 12→23 |
| İnşaatçılar | 60.1 | 60.1 | +0.0 | — |
| Memar Əcəmi | 74.9 | 74.9 | +0.0 | — |
| Nizami metro | 54.3 | 57.9 | +3.6 | səs-küy 0→20 |
| 8-ci km | 50.1 | 49.9 | -0.2 | səs-küy 60→58 |
| Əhmədli | 65.3 | 65.3 | +0.0 | — |
| Həzi Aslanov | 68.4 | 68.4 | +0.0 | — |
| Neftçilər | 60.0 | 62.6 | +2.6 | səs-küy 6→21 |
| Qara Qarayev | 64.8 | 65.4 | +0.6 | səs-küy 24→27 |
| Koroğlu | 44.3 | 41.8 | -2.5 | təhsil 13→4, səs-küy 48→46 |
| Bakmil | 44.1 | 41.3 | -2.8 | təhsil 13→3 |
| Binəqədi qəsəbəsi | 58.1 | 58.1 | +0.0 | — |
| Sulutəpə | 28.1 | 28.1 | +0.0 | — |
| Biləcəri | 50.6 | 50.4 | -0.2 | səs-küy 45→42 |
| Masazır | 30.2 | 30.2 | +0.0 | — |
| Xırdalan | 70.6 | 72.4 | +1.8 | təhsil 73→72, istilik yox→99 |

## Məhəllə səhifələri

Əvvəl 127, sonra 127.

- İtən: yoxdur
- Yeni: yoxdur

Orta balı ən çox dəyişən səhifələr:

| Səhifə | Əvvəl | Sonra |
|---|---:|---:|
| 28-ci Məhəllə | 60.9 | 56.7 |
| AAAF Park | 49.3 | 46.6 |
| Quşçuluq | 44.6 | 42.0 |
| Səngəçal | 23.5 | 21.4 |
| Nübar | 20.8 | 22.9 |
| 1-ci Alatava | 44.4 | 43.0 |
| Sahil | 53.6 | 52.3 |
| Corat bağları | 28.9 | 30.0 |
| Köhnə Corat | 26.5 | 27.6 |
| Ümid | 27.3 | 26.3 |

## Çıxarılan və köçürülən obyektlər

| ID | Ad | Siyahı | Nədir | Sübut | Vəziyyət |
|---|---|---|---|---|---|
| node/5536666339 | Mediline / Medilayn | məktəb | dil kursu | OSM: Mediline-ın öz sayt və e-poçtu; Overture: «Mediline Alman Dili Tədris Mərkəzi», language_school | çıxıb |
| node/5535919321 | Asudə Vaxt Mərkəzi | məktəb | asudə vaxt mərkəzi | Ad növü göstərir: məktəbdənkənar mərkəz; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| node/10722275351 | Çingiz Mustafayev DİN Düşərgəsi | məktəb | düşərgə | Ad növü göstərir: DİN düşərgəsi; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| way/1072079143 | Köhnə pioner düşərgəsi | məktəb | köhnə düşərgə | OSM alt_name: «Pioner lageri Pirşağı»; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| way/1080353848 | Kampus Tələbə Yatağxanası | məktəb | yataqxana | Ad növü göstərir: tələbə yataqxanası; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| node/3409522230 | Şuşa Humanitar Kolleci | məktəb | kollec | Nazirliyin orta ixtisas təhsili müəssisələri siyahısında var (edu.gov.az) | çıxıb |
| node/4586692691 | Regional peşə məktəbi \ Dərnəgül | məktəb | peşə məktəbi | Ad növü göstərir: peşə məktəbi; rəsmi ümumtəhsil siyahılarında yoxdur | çıxıb |
| node/4714122891 | 7 saylı Bakı Peşə Liseyi | məktəb | peşə liseyi | Nazirliyin peşə təhsili islahatı sənədi (edu.gov.az): 7 nömrəli Bakı Peşə Liseyi | çıxıb |
| node/5217985021 | Profi Resurs Peşə Tədris Mərkəzi | məktəb | peşə tədris mərkəzi | Avropa Təhsil Fondunun siyahısı: özəl peşə təhsil mərkəzi Profi-Resurs; OSM saytı pr.edu.az | çıxıb |
| node/8701157817 | Sənaye və İnnovasiyalar üzrə Bakı peşə məktəbi | məktəb | peşə təhsil mərkəzi | Rəsmi siyahı: «Sənaye və İnnovasiyalar üzrə Bakı Dövlət Peşə Təhsil Mərkəzi»; Overture 23 m-də eyni ad; OSM saytı vet.edu.az | çıxıb |
| way/1218376381 | 14 saylı Bakı Peşə Liseyi | məktəb | peşə liseyi | Nazirliyin peşə təhsili islahatı sənədi (edu.gov.az): 14 nömrəli Bakı Peşə Liseyi | çıxıb |
| way/1219353850 | 16 saylı Peşə Liseyi | məktəb | peşə liseyi | Nazirliyin peşə təhsili islahatı sənədi (edu.gov.az): 16 nömrəli Bakı Peşə Liseyi | çıxıb |
| overture/d83f587e-e2c3-4d72-a0ae-7c78fb9c2dcd | Bakı Turizm Peşə Məktəbi | məktəb | peşə məktəbi | Ad və öz saytı btpm.edu.az; rəsmi siyahıda turizm üzrə peşə təhsil mərkəzi var, ümumtəhsil siyahılarında yoxdur | çıxıb |
| overture/074d18f9-0308-4510-a535-084e1e8e9569 | Professional Hospitality Services School | məktəb | peşə kursu | Öz saytı phs-school: 2021-də açılmış iaşə və xidmət təlimləri | çıxıb |
| overture/73c2e36e-1182-4dad-a875-990e9d82e763 | 5 nömreli Bakı Peşə Məktəbi | məktəb | peşə məktəbi | Overture eyni ünvanda (Heydər Eyvazov 28) «Bakı Dövlət Peşə Təhsil Mərkəzi», vocational_and_technical_school | çıxıb |
| node/4652144690 | Ulduz Hazırlıq Mərkəzi | məktəb | hazırlıq kursu | Ad növü göstərir: hazırlıq mərkəzi; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| node/5300881324 | Azəri Kursları | məktəb | kurs | Ad növü göstərir; OSM saytı azeri.edu.az; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| node/5302348223 | Hədəf Kursu | məktəb | kurs | Ad «Kursu»dur; Hədəf Liseyi Overture-də başqa ünvanlarda ayrıca obyektdir və siyahıda qalır | çıxıb |
| node/7555742385 | Təhsil Kuesları | məktəb | kurs | Ad «Təhsil Kursları»nın yazılış səhvidir; rəsmi məktəb siyahılarında yoxdur | çıxıb |
| node/10215480899 | Zəka Kursu | məktəb | kurs | Ad «Kursu»dur; 287 nömrəli «Zəkalar» liseyi Xətaidə ayrıca obyektdir və siyahıda qalır | çıxıb |
| way/355405218 | "Edu Company" Təhsil Mərkəzi | məktəb | kurs | Overture 17 m-də «EDU Company Neftçilər Filialı», education; navigator.az: məktəbə və abituriyent hazırlığı kursları şəbəkəsi | çıxıb |
| overture/6c51aa3a-cdcc-43b4-a81a-b6b241a8fdf3 | Eazi Start Startup School | məktəb | startap təlimi | Neft və Sənaye Universitetinin startap mərkəzi (asoiu.edu.az/eazi) | çıxıb |
| overture/93219c59-0090-4a67-a1bb-99e6b47aa25e | Lumos School of Data | məktəb | kurs | Xəzər Universiteti ilə bağlı data kursu (khazar.org) | çıxıb |
| overture/c972b877-b4d7-4388-889d-0b139e44d926 | Lumos School of Data | məktəb | kurs | Xəzər Universiteti ilə bağlı data kursu (khazar.org); eyni kursun ikinci qeydi | çıxıb |
| node/10103692917 | Ümid Yeri uşaq sığınacağı | bağça | sığınacaq | Ad növü göstərir: uşaq sığınacağı; rəsmi bağça siyahılarında yoxdur | çıxıb |
| way/1071755836 | 3 saylı Uşaq Evi Yay Düşərgəsi | bağça | düşərgə | Ad növü göstərir: yay düşərgəsi; rəsmi bağça siyahılarında yoxdur | çıxıb |
| way/1152255286 | 1 saylı Uşaq Evinin Yay Düşərgəsi | bağça | düşərgə | Ad növü göstərir: yay düşərgəsi; rəsmi bağça siyahılarında yoxdur | çıxıb |
| way/1185380190 | 2 saylı Uşaq Evi | bağça | uşaq evi | AZƏRTAC: Suraxanı rayonundakı 2 nömrəli uşaq evi; bağça deyil | çıxıb |
| enriched/f0225a7a-b09a-44c8-940c-83867d957731 | Şərq-Qərb Çay Bağçası | bağça | çay evi | Overture kateqoriyası: cafe | çıxıb |
| node/4608733690 | İqtisad və Humanitar Kolleci Texniikum\ Xırdalan | bağça | kollec | Rəsmi siyahı: «Xırdalan şəhər Bakı Dövlət Universitetinin nəzdində İqtisadiyyat və Humanitar Kollec» | çıxıb |
| node/10974521434 | Günəş Uşaq Kursları | bağça | kurs | Overture 9 m-də «Günəş Tədris və Psixoloji İnkişaf Mərkəzi», education; rəsmi bağça siyahılarında yoxdur | çıxıb |
| way/1185363997 | 32 saylı Uşaq Yaradıcılıq Mərkəzi | bağça | yaradıcılıq mərkəzi | Rəsmi siyahıda «Uşaq Yaradıcılıq Mərkəzi» məktəbdənkənar müəssisə növüdür; bağça siyahılarında yoxdur | çıxıb |
| node/10753752201 | Aptek | məktəb → aptek | aptek | Ad «Aptek», OSM-də səhv amenity=school | köçüb |
| node/10951959992 | Zeytun Aptek | məktəb → aptek | aptek | Ad «Zeytun Aptek», OSM-də səhv amenity=school | köçüb |

## Şübhəli, saxlanılan obyektlər

| ID | Ad | Siyahı | Qeyd |
|---|---|---|---|
| node/10152383168 | Ada Tədris Mərkəzi | məktəb | Eyni adlı «Ada Tədris Mərkəzi» Overture-də (Pirallahı) school kimi verilib, başqa sübut yoxdur |
| node/10093299880 | Lesson Tədris Mərkəzi | məktəb | Yalnız ad var, ikinci mənbə yoxdur |
| overture/9d99516b-89e4-407b-927e-da6c2bcff512 | Mini Lisey - Şagird Evi | məktəb | Ad «Mini Lisey», Overture: school; saytı (minilisey.az) yoxlamaq olmadı |
| node/10043347898 | Uşaq Evi | bağça | «Uşaq Evi» xalq dilində bağça da ola bilər, nömrəsi və ikinci mənbəsi yoxdur |
| way/355393157 | 1 saylı Uşaq Evi - Neftçilər | bağça | Uşaq evi (internat) ola bilər, amma bu bina üçün ikinci mənbə tapılmadı |
| node/2035130632 | Dəmiryol Liseyi Bakı | məktəb | Rəsmi siyahıda dəmir yolu üzrə peşə mərkəzi var, amma bunun həmin bina olduğu təsdiqlənmədi |
| node/3409557196 | Gənc İstedadlar Liseyi | məktəb | Rəsmi siyahıda var: BDU nəzdində Gənc İstedadlar Liseyi, əsl liseydir |
| node/9993726417 | English School \ Hәzi Aslanov | məktəb | Overture 14 m-də «ECIC English School», language_school, amma etibarı 0,42 |
| overture/a83e5ceb-1a70-48d1-98f3-4a68bb31b670 | Master School | məktəb | Overture kateqoriyası məktəb və ya bağçadır |
| overture/e7beb209-3e3f-4cc5-836c-8a767080e06b | Genius School Yeni Yasamal | məktəb | Overture kateqoriyası məktəb və ya bağçadır |
| overture/8141a981-5b2c-468d-8950-ccaae67d4a2b | Master School Yeni Günəşli Filialı | məktəb | Overture kateqoriyası məktəb və ya bağçadır |
| overture/2d00769c-a920-4bc4-a38f-14fd57bf1083 | ABC First School | məktəb | Overture kateqoriyası məktəb və ya bağçadır |
| overture/8b5e800a-e427-4f5e-a45d-fb06993cb5e0 | Genius Kids Montessori İnternational Preschool | məktəb | Overture kateqoriyası məktəb və ya bağçadır |
| overture/c89b56e9-3427-46b6-84a4-d7cd9eecc89a | Emi School Baku | məktəb | Overture kateqoriyası məktəb və ya bağçadır |
| overture/aa5e60a0-fda8-43a1-acae-d88fa475cafb | Azərbaycan Dövlət Dəmir Yolu Liseyi | məktəb | Overture: school; yaxınlıqda peşə təhsil mərkəzi var, eyni bina olduğu təsdiqlənmədi |
| enriched/f5c033de-7066-4de5-9ff9-5c92f15f2a77 | Dovlet Demir Yolu Liseyi | məktəb | Overture: school; dəmir yolu liseyinin ikinci qeydi ola bilər |
| node/9744984655 | Sunny Uşaq Akademiyası | bağça | Yalnız OSM qeydi var, ad bağçaya uyğun gəlir |
| node/13392139840 | QF İnkişaf Mərkəzi Xırdalan | bağça | Yalnız OSM qeydi var, ad bağçaya uyğun gəlir |
| way/1138136754 | 2 saylı Uşaq İnkişaf Mərkəzi | bağça | Yalnız OSM qeydi var, ad bağçaya uyğun gəlir |
| overture/acc0b5d5-4ea8-474a-b8c7-6d11cedefd63 | Bumblebee Preschool & Montessori | bağça | Overture kateqoriyası məktəb və ya bağçadır |
| overture/b6b8f801-1ea8-43b0-b9b5-074173f9f76a | Baby Step Uşaq Bağçası - İnkişaf Mərkəzi | bağça | Overture kateqoriyası məktəb və ya bağçadır |
| enriched/f05ab7cf-3c96-4fc1-adc7-8c1eea348f09 | Uğur Böcəyi Uşaq Bağçası və İnkişaf Mərkəzi | bağça | Overture kateqoriyası məktəb və ya bağçadır |
| enriched/aa457171-abb9-43ed-baf2-bfd647d417cd | Montessori Yasli • Nido • Casa dei Bambini | bağça | Overture kateqoriyası məktəb və ya bağçadır |

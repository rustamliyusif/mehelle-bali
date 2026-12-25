# 26 — Sumqayıt

Sumqayıt (Corat və Hacı Zeynalabdin daxil) əhatəyə əlavə olunub. Düstur v1.0, çəkilər və hədlər dəyişməyib. Rəqəmlər 2026-12-23 tarixli xam datadandır, yəni v1.0 ilə eyni data üzərində müqayisədir.

![İlk ekran](26-sumqayit/xerite-komputer.png)

## Regionlar

| Region | Hexagon | Yaşayış | Gizlədilən | low, % | Median bal | İstilik datası olmayan, % |
|---|---:|---:|---:|---:|---:|---:|
| Bakı | 132 542 | 40 267 | 1 094 | 34.2 | 25.2 | 0.0 |
| Abşeron | 119 695 | 6 765 | 97 | 41.7 | 24.7 | 0.0 |
| Sumqayıt | 7 135 | 3 230 | 74 | 12.5 | 28.2 | 0.0 |

v1.0-da: 253 197 hexagon, 47 049 yaşayış, median 25.2 (Bakı 40 270 / 25.2, Abşeron 6 779 / 25.0). İstilik doldurulmazdan əvvəl Abşeronun medianı 24.6, Sumqayıtınkı 27.4 idi. Abşeronun medianı 402 hexagon Sumqayıta keçdiyi üçün düşüb, qalan hexagonların medianı əvvəl də 24.6 idi.

## 10 nöqtə

| Nöqtə | Bal | Avtobus | 15 dəq: məktəb / bağça / market | Poliklinika | Park | Məntiqli |
|---|---:|---:|---|---:|---:|---|
| Şəhər mərkəzi, 14-cü məhəllə | 66.7 | 3 dəq | 16 / 14 / 57 | 8 dəq | 2 dəq | bəli |
| Dənizkənarı bulvar | 50.2 | 9 dəq | 4 / 3 / 19 | 3 dəq | 1 dəq | bəli |
| 1-ci mikrorayon | 66.1 | 4 dəq | 10 / 10 / 32 | 5 dəq | 2 dəq | bəli |
| 9-cu mikrorayon | 52.3 | 7 dəq | 17 / 5 / 17 | 4 dəq | 3 dəq | bəli |
| 18-ci mikrorayon | 47.0 | 4 dəq | 10 / 6 / 15 | 12 dəq | 22 dəq | bəli |
| Sumqayıt Dövlət Universiteti | yoxdur | 4 dəq | 9 / 3 / 5 | 4 dəq | 5 dəq | bəli, qeyri-yaşayış |
| Corat | 28.4 | 13 dəq | 3 / 0 / 11 | 20 dəq | 23 dəq | bəli |
| Hacı Zeynalabdin | 41.3 | 32 dəq | 2 / 4 / 21 | 6 dəq | 7 dəq | **xeyr**, məsafə realdır, amma dayanacaq datası natamamdır |
| Kimyaçılar qəsəbəsi, sənaye zonasının yanı | 42.3 | 4 dəq | 2 / 2 / 3 | 18 dəq | 8 dəq | bəli |
| Yeni Sumqayıt qəsəbəsi | 16.3 | 19 dəq | 0 / 0 / 2 | 37 dəq | 16 dəq | bəli |

20 validasiya ünvanının balı dəyişməyib.

## Köhnə hexagonlar

Bu bölmə Sumqayıtın ilk nəşrinin v1.0-dan fərqidir. İstilik doldurulmasının təsiri aşağıda ayrıca yazılıb.

- İtən H3 ID 0, əlavə olunan 6 175, dublikat 0.
- Balı dəyişən 666 hexagon, maksimum fərq 17.3. Yaşayış statusu dəyişən 12, etibarlılığı dəyişən 46.
- Balı 5-dən çox dəyişən **74** hexagon: hamısı artıb, hamısı Sumqayıtdan 629 m-dən yaxındır (55-i indi Sumqayıtda, 19-u Abşerondadır).
- 17.3 fərq `8a2ce5971527fff` hexagonundadır, 18.0 → 35.3. Əvvəl Sumqayıtın yolları və obyektləri əhatədən kənarda qalırdı. İndi avtobus dayanacağı 19 → 4 dəq, market 18 → 3 dəq, aptek 29 → 14 dəq, poliklinika 38 → 22 dəq.
- 3 km-dən uzaqda balı dəyişən 1 hexagon var: `8a2ce594155ffff` (Sarı Qaya), 3 041 m, 31.7 → 31.6. İcazə verilən istisnadır (3–3.2 km, 0.5 bala qədər). `8a2ce594ec97fff` hexagonunda (4 710 m) bal 18.0 qalıb, etibarlılıq "low"dan "medium"a keçib.

## Sərhəd

Mənbə geoBoundaries ADM2-dir, OSM inzibati sərhədi ilə tutuşdurulub. Hər hexagon bir regiona aiddir, dublikat və regionsuz hexagon yoxdur.

| OSM konturu | Hexagon | Region |
|---|---:|---|
| Corat | 108 | Sumqayıt |
| Köhnə Corat | 80 | Sumqayıt |
| Təzə Corat | 25 | Sumqayıt |
| Corat bağları | 123 | Sumqayıt |
| Hacı Zeynalabdin | 225 | Sumqayıt |
| Ceyranbatan, Yeni Ceyranbatan | 284 | Abşeron |
| Saray, Saray Üzümlük | 157 | Abşeron |

Sahil zolağı sahil xəttinə qədər daxildir, dəniz tərəfdə kənarda qalan bina yoxdur. Sərhəddə düzəliş lazım olmadı.

Sumqayıta 405 yaşayış hexagonu keçib, 402-si Abşerondan, 3-ü Bakıdan (Corat bağları). Abşerondan keçən 402:

| Yer | Say |
|---|---:|
| Corat bağları | 121 |
| 16, 17, 18, 20 və 21-ci mikrorayonlar | 117 |
| Köhnə Corat | 55 |
| Stansiya Sumqayıt | 13 |
| Yaşıl Dərə | 10 |
| Yaşma bağları | 3 |
| Səhifəsi olmayan yer: Hacı Zeynalabdin kənarı | 22 |
| Səhifəsi olmayan yer: Corat, Köhnə Corat və Corat bağları kənarı | 26 |
| Səhifəsi olmayan yer: Sarayla sərhəd zolağı | 22 |
| Səhifəsi olmayan yer: Şirvan qəsəbəsi və Stansiya Sumqayıt kənarı | 13 |

Bəzi sərhəd hexagonlarında kart ən yaxın yerin adını göstərir. Ona görə Sumqayıtdakı hexagonda "Saray" və ya "Ceyranbatan" adı görünə bilər, region isə düzgündür.

## Sənaye zonası

OSM-də sənaye zonasının içində olub yaşayış sayılan 48 hexagona peyk şəklində baxılıb. 13-ü gizlədilib, 35-i göstərilir: 15-ində evlər aydın görünür, 20-si qeyri-müəyyəndir.

| Gizlədilən | Səbəb |
|---|---|
| `8a2c0b2c069ffff` | Peykdə yol kənarı anbar və ticarət tikililəri |
| `8a2c0b2c3c27fff` | Peykdə boş sahə |
| `8a2c0b2c3c4ffff` | Peykdə anbar və boş sahə |
| `8a2c0b2da0a7fff` | Peykdə sənaye tikilisi, maşın dayanacağı və boş sahə |
| `8a2c0b2da817fff` | Peykdə sənaye tikilisi və silos |
| `8a2c0b2db4e7fff` | Peykdə anbar və boş sahə |
| `8a2c0b2dbc77fff` | Peykdə iri sənaye tikilisi və yol |
| `8a2c0b2dd86ffff` | Peykdə sənaye zonasında boş sahə |
| `8a2c0b2dd8d7fff` | Peykdə sənaye zonasında yol və dayanacaq |
| `8a2c0b2c149ffff` | Peykdə iri sənaye tikilisi |
| `8a2c0b2d9ce7fff` | Peykdə sənaye zonasında boş sahə |
| `8a2c0b2db30ffff` | Peykdə sənaye tikilisi |
| `8a2c0b2d8247fff` | Peykdə sənaye zonasında boş sahə |

Qeyri-müəyyən, gizlədilməyib:

| H3 | Koordinat |
|---|---|
| `8a2c0b2c00d7fff` | 40.61573, 49.55891 |
| `8a2c0b2c02a7fff` | 40.61883, 49.56486 |
| `8a2c0b2c039ffff` | 40.61836, 49.56341 |
| `8a2c0b2c060ffff` | 40.61317, 49.56550 |
| `8a2c0b2c06e7fff` | 40.61241, 49.56679 |
| `8a2c0b2c076ffff` | 40.61713, 49.56325 |
| `8a2c0b2c0af7fff` | 40.62506, 49.55875 |
| `8a2c0b2c15b7fff` | 40.62192, 49.57081 |
| `8a2c0b2c389ffff` | 40.61201, 49.57643 |
| `8a2c0b2d86d7fff` | 40.57328, 49.63089 |
| `8a2c0b2d94dffff` | 40.58559, 49.64360 |
| `8a2c0b2d972ffff` | 40.59294, 49.64458 |
| `8a2c0b2d9747fff` | 40.59387, 49.64747 |
| `8a2c0b2dacf7fff` | 40.55363, 49.61722 |
| `8a2c0b2db0a7fff` | 40.57106, 49.64584 |
| `8a2c0b2db76ffff` | 40.57263, 49.65436 |
| `8a2c0b2e3377fff` | 40.65380, 49.52786 |
| `8a2ce5964cb7fff` | 40.60414, 49.65022 |
| `8a2ce59669affff` | 40.59299, 49.65567 |
| `8a2ce5966ca7fff` | 40.58290, 49.65710 |

## Hacı Zeynalabdində avtobus

OSM-də qəsəbənin konturu daxilində dayanacaq yoxdur, konturun 81 m kənarında 1 adsız dayanacaq var. Overture-də ən yaxın dayanacaq 12 km uzaqdadır. OSM-də 30 və 55 nömrəli marşrutlar qəsəbədən keçir, amma dayanacaqları yazılmayıb. Dayanacaq uydurulmayıb, kartda və səhifədə "Avtobus datası natamam ola bilər" yazılır.

### 32 dəqiqənin səbəbi

Məsafə realdır, bu yolda qırıq yer yoxdur. 81 m dayanacağın qəsəbənin ən yaxın **kənarına** məsafəsidir, yoxlanan nöqtəyə yox: qəsəbə təxminən 3 km uzunluğundadır.

| Nöqtə (40.62289, 49.55912) → dayanacaq (40.60829, 49.57532) | |
|---|---:|
| Düz xətt | 2 123 m |
| Yolla | 2 545 m (düz xəttin 1.2 misli) |
| Yola birləşmə, nöqtə / dayanacaq | 32 / 26 m |
| Piyada vaxt | 31.8 dəq |

Qəsəbənin 224 yaşayış hexagonunda dayanacağa vaxt 1.7–47.2 dəqiqədir, ortası 23.7. Yol düz xəttin median 1.21, 90%-də 1.46 mislindən azdır.

### Qrafda qırıq yollar

Bütün əhatədə sonu başqa yola 10 m-dən yaxın olan, amma yolla ora 300 m-dən uzaq və ya heç çatmayan **782 dalan** tapılıb. Onların 528-i əsas şəbəkədən ayrı qaldığı üçün hesabdan çıxarılan hissələrdədir (17 286 km-in 160 km-i, 0.9%). Hamısı birləşdirilsə, avtobus vaxtı belə dəyişərdi:

| Region | Yaşayış | ≥ 1 dəq azalan | ≥ 5 dəq azalan | Maks., dəq |
|---|---:|---:|---:|---:|
| Bakı | 40 267 | 131 | 9 | 17.3 |
| Abşeron | 6 765 | 11 | 6 | 18.2 |
| Sumqayıt | 3 230 | 10 | 0 | 3.6 |
| Cəmi | 50 262 | 152 (0.3%) | 15 | 18.2 |

Hacı Zeynalabdində 2 hexagon ≥ 1 dəq dəyişər, orta vaxt 23.71-dən 23.68-ə düşər. Bu, yuxarı həddir: dalanların bir hissəsində real hasar və ya divar ola bilər. Yalnız avtobus vaxtı yoxlanıb, məktəb, market və digər obyektlər yox. Hesablama lokal OSM kəsiyi ilədir, istehsal datasından bir az fərqlənir. **Düzəliş tətbiq edilməyib.**

![Hacı Zeynalabdin kartı](26-sumqayit/kart-haci-zeynalabdin.png)

## İstilik

Landsat-ın hazır temperatur məhsulu Sumqayıtın təxminən yarısında boşdur. Xırdalandakı üsul (docs/05-satellite.md, docs/23-heat-check.md) əvvəl rəsmi datası olan hexagonlarda sınanıb, sonra "təxmini" işarəsi ilə tətbiq olunub. Düsturun kilidi pozulmayıb: kilid düsturu, çəkiləri və hədləri qoruyur, burada yalnız data əhatəsi dəyişir.

### Sınaq

Hər hexagonun təxmini dəyəri onun olduğu 2 km-lik zolaq qurulmada iştirak etmədən hesablanıb. İstilik balı olan 1 600 hexagondan 291-i artıq köhnə doldurma ilə gəlirdi, onlarda dəyər rəsmi sayılmır. Rəsmi temperatur pikseli olan hexagon 1 358-dir (`pipeline/42_sumqayit_lst_check.py`):

| Sumqayıt, yaşayış | Hexagon | Orta fərq, °C | İşarəli | p90 | < 1.5 °C, % | Maks. |
|---|---:|---:|---:|---:|---:|---:|
| Hamısı | 1,358 | 0.47 | -0.01 | 0.85 | 97.1 | 13.3 |
| Boşluğun kənar halqası | 360 | 0.86 | +0.27 | 1.49 | 90.0 | 13.3 |
| Kənar halqasız | 998 | 0.33 | -0.12 | 0.70 | 99.7 | 3.0 |
| Sənaye zonasına ≤ 250 m | 205 | 0.77 | +0.18 | 1.13 | 92.7 | 13.3 |
| Sənaye zonasına ≤ 250 m, kənar halqasız | 114 | 0.39 | -0.14 | 0.92 | 99.1 | 1.7 |
| Sənaye zonasına 250–500 m | 209 | 0.42 | -0.12 | 0.80 | 99.0 | 7.4 |
| Sənaye zonasına 250–500 m, kənar halqasız | 157 | 0.37 | -0.19 | 0.76 | 99.4 | 1.5 |
| Sənaye zonasına 500–1000 m | 437 | 0.38 | -0.06 | 0.70 | 97.9 | 9.5 |
| Sənaye zonasına 500–1000 m, kənar halqasız | 361 | 0.28 | -0.13 | 0.60 | 99.7 | 3.0 |
| Sənaye zonasına > 1000 m | 507 | 0.45 | -0.00 | 0.82 | 97.4 | 9.1 |
| Sənaye zonasına > 1000 m, kənar halqasız | 366 | 0.34 | -0.06 | 0.69 | 100.0 | 1.4 |

Şərt: orta fərq < 0.5 °C və hexagonların ≥ 90%-ində fərq < 1.5 °C. Nəticə 0.47 °C və 97.1%, şərt ödənir, amma orta fərq həddə yaxındır:

- 1 600 hexagondan köhnə doldurma ilə gələn 291-i çıxılanda qalan 1 309-da nəticə eynidir: 0.47 °C və 97.1%. Orta fərqin 95% intervalı 0.43–0.53 °C-dir, yəni 0.5 həddi intervalın içindədir. Daha dar ərazi ilə ilk sınaq (1 201 hexagon) 0.496 °C vermişdi.
- Nəşr olunan modelin öz yoxlaması (qonşu Abşeron hexagonları da daxil, 1 299 hexagon) 0.52 °C verir.
- Böyük fərqlər boşluğun kənar halqasındadır. Orada rəsmi dəyər özü etibarsızdır, ona görə halqa da təxmini dəyərlə əvəz olunur. Halqasız orta fərq 0.33 °C-dir.
- Sənaye zonasına 250 m-dən yaxın yerlər ayrıca götürülsə, 0.77 °C ilə 0.5 həddini keçmir (kənar halqasız 0.39 °C). Boşluqdakı yaşayış hexagonlarının 59%-i sənayeyə 500 m-dən yaxındır, rəsmi datası olanlarda bu pay 34%-dir. Yəni sınaq ən çox lazım olan yerdə nisbətən zəifdir.

### Nəticə

| | Əvvəl | Sonra |
|---|---:|---:|
| İstiliyi olmayan yaşayış hexagonu, Sumqayıt | 1 630 | 0 |
| İstiliyi olmayan yaşayış hexagonu, Abşeron | 189 | 0 |
| "Təxmini" istilik, Sumqayıt | 291 | 2 229 (69%) |
| Median bal, Sumqayıt | 27.4 | 28.2 |
| Median bal, Abşeron | 24.6 | 24.7 |
| Median bal, Bakı | 25.2 | 25.2 |

- Balı dəyişən 2 342 hexagon: Sumqayıt 2 075, Abşeron 249, Bakı 18. Bakı və Abşerondakılar Sumqayıtla sərhəddədir, ən uzağı 2 946 m.
- 5 baldan çox dəyişən 39 hexagon (31-i Sumqayıtda, 8-i Abşeronda), maksimum 7.0.
- Yaşayış statusu və etibarlılıq heç bir hexagonda dəyişməyib, 20 validasiya ünvanının balı da eynidir.
- Rəsmi və təxmini hissənin sərhədində qonşu hexagonların fərqi 0.82 °C-dir, rəsmi datanın içində adi fərq 0.67 °C-dir. Sistematik sıçrayış yoxdur (+0.02 °C).

İstilik ümumiyyətlə çıxarılsa, bal belə dəyişərdi (yalnız ölçmə, tətbiq olunmur):

| Region | Hexagon | Median fərq | Mütləq fərqin medianı | Min / maks. | 5 baldan çox, % |
|---|---:|---:|---:|---:|---:|
| Sumqayıt | 3 230 | −1.1 | 1.6 | −7.0 / +6.2 | 2.0 |
| Bakı | 40 267 | −1.5 | 1.8 | −7.3 / +10.8 | 5.9 |
| Abşeron | 6 765 | −1.2 | 1.7 | −6.9 / +8.5 | 3.3 |

### Təxmini istiliyin göstərilməsi

- Məhəllə səhifəsində istilik hexagonların yarıdan çoxunda təxminidirsə, "Güclü tərəflər" və "Zəif tərəflər"ə, meta təsvirə düşmür. Qayda bütün ərazilərə aiddir, Xırdalan daxil.
- Bal kartının xülasə cümləsi, PNG və OG qeydi təxmini istiliyi güclü və ya zəif saymır. "Uyğun yer"də ərazinin hexagonlarının yarıdan çoxunda istilik təxminidirsə, "güclü tərəfi" kimi yazılmır.
- Müqayisə cədvəlində, PNG və OG şəkillərində, saxlanılanlarda istiliyin yanında "təxmini" yazılır. Bu yenilikdən əvvəl saxlanılan yerlərdə qeyd yoxdur, yer yenidən saxlanılanda görünür.
- Sənaye zonasına 250 m-dən yaxın yerdə izaha "sənaye zonasının yanında bu təxmin daha az dəqiqdir" əlavə olunur (3 070 yaşayış hexagonu: Abşeron 1 063, Bakı 1 042, Sumqayıt 965).

## Yer adlarında qarışıqlıq

40.5897, 49.6686 nöqtəsində başlıq "16-cı Məhəllə", alt sətir "4-cü Məhəllə" idi. Başlıq nöqtəni əhatə edən OSM konturundan götürülürdü, alt sətir isə kontura baxmadan 700 m radiusda ən yaxın məhəllə mərkəzindən. 16-cı Məhəllə OSM-də `landuse=residential` kimi çəkilib, məhəllə mərkəzləri siyahısında yox idi, ona görə 402 m uzaqdakı 4-cü Məhəllə seçilirdi.

| Yaşayış hexagonları, 50 262-dən | Əvvəl | Sonra |
|---|---:|---:|
| Başlıqda bir məhəllə, alt sətirdə başqası | 515 (Sumqayıt 370, Bakı 114, Abşeron 31) | 0 |
| Nöqtəni bir yerin konturu əhatə edir, alt sətirdə başqa yer yazılır | 10 793 (Bakı 8 451, Abşeron 1 451, Sumqayıt 891) | 0 |

İkinci sətir birincini də əhatə edir. Orada iç-içə yerlər də var: məsələn, "Zabrat" konturunda "Zabrat qəsəbəsi" yazılması səhv yox, qeyri-dəqiqlik idi.

İndi ad əvvəlcə nöqtəni əhatə edən ən kiçik OSM konturundan götürülür (290 kontur, `hoods.json`). Kontur yoxdursa, əvvəlki kimi ən yaxın mərkəz seçilir, amma nömrəli məhəllənin öz konturu varsa, adı konturdan kənarda yazılmır. 11 872 hexagonda başlıq və ya məhəllə adı dəyişib. Region, rayon və ballar dəyişməyib, məhəllə səhifələrinin sərhədləri də eynidir.

## Qatar simulyasiyası

Tətbiq edilmir, qərar verilib. Bakı–Sumqayıt elektrik qatarının 15 stansiyası OSM marşrutlarından götürülüb. Ən yaxın stansiya Sumqayıt kartlarında və səhifələrində yalnız məlumat kimi göstərilir.

| Ssenari | Region | Balı artan, % | Median | Maks. artım |
|---|---|---:|---|---:|
| Metro kimi (əmsal 1.0) | Sumqayıt | 6.4 | 28.2 → 28.4 | 8.1 |
| | Bakı | 12.5 | 25.2 → 25.7 | 22.5 |
| | Abşeron | 5.0 | 24.7 → 24.7 | 6.0 |
| Avtobus kimi (əmsal 0.8) | Sumqayıt | 4.8 | 28.2 → 28.3 | 5.4 |
| | Bakı | 11.3 | 25.2 → 25.6 | 18.6 |
| | Abşeron | 3.7 | 24.7 → 24.7 | 3.7 |

## Sürət və ölçü

| Fayl, gzip KB | Əvvəl | Sonra | Hədd |
|---|---:|---:|---:|
| Ballar (scores) | 364.7 | 381.0 | 600 |
| Aqreqat (agg) | 24.6 | 25.7 | 600 |
| Süzgəc (finder) | 313.1 | 325.1 | 500 |

Lighthouse mobil (3 ölçmənin medianı, nəşr run-ı): `/`, `/mehelle`, `/mehelle/bine` və `/mehelle/sumqayit` səhifələrinin hamısında performans 100.

## Yoxlama

- `commit=false` run-ı: 201 pytest, 312 e2e yoxlaması (375, 1024, 1440 px, açıq və tünd tema), a11y pozuntusu yoxdur. Əvvəlki iki run-da 3, lokal yoxlamada daha 1 e2e yoxlaması düşmüşdü: testlər köhnə ilk ekrana, unikal məhəllə adına və istiliyin hər yerdə olmasına bağlı idi. Testlər yeni vəziyyətə uyğunlaşdırılıb, yoxlama çıxarılmayıb.
- Dayanma şərtləri keçib: Sumqayıtda low 12.5%, 10 nöqtədən 1-i məntiqsiz, 3 km-dən uzaqda icazədən kənar dəyişiklik yoxdur, ölçülər həddin altındadır.
- Canlı saytda e2e yoxlamaları keçib, v1.0-dakı 127 məhəllə səhifəsinin hamısı və köhnə linklər açılır.
- İstilik doldurulandan sonra hamısı təkrar olunub: hər iki run-da (`commit=false`, sonra `commit=true`) 201 pytest və 312 e2e keçib, a11y pozuntusu yoxdur, Lighthouse 100-dür. 1 pytest ötürülür: komponenti olmayan hexagonu yoxlayır, indi belə yaşayış hexagonu yoxdur. Canlı saytda Sumqayıt, istilik, süzgəc, axtarış və məhəllə səhifələri üzrə 180 e2e yoxlaması keçib.
- Təxmini istiliyin göstərilməsi və yer adları düzəldiləndən sonra hər iki run-da 206 pytest və 320 e2e keçib, a11y pozuntusu yoxdur, Lighthouse 100-dür, balı dəyişən hexagon 0-dır. Canlı saytda 240 e2e yoxlaması keçib. Bir köhnə e2e testinin nöqtəsi dəyişdirilib: gözlədiyi "Yeni Müşfiqabad qəsəbəsi" adı həmin nöqtə üçün səhv idi.
- Aylıq avtomatik run Sumqayıtı da əhatə edir (`coverage.sumqayit.enabled: true`).

Yaddaş həddi 16 GB, ən çoxu 3.16 GB (14_layers). Peyk addımı (05) cache-dən işləyib.

| Addım | RAM, GB | Vaxt |
|---|---:|---:|
| 01_fetch_osm | 2.83 | 0:56.47 |
| 01_audit | 0.96 | 0:01.69 |
| 01b_overture | 0.80 | 0:02.26 |
| 02_h3_grid | 0.74 | 0:14.41 |
| 21_enrich_fetch | 0.36 | 0:25.15 |
| 22_enrich_official | 0.22 | 0:01.20 |
| 22_enrich_poi | 0.93 | 0:54.83 |
| 25_use_enriched | 0.24 | 0:00.82 |
| 03_access | 1.86 | 3:09.75 |
| 04_scores | 2.08 | 1:25.82 |
| 05_satellite | 0.78 | 0:03.46 |
| nonres | 1.25 | 0:33.44 |
| 06_final | 1.50 | 0:37.16 |
| 11_overture_report | 1.68 | 0:03.09 |
| 07_search_index | 0.72 | 0:46.72 |
| 08_reverse_index | 2.47 | 0:35.47 |
| 09_validation | 1.07 | 0:03.68 |
| 10_places | 0.53 | 0:22.46 |
| 14_layers | 3.16 | 0:43.45 |
| 12_static | 1.07 | 0:14.88 |
| pytest | 1.23 | 0:37.33 |
| 13_res10_report | 0.35 | 0:01.35 |

## Data boşluqları

- Hacı Zeynalabdində avtobus dayanacaqları.
- Sumqayıtın 69%-ində istilik ölçülməyib, təxminidir.
- Piyada qrafında 782 şübhəli dalan (yuxarıda).
- Hava keyfiyyəti ölçülmür. Sənaye zonasına məsafə yalnız məlumatdır.
- Lisenziyası göstərilmədiyi üçün yüklənməyənlər: BakuBus dayanacaq koordinatları, Xəzər, Abşeron və Nəsimi rayonlarının məktəb, bağça və park siyahıları, idman qurğuları (opendata.az), AYNA xəritə servisi (17-data).

## Qərarlar

- Qatar bala qatılmır, yalnız məlumatdır.
- 20 qeyri-müəyyən sənaye hexagonu göstərilir.
- OSM-ə heç nə əlavə edilmir.
- Piyada qrafındakı 782 dalan olduğu kimi qalır. Təsir kiçikdir (hexagonların 0.3%-i).

## Digər screenshot-lar

![Hacı Zeynalabdin PNG kartı](26-sumqayit/png-haci-zeynalabdin.png)

| Şəhər mərkəzi | Bakı ilə müqayisə |
|---|---|
| ![](26-sumqayit/kart-merkez.png) | ![](26-sumqayit/muqayise-baki.png) |

| Mobil | Mobil, tünd tema | Məhəllə səhifəsi |
|---|---|---|
| ![](26-sumqayit/xerite-mobil.png) | ![](26-sumqayit/kart-mobil-tund.png) | ![](26-sumqayit/sehife-haci-zeynalabdin.png) |

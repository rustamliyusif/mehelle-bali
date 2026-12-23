# 17 — Əlavə data: mənbələr, boşluqlar və simulyasiya

> Bu hesabat 2026-12-23 qərarından əvvəlki müqayisədir. Rəsmi siyahı ilə təsdiqlənən obyektlər, süzgəcdən keçmiş Overture qeydləri və yoxuş sonra bala əlavə olunub: docs/18-bal-yenilenmesi.md.

- Hesablama tarixi (UTC): 2026-12-23T14:54:28+00:00
- OSM: Geofabrik azerbaijan-latest, Wed, 23 Dec 2026 00:22:15 GMT; Overture 2026-12-16.0
- Çıxış: `data/enriched/hex_layers.parquet` (yeni qatlar), `hex_simulation.parquet` (simulyasiya), `samples/` (yoxlanmış nümunələr)
- **Bala heç nə əlavə olunmayıb.** `data/processed`, düstur, `config.yaml` və sayt dəyişməyib. Aşağıdakı bal rəqəmləri yalnız simulyasiyadır.

## Qısa nəticə

- 8 mövcud kateqoriyaya **227** yeni obyekt tapıldı. "Low" hexagon 16,870-dən 16,861-ə düşür (cəmi 9 azalma; 48,232 yaşayış hexagonu var).
- **Əsas nəticə:** yoxlanmış açıq mənbələr kənar qəsəbələrin boşluğunu doldurmur. Yeni obyektlərin 93%-i datası onsuz da yaxşı olan ("high") hexagonlardadır, "low" hexagonlara cəmi 0%-i düşür.
- Səhifəsi olmayan 47 yerdən kifayət qədər data qazanan: **0**. Kafe, bank, xəstəxana, universitet və idman zalı da etibarlılığa sayılsa: **13**.
- Median bal: indi 25.0, yeni POI-lərlə 25.1, hər şey birlikdə 23.4.

## 1. Mənbələr və lisenziyalar

| Mənbə | Lisenziya (saxlamaq, yaymaq, kommersiya) | Ayırdetmə | Tarix | Giriş | Vəziyyət |
|---|---|---|---|---|---|
| [OpenStreetMap](https://www.openstreetmap.org/copyright) (Geofabrik) | ODbL: hamısına icazə, atribusiya və share-alike | obyekt | 2026-12-23 | açıq | istifadə olundu |
| [Overture places](https://docs.overturemaps.org/attribution/) | CDLA-Permissive-2.0, Apache-2.0, CC0: icazə var | obyekt | 2026-12-16.0 | açıq | istifadə olundu |
| [Foursquare OS Places](https://huggingface.co/datasets/foursquare/fsq-os-places) | Apache-2.0: icazə var | obyekt | — | **qeydiyyat və token lazımdır** | keçildi; 762 Foursquare qeydi Overture ilə onsuz da gəlir |
| [AllThePlaces](https://www.alltheplaces.xyz/) | CC0: icazə var | obyekt | 2026-12-12 | açıq | yükləndi, 513 qeyd |
| [Ekologiya Nazirliyi, obyektlər və məkanlar](https://opendata.az) | CC-BY: icazə var, atribusiya | obyekt | portalda 2025-08, məzmun xeyli köhnə (aşağıda) | opendata.az | yalnız rəsmi siyahı ilə təsdiqlənən hissəsi |
| [Elm və Təhsil Nazirliyi: məktəb, bağça siyahıları](https://opendata.az) | CC0: icazə var | ünvan mətni | 2025-04 – 2026-12 | opendata.az | istifadə olundu |
| [TƏBİB və İTSDA tibb müəssisələri](https://opendata.az) | CC-BY: icazə var | ünvan mətni | 2025-04 | opendata.az | istifadə olundu |
| [AYNA: avtobus trayektoriyaları, velosiped zolaqları](https://opendata.az) | CC0: icazə var | xətt | 2025-11 (fayl adı), portalda 2026-12 | opendata.az | istifadə olundu |
| [Bakı Metropoliteni: metro çıxışları](https://opendata.az) | CC-BY: icazə var | nöqtə | 2026-12 | opendata.az | yoxlama üçün |
| BakuBus dayanacaq koordinatları (opendata.az) | **göstərilməyib** | nöqtə | — | opendata.az | **yüklənmədi** |
| Xəzər, Abşeron və Nəsimi rayonlarının məktəb, bağça, park siyahıları; idman qurğuları (opendata.az) | **göstərilməyib** | nöqtə | — | opendata.az | **yüklənmədi** |
| AYNA xəritə servisi (map.ayna.gov.az) və ondan çıxarılmış GTFS | **dərc olunmayıb** | nöqtə | — | sənədsiz API | **yüklənmədi** |
| Google Maps/Places | saxlamaq və yaymaq qadağandır | — | — | — | istifadə olunmur |
| [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM) GLO-30 | pulsuz, atribusiya ilə | 30 m | 2011–2015 | açıq | **Bakı üçün mövcud deyil** (Azərbaycan plitələri açıqlanmayıb) |
| Copernicus DEM GLO-90 | pulsuz, atribusiya ilə | 90 m | 2011–2015 | AWS | əsas relyef |
| SRTM 1″ (Mapzen/AWS) | ictimai mülkiyyət | 30 m | 2000 | AWS | yoxlama |
| [Meta/WRI canopy height v2](https://registry.opendata.aws/dataforgood-fb-forestsv2) | CC BY 4.0: icazə var | ~1 m (4.8 m-ə seyrəldilib) | 2019-dan sonrakı şəkillər | AWS | istifadə olundu |
| [ESA WorldCover v200](https://esa-worldcover.org/en) | CC BY 4.0: icazə var | 10 m | 2021 | AWS | müqayisə üçün |
| [GHSL R2023A](https://human-settlement.emergency.copernicus.eu/) (əhali, bina hündürlüyü) | sərbəst, atribusiya ilə | 100 m | 2025 / 2018 | JRC serveri | **yüklənmədi:** server "Temporary unavailability of services" səhifəsi qaytarır |
| [WorldPop R2025A](https://www.worldpop.org/) | CC BY 4.0: icazə var | 100 m | 2025 | açıq | GHSL əhalisinin əvəzi |
| [Global Wind Atlas](https://datacatalog.worldbank.org/search/dataset/0038957) | CC BY 4.0 (Dünya Bankı kataloqu) | **250 m** | 2008–2017 iqlimi | açıq API | res 9-da, kobud qat |

Lisenziyası göstərilməyən dəstlər üçün opendata.az-ın "Açıq məlumat sorğusu" forması ilə aydınlaşdırma istəmək olar. Ən dəyərlisi BakuBus dayanacaqlarıdır.

## 2. Boşluqların doldurulması

Birləşdirmə qaydası `01b_overture.py`-dəki ilə eynidir: 50 m (metro 300 m, park 100 m) və ad oxşarlığı 80. Əlavə olaraq nömrəli məktəb, bağça və poliklinika Bakıda təkrarlanmır: eyni nömrə varsa, dublikat sayılır. Hər obyektdə `source` sahəsi var, bağlanmış obyektlər çıxarılıb.

| Mənbə | məktəb | bağça | market | aptek | klinika/poliklinika | park | dayanacaq | Cəmi yeni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ekologiya Nazirliyi nöqtələri | 5 | 37 | 0 | 0 | 6 | 0 | 0 | 48 |
| Təhsil Nazirliyi siyahıları | 0 | 22 | 0 | 0 | 0 | 0 | 0 | 22 |
| İTSDA klinikaları | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| TƏBİB müəssisələri | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Overture 0.4–0.6 | 8 | 14 | 51 | 13 | 28 | 13 | 5 | 132 |
| Overture ≥0.6, addan tapılan | 0 | 13 | 9 | 1 | 2 | 0 | 0 | 25 |
| **Cəmi** | **13** | **86** | **60** | **14** | **36** | **13** | **5** | **227** |
| Artım (indiki saya görə) | +1.5% | +17.4% | +1.5% | +2.3% | +3.4% | +0.8% | +0.3% | |

**Rəsmi siyahı ilə əhatə** (Bakı, nömrəli müəssisələr):

| | Rəsmi siyahıda | İndi bizdə | Yeni data ilə |
|---|---:|---:|---:|
| Məktəb | 315 | 294 (93%) | 299 (95%) |
| Bağça | 280 | 158 (56%) | 210 (75%) |

Hələ tapılmayan bağça nömrələri: 6, 14, 16, 19, 25, 38, 42, 45, 46, 48, 49, 52, 55, 56, 63, 69, 71, 76, 78, 79, 82, 90, 93, 94, 99, 102, 111, 114, 116, 119, 122, 123, 125, 132, 134, 135, 136, 139, 143, 146, 147, 152, 153, 159, 166, 180, 182, 184, 185, 202, 210, 217, 223, 225, 226, 254, 274, 288, 295, 299, 303, 310, 318, 325, 335, 341, 344, 347, 348, 349.

### Dəqiqlik

Bunlar masaüstü yoxlamadır (ad, kateqoriya, rəsmi siyahı, başqa mənbə ilə müqayisə), yerində yoxlama deyil.

| Mənbə | Yoxlama | Nəticə |
|---|---|---|
| Overture 0.4–0.6, xam | 100 təsadüfi qeyd | **52 düzgün, 38 səhv, 10 qeyri-müəyyən (100 nümunə)** |
| Overture 0.4–0.6, süzgəcdən sonra | 30 ayrı nümunə | 26 düzgün, 1 səhv, 3 qeyri-müəyyən (30 nümunə) |
| Overture ≥0.6, addan tapılan | 24 qeyd | 24 düzgün, 0 səhv, 0 qeyri-müəyyən (24 nümunə) |
| Ekologiya Nazirliyi | nömrənin rəsmi rayonu ilə nöqtənin rayonu | 34 nöqtədən uyğun olan: 23; uyğun olmayanlar əlavə edilməyib |
| Təhsil Nazirliyi, ev dəqiqliyi | koordinatı məlum 16 bağça | median səhv **84 m**, 75%-i 200 m içində |
| Yeni qatların Overture hissəsi | 33 nümunə (6 kateqoriya) | 27 düzgün, 4 səhv, 2 qeyri-müəyyən (33 nümunə) |
| Copernicus GLO-90 | 30 hexagon, SRTM ilə | median fərq 2.9 m, 29/30-u 5 m içində |
| Ağac örtüyü (Meta) | 15 ağaclı + 15 ağacsız hexagon, WorldCover ilə | 18/30 uyğun; WorldCover-in 15 ağaclıdan gördüyü: 9; NDVI ilə korrelyasiya 0.44 |
| Əhali (WorldPop) | 30 yaşayış hexagonu | 30/30-da əhali > 0; bina sayı ilə korrelyasiya 0.52 |
| AYNA trayektoriyaları | 30 OSM dayanacağı | 29/30-u marşrut xəttinə ≤50 m |
| Metro çıxışları | 98 rəsmi çıxış | OSM girişinə ≤50 m olan: 98 |
| Global Wind Atlas, OSM mənfi amillər | — | müstəqil açıq etalon tapılmadı, dəqiqlik **yoxlanmayıb** |

0.4–0.6 arası kateqoriya üzrə (100 nümunə): dayanacaq 2/3; klinika/poliklinika 11/21; bağça 0/5; market 17/19; park 5/10; aptek 2/2; məktəb 15/40. Məktəb kateqoriyasında əsas problem kurslar və inkişaf mərkəzləri, klinikada stomatologiyadır. Marketlər etibarlıdır.

**Ekologiya Nazirliyi datası niyə tam istifadə olunmadı.** Dəst 3,226 uyğun nöqtə verir və koordinatları dəqiqdir (məktəblərin medianı bizimkindən 2 m aralıdır), amma məzmunu köhnədir: apteklərin yalnız 35%-nin, marketlərin 55%-nin 100 m-də indi belə obyekt var, məktəblərdə isə 81%. Aptek və market götürülmədi. Məktəb, bağça və poliklinika yalnız nömrəsi hazırkı rəsmi siyahıda varsa əlavə edildi.

**Ünvanların koordinata çevrilməsi** (549 ünvan, öz axtarış indeksimizlə): ev dəqiqliyi 49, qısa küçə 23, uzun küçə 165, yalnız qəsəbə 71, tapılmadı 241. Yalnız ev dəqiqliyi istifadə olundu: qısa küçədə median səhv 219 m, uzun küçədə 583 m-dir. Səbəb indeksdəki ev nömrələrinin azlığıdır.

**AllThePlaces.** 513 qeyddən 247 qeyd Overture-də yoxdur, amma onların 210 ədədi poçt avtomatıdır; market, aptek, klinika yoxdur (0 yararlı qeyd).

## 3. Yeni qatlar (res 10)

| Qat | OSM | Overture-dən yeni | 15 dəqiqədə ən azı biri olan yaşayış hexagonu |
|---|---:|---:|---:|
| Universitet/kollec | 80 | 78 | 12.2% |
| Xəstəxana | 502 | 58 | 36.6% |
| Kafe/restoran | 3,256 | 1,812 | 72.0% |
| İdman zalı | 222 | 187 | 26.9% |
| Bank/ATM | 916 | 99 | 36.4% |
| Parkinq | 1,881 | 3 | 60.8% |
| Uşaq meydançası | 96 | 0 | 8.0% |

| Qat (düz xətt məsafəsi) | Obyekt | Median məsafə | ≤300 m olan yaşayış hexagonu |
|---|---:|---:|---:|
| Velosiped yolu | 467 | 8,296 m | 3.2% |
| Dəniz sahili | 31 | 4,442 m | 3.0% |
| Sənaye zonası | 1,779 | 498 m | 31.3% |
| Neft mədəni/quyu | 66 | 5,270 m | 0.6% |
| Zibillik | 1 | 18,686 m | 0.1% |
| Yüksək gərginlik xətti (≥110 kV) | 405 | 1,444 m | 13.5% |

Velosiped: AYNA-nın rəsmi zolaqları 57.1 km, bunun 94%-i OSM-də də var; ikisi birləşdirilib. OSM-də cəmi 66 neft obyekti və 1 zibillik var. Bu, Abşeronun real vəziyyətindən qat-qat azdır, ona görə bu iki qatda "yaxınlıqda yoxdur" nəticəsinə inanmaq olmaz.

| Raster qat | Əhatə (yaşayış hexagonu) | p10 | Median | p90 |
|---|---:|---:|---:|---:|
| Hündürlük | 100.0% | -18.3 m | 18.4 m | 84.0 m |
| Yamac | 100.0% | 0.3 ° | 1.1 ° | 4.4 ° |
| Ağac örtüyü, Meta (qonşuluqla) | 100.0% | 0.1 % | 2.9 % | 15.1 % |
| Ağac örtüyü, WorldCover (qonşuluqla) | 100.0% | 0.0 % | 0.5 % | 8.8 % |
| Əhali sıxlığı, WorldPop | 98.5% | 448.0 /km² | 2,672.0 /km² | 8,669.2 /km² |
| Bina hündürlüyü, GHSL | 0.0% | — | — | — |
| 300 m-də AYNA marşrutu | 100.0% | 0.0 | 1.0 | 8.0 |
| Külək, 10 m (kobud, 250 m) | 100.0% | 3.6 m/s | 4.2 m/s | 5.3 m/s |

Küləyin 250 m ayırdetməsi var. Dəyər res 9 hexagonunda oxunub və onun res 10 hissələrində eynidir, ona görə res 10 dəqiqliyi kimi göstərilməməlidir. GLO-90 də 90 m-dir: yamac kiçik döngələri yox, ümumi meyli göstərir.

### Yoxuşa görə piyada vaxtı (Tobler)

Hər küçə parçasının sürəti yamaca görə dəyişir, gediş və qayıdışın ortası götürülür, düz yolda sürət əvvəlki kimi 4.8 km/saatdır. Şəbəkənin 7.3%-i 5%-dən, 1.7%-i 10%-dən dikdir.

| Hədəf | Median fərq | p90 | Maks. | >1 dəq artan hexagon | SRTM ilə median |
|---|---:|---:|---:|---:|---:|
| Metro | +0.2 dəq | +1.5 | +7.1 | 16.3% | +0.2 |
| Dayanacaq | +0.0 dəq | +0.3 | +6.4 | 2.8% | +0.0 |
| Məktəb | +0.0 dəq | +0.3 | +5.7 | 2.8% | +0.0 |
| Market | +0.0 dəq | +0.2 | +5.7 | 1.7% | +0.0 |

## 4. Etibarlılıq: "low" hexagonlar

| | Low | Fərq | Yaşayış hexagonunun payı |
|---|---:|---:|---:|
| İndi | 16,870 | — | 35.0% |
| Yeni POI ilə (qayda dəyişmir) | 16,861 | -9 | 35.0% |
| Üstəlik kafe, bank, xəstəxana, universitet, idman zalı sayılsa | 15,492 | -1,378 | 32.1% |

Üçüncü sətir etibarlılıq qaydasını dəyişir: hədd (3.8 POI/km²) 8 kateqoriya üçün seçilib, daha çox kateqoriya sayılsa, onu asanlaşdırır. Qərar verilsə, hədd yenidən ölçülməlidir.

Ən çox azalan yerlər (yeni POI ilə):

| Yer | Rayon | Hexagon | Low indi | Low sonra | Azalma |
|---|---|---:|---:|---:|---:|
| Maştağa | Sabunçu rayonu | 1571 | 876 | 872 | −4 |
| Ləhiş bağları | Sabunçu rayonu | 729 | 607 | 604 | −3 |
| Türkan | Xəzər rayonu | 1067 | 518 | 517 | −1 |

| Rayon | Yaşayış | Low indi | Yeni POI | Geniş qayda |
|---|---:|---:|---:|---:|
| Sabunçu rayonu | 10,207 | 4,744 | 4,737 | 4,308 |
| Abşeron rayonu | 10,443 | 4,741 | 4,741 | 4,431 |
| Xəzər rayonu | 9,825 | 4,368 | 4,366 | 4,015 |
| Suraxanı rayonu | 3,957 | 1,107 | 1,107 | 987 |
| Qaradağ rayonu | 2,867 | 834 | 834 | 785 |
| Binəqədi rayonu | 3,522 | 443 | 443 | 381 |
| Pirallahı rayonu | 786 | 395 | 395 | 369 |
| Səbail rayonu | 1,442 | 193 | 193 | 174 |
| Xətai rayonu | 1,628 | 33 | 33 | 31 |
| Nərimanov rayonu | 1,076 | 9 | 9 | 8 |
| Nizami rayonu | 998 | 2 | 2 | 2 |
| Yasamal rayonu | 871 | 1 | 1 | 1 |
| Nəsimi rayonu | 610 | 0 | 0 | 0 |

## 5. Səhifəsi olmayan 47 yer

Səhifə şərti: hexagonların ən çoxu 50%-i "low" olsun. Yeni POI ilə **0** yer, geniş qayda ilə **13** yer şərti ödəyir.

| Yer | Hexagon | Low payı indi | Yeni POI | Geniş qayda | Səhifə açılardı? |
|---|---:|---:|---:|---:|---|
| Bilgəh | 880 | 56% | 56% | 49% | yalnız geniş qayda ilə |
| Maştağa | 1571 | 56% | 56% | 51% | xeyr |
| Nardaran | 712 | 69% | 69% | 64% | xeyr |
| Novxanı | 827 | 52% | 52% | 51% | xeyr |
| Albalılıq | 365 | 56% | 56% | 46% | yalnız geniş qayda ilə |
| Aşağı Güzdək | 147 | 54% | 54% | 49% | yalnız geniş qayda ilə |
| Digah | 384 | 53% | 53% | 47% | yalnız geniş qayda ilə |
| Fatmayı | 159 | 57% | 57% | 43% | yalnız geniş qayda ilə |
| Fatmayı bağları | 368 | 59% | 59% | 49% | yalnız geniş qayda ilə |
| Massiv 2 (Qobustan) | 28 | 57% | 57% | 50% | yalnız geniş qayda ilə |
| Massiv 5 (Qobustan) | 28 | 57% | 57% | 0% | yalnız geniş qayda ilə |
| Mehdiabad | 457 | 50% | 50% | 48% | yalnız geniş qayda ilə |
| Pirəkəşkül | 38 | 82% | 82% | 50% | yalnız geniş qayda ilə |
| Sarı Qaya | 227 | 50% | 50% | 37% | yalnız geniş qayda ilə |
| Şüvəlan Şimal Qres | 359 | 68% | 68% | 48% | yalnız geniş qayda ilə |
| Xəyal Adası Villalar (Hövsan) | 28 | 89% | 89% | 46% | yalnız geniş qayda ilə |

## 6. Bal simulyasiyası

Bazis eyni datada dəyişdirilməmiş 04 və 06 skriptləri ilə yenidən hesablanıb: median 25.0 (saytda 24.8).

| Variant | Median | Fərq | Orta | ≥3 bal dəyişən hexagon | Ən böyük dəyişmə |
|---|---:|---:|---:|---:|---:|
| İndi | 25.0 | — | 28.5 | — | — |
| Yeni POI-lər | 25.1 | +0.1 | 28.7 | 0.9% | +6.8 |
| Yoxuşa görə piyada vaxtı | 24.9 | -0.1 | 28.4 | 0.5% | -8.2 |
| Yeni POI + yoxuş | 25.0 | +0.0 | 28.5 | 1.2% | -8.2 |
| Kafe, bank, idman (gündəlik ehtiyaca 20%) | 24.8 | -0.2 | 28.3 | 0.0% | +3.9 |
| Mənfi amillər (səs-küy balına) | 23.9 | -1.1 | 27.4 | 12.9% | -15.2 |
| Ağac örtüyü (yaşıllığa 20%) | 24.7 | -0.3 | 28.4 | 0.1% | +3.5 |
| Üç yeni qat birlikdə | 23.4 | -1.6 | 27.1 | 15.4% | -16.2 |
| Hamısı birlikdə | 23.4 | -1.6 | 27.1 | 17.3% | -16.0 |

Formullar (yalnız simulyasiya üçün seçilib): gündəlik ehtiyac = 80% indiki + 20% kafe/bank/idman yaxınlığı; səs-küy balı = min(indiki, 100·(1−e^(−d/τ))), τ: sənaye 150, neft 300, zibillik 500, elektrik xətti 50 m; yaşıllıq = 80% indiki + 20% ağac örtüyü (20% örtük = 100 bal). Külək, əhali və hündürlük bala qatılmayıb.

### 20 ünvan

| Ünvan | İndi | Yeni POI | Yoxuş | Kafe/bank/idman | Mənfi amillər | Ağac | Hamısı |
|---|---:|---:|---:|---:|---:|---:|---:|
| 28 May | 64.8 | 65.6 | 64.5 | 65.1 | 64.8 | 64.6 | 65.4 |
| Fəvvarələr meydanı | 68.7 | 70.1 | 68.7 | 68.7 | 68.7 | 69.2 | 70.5 |
| Gənclik | 52.0 | 52.7 | 51.9 | 52.5 | 52.0 | 52.2 | 53.5 |
| Nərimanov metro | 79.3 | 80.4 | 79.3 | 79.3 | 79.3 | 79.8 | 80.9 |
| Elmlər Akademiyası | 62.7 | 64.4 | 62.5 | 63.0 | 62.7 | 63.4 | 65.4 |
| İnşaatçılar | 55.6 | 56.0 | 55.5 | 56.0 | 55.6 | 57.3 | 58.1 |
| Memar Əcəmi | 72.9 | 73.0 | 72.8 | 73.3 | 72.8 | 73.8 | 74.2 |
| Nizami metro | 54.5 | 54.7 | 54.3 | 54.4 | 54.5 | 55.1 | 55.1 |
| 8-ci km | 50.6 | 50.7 | 50.0 | 50.2 | 50.6 | 50.8 | 50.0 |
| Əhmədli | 62.2 | 62.9 | 62.1 | 63.1 | 62.2 | 63.0 | 64.4 |
| Həzi Aslanov | 70.0 | 70.1 | 70.0 | 70.2 | 70.0 | 69.9 | 70.0 |
| Neftçilər | 55.0 | 55.0 | 55.0 | 54.8 | 55.0 | 56.5 | 56.4 |
| Qara Qarayev | 63.9 | 64.4 | 63.9 | 63.4 | 63.9 | 65.3 | 65.1 |
| Koroğlu | 35.0 | 35.3 | 35.0 | 36.2 | 35.0 | 33.9 | 35.3 |
| Bakmil | 43.8 | 44.1 | 43.8 | 45.3 | 39.4 | 43.0 | 40.3 |
| Binəqədi qəsəbəsi | 58.1 | 58.1 | 58.1 | 58.2 | 55.6 | 58.2 | 55.9 |
| Sulutəpə | 28.4 | 28.4 | 28.3 | 28.1 | 23.6 | 28.2 | 23.0 |
| Biləcəri | 50.8 | 50.8 | 50.6 | 50.1 | 45.8 | 52.8 | 46.8 |
| Masazır | 31.3 | 31.3 | 30.2 | 30.5 | 31.3 | 31.6 | 29.7 |
| Xırdalan | 68.5 | 70.9 | 68.2 | 68.2 | 67.3 | 68.7 | 69.2 |

20 ünvanın medianı: indi 56.9, yeni POI ilə 57.0, hamısı ilə 57.2.

## 7. Tövsiyə

| Data | Tövsiyə | Səbəb |
|---|---|---|
| Rəsmi siyahı ilə təsdiqlənən məktəb, bağça, poliklinika | **bala əlavə et** | rəsmi mənbədir; bağça əhatəsi 56% → 75% |
| Overture 0.4–0.6, sərt süzgəclə; addan tapılanlar | **bala əlavə et** (süzgəclə) | süzgəcsiz təxminən yarısı düzgündür, süzgəclə 30-dan 26-sı; həddi sadəcə 0.4-ə endirmək olmaz |
| Yoxuşa görə piyada vaxtı | **bala əlavə et** | iki relyef mənbəyi eyni nəticəni verir; medianı az dəyişir (-0.1), yamacdakı evlərdə isə real fərqdir |
| Ağac örtüyü (Meta) | **ayrıca qat** | Bakıda çox azdır (median 2.9%), NDVI ilə qismən eyni şeyi ölçür; bala qatılsa, medianı -0.3 dəyişir |
| Kafe/restoran, bank/ATM, idman zalı | **ayrıca qat** | faydalıdır, amma "gündəlik ehtiyac"ın mənasını dəyişir və mərkəzi daha da üstün edir; "Mənə uyğun yer tap"da şərt kimi daha yaxşıdır |
| Universitet, xəstəxana | **ayrıca qat** | hər ailəyə lazım deyil; tələbə profili üçün süzgəc ola bilər |
| Dəniz sahilinə məsafə | **ayrıca qat** | dəqiq və başa düşüləndir, amma yaxşı və ya pis olması zövq məsələsidir |
| AYNA avtobus marşrutları | **ayrıca qat**, sonra bal üçün namizəd | 300 m-dəki marşrut sayı nəqliyyat balını yaxşılaşdıra bilər; əvvəl intervallar lazımdır |
| Sənaye zonası, elektrik xətti | **ayrıca qat** | OSM-də kifayət qədər xəritələnib; bala qatılsa, medianı -1.1 dəyişir, amma "sənaye" poliqonları anbar və ofisləri də əhatə edir |
| Neft mədəni, zibillik | **istifadə etmə** | OSM-də cəmi 66 və 1 obyekt var; boşluq təmizlik kimi görünərdi |
| Əhali sıxlığı (WorldPop) | **ayrıca qat** | bal üçün yox, etibarlılıq və B2B hesabat üçün faydalıdır; model nəticəsidir |
| Bina hündürlüyü (GHSL) | **hələ yox** | JRC serveri işləmir |
| Külək | **istifadə etmə** (bal), kobud fon məlumatı kimi olar | 250 m ayırdetmə məhəllə daxilində fərq göstərmir |
| Parkinq, uşaq meydançası, velosiped yolu | **istifadə etmə** (hələlik) | OSM əhatəsi natamamdır (meydança 96); olmaması "yoxdur" demək deyil |
| AllThePlaces | **istifadə etmə** | bizim kateqoriyalar üçün yeni obyekt vermir |
| Ekologiya Nazirliyinin aptek və marketləri | **istifadə etmə** | köhnədir: apteklərin yalnız 35%-i indiki obyektə uyğundur |

## 8. Sizdən lazım olanlar

- **Foursquare:** Hugging Face və ya Foursquare Places Portal-da pulsuz qeydiyyat və token. Verilsə, workflow sirri (`FSQ_TOKEN`) kimi əlavə olunar.
- **opendata.az:** BakuBus dayanacaqları və rayon siyahılarının lisenziyasını portaldan soruşmaq.
- **GHSL:** JRC serveri işləyəndə `data-enrich.yml`-i yenidən işə salmaq kifayətdir. Bina hündürlüyü qatı o vaxt dolacaq.
- **Qərar:** yuxarıdakı cədvəldən bala nə əlavə olunsun.

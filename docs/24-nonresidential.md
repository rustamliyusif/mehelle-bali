# 24 — Qeyri-yaşayış hexagonları (araşdırma)

Canlı bal, filtr və data dəyişməyib. Mənbə: OSM (Baku.osm.pbf, 2026-12-19, kənar ərazilər Overpass API) və Overture binaları; bal 2026-12-23. Skript: `pipeline/39_nonresidential.py`.

## İndiki filtr necə işləyir

`04_scores.py`, `residential_mask`. Hexagon iki haldan birində yaşayış sayılır:

1. İçində ən azı bir bina var və özü ilə 6 qonşusunda sıxlıq 45 bina/km²-dən çoxdur. **Binanın növünə baxılmır**: köşk, qaraj və anbar da sayılır.
2. İçində ən azı 0,55 ha `landuse=residential` var.

Yalnız bir halda çıxarılır: sahənin yarısı və daha çoxu `landuse` = industrial, commercial, farmland, cemetery, military, quarry və ya railway olanda və yaşayış növlü bina olmayanda. `amenity`, `public_transport`, `aeroway`, `leisure`, `tourism`, `shop` və `landuse=retail` nəzərə alınmır.

**Bakı Beynəlxalq Avtovağzalı** (hexagon `8a2ce5800b1ffff`): içində 4 bina var (3-ü qeyri-yaşayış növlü, 1-i növsüz), qonşularla birlikdə sıxlıq həddi keçir. Vağzalın sahəsi OSM-də `amenity=parking` + `public_transport=station` kimi çəkilib, `landuse` yoxdur. Ona görə qeyri-yaşayış payı 0 çıxır və bal verilir. Yeni bölgüdə bu hexagon **qeyri-müəyyən** olur: sahənin 53%-i vağzaldır, amma kənarında növü yazılmayan bir bina var. Vağzalın içindəki iki qonşu hexagon (`8a2ce5800b17fff`, `8a2ce5800baffff`) **qeyri-yaşayış** olur.

## Bölgü qaydası

- Obyekt payı: OSM-dəki sənaye, ticarət, nəqliyyat, aeroport, hərbi, təhsil, xəstəxana, park, su, qəbiristanlıq, tarla və s. sahələrin hexagondakı ümumi payı. Bir-birinin üstünə düşən sahələr bir dəfə sayılır.
- Yaşayış sübutu: OSM və Overture-də yaşayış növlü bina; obyektdən kənarda 4+ mərtəbəli bina; obyektdən kənarda növü yazılmayan, 35 m²-dən böyük bina.
- **Qeyri-yaşayış**: obyekt payı ən azı 50% və yaşayış sübutu yoxdur.
- **Yaşayış**: sübut var, o cümlədən obyekt sahənin çoxu olsa da kənarında 3 və daha çox bina olan qarışıq yerlər.
- **Qeyri-müəyyən**: qalan şübhəli hallar.

## Gözlə yoxlama

Hər qrupdan aşağıdakı 30 təsadüfi hexagona peyk şəklində baxıldı. Qeyri-yaşayış: heç birində yaşayış məhəlləsi görünmür. Yaşayış: 30-un hamısında ev var. Qeyri-müəyyən: təxminən üçdə birində ev var, qalanı boş sahə, istixana, anbar və yoldur. Baxış Esri peyk şəkli ilədir və şəxsi qiymətdir.

## Qruplar

| Qrup | Hexagon | Pay | Median bal | Etibarlılığı aşağı |
|---|---:|---:|---:|---:|
| yaşayış | 42,112 | 87.3% | 25.5 | 35% |
| qeyri-müəyyən | 4,025 | 8.3% | 21.3 | 39% |
| qeyri-yaşayış | 2,095 | 4.3% | 24.2 | 26% |

| Qrup | Səbəb | Hexagon |
|---|---|---:|
| yaşayış | landuse=residential və növü yazılmayan binalar | 29,702 |
| yaşayış | növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur | 4,624 |
| yaşayış | bina yoxdur, amma landuse=residential sahənin çoxudur | 3,150 |
| yaşayış | obyektdən kənarda 4+ mərtəbəli bina var | 2,285 |
| qeyri-yaşayış | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 2,095 |
| yaşayış | yaşayış növlü bina var | 1,833 |
| qeyri-müəyyən | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 1,603 |
| qeyri-müəyyən | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 956 |
| qeyri-müəyyən | bina yoxdur, landuse=residential sahənin yarısından azdır | 685 |
| qeyri-müəyyən | yalnız çox kiçik tikililər | 535 |
| yaşayış | qarışıq: obyekt sahənin çoxudur, kənarında 3+ bina var | 518 |
| qeyri-müəyyən | tikinti sahəsi: yeni yaşayış binası ola bilər | 125 |
| qeyri-müəyyən | bütün binalar qeyri-yaşayış növlüdür | 121 |

## Növlər üzrə

Hexagonda ən çox yer tutan obyekt növü.

| Növ | Qeyri-yaşayış | Qeyri-müəyyən | Yaşayış |
|---|---:|---:|---:|
| park, meşə, su | 552 | 722 | 3,693 |
| sənaye | 406 | 955 | 3,101 |
| kənd təsərrüfatı | 295 | 779 | 1,594 |
| ticarət | 262 | 102 | 597 |
| məktəb, bağça, universitet | 158 | 105 | 1,301 |
| idman və əyləncə | 104 | 109 | 302 |
| qəbiristanlıq | 65 | 83 | 490 |
| xəstəxana | 60 | 56 | 321 |
| dövlət, həbsxana, ibadət | 55 | 50 | 279 |
| aeroport | 49 | 15 | 65 |
| hərbi | 32 | 60 | 168 |
| dayanacaq və qaraj | 29 | 83 | 1,001 |
| nəqliyyat (vağzal, stansiya, depo) | 28 | 40 | 95 |
| tikinti və boş sahə | 0 | 199 | 303 |

## GHSL

GHS-BUILT-S (yaşayış və qeyri-yaşayış tikilisi, 10 m) JRC serverindən yüklənmədi: server "müvəqqəti işləmir" səhifəsinə yönləndirir. Skript GeoTIFF-ləri `GHSL_DIR` qovluğundan oxuyur; fayllar olanda sahəsinin 10%-i və daha çoxu yaşayış tikilisi olan hexagon "qeyri-yaşayış" yox, "qeyri-müəyyən" olur.

Əvəzinə WorldPop 2025 (R2025A, 100 m, CC BY 4.0) yoxlandı və təsnifata qatılmadı: aeroport ərazisinə də əhali paylayır, ona görə yaşayışı obyektdən ayırmır.

## Təsir

| Ssenari | Bal alan hexagon | Median bal | Orta bal | Məhəllə səhifəsi |
|---|---:|---:|---:|---:|
| İndiki | 48,232 | 25.1 | 28.55 | 127 |
| Qeyri-yaşayış çıxsa | 46,137 | 25.1 | 28.55 | 127 |
| Qeyri-müəyyən də çıxsa | 42,112 | 25.5 | 28.88 | 124 |


**Qeyri-yaşayış çıxsa** — itən səhifə: 0. Orta balı 1-dən çox dəyişən səhifə: 0.

| Ən çox dəyişən səhifə | Hexagon | Orta bal |
|---|---:|---:|
| Xırdalan | 768 → 693 | 34.6 → 35.6 |
| Zığ | 334 → 273 | 35.9 → 36.7 |
| Mərdəkan | 1191 → 1116 | 30.8 → 30.3 |
| Suraxanı | 141 → 137 | 45.6 → 45.2 |
| Corat bağları | 123 → 120 | 30.0 → 29.6 |
| 6-cı mikrorayon | 112 → 108 | 61.3 → 61.7 |
| Hövsan | 761 → 740 | 30.2 → 29.9 |
| Dərnəgül | 164 → 154 | 59.5 → 59.8 |

**Qeyri-müəyyən də çıxsa** — itən səhifə: 3 (Şıxov Sədərək (12 → 11 hexagon); Yeni Kürdəxanı (21 → 8 hexagon); Yeni Müşfiqabad qəsəbəsi (etibarlılığı aşağı olan pay 51%)). Orta balı 1-dən çox dəyişən səhifə: 3.

| Ən çox dəyişən səhifə | Hexagon | Orta bal |
|---|---:|---:|
| Xırdalan | 768 → 611 | 34.6 → 37.1 |
| Bakıxanov | 556 → 468 | 47.0 → 48.5 |
| Zığ | 334 → 257 | 35.9 → 37.1 |
| Dərnəgül | 164 → 136 | 59.5 → 60.3 |
| Mərdəkan | 1191 → 1044 | 30.8 → 30.0 |
| Əhmədli | 104 → 99 | 40.6 → 41.3 |
| 6-cı mikrorayon | 112 → 104 | 61.3 → 61.9 |
| Kürdəxanı | 368 → 341 | 32.2 → 32.7 |

Hesab canlı saytın öz səhifə bölgüsü ilə aparılıb (`web/server-data`). Səhifə şərti: ən azı 12 hexagon və etibarlılığı aşağı olanların payı 50%-dən çox olmasın.

## Ən böyük 30 qeyri-yaşayış ərazisi

| # | Hexagon | Növ | Obyektlər | Yer | Median bal | Peyk |
|---:|---:|---|---|---|---:|---|
| 1 | 134 | ticarət | Sədərək Ticarət Mərkəzi; Absheron Ticaret Merkezi; Parkinq | Şıxov Sədərək | 18.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.32453&lon=49.77200&z=17&base=sat) |
| 2 | 51 | park, meşə, su, ticarət | Zağulba Hökümət bağları; Hillside Hotel \ Hilsayd; 234 saylı Məktəb | Buzovna | 28.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.53914&lon=50.09238&z=17&base=sat) |
| 3 | 39 | ticarət, dayanacaq və qaraj | Binə Bazarı; Parkinq Binə Bazarı; Avtovağzal \ Binə Bazarı | Bakı Cənub Qapısı YK | 17.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.30260&lon=49.75111&z=17&base=sat) |
| 4 | 29 | kənd təsərrüfatı, qəbiristanlıq | Zeytunluq / Zığ; Qəbirstanlıq | Zeytunluq Yaşayış Sahəsi | 26.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.35035&lon=49.97735&z=17&base=sat) |
| 5 | 24 | məktəb, bağça, universitet, kənd təsərrüfatı | Heydər Əliyev adına Ali Hərbi Məktəb; Cəmşid Naxçıvanski adına Hərbi Lisey | Zeytunluq Yaşayış Sahəsi | 38.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.34467&lon=49.96688&z=17&base=sat) |
| 6 | 23 | idman və əyləncə, park, meşə, su | ADA Universiteti; Bakı Zooparkı; Tofiq Bəhramov adına Respublika Stadionu | 1-ci Alatava | 57.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39617&lon=49.84941&z=17&base=sat) |
| 7 | 22 | park, meşə, su, sənaye | Türkan Aqro MMC; Türkan İstirahət Zonası; Каспий теңізі - Hazar deňzi - دریای خزر - Xəzər dənizi - Каспийское море - دریای مازندران | Türkan | 23.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.35578&lon=50.20113&z=17&base=sat) |
| 8 | 22 | ticarət, dayanacaq və qaraj | Meyvəli Ticarət Bazarı; Meyvəli TIR Park; Meyvəli Gömrük Avto Meydançası | Badamdar | 12.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.34076&lon=49.78247&z=17&base=sat) |
| 9 | 20 | aeroport, park, meşə, su | Heydər Əliyev Beynəlxalq Aeroportu (GYD); Baku Cargo Terminal 1; Baku Cargo Terminal 2 | Binə | 15.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45684&lon=50.05448&z=17&base=sat) |
| 10 | 20 | idman və əyləncə | DTX Sanatoriyası; Kardioloji Sanatoriya; Jumeirah Cumeyra | Zəfəran YK | 31.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.57512&lon=50.06546&z=17&base=sat) |
| 11 | 19 | nəqliyyat (vağzal, stansiya, depo), park, meşə, su | Biləcəri Dəmiryol Stansiyası; Yük həyəti | Biləcəri | 32.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43460&lon=49.80480&z=17&base=sat) |
| 12 | 17 | park, meşə, su | adsız | Digah | 25.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49954&lon=49.87594&z=17&base=sat) |
| 13 | 14 | məktəb, bağça, universitet, kənd təsərrüfatı | Bakı Mühəndislik Universiteti | Quşçuluq | 21.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47457&lon=49.72852&z=17&base=sat) |
| 14 | 14 | park, meşə, su, xəstəxana | Yesenin Bağı \ Dendrari Mərdəkan; Polis Akademiyası; Heydər Əliyev Parkı | Mərdəkan | 63.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48815&lon=50.16439&z=17&base=sat) |
| 15 | 14 | aeroport | Heydər Əliyev Beynəlxalq Aeroportu (GYD); Apron D; SilkWay Technics | Binə | 24.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45899&lon=50.06866&z=17&base=sat) |
| 16 | 13 | park, meşə, su | Şəhidlər Xiyabanı; Alley of Martyrs; Dağüstü Park / Highland Park | İçəri Şəhər | 43.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.35726&lon=49.83030&z=17&base=sat) |
| 17 | 13 | park, meşə, su | Dağüstu Park | Bakıxanov | 52.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41567&lon=49.95451&z=17&base=sat) |
| 18 | 13 | məktəb, bağça, universitet, kənd təsərrüfatı | Daxili Qoşunların Ali Hərbi Məktəbi \ Qala; Mərdəkan Broyler | Qala 2 | 19.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47618&lon=50.11548&z=17&base=sat) |
| 19 | 13 | park, meşə, su | adsız | Buzovna | 21.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.51925&lon=50.13683&z=17&base=sat) |
| 20 | 12 | xəstəxana | 1 saylı Psixiatriya Xəstəxana | Maştağa | 26.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54362&lon=50.00688&z=17&base=sat) |
| 21 | 12 | sənaye | NB Group ASC Boya Zavodu \ Albalıq | Albalılıq | 14.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.53113&lon=50.05236&z=17&base=sat) |
| 22 | 12 | idman və əyləncə, park, meşə, su | Atçılıq Mərkəzi Binə | Binə | 24.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46697&lon=50.08642&z=17&base=sat) |
| 23 | 11 | dövlət, həbsxana, ibadət, hərbi | Ələt Türməsi; Səhiyyə İşçilərinin Düşərgəsi; Hərbi hissə | Ələt | 16.3 | [peyk](https://mehelle-bali.vercel.app/?lat=39.94055&lon=49.40568&z=17&base=sat) |
| 24 | 11 | ticarət, dayanacaq və qaraj | Maşın Bazar \ Badamdar | Park Yasamal YK | 13.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36101&lon=49.80178&z=17&base=sat) |
| 25 | 11 | sənaye | adsız | Qobu | 27.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39985&lon=49.70748&z=17&base=sat) |
| 26 | 11 | ticarət | Toyuq Ferması \ Qobu | Atyalı | 11.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42395&lon=49.69134&z=17&base=sat) |
| 27 | 10 | park, meşə, su | President's Residence; Qələbə Parkı | Dərnəgül | 57.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40735&lon=49.85508&z=17&base=sat) |
| 28 | 10 | məktəb, bağça, universitet, park, meşə, su | Bakı Dövlət Universiteti; Akademiya bağı | Yasamal | 58.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.37235&lon=49.81160&z=17&base=sat) |
| 29 | 10 | ticarət | Riyad Mebel Ticarət Mərkəzi; Parkinq | 28-ci Məhəllə | 30.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46727&lon=49.73862&z=17&base=sat) |
| 30 | 10 | ticarət, dayanacaq və qaraj | Karvansaray Ticarət Mərkəzi; Bakı Cənub Avtostansiyası | Green City Socar | 16.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.30630&lon=49.76265&z=17&base=sat) |

## Təsadüfi 30: qeyri-yaşayış

| # | Hexagon | Yer | Növ | Səbəb | Bal | Peyk |
|---:|---|---|---|---|---:|---|
| 1 | 8a2ce5942767fff | Novxanı | kənd təsərrüfatı | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 12.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54265&lon=49.76536&z=17&base=sat) |
| 2 | 8a2ce5870b8ffff | Digah | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 28.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49878&lon=49.87723&z=17&base=sat) |
| 3 | 8a2ce5b1254ffff | Buzovna | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 35.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.53240&lon=50.09700&z=17&base=sat) |
| 4 | 8a2ce5941477fff | Sarı Qaya | dayanacaq və qaraj | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 33.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.57468&lon=49.77383&z=17&base=sat) |
| 5 | 8a2ce5b82b67fff | Qala | sənaye | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 17.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45229&lon=50.15098&z=17&base=sat) |
| 6 | 8a2ce5b14b77fff | Zəfəran YK | idman və əyləncə | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 45.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.57864&lon=50.06178&z=17&base=sat) |
| 7 | 8a2ce585215ffff | Sabunçu | sənaye | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 31.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43449&lon=49.94741&z=17&base=sat) |
| 8 | 8a2ce5825a87fff | Quşçuluq | kənd təsərrüfatı | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 16.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47428&lon=49.73125&z=17&base=sat) |
| 9 | 8a2ce580e4dffff | Dərnəgül | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 60.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40642&lon=49.85218&z=17&base=sat) |
| 10 | 8a2ce580e697fff | Dərnəgül | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 45.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40705&lon=49.85780&z=17&base=sat) |
| 11 | 8a2ce585369ffff | Bülbülə | sənaye | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 21.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43775&lon=49.97973&z=17&base=sat) |
| 12 | 8a2ce5bb434ffff | Binə | aeroport | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 16.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45408&lon=50.05687&z=17&base=sat) |
| 13 | 8a2ce5804b9ffff | Sulutəpə | sənaye | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 25.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42225&lon=49.76993&z=17&base=sat) |
| 14 | 8a2ce4a4066ffff | Ələt | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 16.6 | [peyk](https://mehelle-bali.vercel.app/?lat=39.93433&lon=49.41172&z=17&base=sat) |
| 15 | 8a2ce5818227fff | Montin Qəsəbəsi | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 63.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.37587&lon=49.87016&z=17&base=sat) |
| 16 | 8a2ce5801307fff | Rəsulzadə qəsəbəsi | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 63.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42854&lon=49.82612&z=17&base=sat) |
| 17 | 8a2ce581e8b7fff | İçəri Şəhər | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 52.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.35848&lon=49.83046&z=17&base=sat) |
| 18 | 8a2ce598b2e7fff | Şıxov Sədərək | ticarət | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 17.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.32204&lon=49.76062&z=17&base=sat) |
| 19 | 8a2ce5952657fff | Masazır | qəbiristanlıq | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 27.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47959&lon=49.76242&z=17&base=sat) |
| 20 | 8a2ce582456ffff | Nübar | sənaye | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 9.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44970&lon=49.70583&z=17&base=sat) |
| 21 | 8a2ce5bb501ffff | Binə | aeroport | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 19.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46144&lon=50.06900&z=17&base=sat) |
| 22 | 8a2ce58e495ffff | 205-ci Qəsəbə | dövlət, həbsxana, ibadət | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 30.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40974&lon=49.89554&z=17&base=sat) |
| 23 | 8a2ce581db47fff | Dərnəgül | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 57.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40612&lon=49.85491&z=17&base=sat) |
| 24 | 8a2ce5bb52cffff | Binə | idman və əyləncə | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 38.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46483&lon=50.08335&z=17&base=sat) |
| 25 | 8a2ce5816607fff | Şıxov Sədərək | ticarət | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 25.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.32882&lon=49.77810&z=17&base=sat) |
| 26 | 8a2ce58caaaffff | Hövsan | məktəb, bağça, universitet | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 56.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36375&lon=50.07475&z=17&base=sat) |
| 27 | 8a2ce5168427fff | Türkan | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 25.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.35685&lon=50.19712&z=17&base=sat) |
| 28 | 8a2ce5820337fff | Xırdalan | sənaye | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 40.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45029&lon=49.74049&z=17&base=sat) |
| 29 | 8a2ce580aa8ffff | 205-ci Qəsəbə | park, meşə, su | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 37.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41521&lon=49.87968&z=17&base=sat) |
| 30 | 8a2ce585ec97fff | Ramana | qəbiristanlıq | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 42.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45444&lon=49.98065&z=17&base=sat) |

## Təsadüfi 30: qeyri-müəyyən

| # | Hexagon | Yer | Növ | Səbəb | Bal | Peyk |
|---:|---|---|---|---|---:|---|
| 1 | 8a2ce5ba216ffff | Binə Atçılıq | kənd təsərrüfatı | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 10.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48168&lon=50.08849&z=17&base=sat) |
| 2 | 8a2ce59592dffff | Goradil | kənd təsərrüfatı | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 23.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54570&lon=49.85173&z=17&base=sat) |
| 3 | 8a2ce584052ffff | Yeni Kürdəxanı | sənaye | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 18.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50827&lon=49.94370&z=17&base=sat) |
| 4 | 8a2ce5b83c87fff | Qala | kənd təsərrüfatı | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 20.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44831&lon=50.16430&z=17&base=sat) |
| 5 | 8a2ce58e0337fff | Əhmədli | park, meşə, su | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 41.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39834&lon=49.93690&z=17&base=sat) |
| 6 | 8a2ce5b9b36ffff | Zirə Südçülük | kənd təsərrüfatı | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 4.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42484&lon=50.24566&z=17&base=sat) |
| 7 | 8a2ce58424dffff | Zabrat qəsəbəsi | sənaye | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 32.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48166&lon=49.95945&z=17&base=sat) |
| 8 | 8a2ce585c49ffff | Ramana Südçülük | sənaye | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 19.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47206&lon=49.98447&z=17&base=sat) |
| 9 | 8a2ce58edba7fff | Yeni Ramana | kənd təsərrüfatı | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 25.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44681&lon=49.99346&z=17&base=sat) |
| 10 | 8a2c0b6c9147fff | Qaradağ Stansiyası | sənaye | yalnız çox kiçik tikililər | 2.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.23937&lon=49.59110&z=17&base=sat) |
| 11 | 8a2ce587538ffff | 2-ci Sovxoz | sənaye | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 19.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.51593&lon=49.87957&z=17&base=sat) |
| 12 | 8a2ce59522effff | Masazır | idman və əyləncə | bütün binalar qeyri-yaşayış növlüdür | 39.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48741&lon=49.76485&z=17&base=sat) |
| 13 | 8a2ce5853a0ffff | Ramana | sənaye | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 22.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45611&lon=49.97118&z=17&base=sat) |
| 14 | 8a2ce5ba4ccffff | Albalılıq | — | yalnız çox kiçik tikililər | 17.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50339&lon=50.04988&z=17&base=sat) |
| 15 | 8a2ce598b45ffff | Bakı Cənub Qapısı YK | sənaye | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 18.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.31192&lon=49.75098&z=17&base=sat) |
| 16 | 8a2ce5b84b77fff | Şağan San Siti \ Shagan Sun City | kənd təsərrüfatı | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 14.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48108&lon=50.11617&z=17&base=sat) |
| 17 | 8a2ce5850377fff | Sabunçu | sənaye | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 27.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46051&lon=49.94822&z=17&base=sat) |
| 18 | 8a2ce586c657fff | Ləhiş bağları | tikinti və boş sahə | tikinti sahəsi: yeni yaşayış binası ola bilər | 14.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.57765&lon=49.94076&z=17&base=sat) |
| 19 | 8a2ce58414e7fff | Savalan qəsəbəsi | kənd təsərrüfatı | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 18.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.52073&lon=49.97178&z=17&base=sat) |
| 20 | 8a2ce5919647fff | Nübar | — | bina yoxdur, landuse=residential sahənin yarısından azdır | 15.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43560&lon=49.69842&z=17&base=sat) |
| 21 | 8a2ce5955717fff | Saray Bağları | idman və əyləncə | bina yoxdur, landuse=residential sahənin yarısından azdır | 9.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.52343&lon=49.74199&z=17&base=sat) |
| 22 | 8a2ce5811af7fff | Mirvari Park kompleksi | məktəb, bağça, universitet | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 62.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.37129&lon=49.81561&z=17&base=sat) |
| 23 | 8a2ce5aac307fff | 28-ci Məhəllə | sənaye | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 14.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48146&lon=50.32885&z=17&base=sat) |
| 24 | 8a2ce599479ffff | Qaradağ Stansiyası | sənaye | yalnız çox kiçik tikililər | 10.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.24300&lon=49.62049&z=17&base=sat) |
| 25 | 8a2ce5954597fff | Yeni Saray | sənaye | yalnız çox kiçik tikililər | 10.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50189&lon=49.71141&z=17&base=sat) |
| 26 | 8a2ce5ba4d17fff | Albalılıq | kənd təsərrüfatı | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 17.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50384&lon=50.04022&z=17&base=sat) |
| 27 | 8a2ce585205ffff | Bakıxanov | sənaye | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 42.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43342&lon=49.95142&z=17&base=sat) |
| 28 | 8a2ce584a6effff | Albalılıq | sənaye | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 13.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50951&lon=50.03963&z=17&base=sat) |
| 29 | 8a2ce5825117fff | Quşçuluq | sənaye | yalnız çox kiçik tikililər | 24.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46874&lon=49.72498&z=17&base=sat) |
| 30 | 8a2ce5842817fff | Zabrat | xəstəxana | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 27.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49618&lon=49.94620&z=17&base=sat) |

## Təsadüfi 30: yaşayış

| # | Hexagon | Yer | Növ | Səbəb | Bal | Peyk |
|---:|---|---|---|---|---:|---|
| 1 | 8a2ce58242c7fff | AAAF Park | — | landuse=residential və növü yazılmayan binalar | 40.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45604&lon=49.72189&z=17&base=sat) |
| 2 | 8a2ce5813ce7fff | Badamdar | idman və əyləncə | yaşayış növlü bina var | 52.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.33824&lon=49.81114&z=17&base=sat) |
| 3 | 8a2ce5848967fff | Maştağa | xəstəxana | qarışıq: obyekt sahənin çoxudur, kənarında 3+ bina var | 23.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54653&lon=50.00868&z=17&base=sat) |
| 4 | 8a2ce5943bb7fff | Sarı Qaya | — | landuse=residential və növü yazılmayan binalar | 20.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.56505&lon=49.77669&z=17&base=sat) |
| 5 | 8a2ce5b81b8ffff | Şüvəlan | dayanacaq və qaraj | landuse=residential və növü yazılmayan binalar | 50.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48417&lon=50.16660&z=17&base=sat) |
| 6 | 8a2ce5864057fff | Fatmayı bağları | — | landuse=residential və növü yazılmayan binalar | 23.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.56028&lon=49.86065&z=17&base=sat) |
| 7 | 8a2ce5bb260ffff | Binə Sovxoz | — | landuse=residential və növü yazılmayan binalar | 17.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41230&lon=50.09125&z=17&base=sat) |
| 8 | 8a2ce586e257fff | Ləhiş bağları | — | landuse=residential və növü yazılmayan binalar | 15.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.56372&lon=49.94857&z=17&base=sat) |
| 9 | 8a2ce58640f7fff | Fatmayı bağları | — | landuse=residential və növü yazılmayan binalar | 19.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.55783&lon=49.86032&z=17&base=sat) |
| 10 | 8a2ce5b83a1ffff | Qala Bağları | — | landuse=residential və növü yazılmayan binalar | 20.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46256&lon=50.17604&z=17&base=sat) |
| 11 | 8a2ce595e877fff | Novxanı | — | landuse=residential və növü yazılmayan binalar | 31.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.52115&lon=49.78602&z=17&base=sat) |
| 12 | 8a2ce581991ffff | Montin Qəsəbəsi | — | landuse=residential və növü yazılmayan binalar | 55.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39255&lon=49.87105&z=17&base=sat) |
| 13 | 8a2ce5858447fff | Şuşa Qəsəbəsi \ Ramana | — | landuse=residential və növü yazılmayan binalar | 37.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47072&lon=50.01341&z=17&base=sat) |
| 14 | 8a2ce59b115ffff | Qızıldaş | — | landuse=residential və növü yazılmayan binalar | 18.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.29853&lon=49.60023&z=17&base=sat) |
| 15 | 8a2ce58059affff | Villa Butik Paradis | park, meşə, su | növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur | 27.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43605&lon=49.78009&z=17&base=sat) |
| 16 | 8a2ce582174ffff | Masazır | — | landuse=residential və növü yazılmayan binalar | 30.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45987&lon=49.76669&z=17&base=sat) |
| 17 | 8a2ce5ab2757fff | Zirə | — | landuse=residential və növü yazılmayan binalar | 25.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36121&lon=50.28513&z=17&base=sat) |
| 18 | 8a2ce58c4c17fff | Bakı | dayanacaq və qaraj | obyektdən kənarda 4+ mərtəbəli bina var | 56.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36012&lon=49.95655&z=17&base=sat) |
| 19 | 8a2ce594352ffff | Sarı Qaya | — | landuse=residential və növü yazılmayan binalar | 27.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.55279&lon=49.77504&z=17&base=sat) |
| 20 | 8a2ce5801657fff | 6-cı mikrorayon | hərbi | yaşayış növlü bina var | 51.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41983&lon=49.83186&z=17&base=sat) |
| 21 | 8a2ce5832aaffff | Şubanı | — | bina yoxdur, amma landuse=residential sahənin çoxudur | 13.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.37059&lon=49.73674&z=17&base=sat) |
| 22 | 8a2ce58204cffff | Hökməli | — | landuse=residential və növü yazılmayan binalar | 25.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43729&lon=49.74014&z=17&base=sat) |
| 23 | 8a2ce5825447fff | Quşçuluq | — | landuse=residential və növü yazılmayan binalar | 33.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46250&lon=49.73106&z=17&base=sat) |
| 24 | 8a2ce5ba2daffff | Binə Atçılıq | — | bina yoxdur, amma landuse=residential sahənin çoxudur | 20.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47309&lon=50.07618&z=17&base=sat) |
| 25 | 8a2ce5b8170ffff | Şüvəlan | — | landuse=residential və növü yazılmayan binalar | 26.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47344&lon=50.17342&z=17&base=sat) |
| 26 | 8a2ce58e48e7fff | Keşlə | sənaye | növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur | 20.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40699&lon=49.89793&z=17&base=sat) |
| 27 | 8a2ce5971567fff | Saray Üzümlük | — | növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur | 21.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.55417&lon=49.69900&z=17&base=sat) |
| 28 | 8a2ce5b32cf7fff | Bilgəh | — | landuse=residential və növü yazılmayan binalar | 22.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.57000&lon=50.02722&z=17&base=sat) |
| 29 | 8a2ce5849707fff | Zəfəran Qəsəbəsi | — | landuse=residential və növü yazılmayan binalar | 14.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54797&lon=50.04638&z=17&base=sat) |
| 30 | 8a2ce5b96b6ffff | Binə Sovxoz | — | növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur | 16.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40021&lon=50.11589&z=17&base=sat) |

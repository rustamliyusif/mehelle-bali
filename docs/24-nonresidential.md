# 24 — Qeyri-yaşayış hexagonları

Gizlətmə yalnız sınaqda aktivdir (`commit=false`, Actions 51439997221), canlı saytda sönülüdür. Mənbə: OSM (azerbaijan-latest.osm.pbf, 2026-12-23) və Overture binaları; bal 2026-12-23. Skriptlər: `pipeline/nonres.py`, `pipeline/39_nonresidential.py`.

## Qayda

- **Qeyri-yaşayış**: OSM-dəki sənaye, ticarət, nəqliyyat, hərbi, təhsil, xəstəxana, park, su, qəbiristanlıq, tarla və s. sahələr hexagonun ən azı yarısını tutur və yaşayış sübutu yoxdur. Yalnız bu qrup gizlədilir.
- **Yaşayış**: yaşayış növlü bina, obyektdən kənarda 4+ mərtəbəli bina və ya kənarda növü yazılmayan binalar var.
- **Qeyri-müəyyən**: şübhəli hallar. Bal alır, gizlədilmir.

Qeyri-yaşayış şərtini ödəyən hexagon bu hallarda qeyri-müəyyən olur:

1. Obyektin adında bağ, bağları, qəsəbə, kənd, massiv və ya yaşayış var (bütün növlər).
2. Ən yaxın yerin adında bu sözlər var və obyekt park, istirahət yeri və ya tarladır. Zavod, bazar, hərbi hissə kimi növlərə tətbiq olunmur: orada yerin adı qonşu qəsəbədən gəlir.
3. Tarlada 25–600 m², parkda və istirahət yerində 25 m²-dən böyük, növü yazılmayan bina var.
4. Hexagonun qalan hissəsində `landuse=residential` var: park, istirahət yeri və tarlada ən azı 5%, başqa növlərdə 20%.
5. Əl ilə düzəliş faylında belə yazılıb.

## Zağulba bağları niyə qeyri-yaşayış idi

OSM-də `way/271432344` "Zağulba Hökümət bağları" `leisure=park` kimi çəkilib. Köhnə qayda parkı qeyri-yaşayış sayırdı, içindəki binaların isə növü yazılmayıb. Peykdə orada villalar görünür. Yeni qaydada ada görə qeyri-müəyyəndir və balı qalır.

## Peyk yoxlaması

Baxış Esri şəkli ilədir və şəxsi qiymətdir. Yoxlama hazırkı yekun qaydadan əvvəl başlayıb, tapılan səhvlər qaydanı dəyişib.

| Nə yoxlanıb | Baxılan | Ev və ya villa görünən | Nə edilib |
|---|---:|---:|---|
| Park və tarla, təsadüfi | 40 | 4 | 3 və 4-cü qaydalar əlavə edildi |
| Qalan növlər, təsadüfi | 30 | 2 (Bilgəhdə villalar, Zəfəranda yaşayış ola biləcək bloklar) | istirahət yerləri riskli növlərə qatıldı |
| Park və tarlada binası olan bütün hexagonlar | 127 | təxminən 25 | böyük villalar üçün parkda bina ölçüsünün yuxarı həddi götürüldü |
| Yeni qaydadan sonra qalan bütün park, tarla və istirahət yeri hexagonları | 246 | 29 | əl ilə qeyri-müəyyənə keçirildi |
| Yeni qaydadan sonra qalan növlər, təsadüfi | 64 | 1 (məktəbin yanında ev) | əl ilə qeyri-müəyyənə keçirildi |

Park, tarla və istirahət yerlərində qalan hexagonların hamısına baxılıb. Başqa növlərə (sənaye, ticarət, məktəb və s.) isə yalnız təsadüfi nümunə ilə baxılıb, orada tək-tək səhv qala bilər.

## Qruplar

Bal sütunları gizlətmədən əvvəlki baldır.

| Qrup | Hexagon | Pay | Median bal | Etibarlılığı aşağı |
|---|---:|---:|---:|---:|
| yaşayış | 42,111 | 87.3% | 25.5 | 35% |
| qeyri-müəyyən | 4,938 | 10.2% | 22.5 | 37% |
| qeyri-yaşayış | 1,183 | 2.5% | 21.6 | 23% |

| Qrup | Səbəb | Hexagon |
|---|---|---:|
| yaşayış | landuse=residential və növü yazılmayan binalar | 29,702 |
| yaşayış | növü yazılmayan binalar, qeyri-yaşayış əlaməti yoxdur | 4,623 |
| yaşayış | bina yoxdur, amma landuse=residential sahənin çoxudur | 3,150 |
| yaşayış | obyektdən kənarda 4+ mərtəbəli bina var | 2,285 |
| yaşayış | yaşayış növlü bina var | 1,833 |
| qeyri-müəyyən | sahənin çoxu obyektdir, amma növü yazılmayan bina var | 1,602 |
| qeyri-yaşayış | sahənin çoxu obyektdir, yaşayış binası sübutu yoxdur | 1,182 |
| qeyri-müəyyən | sahənin 25–50%-i obyektdir, kənarında bina yoxdur | 957 |
| qeyri-müəyyən | bina yoxdur, landuse=residential sahənin yarısından azdır | 685 |
| qeyri-müəyyən | yalnız çox kiçik tikililər | 535 |
| yaşayış | qarışıq: obyekt sahənin çoxudur, kənarında 3+ bina var | 518 |
| qeyri-müəyyən | park, istirahət yeri və ya tarlada ev və ya villa ola biləcək bina var | 348 |
| qeyri-müəyyən | hexagonun qalan hissəsi landuse=residential sahəsidir | 279 |
| qeyri-müəyyən | obyektin adı yaşayış yeri adına oxşayır (bağ, qəsəbə, kənd, massiv, yaşayış) | 141 |
| qeyri-müəyyən | tikinti sahəsi: yeni yaşayış binası ola bilər | 125 |
| qeyri-müəyyən | bütün binalar qeyri-yaşayış növlüdür | 121 |
| qeyri-müəyyən | yerin adı yaşayış yeri adıdır, obyekt isə park, istirahət yeri və ya tarladır | 115 |
| qeyri-müəyyən | əl ilə düzəliş | 30 |
| qeyri-yaşayış | əl ilə düzəliş | 1 |

## Növlər üzrə

Hexagonda ən çox yer tutan obyekt növü.

| Növ | Qeyri-yaşayış | Qeyri-müəyyən | Yaşayış |
|---|---:|---:|---:|
| sənaye | 335 | 1,026 | 3,102 |
| ticarət | 254 | 110 | 597 |
| kənd təsərrüfatı | 126 | 948 | 1,594 |
| məktəb, bağça, universitet | 120 | 143 | 1,301 |
| park, meşə, su | 88 | 1,186 | 3,694 |
| dövlət, həbsxana, ibadət | 49 | 56 | 279 |
| qəbiristanlıq | 47 | 101 | 490 |
| aeroport | 46 | 18 | 65 |
| xəstəxana | 42 | 74 | 321 |
| nəqliyyat (vağzal, stansiya, depo) | 27 | 41 | 95 |
| dayanacaq və qaraj | 24 | 89 | 1,000 |
| hərbi | 22 | 70 | 168 |
| idman və əyləncə | 3 | 210 | 300 |
| tikinti və boş sahə | 0 | 199 | 303 |

## Əl ilə düzəlişlər

Fayl: `pipeline/nonres_manual.csv`. Avtomatik qrupdan üstündür.

| Hexagon | Yer | Avtomatik | Əl ilə | Səbəb | Tarix | Peyk |
|---|---|---|---|---|---|---|
| 8a2ce5800b1ffff | Motodrom YS | qeyri-müəyyən | qeyri-yaşayış | Bakı Beynəlxalq Avtovağzalı | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41805&lon=49.79703&z=17&base=sat) |
| 8a2ce5b3339ffff | Villalar YK | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.59013&lon=50.06478&z=17&base=sat) |
| 8a2ce5846d07fff | Məhəmmədli | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49733&lon=49.91307&z=17&base=sat) |
| 8a2ce584a6c7fff | Albalılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50828&lon=50.03945&z=17&base=sat) |
| 8a2ce5ab1a9ffff | Dübəndi | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.40670&lon=50.29583&z=17&base=sat) |
| 8a2ce5b88d77fff | Şüvəlan Şimal Qres | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48432&lon=50.20414&z=17&base=sat) |
| 8a2ce5b8ec37fff | Gülçülük Şüvəlan | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46608&lon=50.18349&z=17&base=sat) |
| 8a2ce5b9bad7fff | Zirə Südçülük | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42346&lon=50.24130&z=17&base=sat) |
| 8a2ce5ba2c0ffff | Binə Atçılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47447&lon=50.08054&z=17&base=sat) |
| 8a2ce5ba4617fff | Binə Atçılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50065&lon=50.06338&z=17&base=sat) |
| 8a2ce5ba49b7fff | Albalılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50997&lon=50.04108&z=17&base=sat) |
| 8a2ce5ba504ffff | Albalılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.52488&lon=50.08066&z=17&base=sat) |
| 8a2ce5ba5327fff | Albalılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.52733&lon=50.08100&z=17&base=sat) |
| 8a2ce5bae01ffff | Şağan | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50653&lon=50.13364&z=17&base=sat) |
| 8a2ce5bae0d7fff | Şağan | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50500&lon=50.13621&z=17&base=sat) |
| 8a2ce5bae0f7fff | Şağan | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50576&lon=50.13493&z=17&base=sat) |
| 8a2ce5bb5367fff | Binə Atçılıq | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev məhəlləsi görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46941&lon=50.07566&z=17&base=sat) |
| 8a2ce5802237fff | Mirvari Park kompleksi | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.38949&lon=49.81392&z=17&base=sat) |
| 8a2ce581164ffff | İçəri Şəhər | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36153&lon=49.82535&z=17&base=sat) |
| 8a2ce581cb67fff | 1-ci Alatava | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39184&lon=49.83222&z=17&base=sat) |
| 8a2ce5846b87fff | Məhəmmədli | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50594&lon=49.92535&z=17&base=sat) |
| 8a2ce5846b8ffff | Yeni Kürdəxanı | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50640&lon=49.92680&z=17&base=sat) |
| 8a2ce585a0f7fff | Yeni Ramana | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45312&lon=50.02068&z=17&base=sat) |
| 8a2ce58c4c77fff | Bakı | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36303&lon=49.95834&z=17&base=sat) |
| 8a2ce5973847fff | Saray Üzümlük | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54378&lon=49.70316&z=17&base=sat) |
| 8a2ce5990b4ffff | Qaradağ Stansiyası | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.25607&lon=49.64288&z=17&base=sat) |
| 8a2ce5a84127fff | Dübəndi | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41895&lon=50.30871&z=17&base=sat) |
| 8a2ce5b32417fff | Bilgəh | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.56496&lon=50.03347&z=17&base=sat) |
| 8a2ce5b8dce7fff | Şüvəlan Şimal Qres | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50378&lon=50.20274&z=17&base=sat) |
| 8a2ce5bac477fff | Buzovna | qeyri-yaşayış | qeyri-müəyyən | Peykdə ev və ya villa ola biləcək tikili görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.52292&lon=50.12623&z=17&base=sat) |
| 8a2ce5b12447fff | Buzovna | qeyri-yaşayış | qeyri-müəyyən | Peykdə məktəbin yanında ev görünür | 2026-12-23 | [peyk](https://mehelle-bali.vercel.app/?lat=40.53087&lon=50.09956&z=17&base=sat) |

## 20 nəzarət ünvanı

Gizlənən: Xırdalan. Qruplar: yaşayış 14, qeyri-müəyyən 5, qeyri-yaşayış 1.

| Ünvan | Qrup |
|---|---|
| 28 May | yaşayış |
| Fəvvarələr meydanı | qeyri-müəyyən |
| Gənclik | yaşayış |
| Nərimanov metro | yaşayış |
| Elmlər Akademiyası | qeyri-müəyyən |
| İnşaatçılar | yaşayış |
| Memar Əcəmi | yaşayış |
| Nizami metro | yaşayış |
| 8-ci km | yaşayış |
| Əhmədli | yaşayış |
| Həzi Aslanov | yaşayış |
| Neftçilər | yaşayış |
| Qara Qarayev | qeyri-müəyyən |
| Koroğlu | qeyri-müəyyən |
| Bakmil | qeyri-müəyyən |
| Binəqədi qəsəbəsi | yaşayış |
| Sulutəpə | yaşayış |
| Biləcəri | yaşayış |
| Masazır | yaşayış |
| Xırdalan | qeyri-yaşayış |

## Axtarışda gizlənən yerə düşən nəticələr

Yaşayış yeri və metro adları: 4-cü mikrorayon, Qala, Xırdalan, Ələt. OSM-də bu adların nöqtəsi parkın, məktəbin və ya qəbiristanlığın içindədir. Ünvan: 33, küçə: 22, obyekt: 445.

## Təsir

| Göstərici | Əvvəl | Sonra |
|---|---:|---:|
| Bal alan hexagon | 48,232 | 47,049 |
| Median bal | 25.1 | 25.2 |
| Orta bal | 28.55 | 28.62 |
| Məhəllə səhifəsi | 127 | 127 |

İtən səhifə: yoxdur. Yeni səhifə: yoxdur. Orta balı 1 və daha çox dəyişən: 1.

Orta balı ən çox dəyişən 15 səhifə:

| Səhifə | Hexagon | Orta bal | Fərq |
|---|---:|---:|---:|
| Xırdalan | 768 → 709 | 34.6 → 35.6 | +1.0 |
| Yasamal rayonu | 871 → 841 | 51.2 → 51.7 | +0.5 |
| Bakıxanov | 556 → 532 | 47.0 → 47.4 | +0.4 |
| Qaradağ rayonu | 2867 → 2622 | 21.4 → 21.7 | +0.3 |
| Nizami rayonu | 998 → 971 | 45.5 → 45.8 | +0.3 |
| Dərnəgül | 164 → 157 | 59.5 → 59.8 | +0.3 |
| Xətai rayonu | 1628 → 1578 | 45.3 → 45.5 | +0.2 |
| 5-ci mikrorayon | 27 → 26 | 70.9 → 70.7 | -0.2 |
| Suraxanı | 141 → 140 | 45.6 → 45.4 | -0.2 |
| Yeni Balaxanı | 112 → 110 | 20.4 → 20.6 | +0.2 |
| Suraxanı rayonu | 3957 → 3860 | 31.6 → 31.8 | +0.2 |
| 4-cü mikrorayon | 47 → 46 | 69.4 → 69.6 | +0.2 |
| Abşeron rayonu | 10443 → 10291 | 24.5 → 24.6 | +0.1 |
| Binəqədi rayonu | 3522 → 3446 | 34.9 → 35.0 | +0.1 |
| Nərimanov rayonu | 1076 → 1040 | 44.6 → 44.7 | +0.1 |

## Ən böyük 30 qeyri-yaşayış ərazisi

Yan-yana hexagonlar bir ərazi sayılır.

| # | Hexagon | Növ | Obyektlər | Yer | Median bal | Peyk |
|---:|---:|---|---|---|---:|---|
| 1 | 134 | ticarət | Sədərək Ticarət Mərkəzi; Absheron Ticaret Merkezi; Parkinq | Şıxov Sədərək | 18.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.32453&lon=49.77200&z=17&base=sat) |
| 2 | 39 | ticarət, dayanacaq və qaraj | Binə Bazarı; Parkinq Binə Bazarı; Avtovağzal \ Binə Bazarı | Bakı Cənub Qapısı YK | 17.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.30260&lon=49.75111&z=17&base=sat) |
| 3 | 22 | ticarət, dayanacaq və qaraj | Meyvəli Ticarət Bazarı; Meyvəli TIR Park; Meyvəli Gömrük Avto Meydançası | Badamdar | 12.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.34076&lon=49.78247&z=17&base=sat) |
| 4 | 21 | məktəb, bağça, universitet | Heydər Əliyev adına Ali Hərbi Məktəb; Cəmşid Naxçıvanski adına Hərbi Lisey | Zeytunluq Yaşayış Sahəsi | 38.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.34467&lon=49.96688&z=17&base=sat) |
| 5 | 18 | nəqliyyat (vağzal, stansiya, depo) | Biləcəri Dəmiryol Stansiyası | Biləcəri | 31.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43413&lon=49.80335&z=17&base=sat) |
| 6 | 14 | məktəb, bağça, universitet, kənd təsərrüfatı | Bakı Mühəndislik Universiteti | Quşçuluq | 21.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47457&lon=49.72852&z=17&base=sat) |
| 7 | 14 | aeroport | Heydər Əliyev Beynəlxalq Aeroportu (GYD); Apron D; SilkWay Technics | Binə | 24.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45899&lon=50.06866&z=17&base=sat) |
| 8 | 11 | ticarət, dayanacaq və qaraj | Maşın Bazar \ Badamdar | Park Yasamal YK | 13.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.36101&lon=49.80178&z=17&base=sat) |
| 9 | 11 | xəstəxana | 1 saylı Psixiatriya Xəstəxana | Maştağa | 26.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54362&lon=50.00688&z=17&base=sat) |
| 10 | 11 | ticarət | Toyuq Ferması \ Qobu | Atyalı | 11.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42395&lon=49.69134&z=17&base=sat) |
| 11 | 11 | məktəb, bağça, universitet, kənd təsərrüfatı | Daxili Qoşunların Ali Hərbi Məktəbi \ Qala; Mərdəkan Broyler | Qala 2 | 20.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47618&lon=50.11548&z=17&base=sat) |
| 12 | 10 | sənaye | adsız | Qobu | 26.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39985&lon=49.70748&z=17&base=sat) |
| 13 | 10 | sənaye | NB Group ASC Boya Zavodu \ Albalıq | Albalılıq | 14.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.53235&lon=50.05253&z=17&base=sat) |
| 14 | 10 | park, meşə, su | adsız | Digah | 25.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49954&lon=49.87594&z=17&base=sat) |
| 15 | 10 | ticarət, dayanacaq və qaraj | Karvansaray Ticarət Mərkəzi; Bakı Cənub Avtostansiyası | Green City Socar | 16.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.30630&lon=49.76265&z=17&base=sat) |
| 16 | 10 | park, meşə, su | adsız | Buzovna | 21.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.51925&lon=50.13683&z=17&base=sat) |
| 17 | 10 | aeroport | Heydər Əliyev Beynəlxalq Aeroportu (GYD); Baku Cargo Terminal 1; Baku Cargo Terminal 2 | Binə | 18.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45531&lon=50.05704&z=17&base=sat) |
| 18 | 9 | aeroport, park, meşə, su | Heydər Əliyev Beynəlxalq Aeroportu (GYD) | Binə Atçılıq | 13.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45790&lon=50.05047&z=17&base=sat) |
| 19 | 9 | sənaye | Suraxanı Neft Mədənləri | Suraxanı | 19.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42983&lon=50.00635&z=17&base=sat) |
| 20 | 8 | sənaye | 8- ci Neft Mədəni Binəqədi | Binəqədi | 13.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47070&lon=49.85539&z=17&base=sat) |
| 21 | 8 | sənaye | Zığ Neft Mədəni | Yeni Günəşli \ V massivi | 17.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.38879&lon=49.99512&z=17&base=sat) |
| 22 | 7 | məktəb, bağça, universitet, park, meşə, su | ADA Universiteti | 1-ci Alatava | 53.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.39617&lon=49.84941&z=17&base=sat) |
| 23 | 7 | park, meşə, su | Dağüstu Park | Bakıxanov | 51.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41567&lon=49.95451&z=17&base=sat) |
| 24 | 7 | qəbiristanlıq | Qala qəbirstanlığı | Qala | 27.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44234&lon=50.16762&z=17&base=sat) |
| 25 | 6 | məktəb, bağça, universitet | Bakı Dövlət Universiteti | Yasamal | 58.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.37235&lon=49.81160&z=17&base=sat) |
| 26 | 6 | sənaye | Karton Fabriki; Pasifik Tikinti Zavodu; Kərpic Zavodu | Kristal Abşeron 2 | 28.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44434&lon=49.74385&z=17&base=sat) |
| 27 | 6 | sənaye | Azərsun Loqistika Mərkəzi; Carlsberg Azerbaijan \ Karlsberq Xırdalan | Çiçək qəsəbəsi | 26.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44222&lon=49.75186&z=17&base=sat) |
| 28 | 6 | ticarət | Riyad Mebel Ticarət Mərkəzi; Parkinq | 28-ci Məhəllə | 28.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46727&lon=49.73862&z=17&base=sat) |
| 29 | 6 | dövlət, həbsxana, ibadət | Zabrat Türməsi; Bakı İstintaq Təcridxanası | Yeni Kürdəxanı | 15.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49921&lon=49.92997&z=17&base=sat) |
| 30 | 6 | sənaye | 3-cü Neft Mədəni | Sabunçu | 32.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46433&lon=49.94181&z=17&base=sat) |

## Təsadüfi 30 qeyri-yaşayış hexagonu

| # | Hexagon | Yer | Növ | Bal | Peyk |
|---:|---|---|---|---:|---|
| 1 | 8a2ce5846ab7fff | Yeni Kürdəxanı | park, meşə, su | 17.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50441&lon=49.92791&z=17&base=sat) |
| 2 | 8a2ce5941477fff | Sarı Qaya | dayanacaq və qaraj | 33.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.57468&lon=49.77383&z=17&base=sat) |
| 3 | 8a2ce584ccaffff | Maştağa | sənaye | 23.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.53944&lon=49.98270&z=17&base=sat) |
| 4 | 8a2ce5ab004ffff | Zirə | kənd təsərrüfatı | 16.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.38972&lon=50.27534&z=17&base=sat) |
| 5 | 8a2ce58489affff | Maştağa | xəstəxana | 36.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.54163&lon=50.00799&z=17&base=sat) |
| 6 | 8a2ce58e4b37fff | 205-ci Qəsəbə | xəstəxana | 29.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.41113&lon=49.89988&z=17&base=sat) |
| 7 | 8a2ce58a4827fff | Bakı Cənub Qapısı YK | ticarət | 15.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.30273&lon=49.74423&z=17&base=sat) |
| 8 | 8a2ce58655a7fff | Şikak məhəlləsi | park, meşə, su | 44.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.56445&lon=49.87371&z=17&base=sat) |
| 9 | 8a2ce58ccc37fff | Dədə Qorqud | sənaye | 15.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.38347&lon=50.02624&z=17&base=sat) |
| 10 | 8a2ce581661ffff | Şıxov Sədərək | ticarət | 27.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.32806&lon=49.77938&z=17&base=sat) |
| 11 | 8a2ce5829197fff | Binəqədi | qəbiristanlıq | 30.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48087&lon=49.82491&z=17&base=sat) |
| 12 | 8a2ce58252b7fff | 28-ci Məhəllə | ticarət | 31.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46849&lon=49.73878&z=17&base=sat) |
| 13 | 8a2ce58edbaffff | Yeni Ramana | kənd təsərrüfatı | 21.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.44727&lon=49.99491&z=17&base=sat) |
| 14 | 8a2ce5842807fff | Yeni Kürdəxanı | xəstəxana | 29.3 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49741&lon=49.94637&z=17&base=sat) |
| 15 | 8a2ce58e9d37fff | Suraxanı | sənaye | 21.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42953&lon=50.00908&z=17&base=sat) |
| 16 | 8a2ce58546f7fff | Balaxanı | sənaye | 31.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45510&lon=49.92391&z=17&base=sat) |
| 17 | 8a2ce585259ffff | Bakıxanov | xəstəxana | 61.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42055&lon=49.94410&z=17&base=sat) |
| 18 | 8a2ce5b8524ffff | Mərdəkan | xəstəxana | 52.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.49060&lon=50.15362&z=17&base=sat) |
| 19 | 8a2ce5805217fff | Biləcəri | nəqliyyat (vağzal, stansiya, depo) | 31.0 | [peyk](https://mehelle-bali.vercel.app/?lat=40.43367&lon=49.80191&z=17&base=sat) |
| 20 | 8a2ce5b8552ffff | Qala 2 | kənd təsərrüfatı | 29.2 | [peyk](https://mehelle-bali.vercel.app/?lat=40.47849&lon=50.13386&z=17&base=sat) |
| 21 | 8a2ce5bb501ffff | Binə | aeroport | 19.5 | [peyk](https://mehelle-bali.vercel.app/?lat=40.46144&lon=50.06900&z=17&base=sat) |
| 22 | 8a2ce5b9b367fff | Zirə Südçülük | kənd təsərrüfatı | 8.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42438&lon=50.24421&z=17&base=sat) |
| 23 | 8a2ce5bb4a5ffff | Yeni Suraxanı | aeroport | 12.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.45714&lon=50.05175&z=17&base=sat) |
| 24 | 8a2ce5baea4ffff | Buzovna | park, meşə, su | 25.1 | [peyk](https://mehelle-bali.vercel.app/?lat=40.51848&lon=50.13811&z=17&base=sat) |
| 25 | 8a2ce5863b77fff | Kürdəxanı | məktəb, bağça, universitet | 33.7 | [peyk](https://mehelle-bali.vercel.app/?lat=40.55583&lon=49.91277&z=17&base=sat) |
| 26 | 8a2ce58a4947fff | Bakı Cənub Qapısı YK | ticarət | 15.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.30518&lon=49.74456&z=17&base=sat) |
| 27 | 8a2ce58ed59ffff | Əmircan | sənaye | 43.4 | [peyk](https://mehelle-bali.vercel.app/?lat=40.42813&lon=49.99364&z=17&base=sat) |
| 28 | 8a2ce5bae72ffff | Şağan | kənd təsərrüfatı | 27.9 | [peyk](https://mehelle-bali.vercel.app/?lat=40.50423&lon=50.13749&z=17&base=sat) |
| 29 | 8a2ce5ab39a7fff | Zirə | kənd təsərrüfatı | 18.6 | [peyk](https://mehelle-bali.vercel.app/?lat=40.38358&lon=50.28557&z=17&base=sat) |
| 30 | 8a2ce5ba6ce7fff | Binə Atçılıq | kənd təsərrüfatı | 11.8 | [peyk](https://mehelle-bali.vercel.app/?lat=40.48119&lon=50.05372&z=17&base=sat) |

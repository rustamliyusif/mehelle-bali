# 16 — Məhəllə səhifələri

`/mehelle` siyahısı və `/mehelle/[slug]` səhifələri: 13 rayon və 110 məhəllə, qəsəbə. Ballar və bal düsturu dəyişməyib, səhifələr mövcud hexagon ballarını ərazi üzrə yığır.

![Binə səhifəsi](16-mehelle/01-page.jpg)

## Ərazilər

`pipeline/10_places.py` hər yaşayış hexagonunu bir rayona və ən çoxu bir məhəlləyə bağlayır.

| Sərhəd | Üsul | Səhifədə yazılan |
|---|---|---|
| Rayon | OSM-in inzibati sərhədi, Abşeron üçün geoBoundaries | sərhədin mənbəyi |
| Məhəllə, OSM konturu var | hexagonun mərkəzi konturun içindədir, iç-içə konturlarda kiçik olan götürülür | konturun rəsmi inzibati sərhəd olmadığı |
| Məhəllə, yalnız nöqtəsi var | ən yaxın nöqtə, ən çox 1 km | sərhədin təxmini olduğu |

- Eyni rayonda eyni adlı yerlər birləşir. Məsələn, axtarışdakı iki Lökbatan nəticəsi bir səhifəyə aparır.
- Adı təkrarlanan fərqli yerlər mötərizə ilə ayrılır: «Yeni Ramana» və «Yeni Ramana (Sabunçu)».
- 12 yaşayış hexagonundan kiçik və ya hexagonlarının yarısından çoxunda etibarlılıq aşağı olan yerə səhifə yaradılmır. Hazırda belə 47 yer var, o cümlədən Maştağa, Bilgəh, Nardaran və Novxanı.
- Rayonların hamısının səhifəsi var. Pirallahı rayonunda aşağı etibarlılıq payı 50%-i cüzi keçir, səhifədə datanın az olduğu yazılır.

Hədlər `pipeline/config.yaml`-ın `places` bölməsindədir.

## Rəqəmlər

`pipeline/neighbourhoods.py` hesablayır, `12_static` addımı `web/server-data/mehelle.json`-a yazır.

| Göstərici | Hesablama |
|---|---|
| Orta bal, 6 komponent | ərazinin yaşayış hexagonlarının ortası, standart çəkilərlə |
| Aralıq | hexagon ballarının minimumu və maksimumu |
| Bakı ortası | 12 rayonun yaşayış hexagonları, Abşeron rayonu daxil deyil |
| Güclü və zəif tərəflər | Bakı ortasından ən azı 8 bal fərqlənən komponentlər |
| Ən yaxşı və ən zəif hissə | hexagon və onun ərazidəki qonşularının ortası, ən azı 3 hexagon |
| Metro | hexagonlar üçün ən çox təkrarlanan ən yaxın stansiya, piyada vaxtın minimumu və ortası |
| Məktəb və market | 15 dəqiqəlik piyada məsafədəki orta say |
| Yaxın məhəllələr | hexagonları arasında 3 km-dən az olan ən yaxın 6 səhifə |

![Rayon səhifəsi, tünd tema](16-mehelle/02-raion.jpg)

## Mətnlər

Cümlələr `web/src/lib/mehelle/text.ts`-də yalnız datadan qurulur. Yerlik hal şəkilçisini `web/src/lib/az.ts` seçir: Nərimanovda, Binədə, Nəsimi rayonunda, 28 May qəsəbəsində, Qala 2-də, Yeni Ramanada (Sabunçu).

## Səhifələr və SEO

- Ünvanlar daimidir. `data/processed/slugs.geojson` hər slug-ı OSM ID-lərinə və sərhədinə bağlayır (`pipeline/slugs.py`). OSM-də ad dəyişsə, başlıq dəyişir, slug qalır. OSM ID dəyişsə, köhnə sərhədlə kəsişmə/birləşmə ≥0,5 olan ərazi eyni məhəllə sayılır.
- Məhəllə başqası ilə birləşsə, köhnə ünvan 308 ilə yeni ünvana yönlənir (`web/server-data/redirects.json`). Yalnız adın oxşarlığı və ya böyük ərazinin içində olmaq uyğunluq sayılmır.
- Əvvəl açılan ünvan nə səhifə, nə də yönləndirmədirsə, `10_places` və `api/tests/test_slugs.py` workflow-u dayandırır, sayt köhnə versiyada qalır. Təsdiqlənən uyğunluq `config.yaml`-da `places.redirects`-ə yazılır.
- Bütün səhifələr və OG şəkilləri build zamanı statik yaradılır, naməlum ünvan 404 qaytarır.
- Hər səhifənin öz başlığı, təsviri, canonical ünvanı, OG şəkli və breadcrumb structured data-sı var. `sitemap.xml` hamısını göstərir.
- Səhifə xəritə kitabxanasını və hexagon datasını yükləmir.
- Bal kartında və axtarış nəticələrinin altında məhəllə səhifəsinə link var.
- Aylıq workflow `10_places` və `12_static`-i işlədib `web/server-data`-nı commit edir. Commit Vercel build-ini başladır, səhifələr yeni rəqəmlərlə qurulur.

| Siyahı | Mobil | Axtarış | OG şəkli |
|---|---|---|---|
| ![](16-mehelle/03-list.jpg) | ![](16-mehelle/04-mobile.jpg) | ![](16-mehelle/05-search.jpg) | ![](16-mehelle/07-og.jpg) |

![Bal kartında link](16-mehelle/06-card.jpg)

## Yoxlama

| Yoxlama | Nəticə |
|---|---|
| `api/tests/test_mehelle.py` | 123 səhifənin rəqəmləri parquet-dən ayrıca hesablanıb, hamısı uyğundur |
| e2e `mehelle` | 10 səhifənin göstərdiyi rəqəmlər data ilə uyğundur, linklər, 404, sitemap |
| a11y 375, 1024, 1440 px, açıq və tünd | kritik və ciddi pozuntu yoxdur |
| Lighthouse mobil (lokal build) | məhəllə səhifəsi 99–100, siyahı 98, əsas səhifə 94–99 |

# 15 — Mənə uyğun yer tap

İstifadəçi şərt qoyur, xəritədə yalnız bu şərtlərə uyğun yaşayış hexagonları rəngli qalır. Ballar və bal düsturu dəyişməyib, süzgəc mövcud nəticələri seçir.

![«Uşaqlı ailə» profili](15-finder/01-desktop.jpg)

## Şərtlər

| Şərt | Mənbə | Uyğunluq |
|---|---|---|
| Metro, avtobus, məktəb, bağça, market, aptek, poliklinika, park | `03_access` piyada vaxtları, bal kartındakı kimi yuvarlaqlaşdırılıb | vaxt ≤ 5 / 10 / 15 / 20 dəq |
| Universitet, xəstəxana | OSM və Overture, `14_layers` piyada vaxtı (bala daxil deyil) | vaxt ≤ 5 / 10 / 15 / 20 dəq |
| Dənizə məsafə | OSM `natural=coastline`, düz xətt | ≤ 500 m / 1 / 2 / 5 km |
| Sənaye zonasından uzaqlıq | OSM `landuse=industrial`, düz xətt | ≥ 300 / 500 m / 1 / 2 km |
| Sakitlik, yaşıllıq, istilik | komponent balları | tam ədədə yuvarlaqlaşdırılmış bal ≥ şərt |
| Yekun bal | istifadəçinin öz çəkiləri ilə | eyni qayda |
| Ərazi | Bakının 12 rayonu və Abşeron rayonu | seçilənlərdən biri |
| Təxmini əraziləri gizlət | etibarlılıq səviyyəsi | «aşağı» olanlar çıxır |

- Park dedikdə sahəsi ən azı 0,5 ha olan park nəzərdə tutulur.
- 60 dəqiqədən uzaq obyekt data boşluğu sayılmır, sadəcə şərtə uyğun gəlmir.
- İstilik kimi komponentin datası yoxdursa, hexagon uyğun sayılmır. Yalnız bu səbəbdən çıxan hexagonların sayı paneldə yazılır.

Hazır profillər `pipeline/config.yaml`-ın `finder.profiles` bölməsindədir:

| Profil | Şərtlər | Uyğun hexagon | Ərazi |
|---|---|---:|---:|
| Tələbə | metro 15, avtobus 5, market 5 dəq | 1 994 | 49 |
| Uşaqlı ailə | məktəb 10, bağça 10, park 15 dəq, sakitlik 50 | 6 670 | 230 |
| Sakit həyat | sakitlik 80, yaşıllıq 60, market 10 dəq | 2 310 | 202 |
| Maşınsız həyat | metro 15, avtobus 10, market 5, aptek 10, poliklinika 15 dəq | 2 068 | 48 |

## Ərazilər

1. Yan-yana duran uyğun hexagonlar bir ərazidir.
2. 150 hexagondan böyük ərazi məhəllə adına görə bölünür. Əks halda bütün mərkəz tək sətir olardı.
3. Ərazilər orta yekun bala görə sıralanır. 3 hexagondan kiçik olanlar böyüklərdən sonra gəlir.
4. Ad `pipeline/10_places.py`-dan gəlir: OSM-dəki məhəllə, o yoxdursa 20 dəqiqəlik məsafədəki metro, o da yoxdursa rayon.

Səbəb sətrində ərazinin içindəki real aralıq yazılır: «metroya 7–15 dəq».

![Seçilmiş ərazi, tünd tema](15-finder/02-area.jpg)

## Boş nəticə

Hər şərt ayrıca bir pillə yumşaldılır (10 → 15 dəq, bal −10, rayon seçimi ləğv) və neçə hexagon açdığı sayılır. Ən çox açan şərt düymə ilə təklif olunur. Bir pillə kifayət etmirsə, şərtin tam ləğvi yoxlanılır.

![Boş nəticə](15-finder/03-empty.jpg)

## Mobil

![Mobil vərəq](15-finder/04-mobile.jpg)

## Link

Şərtlər URL-də bir parametrdədir: `/?uygun=metro:10,school:15,quiet:60,min:60,raion:nerimanov.nesimi,est:0`. Yanlış dəyərlər atılır. Şəxsi data yoxdur.

## Fayl və sürət

- `web/public/data/finder-<hash>.json`: 238 KB gzip. Yalnız panel açılanda və ya linkdə şərt olanda yüklənir. Komponent balları əvvəldən olan `scores-<hash>.json`-dan (366 KB gzip) götürülür. Bu fayl çəkilər dəyişəndə də istifadə olunur, brauzer onu bir dəfə yükləyir.
- Hesablama Web Worker-dədir. Worker işləməyən brauzerdə eyni kod əsas axında işləyir.
- 48 232 hexagon üzrə bir süzgəc: 5–20 ms, yeni çəkilərlə də.

## Yoxlama

- `api/tests/test_finder.py`: 4 profil, 20 təsadüfi şərt dəsti (yarısı təsadüfi çəkilərlə) və bir boş nəticə Python-da parquet fayllarından ayrıca hesablanır. Hexagon siyahısı, data boşluğu sayı, ərazilər və yumşaltma təklifi tam üst-üstə düşür.
- `web/e2e/main-flow.cjs`: `finder` ssenarisi.
- `web/e2e/a11y.cjs`: 375, 1024 və 1440 px, açıq və tünd tema.

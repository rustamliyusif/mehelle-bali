# 28 — BakuBus dayanacaqları və avtobus xətti qeydi

Düstur v1.0 və çəkilər dəyişməyib, yalnız avtobus dayanacaqlarının giriş siyahısı genişlənib.

## Mənbə və lisenziya

- [BakuBus dayanacaq koordinatları](https://opendata.az/dataset/bakubus-mmc-ye-mexsus-avtobus-marsrutlari-uzre-dayanacaqlarin-cografi-koordinatlari), opendata.az, "Bakı Metropoliteni" QSC. Portalda lisenziya göstərilməyib, icazə məktubu göndərilir.
- Data yalnız bal hesablamasında istifadə olunur. Koordinat, ad və siyahı yayımlanmır.
- [Avtobusların hərəkət trayektoriyası](https://opendata.az/dataset/avtobuslarin-hereket-trayektoriyasi), AYNA, CC0: yalnız qeyd üçün, bala daxil deyil.

## Necə qoşulub

1. `pipeline/bakubus.py fetch` faylı hər işləmədə `data/tmp/bakubus`-a yükləyir (`.gitignore`-dadır). Yükləmə alınmasa və ya faylın quruluşu dəyişsə, pipeline ilk addımlarda xəta ilə dayanır və heç nə commit olunmur.
2. `merge` siyahını təmizləyib dayanacaqlara qatır: "Təklif" tipli sətirlər, əhatədən kənar nöqtələr, təkrar ID-lər və bir-birinə 10 m-dən yaxın nöqtələr çıxarılır. Mövcud dayanacağa 50 m-dən yaxın olan eyni dayanacaq sayılır.
3. `03_access` və `06_final` dəyişmədən işləyir, sadəcə dayanacaq siyahısı uzundur. Ad saxlanmır.
4. `check` koordinatların `docs`, `data/processed`, `data/enriched`, `web/public/data` və `web/server-data`-ya düşmədiyini yoxlayır. Düşübsə, commit olunmur.
5. `clean` faylı və birləşmiş siyahıdakı nöqtələri silir. Bu addım xəta olanda da işləyir. Actions keşi və artifact yollarına bu qovluqlar daxil deyil.

**"Təklif" tipi.** Faylda 301 sətrin tipi "Təklif"dir. Bu, mövcud yox, təklif olunan dayanacaq ola bilər, ona görə hesaba qatılmır (`bakubus.exclude_types`).

## Avtobus xətti qeydi

`pipeline/43_bus_note.py` hər yeniləmədə yaşayış hexagonlarını yenidən yoxlayır: AYNA xəttinə 150 m-dən yaxın, bütün dayanacaqlara (OSM, Overture, BakuBus) piyada 600 m-dən uzaq və xətti magistraldan keçməyən hexagonlarda qeyd çıxır. Məhəllə səhifəsində qısa forma hexagonların 30%-dən çoxu belə olanda göstərilir (`places.bus_line_share`).

## Nəticə (2026-12-25)

Müqayisə eyni xam data (23 dekabr) üzərindədir, fərq yalnız BakuBus-dandır.

- Faylda 3 600 dayanacaq var. 301 "Təklif", 7 əhatədən kənar, 2 təkrar və 1 662 artıq bizdə olan dayanacaq çıxılandan sonra **1 628 yeni dayanacaq** qalır.
- Balı dəyişən yaşayış hexagonu: 23 206 (50 262-dən). Aşağı düşən yoxdur. Orta artım 4,2, maksimum 21,6 (Ramana Südçülük). 5-dən çox artan: 7 704.
- Başqa komponentlərin balı dəyişməyib. 4 697 hexagonun etibarlılıq səviyyəsi dəyişib.

| Region | Balı dəyişən | Orta fərq | Maks. | Median əvvəl | Median sonra |
|---|---:|---:|---:|---:|---:|
| Bakı | 22 730 | 4,2 | 21,6 | 25,2 | 28,3 |
| Abşeron | 476 | 2,1 | 16,1 | 24,7 | 24,8 |
| Sumqayıt | 0 | — | 0 | 28,2 | 28,2 |

### Bağlanan boşluqlar (docs/27)

| Ərazi | Əvvəl | Bağlanan | Qalan | Qeyd çıxan (magistralsız) |
|---|---:|---:|---:|---:|
| Bakı | 6 538 | 3 909 | 2 629 | 2 210 |
| Abşeron | 1 233 | 40 | 1 193 | 1 047 |
| Sumqayıt | 223 | 0 | 223 | 179 |
| o cümlədən Hacı Zeynalabdin | 66 | 0 | 66 | 66 |
| **Cəmi** | 7 994 | 3 949 | 4 045 | 3 436 |

Qeyd 163 məhəllə səhifəsindən 6-da çıxır: AAAF Park, Sarı Qaya, Şəfəq, Sulutəpə Yeni Massiv, Ümid, Yeni Ceyranbatan.

### Ən çox dəyişən 20 məhəllə

Ən azı 12 yaşayış hexagonu olan yerlər, orta artıma görə.

| Məhəllə | Rayon | Hexagon | Əvvəl | Sonra | Orta | Maks. |
|---|---|---:|---:|---:|---:|---:|
| Pirallahı | Pirallahı rayonu | 179 | 34.7 | 45.2 | +10.5 | +20.7 |
| Şonqar | Qaradağ rayonu | 24 | 9.5 | 18.5 | +9.0 | +15.3 |
| Məmmədli | Sabunçu rayonu | 169 | 19.3 | 28.3 | +9.0 | +19.7 |
| Şikak məhəlləsi | Sabunçu rayonu | 15 | 39.3 | 48.3 | +8.9 | +13.6 |
| Qızıldaş | Abşeron rayonu | 106 | 26.6 | 34.6 | +8.1 | +18.5 |
| Ramana Südçülük | Sabunçu rayonu | 313 | 27.8 | 35.8 | +8.1 | +21.6 |
| Puta | Qaradağ rayonu | 67 | 24.1 | 32.2 | +8.1 | +18.4 |
| Dədə Qorqud | Suraxanı rayonu | 48 | 20.5 | 28.5 | +8.0 | +15.5 |
| Korgöz | Abşeron rayonu | 137 | 20.0 | 27.8 | +7.8 | +18.5 |
| Yeni Kürdəxanı | Sabunçu rayonu | 21 | 20.8 | 28.0 | +7.2 | +15.9 |
| Qala | Xəzər rayonu | 137 | 25.5 | 32.3 | +6.8 | +17.1 |
| Yeni Ramana (Sabunçu) | Sabunçu rayonu | 64 | 33.0 | 39.7 | +6.7 | +14.3 |
| Gürgan | Pirallahı rayonu | 56 | 23.5 | 30.1 | +6.6 | +17.4 |
| Yeni Balaxanı | Sabunçu rayonu | 110 | 20.6 | 27.1 | +6.5 | +15.8 |
| Şıxov Sədərək | Səbail rayonu | 12 | 12.7 | 19.1 | +6.4 | +12.5 |
| Albalılıq | Xəzər rayonu | 355 | 23.4 | 29.7 | +6.4 | +19.9 |
| Hövsan | Suraxanı rayonu | 750 | 30.2 | 36.3 | +6.1 | +17.3 |
| Zirə | Xəzər rayonu | 564 | 22.0 | 28.0 | +6.1 | +19.8 |
| Balaxanı | Sabunçu rayonu | 121 | 39.0 | 44.7 | +5.7 | +17.2 |
| Fatmayı bağları | Sabunçu rayonu | 368 | 22.9 | 28.5 | +5.5 | +19.3 |

20 yoxlama ünvanından yalnız Sulutəpə dəyişib: 28,1 → 29,5. Qalan 19-u eynidir.

## Geri qaytarma

1. `pipeline/config.yaml`-da `bakubus_stops: false` et və main-ə push et.
2. Actions → data-pipeline → Run workflow: `commit` və `approve_changes` seçili olsun. İkincisi lazımdır, çünki 100-dən çox hexagonun balı 5-dən çox dəyişəcək.
3. Ballar və mənbə mətnləri BakuBus-suz hesablanır. Qeyd qalır və boşluqlar yenidən açılır.

Açar `false` olanda piyada vaxtları əvvəlki kodla bayt-bayt eynidir (2026-12-25 yoxlaması), bunu testlər də yoxlayır. Tam əvvəlki vəziyyət: `a163cd5` commit-i.

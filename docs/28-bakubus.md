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

## Geri qaytarma

1. `pipeline/config.yaml`-da `bakubus_stops: false` et və main-ə push et.
2. Actions → data-pipeline → Run workflow: `commit` və `approve_changes` seçili olsun. İkincisi lazımdır, çünki 100-dən çox hexagonun balı 5-dən çox dəyişəcək.
3. Ballar və mənbə mətnləri BakuBus-suz hesablanır. Qeyd qalır və boşluqlar yenidən açılır.

Açar `false` olanda piyada vaxtları əvvəlki kodla bayt-bayt eynidir (2026-12-25 yoxlaması), bunu testlər də yoxlayır. Tam əvvəlki vəziyyət: `a163cd5` commit-i.

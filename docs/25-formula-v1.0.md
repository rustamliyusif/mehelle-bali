# 25 — Düstur v1.0

Dondurulma tarixi: 2026-12-23. Git tag: `v1.0`. Canlı sayt: https://mehelle-bali.vercel.app. Rəqəmlər 2026-12-23 21:53 UTC hesablamasındandır.

## Düstur

```
ortalama = Σ (bal × çəki) / Σ çəki
zəif     = ən aşağı 2 komponentin sadə ortalaması
yekun    = 0.80 × ortalama + 0.20 × zəif
```

Bal hər H3 hexagonu (res 10, eni ~130 m) üçün 0–100 arasıdır və yalnız yaşayış hexagonlarına verilir. İstifadəçi çəkiləri dəyişə bilir, aşağıdakılar standart çəkilərdir.

| Komponent | Çəki | Necə hesablanır |
|---|---:|---|
| Nəqliyyat | 25 | Metroya və avtobus dayanacağına piyada vaxt: max(metro, avtobus × 0.8) |
| Təhsil | 20 | Məktəb və bağça: ən yaxına vaxt (0.6) və 15 dəqiqədəki say (0.4) |
| Gündəlik ehtiyac | 20 | Market və aptek: vaxt və say; poliklinika: vaxt |
| Yaşıllıq | 15 | ≥0.5 ha parka piyada vaxt (0.6) və ətrafın NDVI-si (0.4) |
| Səs-küy | 10 | Magistral, əsas küçə və dəmiryoluna məsafə (proksi) |
| İstilik | 10 | Yay səth temperaturu: ≤39.6°C → 100, ≥46.13°C → 0 |

Piyada sürəti 4.8 km/saat, yoxuş nəzərə alınır. Bütün parametrlər `pipeline/config.yaml`-dadır, ətraflı izah: 04-scores, 05-satellite, 06-final.

## Mənbələr

| Mənbə | Nə üçün | Tarix |
|---|---|---|
| OpenStreetMap (Geofabrik) | yollar, obyektlər, binalar, ərazi növləri | 2026-12-23 |
| Overture Maps | əlavə obyektlər və binalar | buraxılış 2026-12-16.0 |
| opendata.az: Elm və Təhsil Nazirliyi, Ekologiya və Təbii Sərvətlər Nazirliyi | rəsmi siyahılardan əlavə olunan məktəb, bağça və poliklinikalar | siyahılar 2025-04 – 2026-12 (17-data) |
| Sentinel-2 L2A | yaşıllıq (NDVI) | 2025 və 2026, iyun–avqust |
| Landsat 8/9 C2 L2 | səth temperaturu | 2025 və 2026, iyun–avqust |
| Copernicus DEM GLO-90 | yoxuş | statik |
| geoBoundaries | ərazi və rayon sərhədləri | statik |

## Əsas rəqəmlər

| Göstərici | Dəyər |
|---|---:|
| Bütün hexagonlar | 253,197 |
| Bal alan hexagon | 47,049 |
| Median bal | 25.2 |
| Orta bal | 28.6 |
| p10 / p90 | 13.5 / 50.7 |
| Ən yüksək bal | 84.4 |
| Etibarlılığı yüksək | 14,166 (30.1%) |
| Etibarlılığı orta | 16,261 (34.6%) |
| Etibarlılığı aşağı | 16,622 (35.3%) |
| Məhəllə səhifəsi | 127 (114 məhəllə və qəsəbə, 13 rayon) |
| Gizlədilən qeyri-yaşayış hexagonu | 1,183 |

## Bilinən məhdudiyyətlər

- Bal alan hexagonların 35.3%-ində data azdır. Orada bal "təxmini" kimi göstərilir. Səbəb OSM-də obyektlərin tam olmamasıdır, ona görə kənar qəsəbələrdə bal real vəziyyətdən aşağı ola bilər.
- Səs-küy ölçülmür, yola və dəmiryoluna məsafədən təxmin edilir.
- İstilik havanın yox, səthin temperaturudur. 6,897 hexagonda o, qonşu hexagonlardan təxmin edilib.
- Avtobusun tezliyi və marşrutu, məktəbin və poliklinikanın keyfiyyəti, qiymət, təhlükəsizlik bala daxil deyil.
- 4,938 qeyri-müəyyən hexagon (içində həm qeyri-yaşayış, həm yaşayış əlaməti olan və ya data çatmayan yerlər) bal almağa davam edir (24-nonresidential).
- Məhəllə səhifəsindəki orta bal standart çəkilərlədir.

## Dəyişmə qaydası

- Düstur, çəkilər, hədlər və yaşayış maskasının qaydaları yalnız layihə sahibinin təsdiqi ilə dəyişir.
- Aylıq run yalnız datanı yeniləyir. `pipeline/formula_lock.py` hər run-ın əvvəlində konfiqurasiyanı və hesablama funksiyalarını `pipeline/formula.lock.json` ilə tutuşdurur. Fərq varsa, run dayanır və sayt dəyişmir. Eyni yoxlama testlərdə də var.
- commit=true olan run-da `changes` ilə sınaq açarı vermək olmur.
- Kilid OSM, Overture və peyk datasının özünü əhatə etmir: data yenilənəndə bal dəyişə bilər. 100-dən çox hexagon təsirlənəndə run ayrıca təsdiq tələb edir.
- Təsdiqlənmiş dəyişiklikdən sonra: `uv run python pipeline/formula_lock.py --write v1.1`, bu sənədin yeni versiyası və yeni tag.

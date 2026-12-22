# 12 — Statik rejim: sayt backend-siz işləyir

Render-in pulsuz planı 15 dəqiqə sorğu olmayanda servisi yatırır, növbəti istifadəçi onun oyanmasını gözləyirdi. İndi ballar statik fayllardan brauzerdə hesablanır, axtarış və yer adı Vercel funksiyalarında işləyir. Saytdan Render-ə sorğu getmir.

## 1. Quruluş

| Nə | Harada | Fayl |
|---|---|---|
| Res 9 aqreqatı (uzaq zoom) | brauzer | `web/public/data/agg-<hash>.json` |
| Res 10 hexagonları (yaxın zoom, bal kartı) | brauzer, yalnız görünən hissələr | `web/public/data/r10/<res 6 valideyn>-<hash>.json`, 76 hissə |
| Bütün res 10 komponent balları (uzaq zoom-da dəyişdirilmiş çəkilər) | brauzer, yalnız lazım olanda | `web/public/data/scores-<hash>.json` |
| Data əhatəsi (yaşayış olmayan hexagonlar) | brauzer, yalnız lazım olanda | `web/public/data/cover-<hash>.json` |
| Düstur parametrləri, fayl siyahısı, mənbələr, tarix | JS paketinin içində | `web/public/data/manifest.json` |
| Axtarış, yer adı | Vercel Functions (Node, `fra1`) | `/api/search`, `/api/place`, data: `web/server-data/` |
| `/yer` başlığı və OG şəkli | Vercel Functions | `/yer`, `/api/card` |

- Faylları `pipeline/12_static.py` yazır, workflow onları commit edir. Köhnə hash-li fayllar silinir.
- Hash-li fayllar bir illik `immutable` cache ilə verilir, `manifest.json` hər dəfə yoxlanır. Deploy zamanı açıq qalan vərəqdə köhnə fayl 404 versə, sayt manifesti yenidən oxuyub davam edir.
- Hissələrdə hər hexagonun mövqeyi, 6 komponent balı, etibarlılığı və kart izahlarının xam rəqəmləri var. Hexagonun konturu `h3-js` ilə brauzerdə qurulur.
- Çəkilər, zəif komponent payı və digər parametrlər `pipeline/config.yaml`-dan manifestə ixrac olunur, TypeScript kodunda təkrarlanmır.
- Bal kartı yer adını gözləmir: ad gələnə qədər başlıqda skelet görünür. Ad xidməti cavab verməsə, bal qalır.

### Həcmlər (gzip)

| Fayl | Ölçü |
|---|---:|
| Res 9 aqreqatı (ilk açılış, hədəf ≤ 600 KB) | 25 KB |
| Res 10 hissəsi: median / ən böyük / hamısı | 6 / 38 / 851 KB |
| `scores` (çəkilər dəyişəndə) | 366 KB |
| `cover` | 5 KB |

Res 9 faylında komponent balları yoxdur: onlar yalnız çəkilər dəyişəndə lazımdır və onda `scores` faylından dəqiq hesablanır. Bu, ilk faylı 130 KB-dan 25 KB-a endirdi.

## 2. Res 9 balı istifadəçi çəkiləri ilə

Yekun bal xətti deyil (ən zəif iki komponent əlavəsi), ona görə komponentlərin ortalamasından hesablanan bal övladların ballarının ortalamasına bərabər olmur. Res 9-un xəritədə görünən 7,925 hexagonunda ölçülmüş fərq:

| Çəki profili | Orta fərq | p95 \|fərq\| | Maks. \|fərq\| | > 0.1 bal | > 1 bal |
|---|---:|---:|---:|---:|---:|
| Balanslı (default) | +0.19 | 1.04 | 7.50 | 31.4% | 5.2% |
| Ailə | +0.16 | 0.92 | 5.43 | 31.3% | 4.4% |
| Avtomobilsiz | +0.16 | 0.93 | 5.73 | 31.3% | 4.4% |
| Sakit həyat | +0.16 | 0.98 | 7.79 | 31.4% | 4.8% |

Seçilən həll: default çəkilərdə hazır bal göstərilir; çəkilər dəyişəndə `scores` faylı bir dəfə yüklənir və bal API-dəki kimi övladlar üzrə hesablanıb ortalanır.

## 3. API ilə paritet

`api/tests/test_static.py` eyni sorğuları Python API-də və TypeScript kodunda icra edir:

| Yoxlama | Say | Nəticə |
|---|---:|---|
| Res 10 balı, 4 çəki profili | 48,232 × 4 | ±0.1 daxilində |
| Res 9 balı, 4 çəki profili | 7,925 × 4 | ±0.1 daxilində |
| Kart izahları | 48,232 | eyni mətn (API-dəki `-0.00` burada `0.00`-dır) |
| Nöqtə → bal və yer adı | 200 | eyni |
| Axtarış | 100 | eyni nəticələr, eyni sıra |

API cavabındakı `near_place` (nöqtə cavabında) və `match_score` (axtarışda) saytda istifadə olunmadığı üçün ixrac edilmir.

## 4. Əvvəl və sonra

### Eyni şərtdə müqayisə

Köhnə versiya (`49dabd8`, canlı və **oyaq** Render API-si ilə) və yeni versiya eyni maşında, lokal `next start` ilə ölçülüb: 5 təkrarın medianı, service worker bloklanıb. Mobil: 1.6 Mbps, 150 ms RTT, 4× yavaş CPU. "Sayt" JS, CSS və şriftlərdir, "data" bal faylları və ya API cavablarıdır.

| | Əvvəl | Sonra | Sayt, əvvəl → sonra | Data, əvvəl → sonra |
|---|---:|---:|---:|---:|
| Masaüstü, ilk xəritə | 2.5 san | **1.3 san** | 605 → 686 KB | 73 → 25 KB |
| Masaüstü, ilk bal kartı | 0.9 san | **0.3 san** | 605 → 664 KB | 4 → 27 KB |
| Mobil, ilk xəritə | 7.4 san | **6.2 san** | 605 → 686 KB | 25 → 25 KB |
| Mobil, ilk bal kartı | 3.4 san | 3.5 san | 325 → 398 KB | 4 → 27 KB |

Mobil bal kartı oyaq Render ilə müqayisədə sürətlənmədi: `h3-js` və hesablama kodu saytı ~75–80 KB böyüdüb. Əsas qazanc Render yatmış olanda görünür.

### Render-in oyanması (artıq istifadəçiyə təsir etmir)

~15 dəqiqə fasilədən sonra ilk iki `/health` sorğusu 502 qaytardı, üçüncüsü 32.7 saniyə gözlədi. İlk sorğudan ilk uğurlu cavaba qədər ~75 saniyə keçdi (bir ölçmə; həmin vaxt yeni deploy da başlamışdı).

### Canlı sayt (sonra)

`mehelle-bali.vercel.app`, 3 təkrarın medianı, service worker bloklanıb:

| | Vaxt |
|---|---:|
| Masaüstü, ilk xəritə / ilk bal kartı | 1.9 / 0.9 san |
| Mobil, ilk xəritə / ilk bal kartı | 6.5 / 3.8 san |

Dəyişiklikdən əvvəl canlı saytda da ölçülmüşdü (4.0 / 1.7 və 6.3 / 4.0 san), amma onda service worker bloklanmamışdı: onun sorğuları emulyasiya olunan mobil sürətdən yan keçir. Ona görə həmin mobil rəqəmlər yuxarıdakılarla müqayisə olunmur.

### Lighthouse (mobil, canlı sayt, 3 ölçmə)

| | Əvvəl | Sonra |
|---|---:|---:|
| Performance | 94 / 97 / 96 | 95 / 98 / 98 |
| Accessibility, Best Practices, SEO | 100 | 100 |
| LCP | 0.93 san | 0.93 san |
| Speed Index (median) | 3.0 san | 2.2 san |
| Total Blocking Time (median) | 193 ms | 166 ms |
| Ötürülən həcm | 337 KB | 372 KB |

### Vercel funksiyaları

Test maşınından cavabın ilk baytına qədər, bağlantının qurulması daxil. "İlk" deploy-dan dərhal sonrakı ilk sorğudur (iki deploy), cold start-ı təxmini göstərir.

| Funksiya | İlk | Sonrakı | CDN-dən |
|---|---:|---:|---:|
| `/api/place` | 0.66–0.72 san | 0.28 san | 0.16 san |
| `/api/search` | 0.91–0.95 san | 0.37–0.42 san | |
| `/api/card` (OG şəkli) | 1.31–1.41 san | 0.46–0.54 san | |

Təkrar: `cd web && npm run perf` (`WEB_URL`, `RUNS`, `ONLY` dəyişənləri ilə).

## 5. Köhnə rejim

`NEXT_PUBLIC_DATA_MODE=api` və `NEXT_PUBLIC_API_URL` ilə build edildikdə sayt əvvəlki kimi API-dən işləyir. Dəyişən yoxdursa, rejim `static`-dir. Render servisi və `api/` kodu saxlanılıb: testlər və pipeline onlardan istifadə edir.

## 6. Məhdudiyyətlər

- Klikdən sonra koordinat yer adı üçün `/api/place`-ə, axtarış mətni `/api/search`-ə gedir. Tətbiq onları saxlamır, amma cavab Vercel CDN-də 24 saata qədər cache olunur və sorğu ünvanı Vercel-in öz jurnalına düşə bilər.
- Hər data yenilənməsi repo-ya bir neçə MB əlavə edir.

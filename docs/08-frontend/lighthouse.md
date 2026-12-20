# Lighthouse hesabatı (mobil)

Ölçmə: Lighthouse 12, `--form-factor=mobile` (simulyasiya olunmuş 4G, 4x CPU yavaşlatma), headless Chromium, lokal `next start` + lokal API. Tarix: 2026-12-20.

| Səhifə | Performance | Accessibility | Best Practices | SEO |
|---|---|---|---|---|
| `/` — ilk giriş (onboarding açıq) | 96 | 100 | 100 | 100 |
| `/` — təkrar giriş (xəritə dərhal) | 65 | 100 | 100 | 100 |
| `/haqqinda` | 95 | 100 | 100 | 100 |

Hədəf: Performance ≥ 85, qalanları ≥ 95.

## Metriklər

| Səhifə | FCP | LCP | TBT | SI | CLS | TTI |
|---|---|---|---|---|---|---|
| `/` ilk giriş | 0.8 s | 2.3 s | 160 ms | 2.8 s | 0 | 3.2 s |
| `/` təkrar giriş | 0.8 s | 2.4 s | 3 780 ms | 3.3 s | 0.096 | 7.8 s |
| `/haqqinda` | 0.8 s | 2.8 s | 130 ms | 0.8 s | 0 | — |

## Təkrar girişdə Performance niyə 65-dir

Təkrar girişdə bütün fərq Total Blocking Time-dandır. Əsas axında işin 3.9 s-i "other" qrupundadır və demək olar hamısı MapLibre chunk-ındadır. Bu, WebGL çəkilişidir. Headless Chromium-da GPU yoxdur və WebGL SwiftShader ilə proqram təminatı səviyyəsində, CPU-da işləyir. Lighthouse bunu üstəlik 4x yavaşladır. Real telefonda çəkiliş GPU-da gedir, ona görə bu rəqəm real istifadəçi təcrübəsini göstərmir. Amma lab şəraitində hədəf (≥ 85) təkrar giriş üçün **əldə olunmayıb**.

İlk girişdə onboarding pəncərəsi açıq olduğu müddətdə xəritə yüklənmir (yerində skeleton durur), pəncərə bağlananda xəritə başlayır. Ona görə ilk giriş 96 alır.

## Edilən optimizasiyalar

- MapLibre, müqayisə kartı, onboarding və saxlanılanlar paneli `next/dynamic` ilə ayrıca yüklənir; yerində skeleton göstərilir.
- Ana səhifə tam statikdir (`/`), statik qabıq (AppShell) dərhal görünür, LCP 1.7–2.4 s.
- Paylaşılan linklər `/yer?...` marşrutundadır: dinamik metadata və OG şəkli yalnız orada hesablanır, ana səhifənin `<head>`-i statik qalır.
- `/hexes` üçün client-side cache: bbox 0.02° şəbəkəyə yuvarlaqlaşdırılır, eyni bbox və çəkilər üçün təkrar sorğu yoxdur, böyük bbox kiçiyini əhatə edir, eyni vaxtda gedən sorğular birləşdirilir (LRU 24).
- API cavabları gzip ilə sıxılır (`GZipMiddleware`, 1 KB-dan böyük).
- Xəritə: `pixelRatio ≤ 2`, `fadeDuration 150`, tile cache limiti.
- Şriftlər `next/font` ilə self-host edilir, ikonlar statik PNG/SVG-dir.

## Növbəti addımlar (təklif)

- Real cihazda (Chrome DevTools remote) və ya PageSpeed Insights ilə Vercel deploy-undan sonra təkrar ölçmək.
- Lazım olsa, mobil cihazda xəritəni istifadəçi ilk dəfə toxunana qədər statik önizləmə şəkli ilə əvəz etmək.

## Fayllar

- [lighthouse/home-first-visit.html](lighthouse/home-first-visit.html)
- [lighthouse/home-return-visit.html](lighthouse/home-return-visit.html)
- [lighthouse/haqqinda.html](lighthouse/haqqinda.html)

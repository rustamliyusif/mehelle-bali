# 14 — Canlı saytda düzəlişlər

Şəkillərdə solda köhnə, sağda yeni canlı sayt var. Ballara və pipeline-a toxunulmayıb.

| # | Problem | Səbəb | Həll |
|---|---|---|---|
| 1 | 768–1280 px-də axtarış xanası sıxılır, adlar görünmür | Alət düymələri yazı ilə birlikdə yeri tuturdu, siyahı xana enində idi | 1280 px-dən dar ekranda düymələr yalnız ikondur. Xana ən azı 224 px, siyahı ən azı 352 px, uzun ad iki sətrə keçir |
| 2 | Xoş gəldin pəncərəsi açıq ikən xəritə yüklənmir | Xəritə yalnız pəncərə bağlananda başladılırdı | Pəncərədən sonra fayllar öncədən yüklənir. Xəritə istifadəçinin ilk hərəkətində, hərəkət yoxdursa 3 saniyə sonra çəkilir |
| 3 | WebGL olmayanda səhifə çökür | Xəritə kitabxanasının xətası tutulmurdu | Xəritə yerinə izah göstərilir, axtarış, bal kartı və müqayisə işləyir. Xəta səhifələri Azərbaycancadır |
| 4 | Tünd temada yazılar hexagonların altında itir | Tünd üslubda küçə adları bəzi xətt qatlarından əvvəl gəlir, rəngi də tünd boz idi | Bütün yazı qatları hexagonların üstündədir, açıq rəng və halo var. Açıq tema və peykdə də eynidir |
| 5 | Mobil kartda uzun ad × ilə üst-üstə düşür | Başlığın sağında 32 px yer var idi, düymə isə 52 px tutur | Mobildə 56 px yer saxlanılır, bütün panellərdə |
| 6 | /haqqinda mətnləri | — | Bal cümləsi OSM + Overture kimi düzəldildi, başlıqda təkrar silindi, Vercel sorğu jurnalı izah olundu |
| 7 | Konsolda "An unknown error occurred when fetching the script" | Service worker qeydiyyatı: `/sw.js` yüklənə bilməyəndə (şəbəkə, bloklayıcı) brauzer bu xətanı yazır | Qeydiyyat səhifə açılandan sonra, yalnız internet varsa və fayl əlçatandırsa edilir, artıq qeydiyyatlı brauzerdə təkrarlanmır |

Tünd temada və peykdə yazılar böyük hərflərlə idi və "i" hərfi səhv çevrilirdi ("ÇINGIZ"). İndi adlar olduğu kimi yazılır.

## Əlavə düzəlişlər

- **WebGL olmayanda izah bloku:** bal kartı, müqayisə və ya sol panel açıq olanda blok qalan boş sahənin ortasında durur. Boş sahə 176 px-dən dardırsa, blok gizlənir.
- **Service worker qeydiyyatı:** bəzi daxili brauzerlərdə `/sw.js` açılır, amma `register` uğursuz olur. Xəta tutulur, sayt qeydiyyatsız işləyir və həmin brauzerdə cəhd 7 gün təkrarlanmır.

## Lighthouse (mobil, canlı sayt, 5 ölçmə)

Performance 96–99, Accessibility, Best Practices və SEO 100.

Lighthouse ilk girişi ölçür və 3 saniyəlik fasilədən əvvəl bitir, ona görə bu bal xəritənin çəkilişini əhatə etmir. Fasiləsiz variantda bal 66 idi: xəritənin ilk çəkilişi yavaş telefon emulyasiyasında əsas axını ~6 saniyə bloklayır və bu vaxt pəncərənin düymələri gec cavab verir.

## Testlər

`web/e2e/main-flow.cjs`: `narrowSearch` (768, 1024, 1280 px), `mobileTitle` (375 px), `noWebgl` (WebGL söndürülmüş brauzer), `errorPage`, `firstVisit`, `mapLabels`, `aboutPage`, `serviceWorker`, `serviceWorkerRejected`, `weightsShareDownload` (çəkilər paneli, paylaşma linki, PNG yükləmə).

## Şəkillər

Bal kartının üstündəki boş zolaq ekran şəkli alətinin artefaktıdır: brauzerin canlı kadrlarında yoxdur.

### Axtarış, 1024 px
![1024 px](14-live-fixes/01-search-1024.jpg)

### Axtarış, 768 px
![768 px](14-live-fixes/01-search-768.jpg)

### Axtarış, 1280 px
![1280 px](14-live-fixes/01-search-1280.jpg)

### İlk giriş
![İlk giriş](14-live-fixes/02-onboarding.jpg)

### WebGL yoxdur
![WebGL yoxdur](14-live-fixes/03-no-webgl.jpg)

### Tünd tema
![Tünd tema, uzaq](14-live-fixes/04-labels-dark-far.jpg)
![Tünd tema, yaxın](14-live-fixes/04-labels-dark.jpg)

### Açıq tema və peyk
![Açıq tema](14-live-fixes/04-labels-light.jpg)
![Peyk](14-live-fixes/04-labels-sat.jpg)

### Mobil kart, 375 px
![Mobil kart](14-live-fixes/05-mobile-card.jpg)

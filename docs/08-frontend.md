# 8. Frontend

`web/` qovluğunda Next.js 16 (App Router, TypeScript, Tailwind 4) tətbiqi. Xəritə MapLibre GL 6, fon OpenFreeMap `positron` stili (`https://tiles.openfreemap.org/styles/positron`). Bütün data 7-ci mərhələnin FastAPI-sindən gəlir; API ünvanı `NEXT_PUBLIC_API_URL` dəyişənidir (build zamanı bundle-a yazılır).

## Struktur

```
web/
  src/app/layout.tsx         lang="az", metadata, qlobal stil
  src/app/page.tsx           <Suspense> + <App/> (useSearchParams üçün)
  src/components/App.tsx     vəziyyət: çəkilər (URL ilə sinxron), seçilmiş nöqtə, müqayisə, panellər
  src/components/MapView.tsx MapLibre: hexagon qatı, ştrix (low), seçilmiş hexagon, markerlər, atribusiya
  src/components/SearchBox.tsx   /search autocomplete (debounce 250 ms, klaviatura ilə seçim)
  src/components/ScoreCard.tsx   bal kartı
  src/components/CompareCard.tsx A/B müqayisə cədvəli
  src/components/WeightPanel.tsx 6 slayder + "Default-a qaytar"
  src/components/Legend.tsx      rəng şkalası və "təxmini" işarəsi
  src/lib/api.ts             API tipləri və sorğular
  src/lib/weights.ts         komponent açarları, URL parse/serialize (default və hədlər API-dən)
  src/lib/config.tsx         GET / config konteksti (useConfig), düstur mətni
  src/lib/colors.ts          viridis şkalası (0–100)
  src/lib/format.ts          izahların komponentlərə bölünməsi, tarix formatı
  scripts/copy-maplibre-worker.mjs  MapLibre worker faylını public/maplibre/-ə kopyalayır
  e2e/main-flow.cjs          Playwright ssenarisi
```

## Funksiyalar

| Tələb | Həll |
|---|---|
| Konfiqurasiya | açılışda `GET /` yüklənir; default çəkilər, slayder min/max, zəif komponent payı və düstur mətni `config`-dən gəlir, frontend-də sabit rəqəm yoxdur; API əlçatan deyilsə "Yenidən cəhd et" düyməsi |
| Xəritə | MapLibre, mərkəz Bakı (49.867, 40.409), zoom 12, minZoom 9 |
| Hexagon qatı | `moveend` → bbox → 300 ms debounce → `/hexes?bbox=…&w_*=…`; köhnə sorğu `AbortController` ilə ləğv olunur |
| Rəng | viridis (0 `#440154` → 100 `#fde725`), rəng korluğuna uyğun və boz tonda da monoton. Hexagon, bal nişanı, komponent zolaqları, axtarış nişanları və leqenda eyni `scoreColor()` funksiyasından gəlir: hexagon rəngi JS-də hesablanıb feature-a `color` kimi yazılır |
| `low` etibarlılıq | dolğu şəffaflığı 0.25 (digərləri 0.62) + diaqonal ştrix pattern |
| Hexagon qatı (açıb-bağlama) | yuxarıdakı "Hexagonlar" düyməsi və ya `H` qısayolu (input fokusda deyilkən). Aktiv olanda düymə doludur, söndürüləndə yalnız konturu qalır (`aria-pressed`). Söndürüləndə `hex-fill` və `hex-hatch` qatları `setLayoutProperty(…, "visibility", "none")` ilə gizlənir, fon xəritəsi açıq qalır, leqenda gizlənir və `/hexes` sorğusu göndərilmir. Yenidən açılanda görünən ərazi üçün yüklənir. Klik və axtarış işləməyə davam edir: seçilmiş nöqtənin hexagonu `/score` cavabındakı `geometry` ilə ayrıca `selected` mənbəyindən kontur kimi çəkilir, bal kartı açılır. Vəziyyət URL-də (`?hex=0`) və `localStorage`-də (`mehelle-bali:hexes`) saxlanır, URL parametri üstündür. Mobil görünüşdə düymə digər düymələrlə bir sırada, 40 px hündürlükdədir |
| Leqenda | sol aşağıda; mobil panel açıq olanda və hexagon qatı söndürüləndə gizlənir |
| Axtarış | `/search`, nəticədə növ (rayon/metro stansiyası/yer/küçə/obyekt/ünvan), yaxın yer və default bal; seçiləndə `flyTo` + kart |
| Bal kartı | böyük yekun bal, 6 komponent zolağı, çəki faizi (çəkisi 0 olan komponent `opacity: 0.4`), azərbaycanca izah, "təxmini" nişanı, "Zəif komponentlərə görə −X bal" sətri (`weakest_penalty` > 0 olanda), "data yoxdur" (ştrixli zolaq), mənbə və hesablama tarixi, H3 id |
| Yaşayış olmayan / əhatədən kənar | API-nin `message` mətni göstərilir |
| Çəkilər | slayder dərhal dəyişir, sorğular 350 ms debounce ilə; kart və xəritə rəngləri yenilənir; cəm 0 olsa sorğu getmir, xəbərdarlıq çıxır |
| Paylaşma | çəkilər default-dan fərqlidirsə URL-də `?w_transport=…&w_green=…` (`history.replaceState`); link açılanda bərpa olunur; "Default-a qaytar" URL-i təmizləyir |
| Müqayisə | "Müqayisə et" → mövcud nöqtə A olur, növbəti klik/axtarış B; `/compare` cavabı yan-yana cədvəl, fərq ▲/▼ işarəsi ilə (yalnız rəngə güvənmir) |
| Mobil | <768 px: kart və slayderlər aşağıdan çıxan panel (max 55vh), `flyTo` paneli nəzərə alıb nöqtəni yuxarı yerləşdirir |
| Etiketlər | stildəki bütün simvol qatlarında `text-field = coalesce(name:az, name)` (default `name:en` əvəzinə) |
| Atribusiya | `© OpenStreetMap contributors` və `© OpenFreeMap` (açıq, yığılmamış atribusiya kontrolu) |

İzahlar API-də siyahı kimi gəlir; frontend onları açar sözlərlə (metro/avtobus, məktəb/bağça, market/aptek/poliklinika, park/NDVI, magistral/dəmiryolu, temperatur) komponentlərə bölür.

## İşə salma

API (repo kökündə):

```bash
uv run uvicorn api.main:app --port 8000
```

Frontend:

```bash
cd web
cp .env.example .env.local
npm install
npm run dev
```

Brauzerdə `http://localhost:3000`. Production build:

```bash
cd web && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run build && npm run start
```

`predev`/`prebuild` skripti `maplibre-gl-worker.mjs`-i `public/maplibre/`-ə kopyalayır və `maplibregl.setWorkerUrl` onu göstərir. Səbəb: MapLibre 6 worker-i `import.meta.url`-ə nisbətən axtarır, Turbopack bundle-ında isə bu yol işləmir ("Worker failed to load"). Fayl `.gitignore`-dadır, hər build-də paket versiyası ilə yenidən kopyalanır.

Deploy (Vercel, Root Directory `web`) zamanı `NEXT_PUBLIC_API_URL` Railway API ünvanı olmalıdır. Dəyişən yoxdursa, `next build` xəta ilə dayanır (`next.config.ts`). API tərəfində `CORS_ORIGINS` Vercel domenini daxil etməlidir. Ətraflı: `docs/10-deploy.md`.

## Test

API (8000) və `npm run start` (3000) işləyərkən:

```bash
cd web && npm run e2e
```

Ssenari (Playwright, Chromium) 45 yoxlama edir. Bunlara düstur mətni, slayder hədləri və default çəkilərin `GET /` config-i ilə eyniliyi, eləcə də hexagon qatının açıb-bağlanması daxildir: visibility, leqenda, söndürülü halda `/hexes` sorğusunun olmaması, klik və axtarış, URL/localStorage, səhifənin yenilənməsi, `H` qısayolu və mobil düymə:

1. Səhifə açılır, `/hexes` yüklənir, atribusiya və leqenda görünür.
2. "Nerimanov" (diakritiksiz) yazılır → autocomplete "Nərimanov rayonu" qaytarır → seçilir → `/score` → kart açılır, 6 komponent, mənbə və tarix var.
3. Nəqliyyat çəkisi 0, yaşıllıq 60 edilir → `/score` və `/hexes` yeni çəkilərlə çağırılır, URL yenilənir, yekun bal 75 → 68 dəyişir, nəqliyyat komponenti solğunlaşır.
4. URL yeni səhifədə açılır → slayderlər bərpa olunur; "Default-a qaytar" URL-dən çəkiləri silir.
5. Müqayisə: əvvəlki nöqtə A, axtarışla B seçilir → `/compare` və yan-yana kart.
6. Mobil (iPhone 13): "Yasamal" axtarışı → kart ekranın altına yapışan tam enli paneldir; seçimdən sonra autocomplete bağlanır.
7. Brauzerdə JS xətası yoxdur.

`npm run build` xətasız keçir, `npx eslint .` təmizdir.

Screenshot-lar:

- [01-desktop-card-weights.png](08-frontend/01-desktop-card-weights.png) — desktop: Nərimanov kartı, dəyişdirilmiş çəkilər (nəqliyyat 0, yaşıllıq 60), seçilmiş hexagon
- [02-mobile-bottom-sheet.png](08-frontend/02-mobile-bottom-sheet.png) — mobil: Yasamal, aşağıdan çıxan bal kartı
- [03-hexes-off.png](08-frontend/03-hexes-off.png) — hexagon qatı söndürülüb: fon xəritəsi, seçilmiş hexagonun konturu və bal kartı

## Qeydlər və məhdudiyyətlər

- Axtarış nəticəsindəki bal default çəkilərlədir; kart açılanda cari çəkilərlə yenidən hesablanır.
- Mərkəzdə `place` (ən yaxın yaşayış məntəqəsi) adı çaşdıra bilər (06-final), ona görə kartda rayon məlum olanda yalnız rayon göstərilir.
- OpenFreeMap stilində `highway-shield-*` filtrlərinə aid konsol xəbərdarlıqları stilin özündəndir, işə təsir etmir.
- Mobil paneldə qutu kölgəsi istifadə olunmur: headless Chromium-da WebGL kətanı üzərində kompozisiya xətası yaradırdı.

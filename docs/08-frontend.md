# 8. Frontend

`web/` qovluğunda Next.js 16 (App Router, TypeScript, Tailwind 4) tətbiqi. Xəritə MapLibre GL 6, fon OpenFreeMap stilləri: açıq temada `positron`, tünd temada `dark`. Bütün data 7-ci mərhələnin FastAPI-sindən gəlir; API ünvanı `NEXT_PUBLIC_API_URL` dəyişənidir (build zamanı bundle-a yazılır).

![Desktop, açıq tema](08-frontend/desktop-light.png)

## Struktur

```
web/src/
  styles/tokens.css        dizayn tokenləri: rənglər (açıq/tünd), 4 px boşluq şkalası, radius, kölgə, şrift ölçüləri, z-index, animasiya müddətləri
  styles/tokens.ts         JS tərəfi üçün eyni dəyərlər: viridis, xəritə stilləri, theme-color, PNG kart rəngləri
  app/layout.tsx           lang="az", Inter (next/font), metadata, OG/Twitter, viewport, tema skripti (flash-sız)
  app/page.tsx             statik ana səhifə: AppShell skeleton + <App/>
  app/yer/page.tsx         paylaşılan link marşrutu: yerin adı və balı ilə dinamik title/OG
  app/haqqinda/page.tsx    Haqqında və metodologiya
  app/not-found.tsx        404
  app/api/card/route.tsx   bal kartının PNG şəkli (next/og) — OG şəkli və "PNG yüklə"
  app/manifest.ts, robots.ts, sitemap.ts, icon.svg, apple-icon.png, favicon.ico
  components/App.tsx       vəziyyət, URL sinxronu, qısayollar, server oyanma axını
  components/MapView.tsx   MapLibre: tema stili, hexagon qatları, hover tooltip, seçilmiş hexagon, kontrollar
  components/Panel.tsx     desktop yan panel / mobil bottom sheet (peek, yarım, tam)
  components/ScoreCard.tsx, Gauge.tsx, InfoPopover.tsx, SavedPanel.tsx
  components/CompareCard.tsx, Radar.tsx
  components/WeightPanel.tsx, SearchBox.tsx, KindIcon.tsx, SampleSearches.tsx
  components/WakeScreen.tsx, StateMessage.tsx, Skeleton.tsx, AppShell.tsx
  components/Onboarding.tsx, ShortcutsDialog.tsx, Dialog.tsx, ThemeSwitcher.tsx, Footer.tsx, PwaRegister.tsx
  lib/                     api, hexCache, search, share, saved, storage, theme, toast, explain, compare, cardImage, site
public/sw.js, offline.html, icons/
scripts/check-contrast.mjs   token cütlərinin WCAG kontrast yoxlaması
e2e/main-flow.cjs            Playwright ssenariləri + screenshot-lar
e2e/a11y.cjs                 axe-core yoxlaması
```

## Funksiyalar

| Bölmə | Həll |
|---|---|
| Dizayn sistemi | Bütün rənglər `tokens.css`-dədir; Tailwind-in standart palitrası `@theme`-də sıfırlanıb, ona görə komponentlərdə sabit rəng kodu yoxdur (`bg-surface`, `text-fg-muted`, `z-(--z-panel)` və s.). Şrift Inter (latin-ext: ə, ğ, ı, ş, ç, ö, ü), rəqəmlər `tabular-nums`. Bal rəngləri viridis şkalasındandır; bal mətninin rəngi fona görə qara/ağ seçilir (kontrast ≥ 4.5). `npm run check:contrast` bütün token cütlərini hər iki temada yoxlayır |
| Tema | Sistem (default), Açıq, Tünd. Seçim `localStorage`-də (`mehelle-bali:theme`); `<head>`-dəki kiçik skript `data-theme`-i render-dən əvvəl qoyur, flash yoxdur. Xəritə `setStyle` ilə positron ↔ dark keçir, qatlar `style.load`-da yenidən əlavə olunur, etiketlər `name:az`. Tünd fonda hexagon şəffaflığı və konturu ayrıca tokenlərdir. `prefers-contrast: more` dəstəklənir |
| Yüklənmə və xətalar | `/health` 2.5 s-də cavab verməsə "Server oyanır, bir dəqiqəyə hazır olacaq" ekranı və irəliləyiş zolağı; hazır olanda avtomatik davam edir və "Server hazırdır" bildirişi. Kart, axtarış və xəritə qatı üçün skeleton. Şəbəkə xətası, əhatədən kənar nöqtə və yaşayış olmayan ərazi üçün ayrıca mesaj + "Yenidən cəhd et". Toast bildirişləri `aria-live` regionlarındadır |
| Onboarding | İlk girişdə 3 addımlı, bağlana bilən izah (bir dəfə). Boş vəziyyətdə "28 May", "Nərimanov", "Xırdalan" düymələri. `/haqqinda`: hesablama, komponentlər, cari çəkilər (API-dən canlı), mənbələr, lisenziyalar, məhdudiyyətlər, yenilənmə tarixi |
| Axtarış | ↑↓, Enter, Esc, "/" qısayolu; tip ikonu (rayon, metro, məhəllə, küçə, obyekt); uyğun hissə `<mark>` ilə; son 5 axtarış boş inputda, tək-tək və ya hamısı silinir (Delete); debounce və `AbortController` |
| Xəritə | "Mənim yerim" (icazə rədd ediləndə izah), hover tooltip (bal + ən güclü/zəif komponent, yalnız siçanla), seçilmiş hexagon halo + kontur, yumşaq `flyTo` (`prefers-reduced-motion`-da `jumpTo`), zoom, kompas, miqyas xətti, hər iki temada oxunaqlı atribusiya, hexagon toggle (`H`) |
| Yer adı | Kartın başlığı dəqiq yerdir. Axtarışdan gələndə seçilmiş nəticənin adı (`Avtovağzal`, `Mir Cəlal küç. 12`), alt sətirdə `məhəllə/qəsəbə · rayon · Bakı`. Ad URL-də `ad=` ilə saxlanılır, paylaşılan `/yer` linki, səhifə başlığı, OG şəkli və PNG kartı da onu göstərir. Xəritəyə klikdə API-nin `place` obyekti (lokal reverse geocoding, 07-api): 40 m-də bina/POI/metro, 60 m-də ünvan, 100 m-də küçə (`… yaxınlığı`), sonra məhəllə, ən sonda rayon. 30 m-dən uzaq bina/ünvan üçün başlığın yanında `~N m`. Ən yaxın metronun adı və piyada dəqiqəsi xülasənin altında. Saxlanılanların standart adı və alt sətri, müqayisə sütunlarının başlığı və radar seriyaları da eyni adı istifadə edir. Axtarış nəticəsinin alt sətrində məhəllə də görünür. Alt sətirdə region sabit yazılmır: API onu geoBoundaries sərhədindən nöqtə üzrə təyin edir (07-api, Region); başlıq alt sətirdə təkrarlanmır. Alt sətir kəsilmir: uzun olanda `·` ayırıcısından sonra növbəti sətrə keçir (ayırıcı əvvəlki hissə ilə bölünməyən boşluqla bağlıdır) |
| Bal kartı | Dairəvi göstərici, bir cümləlik xülasə, hər komponentdə ⓘ popover, "təxmini" və "data yoxdur" izahları, Paylaş (Web Share API / kopyala; link `/yer?lat&lon&w_*&ad`), PNG yüklə, Saxlanılanlar (ad vermək mümkün, `localStorage`) |
| Çəkilər | Profillər API-dən (`GET /` → `config.profiles`): Balanslı, Ailə, Avtomobilsiz, Sakit həyat; seçiləndə slayderlər animasiya ilə dəyişir. Faiz cəmi və rəngli pay zolağı; xəritə və kart canlı yenilənir |
| Müqayisə | 3 yerə qədər, yan-yana sütunlar, hər komponentdə qalib vurğulanır (fona əlavə olaraq ulduz işarəsi və ekran oxuyucu üçün "qalib"), SVG radar, müqayisə linki (`cmp=`) |
| Mobil | Bottom sheet: peek / yarım / tam, sürüşdürmə jesti, aşağı çəkib bağlama. Toxunma hədəfləri ≥ 44 px, `safe-area-inset`, `interactive-widget=resizes-content` ilə klaviatura açılanda axtarış yerində qalır |
| Əlçatanlıq | Görünən focus ring, "Axtarışa keç" linki, azərbaycanca `aria-label`-lər, kartın xülasəsi ekran oxuyucu üçün `aria-live`-da, `prefers-reduced-motion`, `prefers-contrast`. `npm run a11y`: axe-core 6 vəziyyət × 2 tema × desktop/mobil |
| SEO, PWA | title/description azərbaycanca, `lang="az"`, canonical, dinamik OG şəkli (`/api/card`), favicon dəsti, apple-touch-icon, manifest, service worker, offline "İnternet yoxdur" səhifəsi, robots.txt, sitemap.xml |
| Performans | MapLibre və ağır komponentlər `next/dynamic`, statik ana səhifə, `/hexes` client cache (bbox 0.02°-yə yuvarlaqlaşdırılır, LRU), API gzip. İlk girişdə onboarding açıq olanda xəritə yüklənmir. Hesabat: [08-frontend/lighthouse.md](08-frontend/lighthouse.md) |
| Peyk fonu | Xəritənin sol aşağı küncündə (mobildə sağda, alətlər sırasının altında) "Xəritə / Peyk" açarı, qısayol `B`. "Peyk" Esri World Imagery-dir: World Imagery map tile service, `https://ibasemaps-api.arcgis.com/arcgis/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}?token=…`, 256 px raster, maxzoom 19 (Static Basemap Tiles-ın `arcgis/imagery/static/tile` yolu production-da 404 qaytarırdı). Açar `NEXT_PUBLIC_ARCGIS_KEY`-dən gəlir; yoxdursa düymə göstərilmir, `?base=sat` nəzərə alınmır və heç bir sorğu getmir. Raster mənbə yalnız "Peyk" seçiləndə əlavə olunur (lazy). Etiketlər: OpenFreeMap `dark` stilinin yalnız simvol qatları (`name:az`) peykin üstündə, ağ mətn + qara halo; qalan qatlar gizlədilir. Peykdə hexagon şəffaflığı 0.45, kontur nazik və ağdır, seçilmiş hexagon ağ xətt + qara halo; hexagon toggle işləyir. Seçim URL-də (`?base=sat`) və `localStorage`-də (`mehelle-bali:basemap`). Atribusiya: "Powered by Esri \| Source: Esri, Maxar, Earthstar Geographics" və "© OpenStreetMap contributors" |
| Mikro detallar | Düymələrdə hover/active/disabled, 150–200 ms keçidlər; "?" ilə qısayollar pəncərəsi; footer (Haqqında, Data mənbələri, © Yusif Rustamli); 404 səhifəsi |

### Klaviatura qısayolları

`/` axtarış · `?` qısayollar · `B` fon (açar varsa) · `H` hexagonlar · `W` çəkilər · `C` müqayisə · `S` saxlanılanlar · `L` mənim yerim · `Esc` bağla · xəritə fokusda: `Enter` mərkəzi seç, `+`/`−`, oxlar.

### localStorage açarları

`mehelle-bali:theme`, `:basemap`, `:hexes`, `:onboarded`, `:recent-searches`, `:saved`. Şəxsi data serverə göndərilmir.

## İşə salma

API (repo kökündə):

```bash
uv run uvicorn api.main:app --port 8000
```

Frontend:

```bash
cd web && cp .env.example .env.local && npm install && npm run dev
```

Production build:

```bash
cd web && npm run build && npm run start
```

`predev`/`prebuild` skripti `maplibre-gl-worker.mjs`-i `public/maplibre/`-ə kopyalayır (Turbopack bundle-ında MapLibre 6 worker-i `import.meta.url` ilə tapılmır).

Deploy (Vercel, Root Directory `web`): `NEXT_PUBLIC_API_URL` məcburidir. `NEXT_PUBLIC_SITE_URL` isteğe bağlıdır: verilməsə canonical və OG linkləri üçün Vercel-in `VERCEL_PROJECT_PRODUCTION_URL` dəyişəni götürülür. Ətraflı: `docs/10-deploy.md`.

## Yoxlama

API (8000) və `npm run start` (3000) işləyərkən:

```bash
cd web && npm run e2e
```

```bash
cd web && npm run a11y
```

Nəticələr (2026-12-20):

- `npm run build` və `npm run lint` xətasız, `tsc --noEmit` təmiz, API `pytest` 73/73.
- `npm run e2e`: açarsız build-də 73 yoxlama keçir (screenshot-suz 69):
  - axtarış: "/" fokus, nəticələr, vurğulama, tip, ↓/Enter, son axtarışlar, Esc
  - kart: bal, xülasə, 6 komponent, ⓘ popover, saxlanılanlar
  - paylaşma: link kopyalanır, eyni yeri açır, dinamik OG şəkli PNG qaytarır
  - yer adı: Avtovağzal axtarışı → başlıq `Avtovağzal`, alt sətir, `ad=` URL-də, metro sətri, paylaşılan link, `/yer` başlığı və OG şəkli, saxlanılanlar; 28 May metrosu yanında klik → `28 May`; yaşayış məhəlləsində klik → ünvan/küçə/məhəllə + `~N m`; heç nə tapılmasa `Yasamal rayonu`; müqayisə sütunlarında dəqiq ad
  - region: Hökməli, Xırdalan, Masazır axtarışı → alt sətir `… Abşeron rayonu` (`Bakı` yoxdur, başlıq təkrarlanmır); Xırdalanın `/yer` linki, OG şəkli və Saxlanılanlarda eyni alt sətir; 28 May → `Nəsimi rayonu · Bakı`; Avtovağzal → `… Binəqədi rayonu · Bakı`
  - alt sətir: ən uzun ad (`Yeni Müşfiqabad qəsəbəsi · Binəqədi rayonu · Bakı`) desktop və iPhone 13-də tam görünür, ellipsis yoxdur, mobildə 2 sətrə keçir
  - toggle: hexagon düyməsi, localStorage, `H`
  - tema: sistem → tünd (xəritə `dark` stilinə keçir) → reload-da qalır → sistem
  - müqayisə: 3 sütun, qaliblər, radar, 4-cü yerə bildiriş, link 3 yeri bərpa edir, silmə
  - mobil: bottom sheet yarım → tam → kiçilmə → bağlama, 44 px-dən kiçik hədəf yoxdur
  - fon: açar yoxdursa "Peyk" düyməsi gizlidir, `?base=sat` nəzərə alınmır, peyk sorğusu getmir
  - JS xətası yoxdur
- `E2E_ARCGIS=1 npm run e2e` (build `NEXT_PUBLIC_ARCGIS_KEY=<test dəyəri>` ilə): peyk ssenarisi də işləyir. Cloud mühitində real açar olmadığı üçün tile sorğuları Playwright-da yerli şəkillə əvəz olunur. Yoxlanılanlar: "Peyk" seçilməyənə qədər sorğu yoxdur, tile URL formatı, hexagon şəffaflığı 0.62 → 0.45, Esri və OSM atribusiyası, `?base=sat`, localStorage, peykdə hexagon toggle, `B` qısayolu. Hamısı keçir (screenshot-suz 80 yoxlama). Real Esri şəkilləri ilə görünüş yalnız açarlı Vercel production-da yoxlana bilər
- `npm run a11y`: 24 vəziyyətin hamısında 0 pozuntu (critical, serious, moderate).
- `npm run check:contrast`: bütün token cütləri hər iki temada WCAG AA.
- Lighthouse (mobil): bax [08-frontend/lighthouse.md](08-frontend/lighthouse.md). İlk girişdə 96 / 100 / 100 / 100; təkrar girişdə Performance 65-dir (headless brauzerdə WebGL proqram səviyyəsində işlədiyi üçün TBT yüksəkdir), hədəf 85 bu halda əldə olunmayıb.

Screenshot-lar (`npm run e2e` yaradır):

| | Açıq | Tünd |
|---|---|---|
| Desktop | [desktop-light.png](08-frontend/desktop-light.png) | [desktop-dark.png](08-frontend/desktop-dark.png) |
| Mobil | [mobile-light.png](08-frontend/mobile-light.png) | [mobile-dark.png](08-frontend/mobile-dark.png) |

## Qeydlər və məhdudiyyətlər

- Axtarış nəticəsindəki bal default çəkilərlədir; kart açılanda cari çəkilərlə yenidən hesablanır.
- Klik nöqtəsinin adı OSM-in doluluğundan asılıdır: adlı küçə 100 m-dən uzaqdırsa və nöqtə heç bir məhəllə/qəsəbə daxilində deyilsə, başlıq rayon adına qayıdır.
- OpenFreeMap stilində `highway-shield-*` filtrlərinə aid konsol xəbərdarlıqları stilin özündəndir.
- Service worker yalnız production build-də qeydiyyatdan keçir.

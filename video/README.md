# Məhəllə Balı — tanıtım videosu

Remotion (React) layihəsi. Əsas tətbiqdən (web/, api/, pipeline/) asılı deyil, yalnız `web/src/styles/tokens.ts` rəng tokenlərini oxuyur.

## Versiyalar

| Kompozisiya | Ölçü | Müddət | Fayl |
|---|---|---|---|
| Horizontal | 1920×1080 | 45 san | `out/mehelle-bali-1920x1080.mp4` |
| Vertical | 1080×1920 | 30 san | `out/mehelle-bali-1080x1920.mp4` |

30 fps, H.264, yuv420p. Subtitrlər: `subtitles/*.srt` (render zamanı `out/`-a da yazılır).

## Əmrlər

```bash
cd video
npm install
npm run data       # hexagon, sərhəd, bal kartı və müqayisə datası → src/data/*.json
npm run capture    # production saytından UI kadrları → public/ui/*.jpg
npm run studio     # Remotion Studio ilə önizləmə
npm run stills     # hər səhnədən 1 PNG → preview/
npm run render     # hər iki MP4 → out/ (yalnız birini: npm run render -- Vertical)
npm run srt        # yalnız subtitrlər
```

## Struktur

- `src/config.ts` — rəng, şrift, easing, səhnə müddətləri və bütün mətnlər
- `src/scenes/` — hər səhnə ayrıca komponent
- `src/components/` — hexagon xəritəsi (SVG), bal kartı, cihaz çərçivələri
- `scripts/` — data ixracı, ekran görüntüləri, render, kadrlar, SRT

## Musiqi

`public/music.mp3` faylı varsa avtomatik qoşulur (yumşaq fade in/out), yoxdursa video səssiz render olunur.

## Brauzer

Render sistemdəki Chromium headless shell ilə işləyir. Başqa yol lazımdırsa: `REMOTION_BROWSER=/path/to/chrome npm run render`.

## Data

- Hexagonlar: `data/processed/06_final.parquet` (6 893 yaşayış hexagonu)
- Sərhəd: geoBoundaries ADM2
- Xəritə: © OpenStreetMap contributors; peyk fonu: Esri, Maxar, Earthstar Geographics

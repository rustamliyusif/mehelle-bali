# Məhəllə Balı

Bakı, Abşeron və Sumqayıt üçün ünvana 0–100 arası şəffaf məhəllə balı. Mənzil elanında adətən qiymət, otaq sayı və şəkillər olur. Əsas suallara isə cavab yoxdur: metroya piyada neçə dəqiqədir, məktəb, bağça və market haradadır, küçə səs-küylüdürmü, yayda nə qədər isti olur. Məhəllə Balı bu sualları açıq datadan (OpenStreetMap və peyk görüntüləri) ölçür və hər komponentin necə alındığını izah edir.

![Bal kartı, çəki slayderləri və hexagon xəritəsi](docs/08-frontend/01-desktop-card-weights.png)

## Necə işləyir

1. **Grid.** Bakı, Abşeron və Sumqayıt Uber H3 hexagonlarına (resolution 10, ~0.016 km²) bölünür: ~259 min hexagon, onlardan ~50 mini bal alan yaşayış ərazisidir (dəqiq say: [docs/26-sumqayit.md](docs/26-sumqayit.md)). Xəritə uzaq zoom-da resolution 9 ortalamasını göstərir. Bal yalnız yaşayış hexagonlarına verilir və əvvəlcədən hesablanır.
2. **Piyada əlçatanlıq.** OSM piyada şəbəkəsi üzərində hər hexagon mərkəzindən metro, avtobus dayanacağı, məktəb, bağça, market, aptek, poliklinika və parka qədər piyada vaxtı hesablanır (multi-source Dijkstra, düz yolda 4.8 km/s, yoxuşda Tobler funksiyası ilə yavaşlayır).
3. **Komponentlər** (hər biri 0–100):

   | Komponent | Default çəki | Necə hesablanır |
   |---|---:|---|
   | Nəqliyyat | 25 | metro və avtobusa piyada vaxt, `100 × exp(−t/τ)`; metrosuz ərazidə avtobus × 0.8 |
   | Təhsil | 20 | məktəb və bağçaya vaxt (60%) + 15 dəqiqədə say, `100 × (1 − exp(−n/k))` (40%) |
   | Gündəlik ehtiyac | 20 | market, aptek (vaxt + say), poliklinika (vaxt) |
   | Yaşıllıq | 15 | ≥0.5 ha parka vaxt (60%) + Sentinel-2 NDVI (40%) |
   | Səs-küy | 10 | magistral, əsas küçə və dəmiryoluna məsafə, `100 × (1 − exp(−d/τ))`, ən pis mənbə |
   | İstilik | 10 | Landsat 8/9 yay səth temperaturu (LST) |

4. **Yekun bal** = 80% çəkili ortalama + 20% ən zəif iki komponentin ortalaması. Beləcə bir pis komponent (məsələn, prospektin kənarı) balı hiss olunacaq qədər aşağı salır. Çəkiləri istifadəçi slayderlərlə dəyişə bilir. Data olmayan komponentin çəkisi qalanlara paylanır.
5. **İzah.** Hər hexagonun kartında "metroya 7 dəq piyada", "15 dəqiqədə 8 məktəb, 2 bağça" kimi sətirlər, data mənbəyi, hesablama tarixi və etibarlılıq səviyyəsi göstərilir. Etibarlılıq OSM-in həmin ərazidə nə qədər dolu olduğunu bildirir.
6. **Yer adı.** Kartın başlığı rayon adı deyil, dəqiq yerdir: axtarışdan gələndə seçilmiş nəticənin adı, xəritəyə klikdə isə lokal reverse geocoding (40 m-də adlı bina/POI/metro, 60 m-də ünvan, 100 m-də küçə, sonra məhəllə/qəsəbə, ən sonda rayon). Məhəllə adı əvvəlcə nöqtəni əhatə edən OSM konturundan, kontur yoxdursa ən yaxın mərkəzdən götürülür. Alt sətirdə region geoBoundaries sərhədindən nöqtə üzrə təyin olunur: Bakıda `məhəllə · X rayonu · Bakı`, Abşeronda `məhəllə · Abşeron rayonu`, Sumqayıtda `məhəllə · Sumqayıt`. Xarici geocoding servisi istifadə olunmur.

Bütün parametrlər (τ, k, çəkilər, zəif komponent payı) `pipeline/config.yaml`-dadır. `pipeline/12_static.py` onları `web/public/data/manifest.json`-a ixrac edir, frontend oradan oxuyur (API rejimində `GET /`).

Mərhələlər və nəticələr `docs/`-dadır: data auditi (01), H3 grid (02), əlçatanlıq (03), komponentlər (04), peyk qatları (05), yekun bal (06), API (07), frontend (08), validasiya (09), deploy (10), Overture (11), statik rejim (12), res 10 (13), canlı sayt düzəlişləri (14), uyğun yer süzgəci (15), məhəllə səhifələri (16), əlavə data və simulyasiya (17), yeni obyektlər və yoxuşla balın yenilənməsi (18), köhnə linklər və Maştağa yoxlaması (19), metro girişləri (20), istilik, məktəb və səs-küy hesabatı (21), qeyri-yaşayış hexagonları (24), dondurulmuş düstur v1.0 (25).

## Struktur

```
pipeline/   Python data pipeline (01–13), config.yaml
api/        FastAPI: /score, /hex/{h3_id}, /compare, /hexes, /search, /health, / (ehtiyat rejim)
web/        Next.js + MapLibre GL frontend; public/data (statik ballar), server-data (axtarış və yer adı)
data/       yerli data (git-də yalnız data/processed/06_final.parquet, search_index.parquet, reverse_index.parquet və regions.geojson)
docs/       mərhələ hesabatları
```

## Lokal işə salma

Tələblər: [uv](https://docs.astral.sh/uv/), Node.js ≥ 20.9.

Default rejim statikdir: frontend üçün API lazım deyil, aşağıdakı "Frontend" əmri kifayətdir. API yalnız `NEXT_PUBLIC_DATA_MODE=api` rejimi və testlər üçündür (repo kökündə; lazım olan data faylları git-dədir):

```bash
uv sync
```

```bash
uv run uvicorn api.main:app --port 8000
```

Frontend:

```bash
cd web && cp .env.example .env.local && npm install && npm run dev
```

Brauzerdə `http://localhost:3000` açın.

Testlər:

```bash
uv run pytest
```

```bash
cd web && npm run build && npm run start
```

```bash
cd web && npm run e2e
```

e2e testi frontend-in `:3000`-da işlədiyini gözləyir və backend-ə (onrender.com, `:8000`) gedən sorğuları bloklayır. API rejimində build üçün: `E2E_DATA_MODE=api`.

Pipeline-ı sıfırdan işlətmək üçün skriptlər `pipeline/01_fetch_osm.py`-dan `pipeline/09_validation.py`-a qədər, sonra məhəllə təqsimatı üçün `pipeline/10_places.py`, sonda isə saytın statik faylları üçün `pipeline/12_static.py` işlədilir (`uv run python pipeline/<skript>.py`). Xam data `data/raw`-a yüklənir və git-ə düşmür.

Deploy (Railway + Vercel): `docs/10-deploy.md`.

## Data mənbələri və lisenziyalar

| Mənbə | Nə üçün | Lisenziya / atribusiya |
|---|---|---|
| [OpenStreetMap](https://www.openstreetmap.org/copyright) (Geofabrik `azerbaijan-latest`, ehtiyat: BBBike Baku extract) | yollar, binalar, metro, məktəb, market, park və s.; Sumqayıtın inzibati sərhədi | © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). Hesablanmış ballar OSM-dən törəmə verilənlər bazasıdır və ODbL şərtlərinə tabedir. |
| [Overture Maps Foundation](https://overturemaps.org/) places | OSM-də olmayan məktəb, bağça, market, aptek, poliklinika, park, metro və avtobus POI-ləri | [CDLA-Permissive 2.0](https://cdla.dev/permissive-2-0/), © Overture Maps Foundation. Bakı üzrə mənbələr: Meta, Microsoft, Uberall və b.; Foursquare qeydləri [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0), AllThePlaces qeydləri [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) ([atribusiya](https://docs.overturemaps.org/attribution/)) |
| [Overture Maps Foundation](https://overturemaps.org/) buildings | OSM-də çəkilməmiş binalar: yaşayış maskası və etibarlılıq | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/), © Overture Maps Foundation, © OpenStreetMap contributors. Bakı üzrə mənbələr: OpenStreetMap, Microsoft ML Buildings ([atribusiya](https://docs.overturemaps.org/attribution/)) |
| [opendata.az](https://opendata.az): Elm və Təhsil Nazirliyi | Rəsmi məktəb və bağça siyahıları | CC0 |
| [opendata.az](https://opendata.az): Ekologiya və Təbii Sərvətlər Nazirliyi | Rəsmi siyahı ilə təsdiqlənən məktəb, bağça və poliklinikaların koordinatı | CC BY |
| [Copernicus DEM GLO-90](https://dataspace.copernicus.eu/) | Yoxuşa görə piyada vaxtı (yoxlama: SRTM 30 m) | © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved |
| [Meta/WRI Canopy Height v2](https://registry.opendata.aws/dataforgood-fb-forestsv2) | «Ağac örtüyü» qatı, bala daxil deyil | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| [geoBoundaries](https://www.geoboundaries.org/) gbOpen AZE ADM2 | Bakı və Abşeron sərhədi | geoBoundaries layihəsi ümumilikdə [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) altındadır. İstifadə olunan AZE ADM2 faylının metadatası (mənbə: Wikipedia) isə [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) göstərir, bu fayl üçün o tətbiq olunur. |
| Copernicus Sentinel-2 L2A (Microsoft Planetary Computer vasitəsilə) | NDVI, yaşıllıq | Copernicus Sentinel data, pulsuz və açıq istifadə: "Contains modified Copernicus Sentinel data 2025–2026" |
| USGS Landsat 8/9 Collection 2 Level-2 (Microsoft Planetary Computer vasitəsilə) | yay səth temperaturu | ictimai mülkiyyət (public domain): "Landsat imagery courtesy of the U.S. Geological Survey" |
| [OpenFreeMap](https://openfreemap.org/) / OpenMapTiles | fon xəritəsi | © OpenFreeMap, © OpenMapTiles, data © OpenStreetMap contributors |

Hər xəritədə "© OpenStreetMap contributors" atribusiyası göstərilir. Şəxsi data toplanmır, ünvan sorğuları saxlanmır.

## Məhdudiyyətlər

- MVP yalnız Bakı, Abşeron və Sumqayıt üçündür.
- Sumqayıtda metro yoxdur: nəqliyyat balı avtobus dayanacağına görə hesablanır. Sənaye zonasına məsafə məlumat kimi göstərilir, bala daxil deyil; hava keyfiyyəti ölçülmür.
- Bal OSM-in dolğunluğundan asılıdır: xəritələnməmiş məktəb və ya market balı aşağı salır. Ona görə hər balın yanında etibarlılıq səviyyəsi göstərilir.
- Səs-küy ölçülmür, yollara məsafə ilə qiymətləndirilir. İstilik hava yox, səth temperaturudur.

Ətraflı: `docs/09-validation.md`.

# 10 — Deploy hazırlığı (Railway + Vercel)

> **Cari vəziyyət (2026-12-22):** sayt default olaraq statik rejimdə işləyir və backend-ə sorğu göndərmir ([12-static.md](12-static.md)). `NEXT_PUBLIC_API_URL` yalnız `NEXT_PUBLIC_DATA_MODE=api` olanda lazımdır. Aşağıdakı backend təlimatı bu ehtiyat rejim üçündür.

Deploy edilməyib. Bu sənəd API-ni Railway-də, frontend-i Vercel-də GitHub ilə qoşmaq üçün addımları verir. Hər iki servis `main` branch-ə push olunanda avtomatik yenidən deploy edir.

```
Brauzer ──► Vercel (web/, Next.js) ──► NEXT_PUBLIC_API_URL ──► Railway (Dockerfile, FastAPI)
                                                                   └─ CORS_ORIGINS: Vercel domeni
```

## 1. Repo-dakı hazırlıq

| Fayl | Nə edir |
|---|---|
| `Dockerfile` | `python:3.12-slim` + `uv 0.11.32` (lokal `uv.lock`-u yaradan versiya). `uv sync --frozen --no-default-groups --no-install-project` yalnız API asılılıqlarını quraşdırır: fastapi, uvicorn, pandas, pyarrow, h3, pyyaml, rapidfuzz. Pipeline qrupu (geopandas, osmnx, rasterio…) və dev qrupu (pytest) image-ə düşmür. Proses root olmayan `app` istifadəçisi ilə işləyir. `CMD` `PORT` env dəyişənini oxuyur (default 8000), `exec` ilə işə düşür ki, Railway-in dayandırma siqnalı uvicorn-a çatsın. |
| `.dockerignore` | Allowlist: build kontekstinə yalnız `pyproject.toml`, `uv.lock`, `.python-version`, `api/` (testlərsiz), `pipeline/config.yaml`, üç parquet faylı və `regions.geojson` düşür. |
| `railway.json` | Dockerfile builder, healthcheck `/health` (120 s), xətada yenidən başlatma (5 dəfə). `watchPatterns`: yalnız API ilə bağlı fayllar dəyişəndə yenidən build olunur, `web/` dəyişəndə yox. |
| `api/main.py` | `GET /health`: `{"status":"ok","version":…,"commit":…,"hexagons":…,"residential":…,"computed_at":…,"reverse_index":true,"reverse_rows":…,"data_files":[{"name","exists","size","sha256"}]}`. `commit` `RENDER_GIT_COMMIT`, `RAILWAY_GIT_COMMIT_SHA` və ya `GIT_COMMIT` env dəyişənindən götürülür (ilk 7 simvol), `sha256` faylın hash-inin ilk 12 simvoludur. Data faylı tapılmasa və ya `reverse_index.parquet` boş olsa, API köhnə formata qayıtmır: startup-da `ERROR mehelle_bali: Data faylları tapılmadı: …` loglanır və proses işə düşmür (healthcheck uğursuz olur). `CORS_ORIGINS` vergüllə ayrılmış siyahıdır, boşluqlar və sondakı `/` silinir. Boş və ya `*` olarsa, bütün origin-lərə icazə verilir. |
| `web/next.config.ts` | `next build` zamanı `NEXT_PUBLIC_API_URL` yoxlanır. Dəyişən yoxdursa, URL deyilsə və ya Vercel-də `https` deyilsə, build izahlı xəta ilə dayanır. |
| `web/package.json` | `engines.node >= 20.9` (Next.js 16 tələbi). |

### Dockerfile yoxlaması

Bu mühitdə Docker daemon yoxdur, ona görə image qurulmayıb. Əvəzində build addımları ayrıca təkrarlanıb:

1. **Kontekst.** Railway git klonundan build edir. Buna görə yalnız git-də izlənən fayllardan `.dockerignore` qaydaları ilə kontekst yığıldı. Bütün `COPY` mənbələri mövcuddur: `pyproject.toml`, `uv.lock`, `.python-version`, `api/`, `pipeline/config.yaml`, `data/processed/06_final.parquet`, `data/processed/search_index.parquet`, `data/processed/reverse_index.parquet`, `data/processed/regions.geojson`. Testlər, pipeline skriptləri, `web/` və `docs/` kontekstə düşmür.
2. **Base image-lər.** `python:3.12-slim` və `ghcr.io/astral-sh/uv:0.11.32` registry-də mövcuddur.
3. **Asılılıqlar.** `uv sync` eyni bayraqlar və env dəyişənləri ilə, təmiz Python 3.12-də işlədildi (`UV_PYTHON_DOWNLOADS=never`, yəni image-in öz Python-u). `--frozen` lock faylı ilə uyğun gəldi. `.venv` ~377 MB oldu, geopandas, osmnx və pytest quraşdırılmadı.
4. **İşə salma.** `CMD` boş mühitdə işlədildi (`PORT=8123`, `CORS_ORIGINS="https://mehelle.vercel.app, https://example.az"`). Nəticələr:
   - uvicorn 8123 portunda qalxdı;
   - `/health` və `/score` 200 qaytardı;
   - icazəli origin üçün `access-control-allow-origin` başlığı gəldi, başqa origin üçün gəlmədi, preflight (OPTIONS) 200 qaytardı;
   - RSS ~250 MB idi.

Data faylları (`06_final.parquet` 1.3 MB, `search_index.parquet` 2.0 MB, `reverse_index.parquet` 6.4 MB, `regions.geojson` 17 KB) git-dədir. Pipeline yenidən işlədilsə, bu dörd faylı commit etmək lazımdır. Railway push-dan sonra API-ni yeni data ilə yenidən build edəcək.

## 2. Railway (API)

1. railway.com → **New Project** → **Deploy from GitHub repo** → `rustamliyusif/mehelle-bali`. GitHub icazəsi istənsə, Railway GitHub App-ə bu repo üçün giriş verin.
2. Railway repo kökündəki `railway.json`-u oxuyur: builder **Dockerfile**, healthcheck `/health`. **Settings → Build**-də "Dockerfile" seçildiyini, **Root Directory**-nin boş olduğunu yoxlayın (repo kökü).
3. **Variables** bölməsi:

   | Dəyişən | Dəyər | Qeyd |
   |---|---|---|
   | `CORS_ORIGINS` | ilk deploy üçün `*`, Vercel domeni məlum olandan sonra `https://<vercel-layihə>.vercel.app` | Bir neçə domen vergüllə yazılır: `https://a.vercel.app,https://mehellebali.az`. `/` ilə bitə bilər, silinir. |
   | `PORT` | **yazmayın** | Railway özü təyin edir, Dockerfile onu oxuyur. |
   | `DATA_DIR`, `CONFIG_PATH` | **yazmayın** | Dockerfile-da təyin olunub (`/app/data/processed`, `/app/pipeline/config.yaml`). |

4. **Settings → Networking → Generate Domain.** Port soruşulsa, **Deploy Logs**-dakı `Uvicorn running on http://0.0.0.0:XXXX` sətrindəki portu yazın. Alınan ünvan `https://<ad>.up.railway.app` formasında olur. Onu saxlayın, Vercel-də lazımdır.
5. Deploy "Active" olanda yoxlayın: `curl https://<ad>.up.railway.app/health`.

## 3. Vercel (frontend)

1. vercel.com → **Add New… → Project** → GitHub-dan `rustamliyusif/mehelle-bali`-ni import edin.
2. **Root Directory: `web`** (Edit → `web` seçin). Framework Preset **Next.js** avtomatik tapılmalıdır. Build Command (`npm run build`), Install Command (`npm install`) və Output Directory default qalır. `prebuild` skripti MapLibre worker-ini `public/maplibre/`-ə özü kopyalayır.
3. **Environment Variables:**

   | Dəyişən | Dəyər | Mühit |
   |---|---|---|
   | `NEXT_PUBLIC_API_URL` | `https://<ad>.up.railway.app` (sonda `/` olmadan, mütləq `https`) | Production **və** Preview |
   | `NEXT_PUBLIC_ARCGIS_KEY` | ArcGIS Location Platform API açarı (isteğe bağlı, "Peyk" fonu üçün) | Production |

   Dəyər build zamanı brauzer koduna yazılır. Onu dəyişəndən sonra **Deployments → … → Redeploy** etmək lazımdır, yalnız env-i saxlamaq kifayət deyil. Dəyişən yoxdursa, build bu xəta ilə dayanır: `NEXT_PUBLIC_API_URL təyin edilməyib…`.
4. **Deploy.** Alınan domeni (`https://<layihə>.vercel.app`) Railway-də `CORS_ORIGINS`-ə yazın və Railway-də dəyişikliyi tətbiq edin (**Deploy**).
5. **Preview deploy-lar** (`https://<layihə>-<hash>-<komanda>.vercel.app`) hər dəfə başqa domen alır. Onların API-yə çıxışı üçün iki yol var: domeni `CORS_ORIGINS`-ə müvəqqəti əlavə etmək, ya da test müddətində `*` saxlamaq. API yalnız GET sorğuları qəbul edir və cookie istifadə etmir, ona görə `*` təhlükəsizlik baxımından risk yaratmır. Yalnız başqa saytların API-dən istifadəsini məhdudlaşdırmır.

## 4. Env dəyişənlərinin xülasəsi

| Harada | Dəyişən | Məcburi | Dəyər |
|---|---|---|---|
| Railway → Variables | `CORS_ORIGINS` | bəli (production) | Vercel domen(lər)i, vergüllə |
| Railway | `PORT` | avtomatik | Railway təyin edir |
| Vercel → Settings → Environment Variables | `NEXT_PUBLIC_API_URL` | bəli | Railway domeni, `https://…` |
| Vercel → Settings → Environment Variables | `NEXT_PUBLIC_ARCGIS_KEY` | xeyr | ArcGIS API açarı. Yoxdursa "Peyk" düyməsi gizlənir. Açar brauzer koduna yazılır, ona görə ArcGIS-də referrer məhdudiyyəti qoyulmalıdır: `https://mehelle-bali.vercel.app`, `http://localhost:3000`. Açarın icazəsində "Static basemap tiles" xidməti aktiv olmalıdır |
| Lokal `web/.env.local` | `NEXT_PUBLIC_API_URL` | bəli (`npm run build` üçün) | `http://localhost:8000` (`cp .env.example .env.local`) |

## 5. Deploy-dan sonra yoxlama siyahısı

`API=https://<ad>.up.railway.app` və `WEB=https://<layihə>.vercel.app` götürülür.

- [ ] **Health:**
  ```bash
  curl -s "$API/health"
  ```
  Gözlənilən: `{"status":"ok","hexagons":18121,"residential":6893,"computed_at":"…"}`.
- [ ] **/score nümunəsi** (Nərimanov metrosu):
  ```bash
  curl -s "$API/score?lat=40.4028&lon=49.8706"
  ```
  Gözlənilən: `"is_residential":true`, `"raion":"Nərimanov rayonu"`, `final_score` təxminən 77, 6 komponent, `weakest_penalty`, `sources`, `computed_at`.
- [ ] **Config:** `curl -s "$API/"` → `config.weights.default`, `config.weakest.share` `pipeline/config.yaml` ilə eynidir.
- [ ] **CORS başlığı:**
  ```bash
  curl -s -D - -o /dev/null -H "Origin: $WEB" "$API/health" | grep -i access-control-allow-origin
  ```
  Gözlənilən: `access-control-allow-origin: https://<layihə>.vercel.app` (və ya `*`).
- [ ] **Frontend xəritə açılır:** `$WEB` açılır, "Xəritə yüklənir…" yazısından sonra Bakı xəritəsi və rəngli hexagonlar görünür. Sağ altda "© OpenStreetMap contributors", sol altda leqenda var.
- [ ] **Axtarış və kart:** axtarışa "Nərimanov" yazın, nəticəni seçin. Bal kartı açılmalıdır: yekun bal, 6 komponent, "Zəif komponentlərə görə −X bal" sətri, mənbə və tarix.
- [ ] **Çəkilər və müqayisə:** slayderi dəyişəndə bal və xəritə yenilənir, URL-ə `w_*` yazılır. "Müqayisə et" iki nöqtəni yan-yana göstərir.
- [ ] **CORS xətası yoxdur:** DevTools → Console-da `blocked by CORS policy` və ya `Mixed Content` xətası olmamalıdır. Network-də `/`, `/hexes`, `/score` sorğuları 200 qaytarmalıdır.
- [ ] **Mobil:** telefonda kart aşağıdan panel kimi açılır.

### Tez-tez rast gəlinən problemlər

| Əlamət | Səbəb | Həll |
|---|---|---|
| Vercel build: `NEXT_PUBLIC_API_URL təyin edilməyib` | Env dəyişəni yoxdur və ya yalnız bir mühitə yazılıb | Production və Preview-a əlavə edin, Redeploy |
| Səhifədə "API ilə əlaqə alınmadı" | API işləmir, URL səhvdir və ya CORS bloklayır | `curl $API/health`, sonra Console-da xətaya baxın |
| Console: `blocked by CORS policy` | `CORS_ORIGINS`-də Vercel domeni yoxdur | Domeni dəqiq (`https://…`, `www` daxil) yazın, Railway-də Deploy |
| Railway healthcheck uğursuz | Proses qalxmayıb | Deploy Logs: parquet tapılmadısa, faylların git-də olduğunu yoxlayın (`git ls-files data/processed`) |
| Cavab köhnə formatdadır (`place` sadə string, `near_place` yoxdur) | Servis köhnə image/commit ilə işləyir | `/health`-də `commit` gözlənilən commit-dirmi, `version` `0.2.0`-dırmı, `reverse_index: true`-dırmı; deyilsə, son commit-i yenidən deploy edin (build cache-i təmizləyərək) |
| Köhnə ballar | Pipeline yenidən işlədilib, parquet commit edilməyib | `06_final.parquet`, `search_index.parquet`, `reverse_index.parquet` və `regions.geojson`-u commit edib push edin |

## 6. Məhdudiyyətlər

- Docker image bu mühitdə qurulmayıb, addımlar yuxarıdakı kimi ayrıca yoxlanıb. İlk Railway build-i Dockerfile-ın faktiki yoxlaması olacaq.
- API state saxlamır və data yaddaşda oxunur, ona görə PostGIS lazım deyil (07-api). Railway-də ayrıca baza servisi yaratmaq lazım deyil.
- Ünvan sorğuları saxlanmır. Railway və Vercel öz access loglarında IP saxlaya bilər, bunu servislərin parametrlərində yoxlamaq lazımdır.

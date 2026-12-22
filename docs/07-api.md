# 07 — API

FastAPI, PostGIS-siz. Startup-da `06_final.parquet`, `search_index.parquet`, `reverse_index.parquet` və `regions.geojson` yaddaşa yüklənir, sətirlər `h3_id` üzrə indekslənir. Grid-də 18,121 hexagon var, onlardan 6,893-ü yaşayış hexagonudur (9-cu mərhələdə maska gücləndirilib). Bütün endpointlər `GET`-dir. Avtomatik OpenAPI sənədi `/docs`-dadır.

## İşə salma

```bash
uv sync
uv run python pipeline/07_search_index.py
uv run python pipeline/08_reverse_index.py
uv run uvicorn api.main:app --reload
```

```bash
uv run pytest
```

Mühit dəyişənləri: `DATA_DIR` (default `data/processed`), `CONFIG_PATH` (default `pipeline/config.yaml`), `CORS_ORIGINS` (vergüllə ayrılmış siyahı, default `*`), `PORT` (Docker).

## Ümumi qaydalar

- **Çəkilər.** Bütün bal endpointləri (`/score`, `/hex`, `/compare`, `/hexes`, `/search`) isteğe bağlı `w_transport`, `w_education`, `w_daily`, `w_green`, `w_noise`, `w_heat` parametrlərini qəbul edir (0–100). Verilməyən çəki `config.yaml`-dakı default-u saxlayır. Çəkilər nisbidir və cəmi 100 olmaq məcburiyyətində deyil: cavabda `weights` faizlə normallaşdırılmış qiymətləri göstərir. Çəkilərin cəmi 0 olarsa, 422 qaytarılır.
- **Yekun bal.** `0.8 × çəkili ortalama + 0.2 × ən zəif iki komponentin ortalaması` (`final.weakest` config-də, `enabled: false` ilə adi çəkili ortalama qayıdır). Ən zəif komponentlər yalnız mövcud və çəkisi > 0 olan komponentlərdən seçilir. `weight_pct` çəkili ortalamadakı faktiki çəkini göstərir. `/score`, `/hex` və `/compare` cavabında `weighted_mean` (əlavədən əvvəlki çəkili ortalama), `weakest_penalty` (`weighted_mean − final_score`, ≥ 0) və `weakest_components` (ən zəif komponentlərin açarları) sahələri var. Bunlar istifadəçinin çəkiləri ilə hesablanır.
- **Data yoxdursa.** Komponent `null`-dursa, onun çəkisi qalanlara mütənasib paylanır. Bu halda `components[].available=false`, `weight_pct=0` olur və komponentin adı `missing_components`-ə yazılır.
- **Hexagon konturu.** `/score`, `/hex` və `/compare` cavabında `geometry` (GeoJSON Polygon) var. Frontend hexagon qatı söndürüləndə seçilmiş hexagonu bununla çəkir.
- **Yaşayış olmayan hexagon** 404 deyil, `200` qaytarır: `{"is_residential": false, "in_coverage": true, ...}`.
- **Əhatədən kənar nöqtə** üçün `in_coverage=false` qaytarılır, çünki grid hazırda BBBike kəsiyi ilə məhdudlaşır (02-h3-grid).
- **Yer adı.** `/score`, `/hex` və `/compare` cavabında `place` obyekti var: `{title, subtitle, kind, distance_m}`. Ad lokal reverse geocoding ilə seçilir (aşağıda). `near_place` hexagon mərkəzinə ən yaxın `place=*` obyektidir (əvvəlki `place` sətri), `neighbourhood` isə nöqtəni əhatə edən məhəllə/qəsəbədir.
- `null` sahələr cavablardan çıxarılır. Komponentin `score`-u `null`-dursa, o da cavabda görünmür, `available=false` qalır.
- **Sıxılma.** 1 KB-dan böyük cavablar `Accept-Encoding: gzip` olanda gzip ilə qaytarılır (`GZipMiddleware`); `/hexes` cavabı ~8 dəfə kiçilir (867 KB → 105 KB).
- Atribusiya `GET /`-dadır: © OpenStreetMap contributors (ODbL); Copernicus Sentinel-2; USGS Landsat; geoBoundaries (CC BY-SA 3.0).

## GET /

Servis haqqında məlumat və `config`: bal hesablamasının bütün parametrləri `pipeline/config.yaml`-dan. `weights` (default, min, max), `weakest` (enabled, n, share), `bus_factor`, `decay_tau_min`, `count_window_min`, `count_k`, `mix`, `noise_sources`, `park_min_area_ha`, `reliability`, `targets`. Frontend çəkiləri, slayder hədlərini və düstur mətnini buradan oxuyur. Config dəyişəndə frontend-i yenidən build etmək lazım deyil, API-ni yenidən başlatmaq kifayətdir. `default_weights` köhnə klientlər üçün saxlanılıb.

```
GET /
```

Status `200`

```json
{
  "name": "Məhəllə Balı API",
  "hexagons": 18121,
  "residential": 6893,
  "default_weights": {
    "transport": 25.0,
    "education": 20.0,
    "daily": 20.0,
    "green": 15.0,
    "noise": 10.0,
    "heat": 10.0
  },
  "config": {
    "weights": {
      "default": {
        "transport": 25.0,
        "education": 20.0,
        "daily": 20.0,
        "green": 15.0,
        "noise": 10.0,
        "heat": 10.0
      },
      "min": 0.0,
      "max": 100.0
    },
    "profiles": [
      {
        "id": "balanced",
        "label": "Balanslı",
        "description": "Default çəkilər, bütün komponentlər tarazlı",
        "weights": {
          "transport": 25.0,
          "education": 20.0,
          "daily": 20.0,
          "green": 15.0,
          "noise": 10.0,
          "heat": 10.0
        }
      },
      {
        "id": "family",
        "label": "Ailə",
        "description": "Təhsil və yaşıllıq önə çıxır",
        "weights": {
          "transport": 15.0,
          "education": 30.0,
          "daily": 15.0,
          "green": 25.0,
          "noise": 10.0,
          "heat": 5.0
        }
      },
      {
        "id": "carfree",
        "label": "Avtomobilsiz",
        "description": "Metro, avtobus və piyada əlçatan gündəlik ehtiyac",
        "weights": {
          "transport": 40.0,
          "education": 10.0,
          "daily": 25.0,
          "green": 10.0,
          "noise": 10.0,
          "heat": 5.0
        }
      },
      {
        "id": "quiet",
        "label": "Sakit həyat",
        "description": "Səs-küydən uzaq, yaşıl məhəllə",
        "weights": {
          "transport": 10.0,
          "education": 10.0,
          "daily": 10.0,
          "green": 30.0,
          "noise": 30.0,
          "heat": 10.0
        }
      }
    ],
    "weakest": {
      "enabled": true,
      "n": 2,
      "share": 0.2
    },
    "bus_factor": 0.8,
    "decay_tau_min": {
      "metro": 12.0,
      "bus_stop": 6.0,
      "school": 8.0,
      "kindergarten": 8.0,
      "market": 5.0,
      "pharmacy": 6.0,
      "clinic": 10.0,
      "park": 8.0
    },
    "count_window_min": 15,
    "count_k": {
      "school": 3.0,
      "kindergarten": 3.0,
      "market": 8.0,
      "pharmacy": 3.0
    },
    "mix": {
      "time": 0.6,
      "count": 0.4
    },
    "noise_sources": {
      "motorway_trunk": {
        "tag": "highway",
        "values": [
          "motorway",
          "trunk"
        ],
        "tau_m": 150.0
      },
      "primary": {
        "tag": "highway",
        "values": [
          "primary"
        ],
        "tau_m": 100.0
      },
      "railway": {
        "tag": "railway",
        "values": [
          "rail",
          "light_rail"
        ],
        "tau_m": 120.0
      }
    },
    "park_min_area_ha": 0.5,
    "reliability": {
      "ring_k": 1,
      "poi_categories": [
        "metro",
        "bus_stop",
        "school",
        "kindergarten",
        "market",
        "pharmacy",
        "clinic",
        "park"
      ],
      "high": {
        "min_buildings": 30,
        "min_poi": 10
      },
      "medium": {
        "min_buildings": 7,
        "min_poi": 3
      },
      "estimate_levels": [
        "low"
      ]
    },
    "targets": {
      "population": {
        "reliability": [
          "high"
        ]
      },
      "p90_max": 85,
      "median_min": 40,
      "median_max": 60,
      "top_score": 95,
      "top_max_pct": 1
    }
  },
  "sources": "OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2",
  "computed_at": "2026-12-20T11:30:08+00:00",
  "attribution": "© OpenStreetMap contributors (ODbL); Copernicus Sentinel-2; USGS Landsat; geoBoundaries (CC BY-SA 3.0)"
}
```

`config.profiles` çəki panelindəki hazır profillərdir (`config.yaml` → `final.profiles`): `balanced` (Balanslı, default çəkilər), `family` (Ailə), `carfree` (Avtomobilsiz), `quiet` (Sakit həyat). Nümunə element:

```json
{
  "id": "family",
  "label": "Ailə",
  "description": "Təhsil və yaşıllıq önə çıxır",
  "weights": { "transport": 15.0, "education": 30.0, "daily": 15.0, "green": 25.0, "noise": 10.0, "heat": 5.0 }
}
```

## GET /score?lat=&lon=

Nöqtənin düşdüyü res 9 hexagonun balı. `center` hexagonun mərkəzi, `query` göndərilən nöqtədir.

### Yer adı (`place`)

Xarici servis yoxdur. İndeks `pipeline/08_reverse_index.py` ilə BBBike .pbf-dən qurulur (`data/processed/reverse_index.parquet`, ~364k sətir, 6.4 MB): adlı bina, yaşayış kompleksi, POI, metro, ünvan (`addr:street` + `addr:housenumber`), adlı küçə (hər 15 m-dən bir nöqtə) və `place=*` obyektləri. Sahələr təmsilçi nöqtə və ekvivalent radiusla (`√(sahə/π)`, max 250 m) saxlanılır, məsafə `max(0, d − radius)` kimi ölçülür. Ad `name:az`, yoxdursa `name` götürülür, yazılış olduğu kimi qalır. Axtarış nöqtənin H3 hücrəsi və 2 halqa qonşusu üzrə aparılır (~0.3 ms).

Başlıq bu prioritetlə seçilir (`config.yaml` → `reverse`):

| Addım | Şərt | `kind` | Nümunə |
|---|---|---|---|
| a | 40 m daxilində adlı metro, POI (məktəb, ticarət mərkəzi, park və s.), bina və ya yaşayış kompleksi; bərabər məsafədə metro > POI > bina > kompleks | `metro`, `poi`, `building`, `complex` | `28 May` |
| b | 60 m daxilində ən yaxın ünvan | `address` | `Ağa Nemətulla küç. 78 yaxınlığı` |
| c | 100 m daxilində ən yaxın adlı küçə | `street` | `Rafael Cəfərov küç. yaxınlığı` |
| d | nöqtəni əhatə edən məhəllə/qəsəbə (`neighbourhood`, `quarter`, `suburb`, `village`, `town`) | `place` | `4-cü mikrorayon` |
| — | heç nə tapılmasa | `raion` | `Yasamal rayonu` |

`a` və `b` addımlarında məsafə 30 m-dən çoxdursa, başlığa ` yaxınlığı` əlavə olunur və `distance_m` frontend-də `~N m` kimi göstərilir. `subtitle` mövcud olanlardan yığılır: Bakı daxilində `məhəllə · X rayonu · Bakı`, Abşeron rayonunda `məhəllə · Abşeron rayonu`. Yaşayış olmayan hexagonda da `place` qaytarılır.

### Region (`region`, `raion`)

`region` (Bakı / Abşeron rayonu) sabit yazılmır, nöqtə üzrə təyin olunur:

1. **geoBoundaries ADM2** (`data/processed/regions.geojson`, `boundary.gpkg`-dən 08 skripti ixrac edir): sorğu nöqtəsi üçün nöqtə-poliqon yoxlaması (ray casting, API-də shapely-siz).
2. **Kobud sərhəd düzəlişi.** geoBoundaries ADM2-nin mənbəyi Wikipedia xəritəsidir (orta 139 təpə), sərhəd yüz metrlərlə yanılır: məsələn Hökməli kəndinin OSM nöqtəsi və sahəsinin 56%-i geoBoundaries-də Bakıya düşür. Ona görə nöqtənin aid olduğu məhəllə/qəsəbənin regionu nəzərə alınır. Məntəqənin regionu pipeline-da hesablanır: OSM-də `addr:city`/`is_in` regionu açıq yazırsa ("Abşeron…" → Abşeron rayonu, "Bakı/Baki/Baku" → Bakı), o; yoxdursa, geoBoundaries (sahə üçün ən böyük kəsişmə, nöqtə üçün nöqtə-poliqon; eyni adlı sahə 3 km daxilindədirsə, onun regionu). Nöqtə məntəqənin ərazisindədirsə (`extent_m` + 400 m) və məntəqənin regionu OSM-də açıq yazılıbsa və ya nöqtə geoBoundaries sərhədinə 400 m-dən yaxındırsa, məntəqənin regionu götürülür. 301 məntəqədən 45-i OSM etiketi ilə, 8-i geoBoundaries ilə ziddiyyətdədir (Hökməli, Nübar, Atyalı, 28 May qəsəbəsi, Korgöz, Qızıldaş, Şonqar, Sulutəpə Yeni Massiv: OSM-ə görə Abşeron rayonu).
3. **Rayon** (`raion`) OSM-dən (hexagonun düşdüyü Bakı rayonu) gəlir və yalnız `region == "Bakı"` olanda göstərilir. OSM rayonu geoBoundaries-in Abşeron hissəsinə düşürsə (məsələn Binəqədi rayonunun 49 yaşayış hexagonu), region geoBoundaries-dən qalır, rayon atılır.
4. Başqa regiona aid məhəllə alt sətirdə göstərilmir.

Bu məntiq `/score`, `/hex`, `/compare` (`region`, `raion`, `neighbourhood`, `place.subtitle`) və `/search` nəticələrinə (`region`, `raion`, `neighbourhood`) eyni tətbiq olunur. `06_final.parquet`-dəki `region` sütunu hexagon mərkəzinin geoBoundaries regionudur, API onu yalnız nöqtə heç bir poliqona düşməyəndə istifadə edir. Yaşayış hexagonlarının mərkəzlərində 204 hexagon Bakıdan Abşeron rayonuna, 11-i əksinə keçir.

Ən yaxın metronun adı izahda qalır: `Nəriman Nərimanov metrosuna 3 dəq piyada` (`pipeline/03_access.py` Dijkstra-nın sələf massivindən stansiyanı tapır).

```
GET /score?lat=40.4028&lon=49.8706
```

Status `200`

```json
{
  "h3_id": "892ce580a53ffff",
  "in_coverage": true,
  "is_residential": true,
  "query": {
    "lat": 40.4028,
    "lon": 49.8706
  },
  "center": {
    "lat": 40.40187929510428,
    "lon": 49.870937409412456
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [
        [
          49.868582,
          40.401517
        ],
        [
          49.870233,
          40.400092
        ],
        [
          49.872589,
          40.400455
        ],
        [
          49.873293,
          40.402242
        ],
        [
          49.871642,
          40.403666
        ],
        [
          49.869286,
          40.403304
        ],
        [
          49.868582,
          40.401517
        ]
      ]
    ]
  },
  "region": "Bakı",
  "raion": "Nərimanov rayonu",
  "near_place": "Montin Qəsəbəsi",
  "neighbourhood": "Montin Qəsəbəsi",
  "place": {
    "title": "Nəriman Nərimanov",
    "subtitle": "Montin Qəsəbəsi · Nərimanov rayonu · Bakı",
    "kind": "metro",
    "distance_m": 0
  },
  "final_score": 77.0,
  "weighted_mean": 78.9,
  "weakest_penalty": 1.9,
  "weakest_components": [
    "education",
    "daily"
  ],
  "is_estimate": false,
  "reliability": "high",
  "components": [
    {
      "key": "transport",
      "label": "Nəqliyyat",
      "score": 76.6,
      "weight_pct": 25.0,
      "available": true
    },
    {
      "key": "education",
      "label": "Təhsil",
      "score": 66.3,
      "weight_pct": 20.0,
      "available": true
    },
    {
      "key": "daily",
      "label": "Gündəlik ehtiyac",
      "score": 72.7,
      "weight_pct": 20.0,
      "available": true
    },
    {
      "key": "green",
      "label": "Yaşıllıq",
      "score": 90.4,
      "weight_pct": 15.0,
      "available": true
    },
    {
      "key": "noise",
      "label": "Səs-küy",
      "score": 95.9,
      "weight_pct": 10.0,
      "available": true
    },
    {
      "key": "heat",
      "label": "İstilik",
      "score": 88.2,
      "weight_pct": 10.0,
      "available": true
    }
  ],
  "missing_components": [],
  "explanations": [
    "Nəriman Nərimanov metrosuna 3 dəq piyada",
    "Avtobus dayanacağına 2 dəq",
    "15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 6 dəq",
    "15 dəqiqədə 43 market, 22 aptek; poliklinikaya 4 dəq",
    "Ən yaxın böyük park (≥0.5 ha) 1 dəq",
    "Yaşıllıq indeksi (NDVI) 0.34",
    "Ən yaxın səs-küy mənbəyi: magistral yol, 480 m",
    "Yay səth temperaturu 40.4°C"
  ],
  "weights": {
    "transport": 25.0,
    "education": 20.0,
    "daily": 20.0,
    "green": 15.0,
    "noise": 10.0,
    "heat": 10.0
  },
  "sources": "OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2",
  "computed_at": "2026-12-20T11:30:08+00:00"
}
```

Xüsusi çəkilərlə (yalnız nəqliyyat və yaşıllıq):

```
GET /score?lat=40.4028&lon=49.8706&w_transport=30&w_education=0&w_daily=0&w_green=20&w_noise=0&w_heat=0
```

Status `200`

```json
{
  "h3_id": "892ce580a53ffff",
  "in_coverage": true,
  "is_residential": true,
  "query": {
    "lat": 40.4028,
    "lon": 49.8706
  },
  "center": {
    "lat": 40.40187929510428,
    "lon": 49.870937409412456
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [
        [
          49.868582,
          40.401517
        ],
        [
          49.870233,
          40.400092
        ],
        [
          49.872589,
          40.400455
        ],
        [
          49.873293,
          40.402242
        ],
        [
          49.871642,
          40.403666
        ],
        [
          49.869286,
          40.403304
        ],
        [
          49.868582,
          40.401517
        ]
      ]
    ]
  },
  "region": "Bakı",
  "raion": "Nərimanov rayonu",
  "near_place": "Montin Qəsəbəsi",
  "neighbourhood": "Montin Qəsəbəsi",
  "place": {
    "title": "Nəriman Nərimanov",
    "subtitle": "Montin Qəsəbəsi · Nərimanov rayonu · Bakı",
    "kind": "metro",
    "distance_m": 0
  },
  "final_score": 82.4,
  "weighted_mean": 82.1,
  "weakest_penalty": 0.0,
  "weakest_components": [
    "transport",
    "green"
  ],
  "is_estimate": false,
  "reliability": "high",
  "components": [
    {
      "key": "transport",
      "label": "Nəqliyyat",
      "score": 76.6,
      "weight_pct": 60.0,
      "available": true
    },
    {
      "key": "education",
      "label": "Təhsil",
      "score": 66.3,
      "weight_pct": 0.0,
      "available": true
    },
    {
      "key": "daily",
      "label": "Gündəlik ehtiyac",
      "score": 72.7,
      "weight_pct": 0.0,
      "available": true
    },
    {
      "key": "green",
      "label": "Yaşıllıq",
      "score": 90.4,
      "weight_pct": 40.0,
      "available": true
    },
    {
      "key": "noise",
      "label": "Səs-küy",
      "score": 95.9,
      "weight_pct": 0.0,
      "available": true
    },
    {
      "key": "heat",
      "label": "İstilik",
      "score": 88.2,
      "weight_pct": 0.0,
      "available": true
    }
  ],
  "missing_components": [],
  "explanations": [
    "Nəriman Nərimanov metrosuna 3 dəq piyada",
    "Avtobus dayanacağına 2 dəq",
    "15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 6 dəq",
    "15 dəqiqədə 43 market, 22 aptek; poliklinikaya 4 dəq",
    "Ən yaxın böyük park (≥0.5 ha) 1 dəq",
    "Yaşıllıq indeksi (NDVI) 0.34",
    "Ən yaxın səs-küy mənbəyi: magistral yol, 480 m",
    "Yay səth temperaturu 40.4°C"
  ],
  "weights": {
    "transport": 60.0,
    "education": 0.0,
    "daily": 0.0,
    "green": 40.0,
    "noise": 0.0,
    "heat": 0.0
  },
  "sources": "OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2",
  "computed_at": "2026-12-20T11:30:08+00:00"
}
```

LST-si olmayan hexagon (`missing_components`):

```
GET /score?lat=40.53195&lon=49.48849
```

Status `200`

```json
{
  "h3_id": "892c0b28867ffff",
  "in_coverage": true,
  "is_residential": true,
  "query": {
    "lat": 40.53195,
    "lon": 49.48849
  },
  "center": {
    "lat": 40.53195236678533,
    "lon": 49.48848901082024
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [
        [
          49.486137,
          40.531581
        ],
        [
          49.487796,
          40.530164
        ],
        [
          49.490149,
          40.530535
        ],
        [
          49.490841,
          40.532324
        ],
        [
          49.489182,
          40.53374
        ],
        [
          49.486829,
          40.533369
        ],
        [
          49.486137,
          40.531581
        ]
      ]
    ]
  },
  "region": "Abşeron rayonu",
  "near_place": "Çaylı",
  "place": {
    "title": "Abşeron rayonu",
    "kind": "raion"
  },
  "final_score": 9.7,
  "weighted_mean": 12.2,
  "weakest_penalty": 2.4,
  "weakest_components": [
    "transport",
    "education"
  ],
  "is_estimate": true,
  "reliability": "low",
  "components": [
    {
      "key": "transport",
      "label": "Nəqliyyat",
      "score": 0.0,
      "weight_pct": 27.8,
      "available": true
    },
    {
      "key": "education",
      "label": "Təhsil",
      "score": 0.0,
      "weight_pct": 22.2,
      "available": true
    },
    {
      "key": "daily",
      "label": "Gündəlik ehtiyac",
      "score": 0.0,
      "weight_pct": 22.2,
      "available": true
    },
    {
      "key": "green",
      "label": "Yaşıllıq",
      "score": 6.4,
      "weight_pct": 16.7,
      "available": true
    },
    {
      "key": "noise",
      "label": "Səs-küy",
      "score": 100.0,
      "weight_pct": 11.1,
      "available": true
    },
    {
      "key": "heat",
      "label": "İstilik",
      "weight_pct": 0.0,
      "available": false
    }
  ],
  "missing_components": [
    "İstilik"
  ],
  "explanations": [
    "Metroya piyada 60 dəqiqədən çox",
    "Avtobus dayanacağına 60+ dəq",
    "15 dəqiqədə 0 məktəb, 0 bağça; ən yaxın məktəb 60+ dəq",
    "15 dəqiqədə 0 market, 0 aptek; poliklinikaya 60+ dəq",
    "Ən yaxın böyük park (≥0.5 ha) 60+ dəq",
    "Yaşıllıq indeksi (NDVI) 0.11",
    "Ən yaxın səs-küy mənbəyi: magistral yol, 4200 m",
    "Səth temperaturu: data yoxdur"
  ],
  "weights": {
    "transport": 25.0,
    "education": 20.0,
    "daily": 20.0,
    "green": 15.0,
    "noise": 10.0,
    "heat": 10.0
  },
  "sources": "OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2",
  "computed_at": "2026-12-20T11:30:08+00:00"
}
```

Əhatədən kənar nöqtə:

```
GET /score?lat=41.5&lon=48.0
```

Status `200`

```json
{
  "h3_id": "892c09c2c0bffff",
  "in_coverage": false,
  "is_residential": false,
  "query": {
    "lat": 41.5,
    "lon": 48.0
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [
        [
          47.998027,
          41.498877
        ],
        [
          47.999733,
          41.49749
        ],
        [
          48.002089,
          41.497899
        ],
        [
          48.002739,
          41.499696
        ],
        [
          48.001033,
          41.501084
        ],
        [
          47.998677,
          41.500674
        ],
        [
          47.998027,
          41.498877
        ]
      ]
    ]
  },
  "message": "Bu nöqtə hazırkı data əhatəsindən kənardadır"
}
```

## GET /hex/{h3_id}

`/score` ilə eyni cavab, H3 ID ilə. Yanlış ID və ya res 9 olmayan ID üçün 422 qaytarılır.

```
GET /hex/892c0b28803ffff
```

Status `200`

```json
{
  "h3_id": "892c0b28803ffff",
  "in_coverage": true,
  "is_residential": false,
  "center": {
    "lat": 40.53508884001602,
    "lon": 49.476453121494394
  },
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [
        [
          49.474101,
          40.534717
        ],
        [
          49.475761,
          40.533301
        ],
        [
          49.478113,
          40.533672
        ],
        [
          49.478805,
          40.53546
        ],
        [
          49.477145,
          40.536877
        ],
        [
          49.474793,
          40.536506
        ],
        [
          49.474101,
          40.534717
        ]
      ]
    ]
  },
  "region": "Abşeron rayonu",
  "place": {
    "title": "Çaylı yolu yaxınlığı",
    "subtitle": "Abşeron rayonu",
    "kind": "street",
    "distance_m": 38
  },
  "message": "Bu hexagon yaşayış ərazisi kimi işarələnməyib, bal verilmir"
}
```

## GET /compare?a=lat,lon&b=lat,lon

İki ünvanın yan-yana müqayisəsi. `diff_a_minus_b` yalnız hər iki nöqtə yaşayış hexagonu olanda verilir. Komponentlərdən biri bir tərəfdə `null`-dursa, fərq də `null` olur.

```
GET /compare?a=40.4028,49.8706&b=40.4719,49.7552
```

Status `200`

```json
{
  "a": {
    "h3_id": "892ce580a53ffff",
    "in_coverage": true,
    "is_residential": true,
    "query": {
      "lat": 40.4028,
      "lon": 49.8706
    },
    "center": {
      "lat": 40.40187929510428,
      "lon": 49.870937409412456
    },
    "geometry": {
      "type": "Polygon",
      "coordinates": [
        [
          [
            49.868582,
            40.401517
          ],
          [
            49.870233,
            40.400092
          ],
          [
            49.872589,
            40.400455
          ],
          [
            49.873293,
            40.402242
          ],
          [
            49.871642,
            40.403666
          ],
          [
            49.869286,
            40.403304
          ],
          [
            49.868582,
            40.401517
          ]
        ]
      ]
    },
    "region": "Bakı",
    "raion": "Nərimanov rayonu",
    "near_place": "Montin Qəsəbəsi",
    "neighbourhood": "Montin Qəsəbəsi",
    "place": {
      "title": "Nəriman Nərimanov",
      "subtitle": "Montin Qəsəbəsi · Nərimanov rayonu · Bakı",
      "kind": "metro",
      "distance_m": 0
    },
    "final_score": 77.0,
    "weighted_mean": 78.9,
    "weakest_penalty": 1.9,
    "weakest_components": [
      "education",
      "daily"
    ],
    "is_estimate": false,
    "reliability": "high",
    "components": [
      {
        "key": "transport",
        "label": "Nəqliyyat",
        "score": 76.6,
        "weight_pct": 25.0,
        "available": true
      },
      {
        "key": "education",
        "label": "Təhsil",
        "score": 66.3,
        "weight_pct": 20.0,
        "available": true
      },
      {
        "key": "daily",
        "label": "Gündəlik ehtiyac",
        "score": 72.7,
        "weight_pct": 20.0,
        "available": true
      },
      {
        "key": "green",
        "label": "Yaşıllıq",
        "score": 90.4,
        "weight_pct": 15.0,
        "available": true
      },
      {
        "key": "noise",
        "label": "Səs-küy",
        "score": 95.9,
        "weight_pct": 10.0,
        "available": true
      },
      {
        "key": "heat",
        "label": "İstilik",
        "score": 88.2,
        "weight_pct": 10.0,
        "available": true
      }
    ],
    "missing_components": [],
    "explanations": [
      "Nəriman Nərimanov metrosuna 3 dəq piyada",
      "Avtobus dayanacağına 2 dəq",
      "15 dəqiqədə 8 məktəb, 6 bağça; ən yaxın məktəb 6 dəq",
      "15 dəqiqədə 43 market, 22 aptek; poliklinikaya 4 dəq",
      "Ən yaxın böyük park (≥0.5 ha) 1 dəq",
      "Yaşıllıq indeksi (NDVI) 0.34",
      "Ən yaxın səs-küy mənbəyi: magistral yol, 480 m",
      "Yay səth temperaturu 40.4°C"
    ],
    "weights": {
      "transport": 25.0,
      "education": 20.0,
      "daily": 20.0,
      "green": 15.0,
      "noise": 10.0,
      "heat": 10.0
    },
    "sources": "OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2",
    "computed_at": "2026-12-20T11:30:08+00:00"
  },
  "b": {
    "h3_id": "892ce5821b3ffff",
    "in_coverage": true,
    "is_residential": true,
    "query": {
      "lat": 40.4719,
      "lon": 49.7552
    },
    "center": {
      "lat": 40.4711489962215,
      "lon": 49.75436201202949
    },
    "geometry": {
      "type": "Polygon",
      "coordinates": [
        [
          [
            49.752006,
            40.470783
          ],
          [
            49.753661,
            40.469361
          ],
          [
            49.756017,
            40.469727
          ],
          [
            49.756718,
            40.471514
          ],
          [
            49.755063,
            40.472937
          ],
          [
            49.752707,
            40.472571
          ],
          [
            49.752006,
            40.470783
          ]
        ]
      ]
    },
    "region": "Abşeron rayonu",
    "near_place": "Masazır",
    "neighbourhood": "Masazır",
    "place": {
      "title": "Rza Talıbov küç. yaxınlığı",
      "subtitle": "Masazır · Abşeron rayonu",
      "kind": "street",
      "distance_m": 69
    },
    "final_score": 32.4,
    "weighted_mean": 37.3,
    "weakest_penalty": 4.9,
    "weakest_components": [
      "transport",
      "green"
    ],
    "is_estimate": false,
    "reliability": "medium",
    "components": [
      {
        "key": "transport",
        "label": "Nəqliyyat",
        "score": 5.8,
        "weight_pct": 27.8,
        "available": true
      },
      {
        "key": "education",
        "label": "Təhsil",
        "score": 44.7,
        "weight_pct": 22.2,
        "available": true
      },
      {
        "key": "daily",
        "label": "Gündəlik ehtiyac",
        "score": 50.7,
        "weight_pct": 22.2,
        "available": true
      },
      {
        "key": "green",
        "label": "Yaşıllıq",
        "score": 20.2,
        "weight_pct": 16.7,
        "available": true
      },
      {
        "key": "noise",
        "label": "Səs-küy",
        "score": 99.9,
        "weight_pct": 11.1,
        "available": true
      },
      {
        "key": "heat",
        "label": "İstilik",
        "weight_pct": 0.0,
        "available": false
      }
    ],
    "missing_components": [
      "İstilik"
    ],
    "explanations": [
      "Metroya piyada 60 dəqiqədən çox",
      "Avtobus dayanacağına 16 dəq",
      "15 dəqiqədə 2 məktəb, 3 bağça; ən yaxın məktəb 10 dəq",
      "15 dəqiqədə 33 market, 1 aptek; poliklinikaya 7 dəq",
      "Ən yaxın böyük park (≥0.5 ha) 24 dəq",
      "Yaşıllıq indeksi (NDVI) 0.20",
      "Ən yaxın səs-küy mənbəyi: magistral yol, 1010 m",
      "Səth temperaturu: data yoxdur"
    ],
    "weights": {
      "transport": 25.0,
      "education": 20.0,
      "daily": 20.0,
      "green": 15.0,
      "noise": 10.0,
      "heat": 10.0
    },
    "sources": "OSM (BBBike Baku extract, Sat, 12 Dec 2026 16:53:23 GMT); Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2",
    "computed_at": "2026-12-20T11:30:08+00:00"
  },
  "diff_a_minus_b": {
    "final_score": 44.6,
    "transport": 70.8,
    "education": 21.6,
    "daily": 22.0,
    "green": 70.2,
    "noise": -4.0,
    "heat": null
  }
}
```

## GET /hexes?bbox=minlon,minlat,maxlon,maxlat&zoom=

`zoom` isteğe bağlıdır: < 13 və ya verilməyib → res 9 aqreqatı, ≥ 13 → datanın öz resolution-u (res 10). Cavabda `resolution` sahəsi var. Data res 9 olanda hər zoom res 9 qaytarır. `/hex/{h3_id}` hər iki resolution-un ID-sini qəbul edir. Ətraflı: docs/13-res10.md.

Xəritə üçün GeoJSON `FeatureCollection`. Yalnız mərkəzi bbox-a düşən yaşayış hexagonları qaytarılır. Hər feature-un `properties`-ində `h3_id`, `final_score`, `reliability`, `best` və `worst` var. `best`/`worst` cari çəkilərlə ən güclü və ən zəif komponentin açarıdır (yalnız datası olan və çəkisi > 0 olan komponentlərdən; xəritədəki hover tooltip-i üçün). Limit 20,000 feature-dur, bütün grid bu limitə sığır. Yanlış bbox üçün 422, limiti aşanda 413 qaytarılır. Nümunədə yalnız ilk feature göstərilib.

```
GET /hexes?bbox=49.86,40.40,49.88,40.41
```

Status `200`

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Polygon",
        "coordinates": [
          [
            [
              49.873757,
              40.409027
            ],
            [
              49.875408,
              40.407602
            ],
            [
              49.877764,
              40.407965
            ],
            [
              49.878469,
              40.409752
            ],
            [
              49.876818,
              40.411176
            ],
            [
              49.874461,
              40.410814
            ],
            [
              49.873757,
              40.409027
            ]
          ]
        ]
      },
      "properties": {
        "h3_id": "892ce580a03ffff",
        "final_score": 30.6,
        "reliability": "high",
        "best": "education",
        "worst": "noise"
      }
    }
  ],
  "weights": {
    "transport": 25.0,
    "education": 20.0,
    "daily": 20.0,
    "green": 15.0,
    "noise": 10.0,
    "heat": 10.0
  },
  "count": 15
}
```

## GET /search?q=&limit=

Lokal ünvan axtarışı, xarici servis istifadə olunmur. İndeks `pipeline/07_search_index.py` ilə BBBike .pbf-dən qurulur (`data/processed/search_index.parquet`):

- **küçələr** (7,475): adı olan `highway` xətləri. Eyni adlı seqmentlər 300 m məsafəyə qədər bir yazıya birləşdirilir, nöqtə xəttin üzərindədir.
- **ünvanlar** (7,329): `addr:street` + `addr:housenumber` olan obyektlər.
- **məkanlar** (515): `place=*` (məhəllə, qəsəbə və s.) və OSM-də poliqonu tam olan 5 rayon.
- **metro** (127 yazı, 28 stansiya): `data/raw/metro.parquet`-dən; `Y14`-kimi texniki adlar, depo və çıxışlar atılır. Hər stansiya adı ilə, həm də `… metrosu`, `… m/st`, `… metro` formaları ilə indekslənir.
- **POI** (22,050): adı olan `amenity`, `shop`, `leisure`, `tourism`, `healthcare`, `office`, `historic` obyektləri və metro girişləri.
- Hər obyekt `name:az`, `name`, `name:en`, `name:ru`, `alt_name`, `old_name` adlarının hər biri ilə indekslənir. Yalnız grid daxilindəki obyektlər saxlanılır.

Normallaşdırma (`api/text.py`): kiçik hərf, `ə→e, ı→i, ö→o, ü→u, ş→s, ç→c, ğ→g`, kiril hərfləri latına çevrilir, durğu işarələri silinir. Bu qayda ilə `nerimanov`, `NƏRİMANOV` və `Нариманов` sorğuları eyni nəticəyə gəlir. Uyğunluq `rapidfuzz` `WRatio` ilə hesablanır (hədd 60). Tam uyğunluq +15, söz başlanğıcına uyğunluq +8 bonus alır. Sıralama balı (9-cu mərhələ, parametrlər `config.yaml` → `search`):

```
rank = uyğunluq + bonus + 4 × prioritet − min(0.4 × mərkəzə_km, 12)
```

Prioritet: rayon 6, metro 5, məkan (`suburb`, `quarter`, `village`, `city` və s.) 4, küçə və metro girişi 3 (`hamlet`, `locality` də 3), POI 2, ünvan 1. Məsafə Fəvvarələr meydanından (40.3699, 49.8366) düz xətlə ölçülür. Sorğu `qəsəbəsi`, `qəs.`, `kəndi` kimi sözlə bitirsə, bu söz atılır və məkanlar +12 alır (`Binəqədi qəsəbəsi` → `Binəqədi` town). Metro stansiyası ilə eyni adlı metro girişi nəticədən çıxarılır. Eyni adlı küçələr arasında uzun olan yuxarıda çıxır. Eyni addan ən çox 3 nəticə qaytarılır, `near_place` onları bir-birindən ayırmağa kömək edir.

```
GET /search?q=nerimanov&limit=3
```

Status `200`

```json
{
  "query": "nerimanov",
  "results": [
    {
      "label": "Nərimanov rayonu",
      "matched": "Nərimanov",
      "kind": "place",
      "subtype": "rayon",
      "lat": 40.410693,
      "lon": 49.861804,
      "h3_id": "892ce580e6fffff",
      "region": "Bakı",
      "raion": "Nərimanov rayonu",
      "near_place": "Dərnəgül",
      "neighbourhood": "Dərnəgül",
      "match_score": 100.0,
      "is_residential": true,
      "final_score": 52.0
    },
    {
      "label": "Nəriman Nərimanov",
      "matched": "Nəriman Nərimanov",
      "kind": "metro",
      "subtype": "subway",
      "lat": 40.402822,
      "lon": 49.870638,
      "h3_id": "892ce580a53ffff",
      "region": "Bakı",
      "raion": "Nərimanov rayonu",
      "near_place": "Montin Qəsəbəsi",
      "neighbourhood": "Montin Qəsəbəsi",
      "match_score": 98.0,
      "is_residential": true,
      "final_score": 77.0
    },
    {
      "label": "Nərimanov küç.",
      "matched": "Nərimanov küç.",
      "kind": "street",
      "subtype": "living_street",
      "lat": 40.441936,
      "lon": 49.761227,
      "h3_id": "892ce582317ffff",
      "region": "Bakı",
      "near_place": "Villa Butik Paradis",
      "neighbourhood": "Villa Butik Paradis",
      "match_score": 100.0,
      "is_residential": true,
      "final_score": 45.2
    }
  ]
}
```

```
GET /search?q=icerisheher&limit=2
```

Status `200`

```json
{
  "query": "icerisheher",
  "results": [
    {
      "label": "İçərişəhər",
      "matched": "Icherisheher",
      "kind": "metro",
      "subtype": "subway",
      "lat": 40.365959,
      "lon": 49.831647,
      "h3_id": "892ce581e97ffff",
      "region": "Bakı",
      "near_place": "İçəri Şəhər",
      "neighbourhood": "İçəri Şəhər",
      "match_score": 95.7,
      "is_residential": true,
      "final_score": 65.9
    },
    {
      "label": "İçəri Şəhər",
      "matched": "İçəri Şəhər",
      "kind": "place",
      "subtype": "neighbourhood",
      "lat": 40.366091,
      "lon": 49.834707,
      "h3_id": "892ce581c4bffff",
      "region": "Bakı",
      "near_place": "İçəri Şəhər",
      "match_score": 90.9,
      "is_residential": true,
      "final_score": 52.7
    }
  ]
}
```

## Deploy (Railway)

Ətraflı: `docs/10-deploy.md`. Qısa:

- `Dockerfile`: `python:3.12-slim` + `uv 0.11.32`. Image-ə yalnız API asılılıqları düşür (`uv sync --frozen --no-default-groups`). `PORT` env dəyişənindən oxunur.
- `railway.json`: Dockerfile builder, healthcheck `/health`.
- `GET /health`: `{"status":"ok","version":…,"commit":…,"hexagons":…,"residential":…,"computed_at":…,"reverse_index":true,"reverse_rows":…,"data_files":[{"name","exists","size","sha256"}]}`. `commit` `RENDER_GIT_COMMIT`, `RAILWAY_GIT_COMMIT_SHA` və ya `GIT_COMMIT` env dəyişənindən götürülür (ilk 7 simvol), `sha256` faylın hash-inin ilk 12 simvoludur. Data faylı tapılmasa və ya `reverse_index.parquet` boş olsa, API köhnə formata qayıtmır: startup-da `ERROR mehelle_bali: Data faylları tapılmadı: …` loglanır və proses işə düşmür (healthcheck uğursuz olur).
- `CORS_ORIGINS`: vergüllə ayrılmış origin siyahısıdır, boş və ya `*` olarsa, hamısına icazə verilir.
- **API data faylları repodadır:** `data/processed/06_final.parquet`, `search_index.parquet`, `reverse_index.parquet` və `regions.geojson` (~9.7 MB). Pipeline yenidən işlədiləndə bu dörd faylı da commit etmək lazımdır.
- Deploy edilməyib.

## Testlər

`api/tests/test_api.py`: 59 test, `api/tests/test_sanity.py`: 14 test, cəmi 73, hamısı keçir. Yoxlanılanlar:
- info, `/score`, `/hex`, `/compare`, `/hexes`, `/search` endpointləri;
- yaşayış olmayan və əhatədən kənar hexagonlar;
- xüsusi çəkilər, sıfır və mənfi çəkilər;
- çatışmayan komponentin çəkisinin paylanması;
- API balının pipeline balı ilə eyni çıxması;
- azərbaycan hərfləri və kiril yazılışı ilə axtarış;
- `/health`-də versiya, commit və data faylları; `reverse_index.parquet` olmayanda Store aydın xəta ilə dayanır;
- region: Hökməli, Xırdalan, Masazır → `Abşeron rayonu` (axtarış və `/score`), 28 May → `Nəsimi rayonu · Bakı`, Avtovağzal → `Binəqədi rayonu · Bakı`, nöqtə-poliqon, OSM məntəqə düzəlişi, ziddiyyətdə OSM rayonunun atılması, 400 təsadüfi hexagonda Abşeronda `Bakı` sözünün olmaması;
- yer adı: metro yanında klik → stansiya adı (Avtovağzal, 28 May, Gənclik), yaşayış məhəlləsində ünvan/küçə/məhəllə, məsafə limitləri və `yaxınlığı` qaydası grid üzrə, heç nə tapılmasa rayon adı, `/hex` və `/compare`-də `place`;
- `/hexes` `best`/`worst` sahələri, çəki profilləri, gzip;
- CORS. Testlər real data fayllarından istifadə edir, fayllar yoxdursa skip olunur.

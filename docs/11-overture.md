# 11 — Overture Maps ilə OSM boşluqlarının doldurulması

- Hesablama tarixi (UTC): 2026-12-22T19:38:32+00:00
- Overture release: **2026-12-16.0** (yüklənib 2026-12-22T19:17:06+00:00), `s3://overturemaps-us-west-2/release/2026-12-16.0/`, rəsmi `overturemaps` CLI ilə yalnız Bakı+Abşeron bbox-u, sonra DuckDB ilə lazımi sütunlar
- Lisenziyalar: places — CDLA-Permissive 2.0; Foursquare qeydləri Apache 2.0, AllThePlaces qeydləri CC0 1.0; buildings — ODbL 1.0 (mənbələr: OpenStreetMap, Microsoft ML Buildings). Atribusiya: © Overture Maps Foundation, © OpenStreetMap contributors
- "Əvvəl": əvvəlki pipeline nəticəsi (`data/processed`, 2026-12-22T17:53:14+00:00), yalnız OSM. "Sonra": bu işləmə, OSM + Overture
- Kod: `pipeline/01b_overture.py`, xəritələmə və hədlər `pipeline/config.yaml` → `overture`

## 1. POI (places)

Overture kateqoriyası (`taxonomy.primary`, yoxdursa `basic_category`) `config.yaml`-dakı cədvəl ilə bizim kateqoriyalara xəritələnir. Yalnız `confidence ≥ 0.6` və bağlı olmayan (`operating_status`) obyektlər götürülür. Sonra ad süzgəci (`overture.name_filters`) səhv kateqoriyaları atır: tədris mərkəzləri məktəb, laboratoriyalar poliklinika sayılmır. Dublikat qaydası: eyni kateqoriyada OSM obyektinə (nöqtə və ya poliqon) məsafə ≤50 m (metro 300 m, park 100 m) və ad oxşarlığı `rapidfuzz.token_set_ratio ≥ 80`. Adlar kiril → latın transliterasiyası, ə/ı/ö/ü/ğ/ş/ç sadələşdirməsi və ümumi sözlərin (məktəb, aptek, market, metro...) çıxarılması ilə normallaşdırılır. Nömrələr fərqlidirsə (məs. 132 və 245 nömrəli məktəb) obyektlər fərqli sayılır. Adlardan biri boşdursa, yalnız məsafə yetir. OSM üstündür: Overture yalnız OSM-də olmayanı əlavə edir. Overture daxilindəki dublikatlar da eyni qayda ilə birləşdirilir (yüksək confidence qalır).

| Kateqoriya | OSM | Overture (confidence ≥ həd) | Ad süzgəci atdı | Qalan | OSM ilə dublikat | Overture daxili dublikat | Əlavə olundu |
|---|---:|---:|---:|---:|---:|---:|---:|
| Məktəb | 658 | 491 | 193 | 298 | 108 | 2 | **188** |
| Bağça | 423 | 132 | 51 | 81 | 11 | 0 | **70** |
| Market | 4,032 | 139 | 3 | 136 | 72 | 1 | **63** |
| Aptek | 583 | 35 | 1 | 34 | 8 | 0 | **26** |
| Poliklinika / xəstəxana | 822 | 391 | 37 | 354 | 123 | 1 | **230** |
| Park / bağ | 1,544 | 215 | 5 | 210 | 125 | 1 | **84** |
| Metro | 34 | 3 | 0 | 3 | 3 | 0 | **0** |
| Avtobus dayanacağı | 1,886 | 4 | 0 | 4 | 2 | 0 | **2** |
| **Cəmi** | 9,982 | 1,410 | 290 | 1,120 | 452 | 5 | **663** |

Hər obyektin `source` sahəsi var (`osm` / `overture`): `data/raw/poi/*.parquet`.

## 2. Binalar

Overture buildings sərhəd daxilində: 563,776. Onlardan 39,690-i OSM-in özündəndir və götürülmür. Qalan 524,086 binadan 17,667-i 15 m²-dən kiçikdir, 8-nin daxili nöqtəsi OSM binasının içindədir. Nəticədə **506,411** bina əlavə olunub (Microsoft ML Buildings: 506,411). OSM binaları: 39,744.

Bina sayı (OSM + əlavə) yaşayış maskasında (`≥5 bina` şərti) və etibarlılıqda (hexagon və qonşularında bina sayı) istifadə olunur. Bina tipi Overture-də demək olar ki yoxdur, ona görə qeyri-yaşayış istisnası əvvəlki kimi OSM landuse və bina tag-larına əsaslanır.

## 3. Yaşayış və etibarlılıq: əvvəl / sonra

| Ərazi | Yaşayış əvvəl | Yaşayış sonra | Fərq | Low əvvəl | Low sonra | Fərq | Yaşayış median əvvəl | sonra |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Binəqədi rayonu | 562 | 609 | +47 | 124 | 148 | +24 | 29.4 | 29.2 |
| Nizami rayonu | 110 | 126 | +16 | 0 | 0 | +0 | 52.4 | 49.6 |
| Nərimanov rayonu | 106 | 127 | +21 | 0 | 3 | +3 | 51.6 | 52.4 |
| Nəsimi rayonu | 88 | 91 | +3 | 0 | 0 | +0 | 56.7 | 59.3 |
| Pirallahı rayonu | 128 | 156 | +28 | 64 | 89 | +25 | 15.9 | 15.5 |
| Qaradağ rayonu | 535 | 683 | +148 | 184 | 289 | +105 | 17.4 | 15.6 |
| Sabunçu rayonu | 1,535 | 1,606 | +71 | 730 | 770 | +40 | 23.5 | 23.5 |
| Suraxanı rayonu | 620 | 686 | +66 | 196 | 254 | +58 | 27.8 | 26.7 |
| Səbail rayonu | 195 | 235 | +40 | 30 | 37 | +7 | 30.8 | 28.9 |
| Xətai rayonu | 219 | 229 | +10 | 3 | 5 | +2 | 43.6 | 43.9 |
| Xəzər rayonu | 1,458 | 1,620 | +162 | 661 | 787 | +126 | 20.0 | 19.4 |
| Yasamal rayonu | 117 | 119 | +2 | 0 | 0 | +0 | 50.9 | 53.2 |
| *Abşeron rayonu (bütün)* | 1,105 | 1,234 | +129 | 508 | 619 | +111 | 23.5 | 22.4 |
| *Bakı (bütün)* | 6,076 | 6,705 | +629 | 2,207 | 2,603 | +396 | 24.1 | 23.3 |
| **Cəmi** | 7,181 | 7,939 | +758 | 2,715 | 3,222 | +507 | 24.0 | 23.1 |

**Etibarlılıq qaydası.** `high`: hexagon və 6 qonşusunda ≥30 bina (OSM + Overture) və ≥10 POI. `medium`: ≥3 POI və ya ≥7 **OSM** binası. Overture binaları sıxlığı göstərir (yaşayış maskası və `high` həddi), amma tək başına `medium` vermir: yüzlərlə binası olub ətrafında POI-si olmayan hexagon çox güman ki POI datasında boşluqdur, ona görə `low` qalır. Overture binaları da `medium` şərtində sayılsaydı (`buildings_source: all`), `low` sayı 86 olardı.


## 4. Balların paylanması

Hədəflər (`config.yaml` → `final.targets`, `high` etibarlılıq): median 40–60, p90 ≤ 85, ≥95 bal ən çox 1%. Əvvəlki kalibrləmədə high üçün median ~48, p90 ~64 idi.

| Etibarlılıq | Hexagon əvvəl | sonra | Median əvvəl | sonra | p10 əvvəl | sonra | p90 əvvəl | sonra | ≥95 əvvəl | sonra |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| high | 1,324 | 2,036 | 48.7 | 43.7 | 31.4 | 28.9 | 64.4 | 63.1 | 0 | 0 |
| medium | 3,142 | 2,681 | 26.6 | 24.5 | 15.6 | 14.0 | 39.2 | 35.3 | 0 | 0 |
| low | 2,715 | 3,222 | 16.9 | 16.3 | 11.2 | 10.6 | 25.2 | 24.7 | 0 | 0 |
| hamısı | 7,181 | 7,939 | 24.0 | 23.1 | 12.9 | 12.0 | 48.3 | 48.1 | 0 | 0 |
| high (hər ikisində) | 1,324 | 1,324 | 48.7 | 49.6 | 31.4 | 32.2 | 64.4 | 65.9 | 0 | 0 |

`high` qrupunun tərkibi dəyişir: Overture binaları ilə bəzi kənar hexagonlar `high`-a keçir və onların balı aşağıdır. Ona görə müqayisə üçün "hər ikisində high" sətri də verilib: orada dəyişmə yalnız yeni POI-lərdəndir.

Hədəflər ödənir, kalibrləmə dəyişdirilməyib.

## 5. Mərkəzi ərazilər

28 May, Nəriman Nərimanov, Gənclik, Nizami metro stansiyalarının ətrafında (H3 k=4, ~1 km) hər iki versiyada yaşayış olan 176 hexagon. Bal dəyişməsi: median +2.20, |Δ| maks. 8.8.

5 baldan çox dəyişən hexagonlar (21):

| h3_id | Stansiya | Əvvəl | Sonra | Δ | Səbəb |
|---|---|---:|---:|---:|---|
| `892ce581d57ffff` | 28 May | 58.2 | 67.0 | +8.8 | Təhsil +39 (school 4.1→0.0 dəq, kindergarten 15.6→6.1 dəq) |
| `892ce581d5bffff` | 28 May | 50.0 | 58.3 | +8.3 | Təhsil +32 (kindergarten 19.7→4.0 dəq); Gündəlik +5 (clinic 4.2→2.1 dəq) |
| `892ce581c4fffff` | 28 May | 63.1 | 71.1 | +8.0 | Təhsil +27 (kindergarten 21.1→3.7 dəq); Gündəlik +7 (clinic 3.5→1.0 dəq) |
| `892ce581d43ffff` | 28 May | 49.3 | 56.6 | +7.3 | Təhsil +41 (kindergarten 19.3→0.7 dəq) |
| `892ce581c0bffff` | 28 May | 48.4 | 55.6 | +7.2 | Təhsil +30 (school 6.1→2.7 dəq, kindergarten 20.3→7.3 dəq); Gündəlik +5 (clinic 4.4→2.4 dəq) |
| `892ce5819a3ffff` | Nəriman Nərimanov | 27.0 | 34.1 | +7.1 | Təhsil +32 (school 7.6→4.5 dəq, kindergarten 22.6→4.5 dəq); Gündəlik +12 (pharmacy 9.3→7.5 dəq, clinic 9.0→4.1 dəq); etibarlılıq medium→high |
| `892ce581c57ffff` | Nizami | 54.0 | 60.7 | +6.7 | Təhsil +28 (school 6.9→3.5 dəq, kindergarten 16.5→8.4 dəq) |
| `892ce581c0fffff` | 28 May | 55.2 | 61.3 | +6.1 | Təhsil +30 (kindergarten 18.1→4.5 dəq) |
| `892ce581c7bffff` | 28 May | 62.2 | 68.1 | +5.9 | Təhsil +25 (school 4.1→3.5 dəq, kindergarten 17.6→4.5 dəq) |
| `892ce581c47ffff` | 28 May | 52.7 | 58.5 | +5.8 | Təhsil +34 (school 3.8→3.2 dəq, kindergarten 21.1→2.7 dəq) |
| `892ce580a13ffff` | Nəriman Nərimanov | 56.5 | 62.1 | +5.6 | Təhsil +19 (kindergarten 6.5→0.7 dəq); Gündəlik +15 (pharmacy 8.4→7.5 dəq, clinic 6.8→0.7 dəq) |
| `892ce581c2fffff` | 28 May | 48.7 | 54.3 | +5.6 | Təhsil +25 (school 7.5→7.0 dəq, kindergarten 15.2→6.4 dəq) |
| `892ce581d8fffff` | Gənclik | 46.2 | 51.7 | +5.5 | Təhsil +24 (kindergarten 15.2→7.6 dəq); Gündəlik +4 (clinic 10.7→8.1 dəq) |
| `892ce581c73ffff` | 28 May | 58.5 | 63.9 | +5.4 | Təhsil +24 (kindergarten 20.7→6.6 dəq) |
| `892ce581d47ffff` | 28 May | 51.9 | 57.3 | +5.4 | Təhsil +20 (kindergarten 15.4→6.5 dəq); Gündəlik +7 (clinic 6.2→3.0 dəq) |
| `892ce581eb7ffff` | 28 May | 48.8 | 54.1 | +5.3 | Təhsil +19 (kindergarten 20.8→8.1 dəq) |
| `892ce581d1bffff` | Gənclik | 50.7 | 56.0 | +5.3 | Təhsil +20 (kindergarten 15.6→13.4 dəq) |
| `892ce581dabffff` | Nəriman Nərimanov | 48.0 | 53.3 | +5.3 | Təhsil +24 (kindergarten 14.8→3.4 dəq) |
| `892ce581c2bffff` | 28 May | 49.7 | 54.9 | +5.2 | Təhsil +22 (school 3.6→2.3 dəq, kindergarten 15.1→11.2 dəq) |
| `892ce581c77ffff` | 28 May | 56.4 | 61.5 | +5.1 | Təhsil +20 (kindergarten 18.0→10.7 dəq) |
| `892ce581c53ffff` | Nizami | 57.4 | 62.5 | +5.1 | Təhsil +19 (kindergarten 17.4→8.9 dəq) |

Səbəb sütunu komponent fərqlərindən avtomatik qurulur: Overture-dən gələn yeni POI ən yaxın obyektə vaxtı qısaldır və ya 15 dəqiqədəki sayı artırır.

## 6. Rayon medianları (yaşayış hexagonları)

3-cü bölmənin son iki sütununa baxın. Medianın düşməsi əsasən yeni yaşayış hexagonlarındandır: Overture binaları kənar qəsəbələri maskaya əlavə edir və orada əlçatanlıq zəifdir. Hər iki versiyada yaşayış olan hexagonlarda dəyişmə aşağıdadır.

| Ərazi | Ortaq yaşayış hexagonu | Median Δ | p90 \|Δ\| | \|Δ\| > 5 |
|---|---:|---:|---:|---:|
| Binəqədi rayonu | 562 | +0.00 | 1.5 | 6 |
| Nizami rayonu | 110 | +0.85 | 2.6 | 0 |
| Nərimanov rayonu | 106 | +1.90 | 4.6 | 7 |
| Nəsimi rayonu | 88 | +1.55 | 4.9 | 9 |
| Pirallahı rayonu | 128 | +0.00 | 0.3 | 0 |
| Qaradağ rayonu | 535 | +0.00 | 0.2 | 0 |
| Sabunçu rayonu | 1,535 | +0.00 | 0.5 | 0 |
| Suraxanı rayonu | 620 | +0.00 | 1.5 | 0 |
| Səbail rayonu | 195 | +0.20 | 2.9 | 6 |
| Xətai rayonu | 219 | +0.50 | 2.3 | 1 |
| Xəzər rayonu | 1,458 | +0.00 | 0.3 | 0 |
| Yasamal rayonu | 117 | +1.60 | 4.2 | 6 |
| *Abşeron rayonu (bütün)* | 1,105 | +0.00 | 1.3 | 1 |
| *Bakı (bütün)* | 6,076 | +0.00 | 1.3 | 34 |

## 7. Nümunə ünvanlar

Yer adı `search_index`-dən (OSM `place`). "Nöqtə": yer nöqtəsinin düşdüyü hexagon. "~1 km": nöqtə ətrafında (k=3) yaşayış hexagonlarının medianı.

| Yer | h3_id | Nöqtə əvvəl | Nöqtə sonra | Etibarlılıq əvvəl → sonra | ~1 km yaşayış hexagonu əvvəl / sonra | ~1 km median əvvəl | sonra |
|---|---|---:|---:|---|---:|---:|---:|
| Lökbatan | `892ce59882bffff` | 53.7 | 53.8 | high → high | 32 / 32 | 44.7 | 45.0 |
| Güzdək | `892ce59a947ffff` | 37.1 | 37.1 | medium → high | 19 / 19 | 23.6 | 23.6 |
| Mehdiabad | `892ce58740bffff` | 43.7 | 44.2 | medium → high | 36 / 36 | 36.6 | 36.6 |
| Masazır | `892ce5821b3ffff` | 32.4 | 33.6 | medium → high | 35 / 35 | 30.3 | 31.7 |
| Savalan qəsəbəsi | `892ce58415bffff` | 38.2 | 38.2 | medium → medium | 37 / 37 | 27.6 | 27.6 |

"—": hexagon həmin versiyada yaşayış sayılmır, bal verilmir.


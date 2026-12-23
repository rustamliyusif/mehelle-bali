# 18 — Balın yenilənməsi: yeni obyektlər və yoxuş

- Hesablama tarixi (UTC): 2026-12-23T15:59:26+00:00
- Əvvəl: saytdakı bal (2026-12-22T22:45:05+00:00). Sonra: bu işləmə.
- Mənbələr: OSM (Geofabrik azerbaijan-latest, Wed, 23 Dec 2026 00:22:15 GMT); Overture Maps 2026-12-16.0 (places CDLA-Permissive-2.0, Apache-2.0, CC0-1.0; buildings ODbL-1.0: OpenStreetMap, Microsoft); opendata.az (Elm və Təhsil Nazirliyi CC0, Ekologiya və Təbii Sərvətlər Nazirliyi CC-BY); relyef Copernicus DEM GLO-90; Sentinel-2 L2A NDVI və Landsat C2 L2 LST (2025-06-01–2025-08-31, 2026-06-01–2026-08-31, Microsoft Planetary Computer); sərhəd geoBoundaries gbOpen AZE ADM2
- Düstur, çəkilər, etibarlılıq qaydası və 50% səhifə həddi dəyişməyib. Tam siyahı: `data/enriched/changes_over5.csv`

## 1. Nə əlavə olundu

| Mənbə | məktəb | bağça | market | aptek | poliklinika/xəstəxana | park | metro | dayanacaq | Cəmi |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Overture 0.4–0.6, süzgəclə | 8 | 14 | 51 | 13 | 28 | 13 | 0 | 5 | 132 |
| Ekologiya Nazirliyi (rəsmi siyahı ilə təsdiqlənib) | 5 | 37 | 0 | 0 | 6 | 0 | 0 | 0 | 48 |
| Elm və Təhsil Nazirliyi | 0 | 22 | 0 | 0 | 0 | 0 | 0 | 0 | 22 |
| Overture ≥0.6, addan tapılan | 0 | 13 | 9 | 1 | 2 | 0 | 0 | 0 | 25 |
| **Cəmi** | 13 | 86 | 60 | 14 | 36 | 13 | 0 | 5 | **227** |

## 2. Yoxuş yoxlaması

Metroya piyada vaxt bütün 48,232 yaşayış hexagonunda iki relyeflə, vaxt məhdudiyyəti olmadan hesablanıb: Copernicus GLO-90 və SRTM 30 m.

| Göstərici | Dəyər |
|---|---:|
| Fərq 1 dəqiqədən az | **99.99%** (hədd 90%) |
| Median fərq | 0.08 dəq |
| p99 | 0.50 dəq |
| Ən böyük fərq | 1.56 dəq |

Hədd ödənir, ona görə yoxuş bala əlavə olunub. Eyni yoxlama hər hesablamada təkrarlanır: hədd ödənməsə, proses dayanır və sayt dəyişmir.

## 3. Ümumi təsir

| Göstərici | Əvvəl | Sonra |
|---|---:|---:|
| Yaşayış hexagonu | 48,232 | 48,232 |
| Median bal | 24.8 | 25.0 |
| p10 / p90 | 13.5 / 50.5 | 13.4 / 50.7 |
| high etibarlılıq | 14,383 | 14,532 |
| medium etibarlılıq | 16,865 | 16,839 |
| low etibarlılıq | 16,984 | 16,861 |

| Dəyişmə | Hexagon | Pay |
|---|---:|---:|
| dəyişməyib (≤0.1) | 32,553 | 67.5% |
| 0.1–1 | 11,118 | 23.1% |
| 1–3 | 3,450 | 7.2% |
| 3–5 | 661 | 1.4% |
| >5 | 450 | 0.9% |

## 4. 5 baldan çox dəyişən hexagonlar

Cəmi **450**: artan 422, azalan 28. Səbəb balı ən çox dəyişən addımdır.

| Səbəb | Artan | Azalan |
|---|---:|---:|
| yeni obyekt | 26 | 0 |
| yoxuş | 0 | 28 |
| OSM/Overture yenilənməsi | 396 | 0 |

Yerlər üzrə, hər yerdə ən çox dəyişən hexagonun izahı ilə:

| Yer | Rayon | Səbəb | Hexagon | Dəyişmə | Ən çox dəyişən hexagon |
|---|---|---|---:|---:|---|
| Maştağa | Sabunçu rayonu | OSM/Overture yenilənməsi | 286 | +5.1 … +20.7 | 36.4 → 57.1: nəqliyyat 1 → 79 |
| Subtropik Maştağa | Sabunçu rayonu | OSM/Overture yenilənməsi | 47 | +5.1 … +15.4 | 22.1 → 37.5: nəqliyyat 5 → 69 |
| Savalan qəsəbəsi | Sabunçu rayonu | OSM/Overture yenilənməsi | 38 | +5.1 … +12.8 | 20.8 → 33.6: nəqliyyat 12 → 74 |
| Bayıl | Səbail rayonu | yoxuş | 13 | -8.9 … -5.4 | 29.7 → 20.8: gündəlik ehtiyac 37 → 18 (market 11 → 15 dəq, aptek 11 → 15 dəq, poliklinika/xəstəxana 11 → 14 dəq) |
| Zabrat qəsəbəsi | Sabunçu rayonu | OSM/Overture yenilənməsi | 10 | +5.2 … +9.6 | 29.1 → 38.7: nəqliyyat 20 → 68 |
| Montin Qəsəbəsi | Xətai rayonu | OSM/Overture yenilənməsi | 9 | +5.2 … +11.0 | 50.9 → 61.9: səs-küy 15 → 92 |
| Montin Qəsəbəsi | Nərimanov rayonu | yeni obyekt | 8 | +5.1 … +6.7 | 72.1 → 78.8: təhsil 59 → 88 (bağça 11 → 0 dəq) |
| Yeni Günəşli \ Q massivi | Suraxanı rayonu | yoxuş | 4 | -7.0 … -5.4 | 41.9 → 34.9: təhsil 56 → 41 (məktəb 7 → 9 dəq, bağça 7 → 10 dəq) |
| Yeni Günəşli \ D massivi | Suraxanı rayonu | yoxuş | 4 | -6.4 … -5.1 | 34.8 → 28.4: təhsil 41 → 27 (məktəb 6 → 9 dəq, bağça 14 → 16 dəq) |
| Bakı | Nəsimi rayonu | OSM/Overture yenilənməsi | 3 | +7.1 … +10.6 | 53.9 → 64.5: səs-küy 24 → 94 |
| Rəsulzadə qəsəbəsi | Nərimanov rayonu | yeni obyekt | 3 | +5.2 … +6.1 | 39.8 → 45.9: təhsil 41 → 79 (məktəb 4 → 1 dəq, bağça 11 → 2 dəq) |
| 205-ci Qəsəbə | Nizami rayonu | yeni obyekt | 3 | +5.1 … +6.1 | 30.8 → 36.9: təhsil 13 → 40 (məktəb 12 → 0 dəq, bağça 37 → 22 dəq) |
| İçəri Şəhər | Səbail rayonu | yeni obyekt | 3 | +5.3 … +5.8 | 57.1 → 62.9: təhsil 33 → 56 (bağça 16 → 8 dəq) |
| İçəri Şəhər | Səbail rayonu | yoxuş | 2 | -6.4 … -5.3 | 33.2 → 26.8: gündəlik ehtiyac 23 → 11 (market 12 → 13 dəq, aptek 14 → 16 dəq, poliklinika/xəstəxana 13 → 16 dəq) |
| Albalılıq | Xəzər rayonu | OSM/Overture yenilənməsi | 2 | +5.2 … +5.6 | 25.4 → 31.0: nəqliyyat 16 → 43 |
| Mehdiabad | — | yeni obyekt | 2 | +5.1 … +5.5 | 34.5 → 40.0: təhsil 21 → 49 (bağça 16 → 1 dəq) |
| Yeni Günəşli \ V massivi | Suraxanı rayonu | yoxuş | 2 | -5.5 … -5.3 | 30.8 → 25.3: təhsil 37 → 22 (məktəb 12 → 14 dəq, bağça 10 → 13 dəq) |
| Ramana Südçülük | Sabunçu rayonu | OSM/Overture yenilənməsi | 1 | +9.8 | 11.8 → 21.6: nəqliyyat 6 → 54 |
| 20-ci Sahə | Səbail rayonu | yoxuş | 1 | -7.3 | 25.2 → 17.9: gündəlik ehtiyac 26 → 7 (market 14 → 18 dəq, aptek 15 → 19 dəq, poliklinika/xəstəxana 14 → 18 dəq) |
| Dərnəgül | Nərimanov rayonu | yeni obyekt | 1 | +6.6 | 38.5 → 45.1: təhsil 38 → 80 (məktəb 6 → 2 dəq, bağça 10 → 1 dəq) |
| Uğur 1 YK | Xətai rayonu | yeni obyekt | 1 | +6.0 | 62.3 → 68.3: nəqliyyat 48 → 72 (dayanacaq 6 → 1 dəq) |
| Maştağa | Sabunçu rayonu | yeni obyekt | 1 | +5.9 | 21.9 → 27.8: təhsil 27 → 49 (bağça 9 → 0 dəq) |
| Bakı | Nəsimi rayonu | yeni obyekt | 1 | +5.8 | 53.8 → 59.6: təhsil 58 → 73 (15 dəqiqədə məktəb 20 → 21, bağça 12 → 6 dəq) |
| Türkan | Xəzər rayonu | yeni obyekt | 1 | +5.6 | 31.4 → 37.0: təhsil 39 → 74 (bağça 60+ → 0 dəq) |
| Şağan | Xəzər rayonu | yeni obyekt | 1 | +5.5 | 47.4 → 52.9: təhsil 48 → 73 (bağça 13 → 0 dəq) |
| Zığ | Xətai rayonu | yoxuş | 1 | -5.4 | 36.8 → 31.4: təhsil 37 → 26 (məktəb 12 → 14 dəq, bağça 11 → 13 dəq) |
| Ləhiş bağları | Sabunçu rayonu | yeni obyekt | 1 | +5.2 | 18.3 → 23.5: gündəlik ehtiyac 9 → 36 (poliklinika/xəstəxana 53 → 2 dəq) |
| Yeni Günəşli Yaylası | Suraxanı rayonu | yoxuş | 1 | -5.1 | 33.5 → 28.4: təhsil 36 → 24 (məktəb 10 → 12 dəq, bağça 11 → 13 dəq) |

## 5. 20 ünvan

| Ünvan | Əvvəl | Sonra | Fərq | Yeni obyekt | Yoxuş | OSM/Overture yenilənməsi |
|---|---:|---:|---:|---:|---:|---:|
| 28 May | 64.8 | 65.3 | +0.5 | +0.8 | -0.3 | +0.0 |
| Fəvvarələr meydanı | 68.7 | 70.0 | +1.3 | +1.4 | -0.1 | +0.0 |
| Gənclik | 52.0 | 52.7 | +0.7 | +0.7 | +0.0 | +0.0 |
| Nərimanov metro | 79.3 | 80.4 | +1.1 | +1.1 | +0.0 | +0.0 |
| Elmlər Akademiyası | 62.7 | 64.3 | +1.6 | +1.7 | -0.1 | +0.0 |
| İnşaatçılar | 55.6 | 55.8 | +0.2 | +0.4 | +0.0 | -0.2 |
| Memar Əcəmi | 72.9 | 72.9 | +0.0 | +0.1 | -0.1 | +0.0 |
| Nizami metro | 54.5 | 54.5 | +0.0 | +0.2 | -0.1 | -0.1 |
| 8-ci km | 50.6 | 50.1 | -0.5 | +0.2 | -0.5 | -0.2 |
| Əhmədli | 62.2 | 62.8 | +0.6 | +0.7 | -0.1 | +0.0 |
| Həzi Aslanov | 70.0 | 70.0 | +0.0 | +0.1 | -0.1 | +0.0 |
| Neftçilər | 55.0 | 55.0 | +0.0 | +0.0 | +0.0 | +0.0 |
| Qara Qarayev | 63.9 | 64.3 | +0.4 | +0.5 | -0.1 | +0.0 |
| Koroğlu | 35.0 | 35.3 | +0.3 | +0.3 | +0.0 | +0.0 |
| Bakmil | 43.8 | 44.1 | +0.3 | +0.3 | +0.0 | +0.0 |
| Binəqədi qəsəbəsi | 58.1 | 58.1 | +0.0 | +0.0 | +0.0 | +0.0 |
| Sulutəpə | 28.4 | 28.3 | -0.1 | +0.0 | -0.1 | +0.0 |
| Biləcəri | 50.8 | 50.6 | -0.2 | +0.0 | -0.2 | +0.0 |
| Masazır | 31.3 | 30.2 | -1.1 | +0.0 | -1.1 | +0.0 |
| Xırdalan | 68.5 | 70.6 | +2.1 | +2.4 | -0.3 | +0.0 |

Median: 56.9 → 57.0.

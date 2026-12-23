# 23 — İstilik doldurulmasının yoxlanması

Tarix: 2026-12-23. Qərar: sərhəddə sistematik sıçrayış var, `changes.heat_fill` sönülü qalır. Temperaturlar 2025 və 2026 yaylarının (iyun–avqust) səth temperaturu medianıdır (Landsat 8/9, USGS).

## Xırdalan nəzarət nöqtəsi

| Ərazi | Temperatur, °C |
|---|---:|
| Nöqtənin öz hexagonu (NDVI 0,47) | 38,15 |
| Özü və 6 qonşusu (bal bundan hesablanır) | 39,68 |
| 2 halqa | 40,68 |
| 5 halqa | 42,69 |
| 12 halqa | 43,62 |
| Bakı rayonlarının yaşayış hexagonları, orta | 42,91 |

Bal şkalası: 39,6 °C və aşağı 100, 46,13 °C və yuxarı 0. 39,68 °C buna görə 98,8 verir. Nöqtə və qonşuları yaşıldır (6 doldurulan hexagonda NDVI 0,21–0,47). Rəsmi datada NDVI ≥ 0,4 olan yaşayış hexagonlarının orta temperaturu 39,7 °C-dir. Emissivlik istifadə etməyən parlaqlıq temperaturu da həmin nöqtəni sərin göstərir: 36,9 °C, Bakı ortası 42,9 °C.

## Sərhəd: qonşu hexagonların temperatur fərqi (yaşayış)

| Cüt | Orta | Median | p95 |
|---|---:|---:|---:|
| Rəsmi – rəsmi | 0,73 | 0,54 | 2,10 |
| Doldurulan – doldurulan | 0,59 | 0,44 | 1,65 |
| Sərhəd (doldurulan – rəsmi) | 1,87 | 0,86 | 8,61 |

Sərhəddə doldurulan tərəf orta hesabla 1,20 °C (median 0,36) istidir. Həmin cütlərdə hər iki tərəf eyni üsulla hesablananda fərq 0,21 °C-dir.

## Səbəb

Boşluğa bitişik rəsmi hexagonlarda üsul ilə rəsmi dəyərin fərqi:

| Boşluqdan məsafə, halqa | Hexagon | Orta fərq, °C | Fərqi 2 °C-dən çox olan, % |
|---:|---:|---:|---:|
| 1 | 917 | 0,59 | 9,8 |
| 2 | 747 | 0,08 | 0,4 |
| 3 | 604 | 0,07 | 0 |
| 4 | 521 | 0,05 | 0 |

Piksel səviyyəsində: boşluqdan 100–200 m-də rəsmi temperatur parlaqlıq temperaturundan 0,25 °C aşağıdır, daha uzaqda isə 0,9–1,6 °C yuxarı. Deməli, xəta rəsmi məhsulun boşluğa bitişik zolağındadır, doldurmanın özündə deyil.

## Balın paylanması (yaşayış)

| | Rəsmi | Doldurulan |
|---|---:|---:|
| Hexagon | 42 136 | 6 096 |
| Orta bal | 51,3 | 33,4 |
| p5 / p25 / median / p75 / p95 | 1,7 / 35,8 / 52,8 / 68,5 / 92,0 | 0 / 14,5 / 31,7 / 50,4 / 74,3 |
| 95-dən yuxarı | 4,13% (1 741) | 0,92% (56) |
| 5-dən aşağı | 6,04% | 14,57% |

## Mümkün düzəliş (tətbiq olunmayıb)

Boşluğa bitişik bir halqa (937 rəsmi yaşayış hexagonu) da eyni üsulla hesablansa, sərhəd fərqi adi fərqə bərabər olur: 0,71 və 0,71 °C, işarəli fərq +0,13 °C. İndiki canlı bala görə təsir: 2 255 hexagon 1-dən çox artır, 1 870 azalır; 5-dən çox artan 83, azalan 129.

import type { ScoringConfig } from "./api";
import { pct } from "./config";
import { HAS_SUMQAYIT } from "./coverage";
import type { ComponentKey } from "./weights";

export interface ComponentInfo {
  measures: string;
  how: string;
}

export function componentInfo(k: ComponentKey, c: ScoringConfig): ComponentInfo {
  const t = c.decay_tau_min;
  const k_ = c.count_k;
  const mix = `vaxt ${pct(c.mix.time)}, say ${pct(c.mix.count)}`;
  const noise = Object.values(c.noise_sources)
    .map((s) => `${s.tag === "railway" ? "dəmiryolu" : s.values.join("/")} τ=${s.tau_m} m`)
    .join(", ");
  switch (k) {
    case "transport":
      return {
        measures: "Ən yaxın metro girişinə və avtobus dayanacağına piyada vaxt.",
        how: `Vaxt OSM piyada şəbəkəsi üzrə hesablanır. Bal = 100·e^(−t/τ), τ: metro ${t.metro} dəq, avtobus ${t.bus_stop} dəq. Avtobus balı ${c.bus_factor} əmsalı ilə vurulur, ikisindən yüksəyi götürülür.${HAS_SUMQAYIT ? " Sumqayıtda metro yoxdur, orada yalnız avtobus sayılır." : ""}`,
      };
    case "education":
      return {
        measures: `Ən yaxın məktəb və bağçaya vaxt, ${c.count_window_min} dəqiqəlik piyada radiusda onların sayı.`,
        how: `Vaxt balı 100·e^(−t/τ) (τ: məktəb ${t.school}, bağça ${t.kindergarten} dəq), say balı 100·(1−e^(−n/k)) (k: məktəb ${k_.school}, bağça ${k_.kindergarten}); ${mix}.`,
      };
    case "daily":
      return {
        measures: "Market, aptek və poliklinikaya piyada vaxt və yaxınlıqdakı sayı.",
        how: `Vaxt balı 100·e^(−t/τ) (τ: market ${t.market}, aptek ${t.pharmacy}, poliklinika ${t.clinic} dəq), say balı 100·(1−e^(−n/k)) (k: market ${k_.market}, aptek ${k_.pharmacy}); ${mix}.`,
      };
    case "green":
      return {
        measures: `Ən yaxın parka (≥${c.park_min_area_ha} ha) piyada vaxt və ətrafın (~200 m) yaşıllığı (Sentinel-2 NDVI).`,
        how: `Park balı 100·e^(−t/${t.park}). Yaşıllıq faizi peyk şəkillərinin yay medianından hesablanır. İkisi birləşdirilir.`,
      };
    case "noise":
      return {
        measures: "Magistral, əsas yollar və dəmiryoluna məsafə (səs-küy proksisi, ölçülmüş desibel deyil).",
        how: `Hər mənbə üçün bal = 100·(1−e^(−d/τ)) (${noise}), ən aşağısı götürülür.${c.methods?.includes("noise_mean") ? " Hesab hexagonun içində bərabər paylanmış 49 nöqtədə aparılır və ortası götürülür." : ""}`,
      };
    case "heat":
      return {
        measures: "Yay aylarında ətrafın (~200 m) səth temperaturu (Landsat 8/9, iyun–avqust).",
        how: `Son iki yayın medianı hexagon və qonşuları üzrə ortalanır ki, bal bir isti damı yox, ətrafı göstərsin. Yaşayış ərazilərinin ən sərin 5%-i 100, ən isti 5%-i 0 bal alır, aralıqda xətti.${c.methods?.includes("heat_fill") ? " Rəsmi temperatur məhsulu boş olan yerdə və boşluğun kənarında dəyər eyni şəkillərin istilik siqnalından təxmin edilir." : ""}`,
      };
  }
}

import type { Component, ScoringConfig } from "./api";
import { pct } from "./config";
import { HAS_SUMQAYIT } from "./coverage";
import { COMPONENT_LABELS, type ComponentKey } from "./weights";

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

function lower(s: string) {
  return s.toLocaleLowerCase("az");
}

function join(names: string[]) {
  if (names.length <= 1) return names.join("");
  return `${names.slice(0, -1).join(", ")} və ${names[names.length - 1]}`;
}

function cap(s: string) {
  return s ? s.charAt(0).toLocaleUpperCase("az") + s.slice(1) : s;
}

export const STRONG_MIN = 60;
export const WEAK_MAX = 40;

export function summarize(components: Component[] | undefined, weights?: Record<string, number>): string {
  const list = (components ?? []).filter((c) => c.available && c.score !== null && c.score !== undefined && (weights?.[c.key] ?? 1) > 0);
  if (!list.length) return "";
  const sorted = [...list].sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  const strong = sorted.filter((c) => (c.score ?? 0) >= STRONG_MIN).slice(0, 2);
  const weak = sorted
    .filter((c) => (c.score ?? 0) < WEAK_MAX && !strong.includes(c))
    .slice(-2)
    .reverse();
  const n = (cs: Component[]) => join(cs.map((c) => lower(COMPONENT_LABELS[c.key])));
  if (strong.length && weak.length) return `${cap(n(strong))} güclü, ${n(weak)} zəif.`;
  if (strong.length) return `${cap(n(strong))} güclü, qalan komponentlər orta səviyyədədir.`;
  if (weak.length) return `${cap(n(weak))} zəif, güclü tərəf yoxdur.`;
  const top = sorted[0];
  return `Bütün komponentlər orta səviyyədədir, ən yaxşısı ${lower(COMPONENT_LABELS[top.key])}.`;
}

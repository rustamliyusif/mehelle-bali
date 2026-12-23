import { locative } from "../az.ts";
import { COMPONENT_KEYS, COMPONENT_LABELS, type ComponentKey } from "../weights.ts";

export interface Averages {
  score: number;
  components: (number | null)[];
  schools: number;
  markets: number;
  cells: number;
}

export interface Part {
  score: number;
  lat: number;
  lon: number;
  street: string | null;
}

export interface Unit extends Averages {
  slug: string;
  label: string;
  kind: "raion" | "place";
  raion: string;
  border: "admin" | "osm" | "point";
  min: number;
  max: number;
  heat_gap: number;
  heat_est?: number;
  levels: Record<"low" | "medium" | "high", number>;
  metro: { share: number; name: string; min?: number; mean?: number; km?: number };
  parts: [Part, Part] | null;
  center: [number, number];
  neighbours: string[];
}

export interface MehelleFile {
  computed_at: string;
  radius_m: number;
  notable: number;
  skipped: number;
  min_cells: number;
  max_low_share: number;
  methods?: string[];
  city: Averages;
  items: Unit[];
}

export interface Side {
  key: ComponentKey;
  score: number;
  city: number;
  diff: number;
}

export function decimal(v: number): string {
  return v.toFixed(1).replace(/\.0$/, "").replace(".", ",");
}

export function percent(v: number): string {
  if (v > 0 && v < 0.01) return "1%-dən az";
  return v < 1 && v > 0.99 ? "99%" : `${Math.round(v * 100)}%`;
}

export function componentName(key: ComponentKey): string {
  return COMPONENT_LABELS[key].toLocaleLowerCase("az");
}

export function sides(u: Averages, f: MehelleFile): { strong: Side[]; weak: Side[] } {
  const all = COMPONENT_KEYS.flatMap((key, j) => {
    const own = u.components[j];
    const mean = f.city.components[j];
    if (own === null || mean === null) return [];
    return [{ key, score: Math.round(own), city: Math.round(mean), diff: Math.round(own) - Math.round(mean) }];
  });
  return {
    strong: all.filter((s) => s.diff >= f.notable).sort((a, b) => b.diff - a.diff),
    weak: all.filter((s) => s.diff <= -f.notable).sort((a, b) => a.diff - b.diff),
  };
}

export function versus(own: number, city: number): string {
  const d = Math.round(own) - Math.round(city);
  if (d === 0) return "Bakı ortası ilə eynidir";
  return `Bakı ortasından ${Math.abs(d)} bal ${d > 0 ? "yüksəkdir" : "aşağıdır"}`;
}

export function intro(u: Unit, f: MehelleFile): string {
  const range = Math.round(u.min) === Math.round(u.max) ? "" : ` Ərazinin ayrı-ayrı hissələrində bal ${Math.round(u.min)} ilə ${Math.round(u.max)} arasında dəyişir.`;
  return `${locative(u.label)} orta Məhəllə Balı 100 üzərindən ${Math.round(u.score)} baldır. Bu, ${versus(u.score, f.city.score)} (${Math.round(f.city.score)} bal).${range}`;
}

export function sideText(s: Side): string {
  return `${COMPONENT_LABELS[s.key]}: ${s.score} bal, Bakı ortasından ${Math.abs(s.diff)} bal ${s.diff > 0 ? "yüksək" : "aşağı"}`;
}

export function metroText(u: Unit): string {
  const m = u.metro;
  if (m.min === undefined || m.mean === undefined) {
    return `Metroya 60 dəqiqə ərzində piyada çatmaq olmur. Ən yaxın stansiya: ${m.name}, ərazinin mərkəzindən düz xətlə ${decimal(m.km ?? 0)} km.`;
  }
  const mean = Math.round(m.mean);
  const time = m.min === mean ? `${mean} dəqiqə piyada` : `ən yaxın hissədən ${m.min} dəqiqə, orta hesabla ${mean} dəqiqə piyada`;
  const note = m.share < 0.995 ? ` Orta vaxt metroya 60 dəqiqə ərzində çatan hexagonlar üzrədir (${percent(m.share)}).` : "";
  return `Ən yaxın stansiya: ${m.name}, ${time}.${note}`;
}

export function countsText(u: Averages, f: MehelleFile): string {
  return `15 dəqiqəlik piyada məsafədə orta hesabla ${decimal(u.schools)} məktəb və ${decimal(u.markets)} market var. Bakı ortası: ${decimal(f.city.schools)} məktəb və ${decimal(f.city.markets)} market.`;
}

export function streetName(s: string): string {
  return s.split(/\s*\\/)[0].replace(/\bküç\.\s*(?=\S)/, "küçəsi, ").replace(/\bküç\.$/, "küçəsi");
}

export function partText(p: Part): string {
  return p.street ? `${streetName(p.street)} ətrafı` : "Xəritədə göstərilən hissə";
}

export function borderText(u: Unit, f: MehelleFile): string {
  if (u.kind === "raion") {
    return u.slug === "abseron-rayonu"
      ? "Sərhəd geoBoundaries inzibati sərhədidir. Bakı ilə sərhəddə qalan hexagonlar ən yaxın OpenStreetMap yerinə görə bölünüb, ona görə kənarlar təxminidir."
      : "Sərhəd OpenStreetMap-dəki inzibati rayon sərhədidir.";
  }
  if (u.border === "osm") {
    return "Sərhəd OpenStreetMap-də bu yer üçün çəkilmiş konturdur, rəsmi inzibati sərhəd deyil. Konturun içində ayrıca çəkilmiş daha kiçik yer varsa, həmin hissə bura daxil edilmir.";
  }
  return `Sərhəd təxminidir. OpenStreetMap-də bu yerin konturu yoxdur, yalnız nöqtəsi var. Nöqtədən ən çox ${decimal(f.radius_m / 1000)} km uzaqda olan və başqa yerə daha yaxın olmayan hexagonlar götürülüb.`;
}

export function reliabilityText(u: Unit): string {
  const names = { high: "yüksək", medium: "orta", low: "aşağı" } as const;
  const shares = (["high", "medium", "low"] as const).filter((k) => u.levels[k] > 0).map((k) => `${names[k]} ${percent(u.levels[k])}`);
  const base = `Etibarlılığa görə hexagonların payı: ${shares.join(", ")}.`;
  return u.levels.low >= 0.4 ? `${base} Bu ərazidə açıq data azdır, rəqəmlər təxminidir.` : base;
}

export function heatText(u: Unit): string | null {
  if (u.heat_est) return `İstilik hexagonların ${percent(u.heat_est)}-ində təxminidir: orada Landsat temperatur məhsulu boşdur və ya boşluğun kənarında etibarsızdır, dəyər eyni şəkillərin istilik siqnalından hesablanıb.`;
  if (!u.heat_gap) return null;
  if (u.components[COMPONENT_KEYS.indexOf("heat")] === null) return "İstilik datası bu ərazidə yoxdur, onun çəkisi qalan komponentlərə paylanıb.";
  return `İstilik datası olmayan hexagonların payı ${percent(u.heat_gap)}, orta bal qalan hexagonlardan hesablanıb.`;
}

export function title(u: Unit, raion: string): string {
  const where = u.kind === "raion" || u.label.includes(raion) ? "" : ` (${raion})`;
  return `${u.label}${where}: orta bal ${Math.round(u.score)}/100 — Məhəllə Balı`;
}

export function description(u: Unit, f: MehelleFile): string {
  const { strong, weak } = sides(u, f);
  const brief = (name: string, s?: Side) => (s ? ` ${name} tərəf: ${componentName(s.key)} (${s.score}, Bakı ortası ${s.city}).` : "");
  const metro = u.metro.mean === undefined || u.metro.share < 0.5 ? "" : ` Metro ${u.metro.name}: orta hesabla ${Math.round(u.metro.mean)} dəqiqə piyada.`;
  const text = `${u.label}: orta Məhəllə Balı ${Math.round(u.score)}, Bakı ortası ${Math.round(f.city.score)}.${brief("Güclü", strong[0])}${brief("Zəif", weak[0])}${metro}`;
  return text.length > 130 ? text : `${text} Məktəb, market, yaşıllıq və səs-küy açıq datadan hesablanıb.`;
}

import { locative } from "../az.ts";
import { AIR_TEXT, BUS_GAP_TEXT, NO_METRO_TEXT, NOT_IN_SCORE, SUMQAYIT_SLUG } from "../region.ts";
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
  bus?: { share: number; mean?: number };
  industry?: { median_m: number; within_km: number };
  train?: { name: string; km: number };
  bus_gap?: boolean;
  bus_line?: number;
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
  bus_note?: number;
  city: Averages;
  sumqayit?: Averages;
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

export interface Base {
  name: string;
  from: string;
  mean: Averages;
}

export function baseOf(u: Unit, f: MehelleFile): Base {
  if (f.sumqayit && u.kind === "place" && u.raion === SUMQAYIT_SLUG) return { name: "Sumqayıt ortası", from: "Sumqayıt ortasından", mean: f.sumqayit };
  return { name: "Bakı ortası", from: "Bakı ortasından", mean: f.city };
}

export function heatMostlyEstimated(u: Unit): boolean {
  return (u.heat_est ?? 0) > 0.5;
}

export function sides(u: Unit, f: MehelleFile): { strong: Side[]; weak: Side[] } {
  const base = baseOf(u, f).mean;
  const all = COMPONENT_KEYS.flatMap((key, j) => {
    const own = u.components[j];
    const mean = base.components[j];
    if (own === null || mean === null || (key === "heat" && heatMostlyEstimated(u))) return [];
    return [{ key, score: Math.round(own), city: Math.round(mean), diff: Math.round(own) - Math.round(mean) }];
  });
  return {
    strong: all.filter((s) => s.diff >= f.notable).sort((a, b) => b.diff - a.diff),
    weak: all.filter((s) => s.diff <= -f.notable).sort((a, b) => a.diff - b.diff),
  };
}

export function noSideText(u: Unit, f: MehelleFile, way: "yüksək" | "aşağı"): string {
  const who = heatMostlyEstimated(u) ? "İstilikdən başqa heç bir komponent" : "Heç bir komponent";
  return `${who} ${baseOf(u, f).from} ${f.notable} və daha çox bal ${way} deyil.`;
}

export function versus(u: Unit, f: MehelleFile): string {
  const b = baseOf(u, f);
  const d = Math.round(u.score) - Math.round(b.mean.score);
  if (d === 0) return `${b.name} ilə eynidir`;
  return `${b.from} ${Math.abs(d)} bal ${d > 0 ? "yüksəkdir" : "aşağıdır"}`;
}

export function intro(u: Unit, f: MehelleFile): string {
  const range = Math.round(u.min) === Math.round(u.max) ? "" : ` Ərazinin ayrı-ayrı hissələrində bal ${Math.round(u.min)} ilə ${Math.round(u.max)} arasında dəyişir.`;
  const b = baseOf(u, f);
  const baku = b.mean === f.city ? "" : ` Bakı ortası ${Math.round(f.city.score)} baldır.`;
  return `${locative(u.label)} orta Məhəllə Balı 100 üzərindən ${Math.round(u.score)} baldır. Bu, ${versus(u, f)} (${Math.round(b.mean.score)} bal).${baku}${range}`;
}

export function sideText(s: Side, from: string): string {
  return `${COMPONENT_LABELS[s.key]}: ${s.score} bal, ${from} ${Math.abs(s.diff)} bal ${s.diff > 0 ? "yüksək" : "aşağı"}`;
}

export function busText(u: Unit): string {
  const b = u.bus;
  if (!b || b.mean === undefined) return "Avtobus dayanacağına 60 dəqiqə ərzində piyada çatmaq olmur.";
  const note = b.share < 0.995 ? ` Orta vaxt dayanacağa 60 dəqiqə ərzində çatan hexagonlar üzrədir (${percent(b.share)}).` : "";
  return `Avtobus dayanacağına orta hesabla ${Math.max(1, Math.round(b.mean))} dəqiqə piyada.${note}`;
}

export function industryText(u: Unit): string | null {
  if (!u.industry) return null;
  const { median_m: m, within_km: near } = u.industry;
  const far = m < 100 ? "100 m-dən azdır" : m < 1000 ? `${m} metrdir` : `${decimal(m / 1000)} kilometrdir`;
  return `Ən yaxın sənaye zonasına düz xətlə məsafənin medianı ${far}${near >= 0.01 ? `, hexagonların ${percent(near)}-i 1 kilometrdən yaxındadır` : ""}. OpenStreetMap-də sənaye kimi işarələnən ərazilərə anbar və ofislər də düşür. ${AIR_TEXT} ${NOT_IN_SCORE}`;
}

export function trainText(u: Unit): string | null {
  if (!u.train) return null;
  return `Ən yaxın qatar stansiyası: ${u.train.name}, ərazinin mərkəzindən düz xətlə ${decimal(u.train.km)} km. ${NOT_IN_SCORE}`;
}

export function metroText(u: Unit): string {
  if (u.bus) return `${NO_METRO_TEXT}. ${busText(u)}${u.bus_gap ? ` ${BUS_GAP_TEXT}` : ""}`;
  const m = u.metro;
  if (m.min === undefined || m.mean === undefined) {
    return `Metroya 60 dəqiqə ərzində piyada çatmaq olmur. Ən yaxın stansiya: ${m.name}, ərazinin mərkəzindən düz xətlə ${decimal(m.km ?? 0)} km.`;
  }
  const mean = Math.round(m.mean);
  const time = m.min === mean ? `${mean} dəqiqə piyada` : `ən yaxın hissədən ${m.min} dəqiqə, orta hesabla ${mean} dəqiqə piyada`;
  const note = m.share < 0.995 ? ` Orta vaxt metroya 60 dəqiqə ərzində çatan hexagonlar üzrədir (${percent(m.share)}).` : "";
  return `Ən yaxın stansiya: ${m.name}, ${time}.${note}`;
}

export function countsText(u: Unit, f: MehelleFile): string {
  const b = baseOf(u, f);
  return `15 dəqiqəlik piyada məsafədə orta hesabla ${decimal(u.schools)} məktəb və ${decimal(u.markets)} market var. ${b.name}: ${decimal(b.mean.schools)} məktəb və ${decimal(b.mean.markets)} market.`;
}

export function streetName(s: string): string {
  return s.split(/\s*\\/)[0].replace(/\bküç\.\s*(?=\S)/, "küçəsi, ").replace(/\bküç\.$/, "küçəsi");
}

export function partText(p: Part): string {
  return p.street ? `${streetName(p.street)} ətrafı` : "Xəritədə göstərilən hissə";
}

export function borderText(u: Unit, f: MehelleFile): string {
  if (u.slug === SUMQAYIT_SLUG) {
    return "Sərhəd OpenStreetMap-dəki inzibati sərhədə əsaslanır, Corat və Hacı Zeynalabdin qəsəbələri daxildir. geoBoundaries sərhədindən fərqlənən yerlərdə kənarlar təxminidir.";
  }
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
  if (u.components[COMPONENT_KEYS.indexOf("heat")] === null) return "İstilik datası bu ərazidə yoxdur, onun çəkisi qalan komponentlərə paylanıb. Başqa ərazilərlə müqayisə tam bərabər deyil.";
  return `İstilik datası olmayan hexagonların payı ${percent(u.heat_gap)}, onun orta balı qalan hexagonlardan hesablanıb. Başqa ərazilərlə müqayisə tam bərabər deyil.`;
}

export function title(u: Unit, raion: string): string {
  const where = u.kind === "raion" || u.label.includes(raion) ? "" : ` (${raion})`;
  return `${u.label}${where}: orta bal ${Math.round(u.score)}/100 — Məhəllə Balı`;
}

export function description(u: Unit, f: MehelleFile): string {
  const { strong, weak } = sides(u, f);
  const b = baseOf(u, f);
  const brief = (name: string, s?: Side) => (s ? ` ${name} tərəf: ${componentName(s.key)} (${s.score}, ${b.name} ${s.city}).` : "");
  const metro = u.bus ? ` ${busText(u)}` : u.metro.mean === undefined || u.metro.share < 0.5 ? "" : ` Metro ${u.metro.name}: orta hesabla ${Math.round(u.metro.mean)} dəqiqə piyada.`;
  const text = `${u.label}: orta Məhəllə Balı ${Math.round(u.score)}, ${b.name} ${Math.round(b.mean.score)}.${brief("Güclü", strong[0])}${brief("Zəif", weak[0])}${metro}`;
  return text.length > 130 ? text : `${text} Məktəb, market, yaşıllıq və səs-küy açıq datadan hesablanıb.`;
}

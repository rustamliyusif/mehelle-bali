import tokens from "./data/tokens.json" with { type: "json" };
import { SCORE_NA, THEME_COLOR, VIRIDIS } from "../../web/src/styles/tokens.ts";

export const FPS = 30;

export type SceneId = "hook" | "problem" | "opening" | "how" | "priority" | "compare" | "transparency" | "cta";

export const SCENE_ORDER: SceneId[] = ["hook", "problem", "opening", "how", "priority", "compare", "transparency", "cta"];

export type FormatId = "horizontal" | "vertical";

export const FORMATS: Record<FormatId, { id: string; width: number; height: number; seconds: Record<SceneId, number> }> = {
  horizontal: {
    id: "Horizontal",
    width: 1920,
    height: 1080,
    seconds: { hook: 4, problem: 4, opening: 6, how: 10, priority: 7, compare: 5, transparency: 4, cta: 5 },
  },
  vertical: {
    id: "Vertical",
    width: 1080,
    height: 1920,
    seconds: { hook: 3, problem: 2.5, opening: 4.5, how: 7, priority: 4.5, compare: 3, transparency: 2.5, cta: 3 },
  },
};

export function sceneFrames(format: FormatId): { id: SceneId; from: number; frames: number }[] {
  let from = 0;
  return SCENE_ORDER.map((id) => {
    const frames = Math.round(FORMATS[format].seconds[id] * FPS);
    const s = { id, from, frames };
    from += frames;
    return s;
  });
}

export function totalFrames(format: FormatId): number {
  return sceneFrames(format).reduce((a, s) => a + s.frames, 0);
}

export const SITE = "mehelle-bali.vercel.app";

export const TEXT = {
  listings: [
    { claim: "Metroya yaxın!", price: "145 000 ₼", meta: "3 otaq · 92 m² · Nəsimi" },
    { claim: "İnfrastruktur var!", price: "118 500 ₼", meta: "2 otaq · 68 m² · Yasamal" },
    { claim: "Sakit məhəllə!", price: "96 000 ₼", meta: "3 otaq · 84 m² · Xırdalan" },
  ],
  problem: "Bəs bunu kim ölçür?",
  problemSub: "Elanda yazılır, amma ölçülmür.",
  brand: "Məhəllə Balı",
  openingSub: (n: string) => `${n} yaşayış hexagonu · hər biri 0–100 bal`,
  howTitle: "Hər bal izah olunur",
  priority: "Sənin üçün vacib olanı seç",
  compare: "İki ünvanı yan-yana qoy",
  transparency: "Açıq data. Şəffaf hesablama.",
  sources: [
    { name: "OpenStreetMap", what: "metro, avtobus, məktəb, market, park, yollar", icon: "map" },
    { name: "Copernicus Sentinel-2", what: "yaşıllıq indeksi (NDVI), 500 m radius", icon: "leaf" },
    { name: "USGS Landsat 8/9", what: "yay aylarında səth temperaturu", icon: "sun" },
  ],
  cta: "Bakı və Abşeron üçün",
  attribution: "© OpenStreetMap contributors",
  boundaryAttribution: "Sərhəd: geoBoundaries",
};

export const SUBTITLES: Record<SceneId, string> = {
  hook: "Metroya yaxın! İnfrastruktur var! Sakit məhəllə!",
  problem: "Bəs bunu kim ölçür?",
  opening: "Məhəllə Balı: Bakı və Abşeronun hər yaşayış məhəlləsinə 0–100 bal.",
  how: "28 May: altı komponent, hər biri real datadan və izahı ilə.",
  priority: "Sənin üçün vacib olanı seç: çəkiləri dəyiş, xəritə dərhal yenilənir.",
  compare: "İki ünvanı yan-yana qoy: hansı komponentdə kim qalibdir.",
  transparency: "Açıq data. Şəffaf hesablama. OpenStreetMap, Sentinel-2, Landsat.",
  cta: "Məhəllə Balı. mehelle-bali.vercel.app. Bakı və Abşeron üçün.",
};

export const DARK = tokens.dark as Record<string, string>;
export const LIGHT = tokens.light as Record<string, string>;
export const BG = THEME_COLOR;
export { SCORE_NA, VIRIDIS };

export const FONT = "Inter";
export const EASE: [number, number, number, number] = [0.2, 0, 0, 1];
export const SPRING = { damping: 200, mass: 0.9, stiffness: 120 };
export const SPRING_SOFT = { damping: 30, mass: 1, stiffness: 90 };

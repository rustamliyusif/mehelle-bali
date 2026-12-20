import { INK_DARK, INK_LIGHT, SCORE_NA, VIRIDIS } from "@/styles/tokens";

export { VIRIDIS };

function hexToRgb(h: string): [number, number, number] {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function scoreRgb(score: number): [number, number, number] {
  const s = Math.max(0, Math.min(100, score));
  for (let i = 1; i < VIRIDIS.length; i++) {
    const [b, cb] = VIRIDIS[i];
    if (s <= b) {
      const [a, ca] = VIRIDIS[i - 1];
      const t = (s - a) / (b - a);
      const x = hexToRgb(ca);
      const y = hexToRgb(cb);
      return x.map((v, j) => Math.round(v + (y[j] - v) * t)) as [number, number, number];
    }
  }
  return hexToRgb(VIRIDIS[VIRIDIS.length - 1][1]);
}

export function scoreColor(score: number | null | undefined): string {
  if (score === null || score === undefined || !Number.isFinite(score)) return SCORE_NA;
  const m = scoreRgb(score);
  return `rgb(${m[0]}, ${m[1]}, ${m[2]})`;
}

function channel(c: number): number {
  const s = c / 255;
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
}

export function luminance([r, g, b]: [number, number, number]): number {
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

export function contrast(a: [number, number, number], b: [number, number, number]): number {
  const la = luminance(a);
  const lb = luminance(b);
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

export function textOn(score: number | null | undefined): string {
  const bg = score === null || score === undefined || !Number.isFinite(score) ? hexToRgb(SCORE_NA) : scoreRgb(score);
  return contrast(bg, hexToRgb(INK_DARK)) >= contrast(bg, hexToRgb(INK_LIGHT)) ? INK_DARK : INK_LIGHT;
}

const LEGEND_STOPS = Array.from({ length: 21 }, (_, i) => i * 5);
export const VIRIDIS_CSS = `linear-gradient(to right, ${LEGEND_STOPS.map((s) => `${scoreColor(s)} ${s}%`).join(", ")})`;

export function scoreTextContrast(score: number): number {
  const bg = scoreRgb(score);
  return Math.max(contrast(bg, hexToRgb(INK_DARK)), contrast(bg, hexToRgb(INK_LIGHT)));
}

export const VIRIDIS: [number, string][] = [
  [0, "#440154"],
  [20, "#414487"],
  [40, "#2a788e"],
  [60, "#22a884"],
  [80, "#7ad151"],
  [100, "#fde725"],
];

function hexToRgb(h: string): [number, number, number] {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function scoreColor(score: number | null | undefined): string {
  if (score === null || score === undefined || !Number.isFinite(score)) return "#9ca3af";
  const s = Math.max(0, Math.min(100, score));
  for (let i = 1; i < VIRIDIS.length; i++) {
    const [b, cb] = VIRIDIS[i];
    if (s <= b) {
      const [a, ca] = VIRIDIS[i - 1];
      const t = (s - a) / (b - a);
      const x = hexToRgb(ca);
      const y = hexToRgb(cb);
      const m = x.map((v, j) => Math.round(v + (y[j] - v) * t));
      return `rgb(${m[0]}, ${m[1]}, ${m[2]})`;
    }
  }
  return VIRIDIS[VIRIDIS.length - 1][1];
}

export function textOn(score: number | null | undefined): string {
  return score !== null && score !== undefined && score >= 55 ? "#111827" : "#ffffff";
}

const LEGEND_STOPS = Array.from({ length: 21 }, (_, i) => i * 5);
export const VIRIDIS_CSS = `linear-gradient(to right, ${LEGEND_STOPS.map((s) => `${scoreColor(s)} ${s}%`).join(", ")})`;

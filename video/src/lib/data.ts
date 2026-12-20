import boundaryJson from "../data/boundary.json";
import hexJson from "../data/hexes.json";
import metaJson from "../data/meta.json";

export type Weights = Record<string, number>;
export const COMP_KEYS = ["transport", "education", "daily", "green", "noise", "heat"] as const;

type HexData = { cells: number[][]; scores: number[][]; ids: string[]; bbox: [number, number, number, number] };
const HEX = hexJson as unknown as HexData;

export type CardData = {
  h3_id: string;
  title: string;
  subtitle: string | null;
  final: number;
  components: { key: string; label: string; score: number | null; explain: string }[];
  explanations: string[];
  point: [number, number];
};

export const META = metaJson as unknown as {
  computed_at: string;
  residential: number;
  weights: { balanced: Weights; family: Weights };
  weakest: { enabled: boolean; n: number; share: number };
  focus: [number, number];
  card: CardData;
  compare: CardData[];
};

export const BOUNDARY = boundaryJson as { region: string; ring: number[] }[];

function ringPath(r: number[]) {
  let d = `M${r[0]} ${r[1]}`;
  for (let i = 2; i < r.length; i += 2) d += `L${r[i]} ${r[i + 1]}`;
  return d + "Z";
}

export const HEX_PATHS = HEX.cells.map(ringPath);
export const BOUNDARY_PATHS = BOUNDARY.map((b) => ({ region: b.region, d: ringPath(b.ring), length: perimeter(b.ring) }));
export const HEX_BBOX = HEX.bbox;
export const HEX_IDS = HEX.ids;
export const FINAL = HEX.scores.map((s) => s[0]);
const COMP = HEX.scores.map((s) => s.slice(1));

function perimeter(r: number[]) {
  let L = 0;
  for (let i = 2; i < r.length; i += 2) L += Math.hypot(r[i] - r[i - 2], r[i + 1] - r[i - 1]);
  return L;
}

export function blend(s: number[], w: number[], weakest = META.weakest): number {
  let num = 0;
  let den = 0;
  const use: number[] = [];
  for (let i = 0; i < s.length; i++) {
    if (s[i] >= 0 && w[i] > 0) {
      num += s[i] * w[i];
      den += w[i];
      use.push(i);
    }
  }
  if (den === 0) return NaN;
  const mean = num / den;
  if (!weakest.enabled || !use.length) return mean;
  const low = use.sort((a, b) => s[a] - s[b] || a - b).slice(0, weakest.n);
  const lowMean = low.reduce((a, i) => a + s[i], 0) / low.length;
  return (1 - weakest.share) * mean + weakest.share * lowMean;
}

const wVec = (w: Weights) => COMP_KEYS.map((k) => w[k]);
export const BALANCED = COMP.map((s) => blend(s, wVec(META.weights.balanced)));
export const FAMILY = COMP.map((s) => blend(s, wVec(META.weights.family)));

export const FOCUS_INDEX = HEX_IDS.indexOf(META.card.h3_id);

export const HEX_CENTERS = HEX.cells.map((c) => {
  let x = 0;
  let y = 0;
  for (let i = 0; i < 12; i += 2) {
    x += c[i];
    y += c[i + 1];
  }
  return [x / 6, y / 6] as [number, number];
});

const dists = HEX_CENTERS.map(([x, y]) => Math.hypot(x - META.focus[0], y - META.focus[1]));
const maxD = Math.max(...dists);
export const WAVE = dists.map((d) => Math.sqrt(d / maxD));

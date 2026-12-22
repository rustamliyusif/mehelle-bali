import { COMPONENT_KEYS, type ComponentKey, type Weights } from "../weights.ts";

export interface Weakest {
  enabled: boolean;
  n: number;
  share: number;
}

export type Scores = (number | null)[];

export interface Blend {
  mean: number;
  final: number;
  weakest: ComponentKey[];
}

export function round1(x: number): number {
  const quarters = x * 4;
  if (Number.isInteger(quarters) && quarters % 2 !== 0) return (2 * Math.round((quarters * 5) / 4)) / 10;
  return Number(x.toFixed(1));
}

export function roundEven(x: number): number {
  const f = Math.floor(x);
  const d = x - f;
  if (d !== 0.5) return Math.round(x);
  return f % 2 === 0 ? f : f + 1;
}

export function blend(s: Scores, w: Weights, weakest: Weakest): Blend | null {
  let sum = 0;
  let total = 0;
  const used: number[] = [];
  for (let j = 0; j < COMPONENT_KEYS.length; j += 1) {
    const v = s[j];
    const wj = w[COMPONENT_KEYS[j]];
    if (v === null || !(wj > 0)) continue;
    sum += v * wj;
    total += wj;
    used.push(j);
  }
  if (!used.length) return null;
  const mean = sum / total;
  const n = weakest.enabled ? weakest.n : 0;
  if (n <= 0) return { mean, final: mean, weakest: [] };
  used.sort((a, b) => s[a]! - s[b]! || a - b);
  const low = used.slice(0, n);
  const lowMean = low.reduce((acc, j) => acc + s[j]!, 0) / low.length;
  return { mean, final: (1 - weakest.share) * mean + weakest.share * lowMean, weakest: low.map((j) => COMPONENT_KEYS[j]) };
}

export function extremes(s: Scores, w: Weights): { best: ComponentKey | null; worst: ComponentKey | null } {
  let hi = -1;
  let lo = -1;
  for (let j = 0; j < COMPONENT_KEYS.length; j += 1) {
    const v = s[j];
    if (v === null || !(w[COMPONENT_KEYS[j]] > 0)) continue;
    if (hi < 0 || v > s[hi]!) hi = j;
    if (lo < 0 || v < s[lo]!) lo = j;
  }
  return { best: hi < 0 ? null : COMPONENT_KEYS[hi], worst: lo < 0 ? null : COMPONENT_KEYS[lo] };
}

export function effectivePct(s: Scores, w: Weights): number[] {
  const used = COMPONENT_KEYS.map((k, j) => (s[j] === null ? 0 : w[k]));
  const total = used.reduce((a, b) => a + b, 0);
  return used.map((v) => (total > 0 ? (v / total) * 100 : 0));
}

export function weightsPct(w: Weights): Record<ComponentKey, number> {
  const total = COMPONENT_KEYS.reduce((a, k) => a + w[k], 0);
  return Object.fromEntries(COMPONENT_KEYS.map((k) => [k, round1((w[k] / total) * 100)])) as Record<ComponentKey, number>;
}

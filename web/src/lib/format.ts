import type { ComponentKey } from "./weights";
import type { Reliability } from "./api";

const RULES: [ComponentKey, RegExp][] = [
  ["transport", /metro|avtobus/i],
  ["education", /məktəb|bağça/i],
  ["daily", /market|aptek|poliklinika/i],
  ["green", /park|ndvi|yaşıllıq/i],
  ["noise", /səs-küy|magistral|dəmiryol/i],
  ["heat", /temperatur/i],
];

export function groupExplanations(lines: string[] = []): Partial<Record<ComponentKey, string[]>> {
  const out: Partial<Record<ComponentKey, string[]>> = {};
  for (const line of lines) {
    const hit = RULES.find(([, re]) => re.test(line));
    if (!hit) continue;
    (out[hit[0]] ??= []).push(line);
  }
  return out;
}

export const RELIABILITY_AZ: Record<Reliability, string> = {
  high: "yüksək",
  medium: "orta",
  low: "aşağı",
};

export function formatDate(iso?: string): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getUTCDate())}.${p(d.getUTCMonth() + 1)}.${d.getUTCFullYear()}`;
}

export function round(v?: number | null): string {
  return v === null || v === undefined || !Number.isFinite(v) ? "—" : String(Math.round(v));
}

export function locationTitle(r: { place?: string; raion?: string; region?: string }): string {
  return r.raion || r.place || r.region || "Seçilmiş nöqtə";
}

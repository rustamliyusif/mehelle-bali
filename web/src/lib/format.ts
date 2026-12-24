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

type Named = { place?: { title: string; subtitle?: string }; raion?: string; region?: string };

export function locationTitle(r: Named, name?: string | null): string {
  return name || r.place?.title || r.raion || r.region || "Seçilmiş nöqtə";
}

export function locationSubtitle(r: Named, name?: string | null): string {
  const raw = r.place?.subtitle || [r.raion, r.region].filter(Boolean).join(" · ");
  const key = name?.trim().toLocaleLowerCase("az");
  if (!key) return raw;
  return raw
    .split(" · ")
    .filter((p) => p && p.toLocaleLowerCase("az") !== key)
    .join(" · ");
}

export function decimal(v: number): string {
  return v.toFixed(1).replace(".", ",");
}

export function distance(m: number): string {
  return m < 1000 ? `${m} m` : `${decimal(m / 1000).replace(/,0$/, "")} km`;
}

export function placeKey(p: { lat: number; lon: number }): string {
  return `${p.lat.toFixed(5)},${p.lon.toFixed(5)}`;
}

export function num(n: number): string {
  return String(n).replace(/\B(?=(\d{3})+$)/g, " ");
}

import { SUMQAYIT_SLUG } from "../region.ts";

export const MINUTE_KEYS = ["metro", "bus", "school", "kindergarten", "market", "pharmacy", "clinic", "park", "university", "hospital"] as const;
export const DISTANCE_KEYS = ["sea", "industry"] as const;
export const SCORE_KEYS = ["quiet", "green", "heat", "min"] as const;
export type MinuteKey = (typeof MINUTE_KEYS)[number];
export type ScoreKey = (typeof SCORE_KEYS)[number];
export type DistanceKey = (typeof DISTANCE_KEYS)[number];
export type LimitKey = MinuteKey | DistanceKey | ScoreKey;
export type ConditionKey = LimitKey | "raion" | "est";
export type Limits = Partial<Record<LimitKey, number>>;

export interface Rules {
  limits: Limits;
  raions: string[];
  hideEstimates: boolean;
}

export interface FinderProfile {
  id: string;
  label: string;
  description: string;
  rules: Limits;
}

export interface FinderConfig {
  minutes: number[];
  split_cells: number;
  small_cells: number;
  top: number;
  relax_score: number;
  distances: Record<DistanceKey, number[]>;
  profiles: FinderProfile[];
}

export const NO_RULES: Rules = { limits: {}, raions: [], hideEstimates: false };
export const LIMIT_KEYS: readonly LimitKey[] = [...MINUTE_KEYS, ...DISTANCE_KEYS, ...SCORE_KEYS];
export const SCORE_STEP = 5;
const PARAM = "uygun";
const RAION = /^[a-z]{2,20}$/;

export function isMinute(k: ConditionKey): k is MinuteKey {
  return (MINUTE_KEYS as readonly string[]).includes(k);
}

export function isDistance(k: ConditionKey): k is DistanceKey {
  return (DISTANCE_KEYS as readonly string[]).includes(k);
}

export function atMost(k: ConditionKey): boolean {
  return isMinute(k) || k === "sea";
}

function allowed(k: LimitKey, v: number, config: FinderConfig): boolean {
  if (isMinute(k)) return config.minutes.includes(v);
  if (isDistance(k)) return config.distances[k].includes(v);
  return v > 0 && v <= 100 && v % SCORE_STEP === 0;
}

export function hasRules(r: Rules): boolean {
  return Object.keys(r.limits).length > 0 || r.raions.length > 0 || r.hideEstimates;
}

export function onlySumqayit(r: Rules): boolean {
  return r.raions.length === 1 && r.raions[0] === SUMQAYIT_SLUG;
}

export function effective(r: Rules): Rules {
  return onlySumqayit(r) && r.limits.metro !== undefined ? withLimit(r, "metro", null) : r;
}

export function withLimit(r: Rules, k: LimitKey, v: number | null): Rules {
  const limits = { ...r.limits };
  if (v === null || v <= 0) delete limits[k];
  else limits[k] = v;
  return { ...r, limits };
}

export function sameLimits(a: Limits, b: Limits): boolean {
  return LIMIT_KEYS.every((k) => a[k] === b[k]);
}

export function rulesFromParams(params: URLSearchParams, config: FinderConfig): Rules {
  const out: Rules = { limits: {}, raions: [], hideEstimates: false };
  for (const part of (params.get(PARAM) ?? "").slice(0, 400).split(",")) {
    const [key, value = ""] = part.split(":");
    if (key === "raion") out.raions = [...new Set(value.split(".").filter((v) => RAION.test(v)))].sort();
    else if (key === "est") out.hideEstimates = value === "0";
    else if ((LIMIT_KEYS as string[]).includes(key) && /^\d{1,4}$/.test(value)) {
      const v = Number(value);
      if (allowed(key as LimitKey, v, config)) out.limits[key as LimitKey] = v;
    }
  }
  return out;
}

export function rulesToParams(r: Rules, p: URLSearchParams): void {
  const parts = LIMIT_KEYS.flatMap((k) => (r.limits[k] === undefined ? [] : [`${k}:${r.limits[k]}`]));
  if (r.raions.length) parts.push(`raion:${[...r.raions].sort().join(".")}`);
  if (r.hideEstimates) parts.push("est:0");
  if (parts.length) p.set(PARAM, parts.join(","));
  else p.delete(PARAM);
}

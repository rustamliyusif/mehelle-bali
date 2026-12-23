export const MINUTE_KEYS = ["metro", "bus", "school", "kindergarten", "market", "pharmacy", "clinic", "park"] as const;
export const SCORE_KEYS = ["quiet", "green", "heat", "min"] as const;
export type MinuteKey = (typeof MINUTE_KEYS)[number];
export type ScoreKey = (typeof SCORE_KEYS)[number];
export type LimitKey = MinuteKey | ScoreKey;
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
  profiles: FinderProfile[];
}

export const NO_RULES: Rules = { limits: {}, raions: [], hideEstimates: false };
export const LIMIT_KEYS: readonly LimitKey[] = [...MINUTE_KEYS, ...SCORE_KEYS];
export const SCORE_STEP = 5;
const PARAM = "uygun";
const RAION = /^[a-z]{2,20}$/;

export function isMinute(k: ConditionKey): k is MinuteKey {
  return (MINUTE_KEYS as readonly string[]).includes(k);
}

export function hasRules(r: Rules): boolean {
  return Object.keys(r.limits).length > 0 || r.raions.length > 0 || r.hideEstimates;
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

export function rulesFromParams(params: URLSearchParams, minutes: number[]): Rules {
  const out: Rules = { limits: {}, raions: [], hideEstimates: false };
  for (const part of (params.get(PARAM) ?? "").slice(0, 400).split(",")) {
    const [key, value = ""] = part.split(":");
    if (key === "raion") out.raions = [...new Set(value.split(".").filter((v) => RAION.test(v)))].sort();
    else if (key === "est") out.hideEstimates = value === "0";
    else if ((LIMIT_KEYS as string[]).includes(key) && /^\d{1,3}$/.test(value)) {
      const v = Number(value);
      if (isMinute(key as LimitKey) ? minutes.includes(v) : v > 0 && v <= 100 && v % SCORE_STEP === 0) out.limits[key as LimitKey] = v;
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

export const COMPONENT_KEYS = ["transport", "education", "daily", "green", "noise", "heat"] as const;
export type ComponentKey = (typeof COMPONENT_KEYS)[number];
export type Weights = Record<ComponentKey, number>;

export const COMPONENT_LABELS: Record<ComponentKey, string> = {
  transport: "Nəqliyyat",
  education: "Təhsil",
  daily: "Gündəlik ehtiyac",
  green: "Yaşıllıq",
  noise: "Səs-küy",
  heat: "İstilik",
};

export const DEFAULT_WEIGHTS: Weights = {
  transport: 25,
  education: 20,
  daily: 20,
  green: 15,
  noise: 10,
  heat: 10,
};

export function weightsFromParams(params: URLSearchParams): Weights {
  const w = { ...DEFAULT_WEIGHTS };
  for (const k of COMPONENT_KEYS) {
    const raw = params.get(`w_${k}`);
    if (raw === null) continue;
    const v = Number(raw);
    if (Number.isFinite(v) && v >= 0 && v <= 100) w[k] = Math.round(v);
  }
  return w;
}

export function isDefault(w: Weights): boolean {
  return COMPONENT_KEYS.every((k) => w[k] === DEFAULT_WEIGHTS[k]);
}

export function weightsSum(w: Weights): number {
  return COMPONENT_KEYS.reduce((s, k) => s + w[k], 0);
}

export function weightsToParams(w: Weights, base?: URLSearchParams): URLSearchParams {
  const p = new URLSearchParams(base);
  for (const k of COMPONENT_KEYS) p.delete(`w_${k}`);
  if (!isDefault(w)) for (const k of COMPONENT_KEYS) p.set(`w_${k}`, String(w[k]));
  return p;
}

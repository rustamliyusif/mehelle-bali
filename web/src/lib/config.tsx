"use client";

import { createContext, useContext } from "react";
import type { ScoringConfig } from "./api";

export const ConfigContext = createContext<ScoringConfig | null>(null);

export function useConfig(): ScoringConfig {
  const c = useContext(ConfigContext);
  if (!c) throw new Error("ScoringConfig yüklənməyib");
  return c;
}

export function pct(x: number): string {
  return `${Math.round(x * 100)}%`;
}

export function formulaText(c: ScoringConfig): string {
  const w = c.weakest;
  if (!w.enabled || w.n <= 0 || w.share <= 0) return "bal Σ(bal × çəki) / Σ çəki ilə hesablanır";
  return `bal çəkili ortalama (${pct(1 - w.share)}) və ən zəif ${w.n} komponentin ortalamasından (${pct(w.share)}) hesablanır`;
}

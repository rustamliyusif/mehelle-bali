import type { Component } from "./api.ts";
import { COMPONENT_LABELS } from "./weights.ts";

function lower(s: string) {
  return s.toLocaleLowerCase("az");
}

function join(names: string[]) {
  if (names.length <= 1) return names.join("");
  return `${names.slice(0, -1).join(", ")} və ${names[names.length - 1]}`;
}

function cap(s: string) {
  return s ? s.charAt(0).toLocaleUpperCase("az") + s.slice(1) : s;
}

export const STRONG_MIN = 60;
export const WEAK_MAX = 40;

export function summarize(components: Component[] | undefined, weights?: Record<string, number>): string {
  const used = (components ?? []).filter((c) => c.available && c.score !== null && c.score !== undefined && (weights?.[c.key] ?? 1) > 0);
  const list = used.filter((c) => !c.estimated);
  const partial = list.length < used.length;
  if (!list.length) return "";
  const sorted = [...list].sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  const strong = sorted.filter((c) => (c.score ?? 0) >= STRONG_MIN).slice(0, 2);
  const weak = sorted
    .filter((c) => (c.score ?? 0) < WEAK_MAX && !strong.includes(c))
    .slice(-2)
    .reverse();
  const n = (cs: Component[]) => join(cs.map((c) => lower(COMPONENT_LABELS[c.key])));
  if (strong.length && weak.length) return `${cap(n(strong))} güclü, ${n(weak)} zəif.`;
  if (strong.length) return `${cap(n(strong))} güclü${partial ? "" : ", qalan komponentlər orta səviyyədədir"}.`;
  if (weak.length) return `${cap(n(weak))} zəif${partial ? "" : ", güclü tərəf yoxdur"}.`;
  const top = sorted[0];
  return `${partial ? "İstilikdən başqa bütün" : "Bütün"} komponentlər orta səviyyədədir, ən yaxşısı ${lower(COMPONENT_LABELS[top.key])}.`;
}

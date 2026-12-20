import type { SearchResult } from "./api";

const FOLD: Record<string, string> = { ə: "e", ı: "i", i̇: "i", ş: "s", ç: "c", ö: "o", ü: "u", ğ: "g" };

export function fold(s: string): string {
  return Array.from(s)
    .map((ch) => {
      const l = ch.toLocaleLowerCase("az");
      const one = l.length === 1 ? l : ch.toLowerCase().charAt(0);
      return FOLD[one] ?? one;
    })
    .join("");
}

export function highlight(label: string, query: string): { text: string; hit: boolean }[] {
  const q = fold(query.trim());
  if (!q) return [{ text: label, hit: false }];
  const chars = Array.from(label);
  const f = fold(label);
  const parts: { text: string; hit: boolean }[] = [];
  let i = 0;
  let from = 0;
  while (from <= f.length - q.length) {
    const at = f.indexOf(q, from);
    if (at < 0) break;
    if (at > i) parts.push({ text: chars.slice(i, at).join(""), hit: false });
    parts.push({ text: chars.slice(at, at + q.length).join(""), hit: true });
    i = at + q.length;
    from = i;
  }
  if (i < chars.length) parts.push({ text: chars.slice(i).join(""), hit: false });
  return parts.length ? parts : [{ text: label, hit: false }];
}

export type KindKey = "rayon" | "metro" | "place" | "street" | "poi" | "address";

export function kindOf(r: Pick<SearchResult, "kind" | "subtype">): KindKey {
  if (r.kind === "place") return r.subtype === "rayon" ? "rayon" : "place";
  return r.kind;
}

export const KIND_LABELS: Record<KindKey, string> = {
  rayon: "Rayon",
  metro: "Metro stansiyası",
  place: "Məhəllə / qəsəbə",
  street: "Küçə",
  poi: "Obyekt",
  address: "Ünvan",
};

export const RECENT_LIMIT = 5;

export function pushRecent(list: SearchResult[], r: SearchResult): SearchResult[] {
  const key = (x: SearchResult) => `${x.label}|${x.lat.toFixed(5)}|${x.lon.toFixed(5)}`;
  return [r, ...list.filter((x) => key(x) !== key(r))].slice(0, RECENT_LIMIT);
}

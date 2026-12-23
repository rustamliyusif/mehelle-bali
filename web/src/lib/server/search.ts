import type { LatLon, SearchResult } from "../api.ts";
import { blend, round1 } from "../static/scoring.ts";
import { dataset } from "./dataset.ts";
import { once, serverJson } from "./files.ts";
import { tokenize, wRatio } from "./fuzz.ts";
import { locate } from "./reverse.ts";
import { normalize } from "./text.ts";

interface Dictionary {
  values: string[];
  code: number[];
}

interface SearchFile {
  config: { place_suffixes: string[]; prio_weight: number; km_penalty: number; max_km_penalty: number; place_hint_bonus: number };
  columns: Record<"label" | "alt" | "norm" | "kind" | "subtype" | "region" | "raion" | "near_place", Dictionary> &
    Record<"lat" | "lon" | "prio" | "center_km" | "length_m", number[]>;
}

const CANDIDATES = 300;
const MIN_SCORE = 60;
const MAX_SAME_LABEL = 3;

const load = once(async () => {
  const f = await serverJson<SearchFile>("search.json");
  return { ...f, tokens: f.columns.norm.values.map(tokenize) };
});

type Index = Awaited<ReturnType<typeof load>>;

function text(d: Dictionary, i: number): string | null {
  return d.code[i] < 0 ? null : d.values[d.code[i]];
}

function rank(x: Index, q: string): { i: number; rank: number }[] {
  const { config: sc, columns: c } = x;
  let term = normalize(q);
  if (!term) return [];
  let placeHint = false;
  for (const suffix of sc.place_suffixes) {
    if (term.endsWith(` ${suffix}`) && term.length > suffix.length + 2) {
      term = term.slice(0, -suffix.length - 1).trim();
      placeHint = true;
      break;
    }
  }
  const query = tokenize(term);
  const scores = x.tokens.map((t) => wRatio(query, t));
  const hits: { i: number; score: number }[] = [];
  c.norm.code.forEach((n, i) => {
    if (scores[n] >= MIN_SCORE) hits.push({ i, score: scores[n] });
  });
  hits.sort((a, b) => b.score - a.score || a.i - b.i);
  return hits
    .slice(0, CANDIDATES)
    .map(({ i, score }) => {
      const norm = text(c.norm, i)!;
      const bonus = norm === term ? 15 : norm.startsWith(term) || norm.split(" ").some((t) => t.startsWith(term)) ? 8 : 0;
      const place = text(c.kind, i) === "place" && text(c.subtype, i) !== "rayon";
      const value = score + bonus + c.prio[i] * sc.prio_weight - Math.min(c.center_km[i] * sc.km_penalty, sc.max_km_penalty);
      return { i, rank: placeHint ? value + sc.place_hint_bonus * (place ? 1 : 0) : value };
    })
    .sort((a, b) => b.rank - a.rank || c.length_m[b.i] - c.length_m[a.i]);
}

function select(x: Index, ranked: { i: number }[], limit: number): number[] {
  const c = x.columns;
  const metro = new Set(ranked.filter(({ i }) => text(c.kind, i) === "metro").map(({ i }) => normalize(text(c.label, i)!)));
  const seen = new Set<string>();
  const same = new Map<string, number>();
  const out: number[] = [];
  for (const { i } of ranked) {
    const label = text(c.label, i)!;
    const name = `${label}|${text(c.kind, i)}`;
    if (text(c.subtype, i) === "transport" && metro.has(normalize(label))) continue;
    const key = `${name}|${c.lat[i].toFixed(3)}|${c.lon[i].toFixed(3)}`;
    if (seen.has(key)) continue;
    seen.add(key);
    same.set(name, (same.get(name) ?? 0) + 1);
    if (same.get(name)! > MAX_SAME_LABEL) continue;
    out.push(i);
    if (out.length === limit) break;
  }
  return out;
}

export async function placesNamed(label: string): Promise<LatLon[]> {
  const c = (await load()).columns;
  const code = c.label.values.indexOf(label);
  if (code < 0) return [];
  return c.label.code.flatMap((l, i) => (l === code && text(c.kind, i) === "place" ? [{ lat: c.lat[i], lon: c.lon[i] }] : []));
}

export async function searchPlaces(q: string, limit: number): Promise<SearchResult[]> {
  const [x, data] = await Promise.all([load(), dataset()]);
  const c = x.columns;
  const { weights, weakest } = data.manifest.info.config;
  return Promise.all(
    select(x, rank(x, q), limit).map(async (i) => {
      const lat = c.lat[i];
      const lon = c.lon[i];
      const label = text(c.label, i)!;
      const [picked, loc] = await Promise.all([data.pick(lat, lon), locate(lat, lon, { region: text(c.region, i), raion: text(c.raion, i) })]);
      const score = picked.hit && blend(picked.hit.chunk.scores[picked.hit.i], weights.default, weakest);
      const optional = {
        subtype: text(c.subtype, i),
        region: loc.region,
        raion: loc.raion,
        near_place: text(c.near_place, i),
        neighbourhood: loc.neighbourhood === label ? null : loc.neighbourhood,
        final_score: score && round1(score.final),
      };
      return {
        label,
        matched: text(c.alt, i)!,
        kind: text(c.kind, i) as SearchResult["kind"],
        lat,
        lon,
        h3_id: picked.id,
        is_residential: picked.hit !== null,
        ...(Object.fromEntries(Object.entries(optional).filter(([, v]) => v !== null)) as Partial<SearchResult>),
      };
    }),
  );
}

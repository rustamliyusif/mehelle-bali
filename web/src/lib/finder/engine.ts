import { round1, type Weakest } from "../static/scoring.ts";
import { COMPONENT_KEYS, type Weights } from "../weights.ts";
import { cellKey } from "./cellKey.ts";
import { atMost, DISTANCE_KEYS, effective, isDistance, isMinute, LIMIT_KEYS, MINUTE_KEYS, SCORE_STEP, type ConditionKey, type DistanceKey, type FinderConfig, type LimitKey, type MinuteKey, type Rules } from "./rules.ts";

export interface FinderFile {
  child: string;
  level: string;
  raion: string;
  raions: { id: string; label: string }[];
  names: string[];
  name: number[];
  heatEst?: number[];
  minutes: Record<MinuteKey, string>;
  meters: Record<DistanceKey, string>;
}

export interface FinderInput {
  file: FinderFile;
  scores: number[][];
  parents: string[];
  counts: number[];
  estimateLevels: number[];
  weakest: Weakest;
  config: FinderConfig;
}

type H3 = Pick<typeof import("h3-js"), "childPosToCell" | "cellToLatLng" | "gridDisk">;

export interface Reason {
  key: LimitKey;
  lo: number;
  hi: number;
}

export interface Area {
  id: string;
  name: string;
  raion: string;
  score: number;
  cells: number;
  best: { lat: number; lon: number };
  bounds: [number, number, number, number];
  reasons: Reason[];
  heatEstimated: boolean;
  strengths: { key: (typeof COMPONENT_KEYS)[number]; value: number }[];
}

export interface Relax {
  key: ConditionKey;
  from: number | null;
  to: number | null;
  opens: number;
}

export interface FinderResult {
  cells: number;
  areas: number;
  total: number;
  missing: number;
  missingKeys: LimitKey[];
  top: Area[];
  relax: Relax | null;
  keys: Float64Array;
}

interface Condition {
  key: ConditionKey;
  limit: number;
  values: Float64Array | null;
}

const DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
const DECODE = new Map([...DIGITS].map((c, i) => [c, i]));
const COMPONENT_OF = { quiet: "noise", green: "green", heat: "heat" } as const;
const SIDES = 6;
const METER_STEP = 100;

function quickRound(x: number): number {
  const t = x * 10;
  const f = t - Math.floor(t);
  return Math.abs(f - 0.5) < 1e-6 ? round1(x) : Math.round(t) / 10;
}

function passes(key: ConditionKey, v: number, limit: number): boolean {
  if (atMost(key)) return v <= limit;
  return (isDistance(key) ? v : Math.round(v)) >= limit;
}

function decode(s: string): Uint8Array {
  return Uint8Array.from(s, (c) => DECODE.get(c)!);
}

function spread<T extends Uint8Array | Uint16Array>(runs: number[], out: T): T {
  for (let r = 0, at = 0; r < runs.length; r += 2) {
    out.fill(runs[r], at, at + runs[r + 1]);
    at += runs[r + 1];
  }
  return out;
}

export class FinderEngine {
  readonly n: number;
  readonly ids: string[];
  readonly raions: { id: string; label: string }[];
  private readonly lat: Float64Array;
  private readonly lon: Float64Array;
  private readonly parentOf: Int32Array;
  private readonly near: Int32Array;
  private readonly level: Uint8Array;
  private readonly raion: Uint8Array;
  private readonly name: Uint16Array;
  private readonly heatEst: Uint8Array;
  private readonly minutes: Record<MinuteKey, Float64Array>;
  private readonly meters: Record<DistanceKey, Float64Array>;
  private readonly comps: Float64Array[];
  private readonly input: FinderInput;
  private finals: { key: string; values: Float64Array } | null = null;

  constructor(input: FinderInput, h3: H3) {
    this.input = input;
    const { file, scores, parents, counts } = input;
    const child = decode(file.child);
    const n = child.length;
    this.n = n;
    this.raions = file.raions;
    this.ids = new Array(n);
    this.lat = new Float64Array(n);
    this.lon = new Float64Array(n);
    this.parentOf = new Int32Array(n);
    const index = new Map<string, number>();
    let i = 0;
    parents.forEach((p, k) => {
      for (const end = i + counts[k]; i < end; i += 1) {
        const id = h3.childPosToCell(child[i], p, 10);
        this.ids[i] = id;
        this.parentOf[i] = k;
        [this.lat[i], this.lon[i]] = h3.cellToLatLng(id);
        index.set(id, i);
      }
    });
    if (i !== n) throw new Error("finder faylı hexagon siyahısına uyğun deyil");
    this.near = new Int32Array(n * SIDES).fill(-1);
    for (let a = 0; a < n; a += 1) {
      let k = a * SIDES;
      for (const id of h3.gridDisk(this.ids[a], 1)) {
        const b = index.get(id);
        if (b !== undefined && b !== a) this.near[k++] = b;
      }
    }
    this.level = decode(file.level);
    this.raion = decode(file.raion);
    this.name = spread(file.name, new Uint16Array(n));
    this.heatEst = spread(file.heatEst ?? [], new Uint8Array(n));
    this.minutes = Object.fromEntries(MINUTE_KEYS.map((k) => [k, Float64Array.from(decode(file.minutes[k]))])) as Record<MinuteKey, Float64Array>;
    this.meters = Object.fromEntries(DISTANCE_KEYS.map((k) => [k, Float64Array.from(decode(file.meters[k]), (v) => v * METER_STEP)])) as Record<DistanceKey, Float64Array>;
    this.comps = scores.map((c) => Float64Array.from(c, (v) => (v < 0 ? NaN : v / 10)));
  }

  final(w: Weights): Float64Array {
    const key = COMPONENT_KEYS.map((k) => w[k]).join();
    if (this.finals?.key !== key) {
      const values = this.blendAll(w);
      this.finals = { key, values };
    }
    return this.finals.values;
  }

  private blendAll(w: Weights): Float64Array {
    const { enabled, n, share } = this.input.weakest;
    const used = COMPONENT_KEYS.flatMap((k, j) => (w[k] > 0 ? [{ v: this.comps[j], w: w[k] }] : []));
    const take = enabled ? Math.min(n, used.length) : 0;
    const low = new Float64Array(take + 1);
    const out = new Float64Array(this.n);
    for (let i = 0; i < this.n; i += 1) {
      let sum = 0;
      let total = 0;
      let count = 0;
      for (const c of used) {
        const v = c.v[i];
        if (v !== v) continue;
        sum += v * c.w;
        total += c.w;
        if (!take) continue;
        let at = count;
        while (at > 0 && low[at - 1] > v) {
          low[at] = low[at - 1];
          at -= 1;
        }
        low[at] = v;
        if (count < take) count += 1;
      }
      if (!total) {
        out[i] = NaN;
        continue;
      }
      const mean = sum / total;
      if (!count) {
        out[i] = quickRound(mean);
        continue;
      }
      let weak = 0;
      for (let k = 0; k < count; k += 1) weak += low[k];
      out[i] = quickRound((1 - share) * mean + share * (weak / count));
    }
    return out;
  }

  private values(k: LimitKey, w: Weights): Float64Array {
    if (isMinute(k)) return this.minutes[k];
    if (isDistance(k)) return this.meters[k];
    if (k === "min") return this.final(w);
    return this.comps[COMPONENT_KEYS.indexOf(COMPONENT_OF[k])];
  }

  private conditions(rules: Rules, w: Weights): Condition[] {
    const out: Condition[] = LIMIT_KEYS.flatMap((key) => {
      const limit = rules.limits[key];
      return limit === undefined ? [] : [{ key, limit, values: this.values(key, w) }];
    });
    if (rules.raions.length) out.push({ key: "raion", limit: 0, values: null });
    if (rules.hideEstimates) out.push({ key: "est", limit: 0, values: null });
    return out;
  }

  run(asked: Rules, w: Weights): FinderResult {
    const rules = effective(asked);
    const conds = this.conditions(rules, w);
    const raions = new Set(this.raions.flatMap((r, i) => (rules.raions.includes(r.id) ? [i] : [])));
    const estimates = new Set(this.input.estimateLevels);
    const fail = new Uint32Array(this.n);
    const none = new Uint32Array(this.n);
    conds.forEach(({ key, limit, values }, b) => {
      const bit = 1 << b;
      for (let i = 0; i < this.n; i += 1) {
        if (key === "raion") {
          if (!raions.has(this.raion[i])) fail[i] |= bit;
        } else if (key === "est") {
          if (estimates.has(this.level[i])) fail[i] |= bit;
        } else {
          const v = values![i];
          if (Number.isNaN(v)) none[i] |= bit;
          else if (!passes(key, v, limit)) fail[i] |= bit;
        }
      }
    });
    const match = new Uint8Array(this.n);
    let cells = 0;
    let missing = 0;
    let missingBits = 0;
    for (let i = 0; i < this.n; i += 1) {
      if (fail[i]) continue;
      if (none[i]) {
        missing += 1;
        missingBits |= none[i];
      } else {
        match[i] = 1;
        cells += 1;
      }
    }
    const area = this.connect(match);
    const groups = this.collect(match, area);
    const final = this.final(w);
    const { small_cells: small, top } = this.input.config;
    const ranked = groups
      .map((members) => ({ members, score: members.reduce((s, i) => s + final[i], 0) / members.length }))
      .sort((a, b) => Number(b.members.length >= small) - Number(a.members.length >= small) || b.score - a.score || a.members[0] - b.members[0]);
    const limits = conds.filter((c): c is Condition & { key: LimitKey; values: Float64Array } => c.values !== null);
    return {
      cells,
      areas: groups.length,
      total: this.n,
      missing,
      missingKeys: limits.filter((c) => missingBits & (1 << conds.indexOf(c))).map((c) => c.key),
      top: ranked.slice(0, top).map(({ members, score }) => this.describe(members, score, final, limits)),
      relax: cells === 0 ? this.relax(conds, fail, none) : null,
      keys: this.highlight(match),
    };
  }

  private flood(match: Uint8Array, label: Int32Array, same: (a: number, b: number) => boolean): number[] {
    const sizes: number[] = [];
    const stack: number[] = [];
    for (let s = 0; s < this.n; s += 1) {
      if (!match[s] || label[s] >= 0) continue;
      const id = sizes.length;
      let size = 0;
      label[s] = id;
      stack.push(s);
      while (stack.length) {
        const a = stack.pop()!;
        size += 1;
        for (let k = a * SIDES; k < a * SIDES + SIDES; k += 1) {
          const b = this.near[k];
          if (b >= 0 && match[b] && label[b] < 0 && same(a, b)) {
            label[b] = id;
            stack.push(b);
          }
        }
      }
      sizes.push(size);
    }
    return sizes;
  }

  private connect(match: Uint8Array): Int32Array {
    const { split_cells: limit, small_cells: small } = this.input.config;
    const whole = new Int32Array(this.n).fill(-1);
    const sizes = this.flood(match, whole, () => true);
    const parts = new Int32Array(this.n).fill(-1);
    const big = (i: number) => sizes[whole[i]] > limit;
    const partSizes = this.flood(match, parts, (a, b) => !big(a) || this.name[a] === this.name[b]);
    for (let i = 0; i < this.n; i += 1) {
      if (!match[i] || !big(i) || partSizes[parts[i]] >= small) continue;
      let best = -1;
      for (let k = i * SIDES; k < i * SIDES + SIDES; k += 1) {
        const b = this.near[k];
        if (b >= 0 && match[b] && partSizes[parts[b]] >= small && (best < 0 || partSizes[parts[b]] > partSizes[best])) best = parts[b];
      }
      if (best < 0) continue;
      partSizes[parts[i]] -= 1;
      partSizes[best] += 1;
      parts[i] = best;
    }
    return parts;
  }

  private collect(match: Uint8Array, area: Int32Array): number[][] {
    const groups = new Map<number, number[]>();
    for (let i = 0; i < this.n; i += 1) {
      if (!match[i]) continue;
      const g = groups.get(area[i]);
      if (g) g.push(i);
      else groups.set(area[i], [i]);
    }
    return [...groups.values()];
  }

  private most(members: number[], of: Uint8Array | Uint16Array): number {
    const count = new Map<number, number>();
    for (const i of members) count.set(of[i], (count.get(of[i]) ?? 0) + 1);
    return [...count].sort((a, b) => b[1] - a[1] || a[0] - b[0])[0][0];
  }

  private describe(members: number[], score: number, final: Float64Array, limits: { key: LimitKey; values: Float64Array }[]): Area {
    let best = members[0];
    let [west, south, east, north] = [Infinity, Infinity, -Infinity, -Infinity];
    for (const i of members) {
      if (final[i] > final[best]) best = i;
      west = Math.min(west, this.lon[i]);
      east = Math.max(east, this.lon[i]);
      south = Math.min(south, this.lat[i]);
      north = Math.max(north, this.lat[i]);
    }
    const reasons = limits.map(({ key, values }) => {
      let lo = Infinity;
      let hi = -Infinity;
      for (const i of members) {
        lo = Math.min(lo, values[i]);
        hi = Math.max(hi, values[i]);
      }
      return { key, lo, hi };
    });
    const heatEstimated = members.reduce((sum, i) => sum + this.heatEst[i], 0) > members.length / 2;
    const strengths = COMPONENT_KEYS.flatMap((key, j) => {
      if (heatEstimated && key === "heat") return [];
      let sum = 0;
      let count = 0;
      for (const i of members) {
        const v = this.comps[j][i];
        if (v !== v) continue;
        sum += v;
        count += 1;
      }
      return count ? [{ key, value: sum / count }] : [];
    })
      .sort((a, b) => b.value - a.value)
      .slice(0, 2);
    return {
      id: this.ids[best],
      name: this.input.file.names[this.most(members, this.name)],
      raion: this.raions[this.most(members, this.raion)].label,
      score,
      cells: members.length,
      best: { lat: this.lat[best], lon: this.lon[best] },
      bounds: [west, south, east, north],
      reasons,
      heatEstimated,
      strengths,
    };
  }

  private relax(conds: Condition[], fail: Uint32Array, none: Uint32Array): Relax | null {
    const { minutes, distances, relax_score: drop } = this.input.config;
    const options = (softer: (c: Condition) => number | null): Relax[] =>
      conds.map((c, b) => {
        const bit = 1 << b;
        const to = softer(c);
        let opens = 0;
        for (let i = 0; i < this.n; i += 1) {
          if ((fail[i] | none[i]) !== bit) continue;
          if (to === null) opens += 1;
          else if (!none[i] && passes(c.key, c.values![i], to)) opens += 1;
        }
        return { key: c.key, from: c.values ? c.limit : null, to, opens };
      });
    const pick = (list: Relax[]) => list.reduce<Relax | null>((a, b) => (b.opens > (a?.opens ?? 0) ? b : a), null);
    const step = pick(
      options((c) => {
        if (!c.values) return null;
        if (isMinute(c.key)) return minutes.find((m) => m > c.limit) ?? null;
        if (c.key === "sea") return distances.sea.find((m) => m > c.limit) ?? null;
        if (c.key === "industry") return distances.industry.findLast((m) => m < c.limit) ?? null;
        return c.limit - drop >= SCORE_STEP ? c.limit - drop : null;
      }),
    );
    return step ?? pick(options(() => null));
  }

  private highlight(match: Uint8Array): Float64Array {
    const out: number[] = [];
    let last = -1;
    for (let i = 0; i < this.n; i += 1) {
      if (!match[i]) continue;
      out.push(cellKey(this.ids[i]));
      if (this.parentOf[i] !== last) {
        last = this.parentOf[i];
        out.push(cellKey(this.input.parents[last]));
      }
    }
    return Float64Array.from(out);
  }
}

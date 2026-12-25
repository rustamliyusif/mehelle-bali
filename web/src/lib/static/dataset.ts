import type { HexFeatureCollection, Info, LatLon, Reliability, ScoreResponse } from "../api.ts";
import { COMPONENT_KEYS, type ComponentKey, type Weights } from "../weights.ts";
import type { FinderConfig } from "../finder/rules.ts";
import { citySources } from "../region.ts";
import { explanationLines, NO_METRO, type Facts } from "./explanations.ts";
import { blend, effectivePct, extremes, round1, roundEven, weightsPct, type Scores } from "./scoring.ts";

export type H3 = Pick<
  typeof import("h3-js"),
  "latLngToCell" | "cellToParent" | "cellToLatLng" | "cellToBoundary" | "childPosToCell" | "cellToChildPos" | "gridDisk"
>;
export type Loader = <T>(path: string) => Promise<T>;
export type BBox = [number, number, number, number];

export interface Manifest {
  version: number;
  resolution: number;
  aggResolution: number;
  chunkResolution: number;
  levels: Reliability[];
  labels: Record<ComponentKey, string>;
  estimateLevels: Reliability[];
  agg: string;
  scores: string;
  cover: string;
  finder: string;
  layers: string;
  nonres?: string;
  finderConfig: FinderConfig;
  r10: Record<string, [string, number, number, number, number]>;
  info: Info;
}

interface AggFile {
  groups: string[];
  count: number[];
  pos: number[];
  n: number[];
  level: number[];
  best: number[];
  worst: number[];
  final: number[];
}

interface FactsFile {
  metroNames: string[];
  trainNames?: string[];
  noiseKinds: string[];
  facts: Record<string, (number | null)[]> & Record<"metroName" | "noise", number[]>;
}

interface ChunkFile extends FactsFile {
  pos: number[];
  level: number[];
  s: number[][];
}

interface NonresFile extends FactsFile {
  groups: string[];
  count: number[];
  pos: number[];
}

interface Nonres {
  file: NonresFile;
  row: Map<string, number>;
}

const DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
const METERS_PER_DIGIT = 100;
const HEAT_NEAR_INDUSTRY = 2;

type Ends = ReturnType<typeof extremes>;

interface Layer {
  ids: string[];
  lat: Float64Array;
  lon: Float64Array;
  level: number[];
  rings: (GeoJSON.Position[] | undefined)[];
}

interface Chunk extends Layer {
  scores: Scores[];
  row: Map<string, number>;
  file: ChunkFile;
}

interface Agg extends Layer {
  n: number[];
  final: number[];
  start: number[];
  ends: Ends[];
}

interface LayerFile extends Record<LayerKey, string> {
  child: string;
}

export type LayerKey = "tree" | "sea" | "industry";
export type LayerValues = Map<string, number>;

interface ParentView {
  finals: number[];
  ends: Ends[];
}

const M_PER_DEG = 111320;
const FINE_ZOOM = 13;
const AGG_MIN_CELLS = 2;
const SNAP_MAX_M = 200;
const SNAP_RING = 3;
const WEIGHT_MAX = 100;

export function meters(lat0: number, lon0: number, lat: number, lon: number): number {
  const k = Math.cos((lat0 * Math.PI) / 180);
  return Math.hypot((lat - lat0) * M_PER_DEG, (lon - lon0) * M_PER_DEG * k);
}

function rows(columns: number[][], scale: number): Scores[] {
  return Array.from({ length: columns[0].length }, (_, i) => columns.map((c) => (c[i] < 0 ? null : c[i] / scale)));
}

export function meanScores(kids: Scores[]): Scores {
  return COMPONENT_KEYS.map((_, j) => {
    const v = kids.flatMap((k) => k[j] ?? []);
    return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
  });
}

export function chunkPath(parent: string, hash: string): string {
  return `r10/${parent.slice(0, 7)}-${hash}.json`;
}

export function validWeights(w: Weights): boolean {
  let sum = 0;
  for (const k of COMPONENT_KEYS) {
    if (!(w[k] >= 0 && w[k] <= WEIGHT_MAX)) return false;
    sum += w[k];
  }
  return sum > 0;
}

export class Dataset {
  readonly manifest: Manifest;
  private readonly load: Loader;
  private readonly h3: H3;
  private readonly chunks = new Map<string, Promise<Chunk>>();
  private aggregate?: Promise<Agg>;
  private children?: Promise<Scores[]>;
  private layers?: Promise<LayerFile>;
  private hidden?: Promise<Nonres>;
  private cover?: Promise<Record<string, (string | number)[]>>;

  constructor(manifest: Manifest, load: Loader, h3: H3) {
    this.manifest = manifest;
    this.load = load;
    this.h3 = h3;
  }

  private layer(ids: string[], level: number[]): Layer {
    const lat = new Float64Array(ids.length);
    const lon = new Float64Array(ids.length);
    ids.forEach((id, i) => {
      [lat[i], lon[i]] = this.h3.cellToLatLng(id);
    });
    return { ids, lat, lon, level, rings: new Array(ids.length) };
  }

  private keep<T>(p: Promise<T>, forget: () => void): Promise<T> {
    p.catch(forget);
    return p;
  }

  agg(): Promise<Agg> {
    this.aggregate ??= this.keep(
      this.load<AggFile>(`agg-${this.manifest.agg}.json`).then((f) => {
        const ids: string[] = [];
        let i = 0;
        f.groups.forEach((g, k) => {
          let pos = 0;
          for (const end = i + f.count[k]; i < end; i += 1) {
            pos += f.pos[i];
            ids.push(this.h3.childPosToCell(pos, g, this.manifest.aggResolution));
          }
        });
        const start: number[] = [];
        let sum = 0;
        for (const n of f.n) {
          start.push(sum);
          sum += n;
        }
        const ends = f.best.map((b, k) => ({ best: COMPONENT_KEYS[b], worst: COMPONENT_KEYS[f.worst[k]] }));
        return { ...this.layer(ids, f.level), n: f.n, final: f.final, start, ends };
      }),
      () => (this.aggregate = undefined),
    );
    return this.aggregate;
  }

  async layerValues(key: LayerKey): Promise<LayerValues> {
    this.layers ??= this.keep(this.load<LayerFile>(`layers-${this.manifest.layers}.json`), () => (this.layers = undefined));
    const [file, a] = await Promise.all([this.layers, this.agg()]);
    const scale = key === "tree" ? 1 : METERS_PER_DIGIT;
    const out: LayerValues = new Map();
    a.ids.forEach((id, k) => {
      let sum = 0;
      for (let i = a.start[k]; i < a.start[k] + a.n[k]; i += 1) {
        const v = DIGITS.indexOf(file[key][i]) * scale;
        sum += v;
        out.set(this.h3.childPosToCell(DIGITS.indexOf(file.child[i]), id, this.manifest.resolution), v);
      }
      out.set(id, sum / a.n[k]);
    });
    return out;
  }

  private childScores(): Promise<Scores[]> {
    this.children ??= this.keep(
      this.load<{ s: number[][] }>(`scores-${this.manifest.scores}.json`).then((f) => rows(f.s, 10)),
      () => (this.children = undefined),
    );
    return this.children;
  }

  chunk(parent: string): Promise<Chunk> | null {
    const meta = this.manifest.r10[parent];
    if (!meta) return null;
    let p = this.chunks.get(parent);
    if (!p) {
      p = this.keep(
        this.load<ChunkFile>(chunkPath(parent, meta[0])).then((file) => {
          let pos = 0;
          const ids = file.pos.map((d) => this.h3.childPosToCell((pos += d), parent, this.manifest.resolution));
          return { ...this.layer(ids, file.level), scores: rows(file.s, 10), row: new Map(ids.map((id, i) => [id, i])), file };
        }),
        () => this.chunks.delete(parent),
      );
      this.chunks.set(parent, p);
    }
    return p;
  }

  private parent(id: string): string {
    return this.h3.cellToParent(id, this.manifest.chunkResolution);
  }

  async find(id: string): Promise<{ chunk: Chunk; i: number } | null> {
    const chunk = await this.chunk(this.parent(id));
    const i = chunk?.row.get(id);
    return chunk && i !== undefined ? { chunk, i } : null;
  }

  async covered(id: string): Promise<boolean> {
    this.cover ??= this.keep(this.load<Record<string, (string | number)[]>>(`cover-${this.manifest.cover}.json`), () => (this.cover = undefined));
    return runAt((await this.cover)[this.parent(id)], this.h3.cellToChildPos(id, this.manifest.chunkResolution)) === "1";
  }

  async nonresIds(): Promise<Nonres | null> {
    if (!this.manifest.nonres) return null;
    this.hidden ??= this.keep(
      this.load<NonresFile>(`nonres-${this.manifest.nonres}.json`).then((file) => {
        const row = new Map<string, number>();
        let i = 0;
        file.groups.forEach((g, k) => {
          for (const end = i + file.count[k]; i < end; i += 1) row.set(this.h3.childPosToCell(file.pos[i], g, this.manifest.resolution), i);
        });
        return { file, row };
      }),
      () => (this.hidden = undefined),
    );
    return this.hidden;
  }

  private async nonres(id: string): Promise<{ file: NonresFile; i: number } | null> {
    const hidden = await this.nonresIds();
    const i = hidden?.row.get(id);
    return !hidden || i === undefined ? null : { file: hidden.file, i };
  }

  async pick(
    lat: number,
    lon: number,
  ): Promise<{ id: string; own: string; snap: number | null; hit: { chunk: Chunk; i: number } | null; covered: boolean; nonres?: { file: NonresFile; i: number } }> {
    const own = this.h3.latLngToCell(lat, lon, this.manifest.resolution);
    const direct = await this.find(own);
    if (direct) return { id: own, own, snap: null, hit: direct, covered: true };
    if (!(await this.covered(own))) return { id: own, own, snap: null, hit: null, covered: false };
    const nonres = await this.nonres(own);
    if (nonres) return { id: own, own, snap: null, hit: null, covered: true, nonres };
    const near = await Promise.all(this.h3.gridDisk(own, SNAP_RING).map((c) => this.find(c)));
    let best: { chunk: Chunk; i: number } | null = null;
    let dist = Infinity;
    for (const hit of near) {
      if (!hit) continue;
      const d = meters(lat, lon, hit.chunk.lat[hit.i], hit.chunk.lon[hit.i]);
      if (d < dist) {
        best = hit;
        dist = d;
      }
    }
    if (best && dist <= SNAP_MAX_M) return { id: best.chunk.ids[best.i], own, snap: dist, hit: best, covered: true };
    return { id: own, own, snap: null, hit: null, covered: true };
  }

  private polygon(id: string): GeoJSON.Polygon {
    const ring = this.h3.cellToBoundary(id).map(([la, lo]) => [Number(lo.toFixed(6)), Number(la.toFixed(6))]);
    ring.push(ring[0]);
    return { type: "Polygon", coordinates: [ring] };
  }

  private facts(file: FactsFile, i: number): Facts {
    const f = file.facts;
    const name = f.metroName[i];
    const noise = f.noise[i];
    const plain = Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v[i]])) as unknown as Facts;
    return { ...plain, metroName: name < 0 ? null : file.metroNames[name], noise: noise < 0 ? null : file.noiseKinds[noise] };
  }

  private sources(file: FactsFile, i: number): string {
    const all = this.manifest.info.sources;
    return file.facts.metro[i] === NO_METRO ? citySources(all) : all;
  }

  private extra(file: FactsFile, i: number): Pick<ScoreResponse, "industry_m" | "train" | "bus_gap" | "bus_line" | "heat_near_industry"> {
    const f = file.facts;
    const m = f.industry?.[i] ?? -1;
    const train = f.trainName?.[i] ?? -1;
    return {
      ...(m < 0 ? {} : { industry_m: m }),
      ...(train < 0 ? {} : { train: { name: file.trainNames![train], m: f.train![i] as number } }),
      ...(f.busGap?.[i] ? { bus_gap: true } : {}),
      ...(f.busLine?.[i] ? { bus_line: true } : {}),
      ...(f.lstEst?.[i] === HEAT_NEAR_INDUSTRY ? { heat_near_industry: true } : {}),
    };
  }

  explanations(file: FactsFile, i: number): string[] {
    const cfg = this.manifest.info.config;
    return explanationLines(this.facts(file, i), cfg.count_window_min, cfg.park_min_area_ha);
  }

  async score(p: LatLon, w: Weights): Promise<ScoreResponse> {
    const { id, snap, hit, covered, nonres } = await this.pick(p.lat, p.lon);
    const geometry = this.polygon(id);
    if (!covered) {
      return { h3_id: id, in_coverage: false, is_residential: false, query: p, geometry, message: "Bu nöqtə hazırkı data əhatəsindən kənardadır" };
    }
    const [lat, lon] = this.h3.cellToLatLng(id);
    const base = { h3_id: id, resolution: this.manifest.resolution, in_coverage: true, query: p, center: { lat, lon }, geometry };
    const cfg = this.manifest.info.config;
    if (nonres) {
      return {
        ...base,
        is_residential: false,
        nonres: true,
        explanations: this.explanations(nonres.file, nonres.i),
        ...this.extra(nonres.file, nonres.i),
        sources: this.sources(nonres.file, nonres.i),
        computed_at: this.manifest.info.computed_at,
        message: "Bura yaşayış ərazisi deyil, bal verilmir",
      };
    }
    const s = hit?.chunk.scores[hit.i];
    const b = s && blend(s, w, cfg.weakest);
    if (!hit || !s || !b) {
      return { ...base, is_residential: false, message: "Bu hexagon yaşayış ərazisi kimi işarələnməyib, bal verilmir" };
    }
    const pct = effectivePct(s, w);
    const reliability = this.manifest.levels[hit.chunk.level[hit.i]];
    const components = COMPONENT_KEYS.map((key, j) => ({
      key,
      label: this.manifest.labels[key],
      ...(s[j] === null ? {} : { score: round1(s[j]) }),
      weight_pct: round1(pct[j]),
      available: s[j] !== null,
      ...(key === "heat" && hit.chunk.file.facts.lstEst?.[hit.i] ? { estimated: true } : {}),
    }));
    return {
      ...base,
      is_residential: true,
      final_score: round1(b.final),
      weighted_mean: round1(b.mean),
      weakest_penalty: round1(Math.max(b.mean - b.final, 0)),
      weakest_components: b.weakest,
      is_estimate: this.manifest.estimateLevels.includes(reliability),
      reliability,
      components,
      missing_components: components.filter((c) => !c.available).map((c) => c.label),
      explanations: this.explanations(hit.chunk.file, hit.i),
      ...this.extra(hit.chunk.file, hit.i),
      weights: weightsPct(w),
      sources: this.sources(hit.chunk.file, hit.i),
      computed_at: this.manifest.info.computed_at,
      ...(snap === null
        ? {}
        : {
            snap_m: roundEven(snap),
            message: `Nöqtənin hexagonunda yaşayış binası yoxdur, ən yaxın yaşayış hexagonunun (~${roundEven(snap / 10) * 10} m) balı göstərilir`,
          }),
    };
  }

  isDefault(w: Weights): boolean {
    const d = this.manifest.info.config.weights.default;
    return COMPONENT_KEYS.every((k) => w[k] === d[k]);
  }

  async parents(w: Weights): Promise<ParentView> {
    const a = await this.agg();
    if (this.isDefault(w)) return { finals: a.final.map((v) => v / 10), ends: a.ends };
    const s = await this.childScores();
    const { weakest } = this.manifest.info.config;
    const finals: number[] = [];
    const ends: Ends[] = [];
    a.n.forEach((n, i) => {
      const kids = s.slice(a.start[i], a.start[i] + n);
      finals.push(round1(kids.reduce((sum, k) => sum + (blend(k, w, weakest)?.final ?? NaN), 0) / n));
      ends.push(extremes(meanScores(kids), w));
    });
    return { finals, ends };
  }

  private feature(l: Layer, i: number, final: number | null, ends: Ends): HexFeatureCollection["features"][number] {
    let ring = l.rings[i];
    if (!ring) {
      ring = this.h3.cellToBoundary(l.ids[i], true) as GeoJSON.Position[];
      l.rings[i] = ring;
    }
    return {
      type: "Feature",
      geometry: { type: "Polygon", coordinates: [ring] },
      properties: { h3_id: l.ids[i], final_score: final, reliability: this.manifest.levels[l.level[i]], ...ends },
    };
  }

  async hexes([west, south, east, north]: BBox, zoom: number, w: Weights): Promise<HexFeatureCollection> {
    const inside = (l: Layer, i: number) => l.lon[i] >= west && l.lon[i] <= east && l.lat[i] >= south && l.lat[i] <= north;
    const features: HexFeatureCollection["features"] = [];
    if (zoom < FINE_ZOOM) {
      const a = await this.agg();
      const { finals, ends } = await this.parents(w);
      a.ids.forEach((_, i) => {
        if (a.n[i] >= AGG_MIN_CELLS && inside(a, i)) features.push(this.feature(a, i, Number.isNaN(finals[i]) ? null : finals[i], ends[i]));
      });
      return { type: "FeatureCollection", features, count: features.length, resolution: this.manifest.aggResolution };
    }
    const visible = Object.entries(this.manifest.r10)
      .filter(([, [, x0, y0, x1, y1]]) => x0 <= east && x1 >= west && y0 <= north && y1 >= south)
      .map(([k]) => k);
    const { weakest } = this.manifest.info.config;
    for (const c of await Promise.all(visible.map((k) => this.chunk(k)!))) {
      c.ids.forEach((_, i) => {
        if (!inside(c, i)) return;
        const b = blend(c.scores[i], w, weakest);
        features.push(this.feature(c, i, b && round1(b.final), extremes(c.scores[i], w)));
      });
    }
    return { type: "FeatureCollection", features, count: features.length, resolution: this.manifest.resolution };
  }
}

export function runAt(runs: (string | number)[] | undefined, pos: number): string | null {
  if (!runs) return null;
  let end = 0;
  for (let i = 0; i < runs.length; i += 2) {
    end += runs[i + 1] as number;
    if (pos < end) return runs[i] as string;
  }
  return null;
}

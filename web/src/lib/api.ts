import { COMPONENT_KEYS, type ComponentKey, type WeightLimits, type Weights } from "./weights";
import { DATA_MODE } from "./dataMode";
import * as staticData from "./static/client";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export type Reliability = "high" | "medium" | "low";

export interface Component {
  key: ComponentKey;
  label: string;
  score?: number | null;
  weight_pct: number;
  available: boolean;
  estimated?: boolean;
}

export interface LatLon {
  lat: number;
  lon: number;
}

export interface PlaceInfo {
  title: string;
  subtitle?: string;
  kind: "metro" | "poi" | "building" | "complex" | "address" | "street" | "place" | "raion";
  distance_m?: number;
}

export interface ScoreResponse {
  h3_id?: string;
  in_coverage: boolean;
  is_residential: boolean;
  nonres?: boolean;
  query?: LatLon;
  center?: LatLon;
  geometry?: GeoJSON.Polygon;
  region?: string;
  raion?: string;
  near_place?: string;
  neighbourhood?: string;
  place?: PlaceInfo;
  final_score?: number;
  weighted_mean?: number;
  weakest_penalty?: number;
  weakest_components?: ComponentKey[];
  is_estimate?: boolean;
  reliability?: Reliability;
  components?: Component[];
  missing_components?: string[];
  explanations?: string[];
  weights?: Record<string, number>;
  sources?: string;
  computed_at?: string;
  message?: string;
  resolution?: number;
  aggregated_from?: number;
  snap_m?: number;
  industry_m?: number;
  train?: { name: string; m: number };
  bus_gap?: boolean;
  bus_line?: boolean;
  heat_near_industry?: boolean;
  mehelle?: MehelleLink;
  area?: AreaScore;
  place_pending?: boolean;
}

export interface MehelleLink {
  slug: string;
  label: string;
}

export interface AreaScore extends MehelleLink {
  score: number;
  moved_m?: number;
}

export type PlaceLookup = Pick<ScoreResponse, "region" | "raion" | "neighbourhood" | "place" | "mehelle" | "area">;

export interface SearchResult {
  label: string;
  matched: string;
  kind: "place" | "metro" | "street" | "poi" | "address";
  subtype?: string;
  lat: number;
  lon: number;
  h3_id: string;
  region?: string;
  raion?: string;
  near_place?: string;
  neighbourhood?: string;
  is_residential: boolean;
  final_score?: number;
  mehelle?: MehelleLink;
}

export interface HexFeatureCollection {
  type: "FeatureCollection";
  features: {
    type: "Feature";
    geometry: GeoJSON.Polygon;
    properties: { h3_id: string; final_score: number | null; reliability: Reliability; best?: ComponentKey | null; worst?: ComponentKey | null };
  }[];
  count: number;
  resolution?: number;
}

function weightQuery(w: Weights): string {
  return COMPONENT_KEYS.map((k) => `w_${k}=${w[k]}`).join("&");
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status: number | null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function isAbort(e: unknown): boolean {
  return e instanceof DOMException ? e.name === "AbortError" : (e as { name?: string })?.name === "AbortError";
}

async function getJson<T>(path: string, signal?: AbortSignal, base = API_URL): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${base}${path}`, { signal });
  } catch (e) {
    if (isAbort(e)) throw e;
    throw new ApiError("network", null);
  }
  if (!res.ok) throw new ApiError(`API ${res.status}`, res.status);
  return (await res.json()) as T;
}

const isStatic = DATA_MODE === "static";

async function fromStatic<T>(run: () => T | Promise<T>, signal?: AbortSignal): Promise<T> {
  try {
    const r = await run();
    signal?.throwIfAborted();
    return r;
  } catch (e) {
    if (isAbort(e)) throw e;
    throw new ApiError("network", null);
  }
}

export interface Health {
  status: string;
  hexagons: number;
  residential: number;
  computed_at: string;
}

export function fetchHealth(signal?: AbortSignal) {
  return getJson<Health>("/health", signal);
}

export function fetchScore(p: LatLon, w: Weights, signal?: AbortSignal) {
  if (isStatic) return fromStatic(() => staticData.staticScore(p, w), signal);
  return getJson<ScoreResponse>(`/score?lat=${p.lat.toFixed(6)}&lon=${p.lon.toFixed(6)}&${weightQuery(w)}`, signal);
}

export async function fetchPlace(score: ScoreResponse, signal?: AbortSignal, name?: string | null): Promise<ScoreResponse> {
  const p = score.query!;
  const place = await getJson<PlaceLookup>(`/api/place?lat=${p.lat.toFixed(6)}&lon=${p.lon.toFixed(6)}${name ? `&ad=${encodeURIComponent(name)}` : ""}`, signal, "").catch((e) => {
    if (isAbort(e)) throw e;
    return null;
  });
  if (place) staticData.rememberPlace(p, place);
  return staticData.withPlace(score, place);
}

export function fetchHexes(bbox: [number, number, number, number], zoom: number, w: Weights, signal?: AbortSignal) {
  if (isStatic) return fromStatic(() => staticData.staticHexes(bbox, zoom, w), signal);
  return getJson<HexFeatureCollection>(`/hexes?bbox=${bbox.map((v) => v.toFixed(5)).join(",")}&zoom=${zoom}&${weightQuery(w)}`, signal);
}

export function fetchSearch(q: string, signal?: AbortSignal) {
  return getJson<{ query: string; results: SearchResult[] }>(`/search?q=${encodeURIComponent(q)}&limit=8`, signal, isStatic ? "/api" : API_URL);
}

export interface WeightProfile {
  id: string;
  label: string;
  description: string;
  weights: Weights;
}

export interface ScoringConfig {
  weights: WeightLimits;
  profiles: WeightProfile[];
  weakest: { enabled: boolean; n: number; share: number };
  bus_factor: number;
  decay_tau_min: Record<string, number>;
  count_window_min: number;
  count_k: Record<string, number>;
  mix: { time: number; count: number };
  noise_sources: Record<string, { tag: string; values: string[]; tau_m: number }>;
  park_min_area_ha: number;
  methods?: string[];
  reliability: Record<string, unknown>;
  targets: Record<string, unknown>;
}

export interface Info {
  name: string;
  hexagons: number;
  residential: number;
  resolution?: number;
  default_weights: Weights;
  config: ScoringConfig;
  sources: string;
  computed_at: string;
  attribution: string;
}

export function warmUp(points: LatLon[], ready: boolean) {
  if (isStatic) staticData.warmUp(points, ready);
}

export function fetchInfo(signal?: AbortSignal) {
  if (isStatic) return fromStatic(() => staticData.staticInfo(), signal);
  return getJson<Info>("/", signal);
}

import manifestJson from "../../../public/data/manifest.json";
import type { HexFeatureCollection, Info, LatLon, PlaceLookup, ScoreResponse } from "../api.ts";
import type { Weights } from "../weights.ts";
import { chunkPath, Dataset, type BBox, type LayerKey, type LayerValues, type Manifest } from "./dataset.ts";

const BUNDLED = manifestJson as unknown as Manifest;

class HttpError extends Error {
  constructor(readonly status: number) {
    super(`HTTP ${status}`);
  }
}

const early = new Map<string, Promise<Response>>();

function prefetch(path: string): void {
  if (early.has(path)) return;
  const p = fetch(`/data/${path}`);
  early.set(path, p);
  p.catch(() => early.delete(path));
}

async function load<T>(path: string): Promise<T> {
  const started = early.get(path);
  early.delete(path);
  const res = await (started ?? fetch(`/data/${path}`));
  if (!res.ok) throw new HttpError(res.status);
  return (await res.json()) as T;
}

let current: Promise<Dataset> | null = null;

function open(manifest: () => Promise<Manifest> | Manifest): Promise<Dataset> {
  const p = Promise.all([import("h3-js"), manifest()]).then(([h3, m]) => new Dataset(m, load, h3));
  current = p;
  p.catch(() => {
    if (current === p) current = null;
  });
  return p;
}

async function withData<T>(run: (d: Dataset) => Promise<T>): Promise<T> {
  const pending = current ?? open(() => BUNDLED);
  try {
    return await run(await pending);
  } catch (e) {
    if (!(e instanceof HttpError) || e.status !== 404) throw e;
    const fresh = current !== pending && current ? current : open(() => load<Manifest>(`manifest.json?t=${Date.now()}`));
    return run(await fresh);
  }
}

export function staticInfo(): Info {
  return BUNDLED.info;
}

export function warmUp(points: LatLon[], ready: boolean): void {
  if (points.length) {
    for (const [id, [hash, west, south, east, north]] of Object.entries(BUNDLED.r10)) {
      if (points.some((p) => p.lon >= west && p.lon <= east && p.lat >= south && p.lat <= north)) prefetch(chunkPath(id, hash));
    }
  } else {
    prefetch(`agg-${BUNDLED.agg}.json`);
  }
  if (ready || points.length) void withData(async () => {}).catch(() => {});
}

const places = new Map<string, PlaceLookup>();
const PLACES_LIMIT = 200;

function placeId(p: LatLon): string {
  return `${p.lat.toFixed(6)},${p.lon.toFixed(6)}`;
}

export function rememberPlace(p: LatLon, place: PlaceLookup): void {
  places.set(placeId(p), place);
  if (places.size > PLACES_LIMIT) places.delete(places.keys().next().value!);
}

export function withPlace(score: ScoreResponse, place: PlaceLookup | null): ScoreResponse {
  const { neighbourhood, ...rest } = place ?? {};
  return { ...score, ...rest, ...(score.is_residential && neighbourhood ? { neighbourhood } : {}), place_pending: undefined };
}

export async function staticScore(p: LatLon, w: Weights): Promise<ScoreResponse> {
  const q = { lat: Number(p.lat.toFixed(6)), lon: Number(p.lon.toFixed(6)) };
  const score = await withData((d) => d.score(q, w));
  if (!score.in_coverage) return score;
  const known = places.get(placeId(q));
  return known ? withPlace(score, known) : { ...score, place_pending: true };
}

export function staticHexes(bbox: BBox, zoom: number, w: Weights): Promise<HexFeatureCollection> {
  return withData((d) => d.hexes(bbox, zoom, w));
}

export function staticLayer(key: LayerKey): Promise<LayerValues> {
  return withData((d) => d.layerValues(key));
}

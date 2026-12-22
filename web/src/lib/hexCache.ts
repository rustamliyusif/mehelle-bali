import { fetchHexes, type HexFeatureCollection } from "./api";
import type { Weights } from "./weights";

type BBox = [number, number, number, number];

const LIMIT = 24;
const STEP = 0.02;
const FINE_STEP = 0.005;
export const FINE_ZOOM = 13;

interface Entry {
  bbox: BBox;
  fine: boolean;
  weightsKey: string;
  data: HexFeatureCollection;
}

const cache = new Map<string, Entry>();
const inflight = new Map<string, Promise<HexFeatureCollection>>();

export function snapBbox([w, s, e, n]: BBox, step = STEP): BBox {
  const f = (v: number) => Math.floor(v / step) * step;
  const c = (v: number) => Math.ceil(v / step) * step;
  return [+f(w).toFixed(5), +f(s).toFixed(5), +c(e).toFixed(5), +c(n).toFixed(5)];
}

function contains(outer: BBox, inner: BBox) {
  return outer[0] <= inner[0] && outer[1] <= inner[1] && outer[2] >= inner[2] && outer[3] >= inner[3];
}

function remember(key: string, value: Entry) {
  cache.delete(key);
  cache.set(key, value);
  while (cache.size > LIMIT) cache.delete(cache.keys().next().value!);
}

export function cachedHexes(bbox: BBox, zoom: number, weights: Weights): HexFeatureCollection | null {
  const wk = JSON.stringify(weights);
  const fine = zoom >= FINE_ZOOM;
  const sb = snapBbox(bbox, fine ? FINE_STEP : STEP);
  for (const [key, v] of cache) {
    if (v.weightsKey === wk && v.fine === fine && contains(v.bbox, sb)) {
      remember(key, v);
      return v.data;
    }
  }
  return null;
}

export async function getHexes(bbox: BBox, zoom: number, weights: Weights, signal?: AbortSignal): Promise<{ data: HexFeatureCollection; cached: boolean }> {
  const hit = cachedHexes(bbox, zoom, weights);
  if (hit) return { data: hit, cached: true };
  const fine = zoom >= FINE_ZOOM;
  const sb = snapBbox(bbox, fine ? FINE_STEP : STEP);
  const wk = JSON.stringify(weights);
  const key = JSON.stringify([sb, fine, wk]);
  let p = inflight.get(key);
  if (!p) {
    p = fetchHexes(sb, fine ? FINE_ZOOM : FINE_ZOOM - 1, weights).finally(() => inflight.delete(key));
    inflight.set(key, p);
  }
  const data = await new Promise<HexFeatureCollection>((resolve, reject) => {
    const onAbort = () => reject(new DOMException("Aborted", "AbortError"));
    if (signal?.aborted) return onAbort();
    signal?.addEventListener("abort", onAbort, { once: true });
    p!.then(resolve, reject).finally(() => signal?.removeEventListener("abort", onAbort));
  });
  remember(key, { bbox: sb, fine, weightsKey: wk, data });
  return { data, cached: false };
}

export function hexCacheSize() {
  return cache.size;
}

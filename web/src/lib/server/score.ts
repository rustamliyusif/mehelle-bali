import type { LatLon, ScoreResponse } from "../api.ts";
import { validWeights } from "../static/dataset.ts";
import type { Weights } from "../weights.ts";
import { dataset } from "./dataset.ts";
import { reverse } from "./reverse.ts";

export async function placeAt(p: LatLon) {
  const data = await dataset();
  const { own, covered } = await data.pick(p.lat, p.lon);
  return covered ? reverse(p.lat, p.lon, own) : null;
}

export async function scoreAt(p: LatLon, override: Partial<Weights>): Promise<ScoreResponse | null> {
  const data = await dataset();
  const w = { ...data.manifest.info.config.weights.default, ...override };
  if (!validWeights(w)) return null;
  const score = await data.score(p, w);
  if (!score.in_coverage) return score;
  const { neighbourhood, ...place } = (await placeAt(p)) ?? {};
  return { ...score, ...place, ...(score.is_residential && neighbourhood ? { neighbourhood } : {}) };
}

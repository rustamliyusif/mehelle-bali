import type { Manifest } from "../static/dataset.ts";
import type { Weights } from "../weights.ts";
import type { FinderEngine, FinderResult } from "./engine.ts";
import { openEngine } from "./load.ts";
import type { Rules } from "./rules.ts";

export interface FinderReply extends FinderResult {
  raions: { id: string; label: string }[];
  ms: number;
}

async function load<T>(path: string): Promise<T> {
  const res = await fetch(`/data/${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return (await res.json()) as T;
}

let engine: Promise<FinderEngine> | null = null;

function open(manifest: Manifest): Promise<FinderEngine> {
  engine ??= openEngine(manifest, load)
    .catch(async () => openEngine(await load<Manifest>(`manifest.json?t=${Date.now()}`), load))
    .catch((e) => {
      engine = null;
      throw e;
    });
  return engine;
}

export async function answer(manifest: Manifest, rules: Rules, weights: Weights): Promise<FinderReply> {
  const e = await open(manifest);
  const t = performance.now();
  const r = e.run(rules, weights);
  return { ...r, raions: e.raions, ms: performance.now() - t };
}

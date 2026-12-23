import manifestJson from "../../../public/data/manifest.json";
import type { Manifest } from "../static/dataset";
import type { Weights } from "../weights";
import type { FinderReply } from "./host";
import type { FinderConfig, Rules } from "./rules";

const MANIFEST = manifestJson as unknown as Manifest;
export const FINDER: FinderConfig = MANIFEST.finderConfig;

interface Pending {
  rules: Rules;
  weights: Weights;
  resolve: (r: FinderReply) => void;
  reject: (e: Error) => void;
}

let worker: Worker | null = null;
let broken = false;
let seq = 0;
const waiting = new Map<number, Pending>();

function local(p: Pending): void {
  import("./host").then((h) => h.answer(MANIFEST, p.rules, p.weights)).then(p.resolve, p.reject);
}

function fallBack(): void {
  broken = true;
  worker?.terminate();
  worker = null;
  const list = [...waiting.values()];
  waiting.clear();
  list.forEach(local);
}

function start(): Worker | null {
  if (worker || broken) return worker;
  try {
    worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
  } catch {
    broken = true;
    return null;
  }
  worker.onmessage = ({ data }: MessageEvent<{ id: number; result?: FinderReply; error?: string }>) => {
    const p = waiting.get(data.id);
    waiting.delete(data.id);
    if (data.result) p?.resolve(data.result);
    else p?.reject(new Error(data.error));
  };
  worker.onerror = (e) => {
    e.preventDefault();
    fallBack();
  };
  return worker;
}

export function findPlaces(rules: Rules, weights: Weights): Promise<FinderReply> {
  return new Promise((resolve, reject) => {
    const p = { rules, weights, resolve, reject };
    const w = start();
    if (!w) return local(p);
    seq += 1;
    waiting.set(seq, p);
    w.postMessage({ id: seq, manifest: MANIFEST, rules, weights });
  });
}

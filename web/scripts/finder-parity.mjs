import { readFile, writeFile } from "node:fs/promises";
import { performance } from "node:perf_hooks";
import { cellKey } from "../src/lib/finder/cellKey.ts";
import { openEngine } from "../src/lib/finder/load.ts";
import { rulesFromParams, rulesToParams } from "../src/lib/finder/rules.ts";
import { publicJson } from "../src/lib/server/files.ts";

const [input, output] = process.argv.slice(2);
const req = JSON.parse(await readFile(input, "utf8"));
const manifest = await publicJson("manifest.json");
const t0 = performance.now();
const engine = await openEngine(manifest, publicJson);
const open = performance.now() - t0;
const ms = [];
const out = req.sets.map(({ rules, weights }) => {
  const p = new URLSearchParams();
  rulesToParams(rules, p);
  const parsed = rulesFromParams(new URLSearchParams(p.toString()), manifest.finderConfig.minutes);
  const t = performance.now();
  const r = engine.run(parsed, weights);
  ms.push(performance.now() - t);
  const keys = new Set(r.keys);
  return { ...r, keys: undefined, ids: engine.ids.filter((id) => keys.has(cellKey(id))), url: p.toString() };
});
await writeFile(output, JSON.stringify({ all: engine.ids, sets: out }));
console.log(JSON.stringify({ open_ms: Math.round(open), run_ms: ms.map((x) => Math.round(x * 10) / 10) }));

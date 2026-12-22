import { readFile, writeFile } from "node:fs/promises";
import { performance } from "node:perf_hooks";
import { dataset } from "../src/lib/server/dataset.ts";
import { scoreAt } from "../src/lib/server/score.ts";
import { searchPlaces } from "../src/lib/server/search.ts";
import { blend } from "../src/lib/static/scoring.ts";

const [input, output] = process.argv.slice(2);
const req = JSON.parse(await readFile(input, "utf8"));
const data = await dataset();
const { config } = data.manifest.info;
const everywhere = [-180, -90, 180, 90];

const fine = [];
const coarse = [];
const linear = [];
const agg = await data.agg();
for (const w of req.profiles) {
  const pack = (fc) => fc.features.map(({ properties: p }) => [p.h3_id, p.final_score, p.reliability, p.best, p.worst]);
  fine.push(pack(await data.hexes(everywhere, 13, w)));
  coarse.push(pack(await data.hexes(everywhere, 12, w)));
  linear.push(agg.ids.map((id, i) => [id, blend(agg.scores[i], w, config.weakest).final]));
}
const explanations = {};
for (const parent of Object.keys(data.manifest.r10)) {
  const c = await data.chunk(parent);
  c.ids.forEach((id, i) => (explanations[id] = data.explanations(c, i)));
}
const timed = async (list, run) => {
  const ms = [];
  const out = [];
  for (const x of list) {
    const t = performance.now();
    out.push(await run(x));
    ms.push(performance.now() - t);
  }
  ms.sort((a, b) => a - b);
  return { out, median: ms[ms.length >> 1], max: ms.at(-1) };
};
const scores = await timed(req.points, ({ lat, lon, weights }) => scoreAt({ lat, lon }, weights));
const searches = await timed(req.queries, (q) => searchPlaces(q, 8));
await writeFile(output, JSON.stringify({ fine, coarse, linear, explanations, scores: scores.out, searches: searches.out }));
console.log(JSON.stringify({ score_ms: [scores.median, scores.max], search_ms: [searches.median, searches.max] }));

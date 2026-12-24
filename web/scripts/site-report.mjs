import { readdirSync, readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";

const LIMIT_KB = { first: 600, finder: 500 };
const MIN_PERFORMANCE = 90;
const dir = process.argv[2];
const manifest = JSON.parse(readFileSync("public/data/manifest.json", "utf8"));
const gz = (name) => gzipSync(readFileSync(`public/data/${name}`), { level: 9 }).length;
const size = Object.fromEntries(["agg", "scores", "cover", "finder", "layers", "nonres"].filter((k) => manifest[k]).map((k) => [k, gz(`${k}-${manifest[k]}.json`)]));
const kb = (n) => (n / 1024).toFixed(1);
let bad = size.finder / 1024 > LIMIT_KB.finder || Math.max(size.agg, size.scores) / 1024 > LIMIT_KB.first;

console.log("### Sayt yoxlaması\n\n| Fayl | gzip KB |\n|---|---:|");
for (const [k, v] of Object.entries(size)) console.log(`| ${k} | ${kb(v)} |`);

const runs = {};
for (const f of readdirSync(dir).filter((x) => /^lh.*\.json$/.test(x))) {
  const r = JSON.parse(readFileSync(`${dir}/${f}`, "utf8"));
  (runs[new URL(r.finalDisplayedUrl).pathname] ??= []).push(r);
}
const mid = (a) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)];
console.log("\n| Səhifə | Performance | Accessibility | SEO | LCP, s | Cəmi KB |\n|---|---:|---:|---:|---:|---:|");
for (const [path, rs] of Object.entries(runs)) {
  const score = (k) => Math.round(100 * mid(rs.map((r) => r.categories[k].score)));
  const perf = score("performance");
  bad ||= perf < MIN_PERFORMANCE;
  console.log(`| ${path} | ${perf} | ${score("accessibility")} | ${score("seo")} | ${(mid(rs.map((r) => r.audits["largest-contentful-paint"].numericValue)) / 1000).toFixed(2)} | ${kb(mid(rs.map((r) => r.audits["total-byte-weight"].numericValue)))} |`);
}
process.exit(bad ? 1 : 0);

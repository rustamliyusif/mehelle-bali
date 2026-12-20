import { mkdirSync } from "node:fs";
import path from "node:path";
import { renderStill, selectComposition } from "@remotion/renderer";
import { FORMATS, type FormatId, sceneFrames } from "../src/config.ts";
import { ROOT, browserExecutable, bundled } from "./shared.ts";

const AT: Record<string, number> = { hook: 0.85, problem: 0.75, opening: 0.92, how: 0.95, priority: 0.8, compare: 0.95, transparency: 0.85, cta: 0.9 };

const only = process.argv.slice(2);
const serveUrl = await bundled();
const out = path.join(ROOT, "preview");
mkdirSync(out, { recursive: true });
for (const format of Object.keys(FORMATS) as FormatId[]) {
  const id = FORMATS[format].id;
  const composition = await selectComposition({ serveUrl, id, inputProps: { format }, browserExecutable: browserExecutable() });
  const scenes = sceneFrames(format);
  for (const [i, s] of scenes.entries()) {
    if (only.length && !only.includes(s.id)) continue;
    const frame = s.from + Math.min(Math.floor(s.frames * AT[s.id]), s.frames - 13);
    const output = path.join(out, `${format}-${i + 1}-${s.id}.png`);
    await renderStill({ serveUrl, composition, frame, output, inputProps: { format }, browserExecutable: browserExecutable(), imageFormat: "png" });
    console.log("ok", path.relative(ROOT, output), `kadr ${frame}`);
  }
}

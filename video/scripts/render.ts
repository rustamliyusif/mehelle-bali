import { mkdirSync } from "node:fs";
import path from "node:path";
import { renderMedia, selectComposition } from "@remotion/renderer";
import { FORMATS, type FormatId } from "../src/config.ts";
import { ROOT, browserExecutable, bundled } from "./shared.ts";
import { fileName, writeSrt } from "./srt.ts";

const only = process.argv.slice(2) as FormatId[];
const serveUrl = await bundled();
mkdirSync(path.join(ROOT, "out"), { recursive: true });
writeSrt();
for (const format of Object.keys(FORMATS) as FormatId[]) {
  if (only.length && !only.includes(format)) continue;
  const id = FORMATS[format].id;
  const composition = await selectComposition({ serveUrl, id, inputProps: { format }, browserExecutable: browserExecutable() });
  const outputLocation = path.join(ROOT, "out", fileName(format, "mp4"));
  let last = -1;
  await renderMedia({
    serveUrl,
    composition,
    codec: "h264",
    pixelFormat: "yuv420p",
    crf: 18,
    imageFormat: "jpeg",
    jpegQuality: 92,
    inputProps: { format },
    outputLocation,
    browserExecutable: browserExecutable(),
    onProgress: ({ progress }) => {
      const pct = Math.floor(progress * 10) * 10;
      if (pct !== last) {
        last = pct;
        console.log(`${id}: ${pct}%`);
      }
    },
  });
  console.log("ok", path.relative(ROOT, outputLocation));
}

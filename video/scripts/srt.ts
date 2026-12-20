import { mkdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { FPS, FORMATS, type FormatId, SUBTITLES, sceneFrames } from "../src/config.ts";
import { ROOT } from "./shared.ts";

function ts(frame: number) {
  const ms = Math.round((frame / FPS) * 1000);
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  const s = Math.floor((ms % 60000) / 1000);
  const r = ms % 1000;
  const p = (n: number, w = 2) => String(n).padStart(w, "0");
  return `${p(h)}:${p(m)}:${p(s)},${p(r, 3)}`;
}

export function srt(format: FormatId) {
  return (
    sceneFrames(format)
      .map((s, i) => `${i + 1}\n${ts(s.from)} --> ${ts(s.from + s.frames - 1)}\n${SUBTITLES[s.id]}\n`)
      .join("\n")
  );
}

export function fileName(format: FormatId, ext: string) {
  const f = FORMATS[format];
  return `mehelle-bali-${f.width}x${f.height}.${ext}`;
}

export function writeSrt() {
  const dirs = [path.join(ROOT, "subtitles"), path.join(ROOT, "out")];
  for (const d of dirs) mkdirSync(d, { recursive: true });
  for (const format of Object.keys(FORMATS) as FormatId[]) {
    for (const d of dirs) writeFileSync(path.join(d, fileName(format, "srt")), srt(format));
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  writeSrt();
  console.log("SRT: subtitles/ və out/");
}

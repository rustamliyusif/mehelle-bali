import { existsSync } from "node:fs";
import path from "node:path";
import { bundle } from "@remotion/bundler";

export const ROOT = path.resolve(import.meta.dirname, "..");
export const BROWSER =
  process.env.REMOTION_BROWSER ?? "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell";

export function browserExecutable() {
  return existsSync(BROWSER) ? BROWSER : null;
}

export async function bundled() {
  return bundle({ entryPoint: path.join(ROOT, "src/index.ts"), publicDir: path.join(ROOT, "public"), rootDir: ROOT });
}

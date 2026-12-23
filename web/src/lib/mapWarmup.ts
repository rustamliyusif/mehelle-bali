import { MAP_STYLES } from "@/styles/tokens";
import type { ResolvedTheme } from "./theme";

const START_AFTER_MS = 3000;
const SIGNALS = ["pointermove", "pointerdown", "keydown", "wheel"] as const;

function whenIdle(run: () => void): () => void {
  if (typeof window.requestIdleCallback !== "function") {
    const id = setTimeout(run, 200);
    return () => clearTimeout(id);
  }
  const id = window.requestIdleCallback(run, { timeout: 2000 });
  return () => window.cancelIdleCallback(id);
}

function preload(theme: ResolvedTheme): void {
  for (const url of [MAP_STYLES[theme], "/maplibre/maplibre-gl-worker.mjs"]) fetch(url).catch(() => {});
}

export function startMapAfterDialog(theme: ResolvedTheme, start: () => void): () => void {
  let cancelIdle = () => {};
  const cleanup = () => {
    clearTimeout(timer);
    for (const s of SIGNALS) window.removeEventListener(s, begin);
  };
  const begin = () => {
    cleanup();
    cancelIdle();
    cancelIdle = whenIdle(start);
  };
  const timer = setTimeout(begin, START_AFTER_MS);
  for (const s of SIGNALS) window.addEventListener(s, begin, { once: true, passive: true });
  cancelIdle = whenIdle(() => preload(theme));
  return () => {
    cleanup();
    cancelIdle();
  };
}

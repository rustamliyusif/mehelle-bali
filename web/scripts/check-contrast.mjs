import { readFileSync } from "node:fs";

const css = readFileSync(new URL("../src/styles/tokens.css", import.meta.url), "utf8");

function block(selector) {
  const i = css.indexOf(`${selector} {`);
  const j = css.indexOf("}", i);
  const out = {};
  for (const m of css.slice(i, j).matchAll(/--(c-[\w-]+):\s*(#[0-9a-fA-F]{6})/g)) out[m[1]] = m[2];
  return out;
}

const hex = (x) => {
  const n = parseInt(x.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};
const ch = (c) => {
  c /= 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
};
const lum = (a) => 0.2126 * ch(a[0]) + 0.7152 * ch(a[1]) + 0.0722 * ch(a[2]);
const ratio = (a, b) => {
  const x = lum(hex(a));
  const y = lum(hex(b));
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
};

const PAIRS = [
  ["c-fg", "c-bg", 4.5],
  ["c-fg", "c-surface", 4.5],
  ["c-fg", "c-surface-2", 4.5],
  ["c-fg", "c-surface-3", 4.5],
  ["c-fg-muted", "c-surface", 4.5],
  ["c-fg-muted", "c-surface-2", 4.5],
  ["c-fg-subtle", "c-surface", 4.5],
  ["c-fg-subtle", "c-surface-2", 4.5],
  ["c-accent-fg", "c-accent", 4.5],
  ["c-accent-fg", "c-accent-hover", 4.5],
  ["c-accent-soft-fg", "c-accent-soft", 4.5],
  ["c-accent", "c-surface", 3],
  ["c-danger", "c-surface", 4.5],
  ["c-danger", "c-danger-soft", 4.5],
  ["c-warning", "c-warning-soft", 4.5],
  ["c-warning", "c-surface", 4.5],
  ["c-info", "c-surface", 4.5],
  ["c-success", "c-surface", 4.5],
  ["c-cmp-a", "c-surface", 4.5],
  ["c-cmp-b", "c-surface", 4.5],
  ["c-cmp-c", "c-surface", 4.5],
  ["c-focus", "c-surface", 3],
  ["c-focus", "c-bg", 3],
  ["c-border-strong", "c-surface", 3],
  ["c-marker-fg", "c-marker", 4.5],
];

let failed = 0;
for (const [name, sel] of [["açıq", ":root"], ["tünd", ':root[data-theme="dark"]']]) {
  const base = block(":root");
  const t = { ...base, ...block(sel) };
  console.log(`\n${name} tema`);
  for (const [fg, bg, min] of PAIRS) {
    const r = ratio(t[fg], t[bg]);
    const ok = r >= min;
    if (!ok) failed++;
    console.log(`${ok ? "OK  " : "FAIL"} ${fg.padEnd(18)} / ${bg.padEnd(14)} ${r.toFixed(2)} (≥ ${min})`);
  }
}
process.exit(failed ? 1 : 0);

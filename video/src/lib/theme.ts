import { loadFont } from "@remotion/fonts";
import { continueRender, delayRender, Easing, interpolate, spring, staticFile } from "remotion";
import { EASE, FONT, SCORE_NA, SPRING, VIRIDIS } from "../config";

const RANGES = {
  latin: "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD",
  "latin-ext": "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF",
};

let loaded = false;
export function ensureFonts() {
  if (loaded) return;
  loaded = true;
  const handle = delayRender("Inter");
  const jobs = [];
  for (const subset of ["latin", "latin-ext"] as const) {
    for (const w of ["400", "500", "600", "700"]) {
      jobs.push(loadFont({ family: FONT, url: staticFile(`fonts/inter-${subset}-${w}-normal.woff2`), weight: w, unicodeRange: RANGES[subset] }));
    }
  }
  Promise.all(jobs)
    .then(() => document.fonts.ready)
    .then(() => continueRender(handle));
}

function hexToRgb(h: string): [number, number, number] {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function scoreRgb(score: number): [number, number, number] {
  const s = Math.max(0, Math.min(100, score));
  for (let i = 1; i < VIRIDIS.length; i++) {
    const [b, cb] = VIRIDIS[i];
    if (s <= b) {
      const [a, ca] = VIRIDIS[i - 1];
      const t = (s - a) / (b - a);
      const x = hexToRgb(ca);
      const y = hexToRgb(cb);
      return x.map((v, j) => Math.round(v + (y[j] - v) * t)) as [number, number, number];
    }
  }
  return hexToRgb(VIRIDIS[VIRIDIS.length - 1][1]);
}

export function scoreColor(score: number | null | undefined): string {
  if (score === null || score === undefined || !Number.isFinite(score) || score < 0) return SCORE_NA;
  const [r, g, b] = scoreRgb(score);
  return `rgb(${r}, ${g}, ${b})`;
}

function lum([r, g, b]: [number, number, number]) {
  const c = (v: number) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b);
}

export function textOn(score: number): string {
  const L = lum(scoreRgb(score));
  return (L + 0.05) / 0.05 >= 1.05 / (L + 0.05) ? "#000000" : "#ffffff";
}

export const ease = Easing.bezier(...EASE);

export function prog(frame: number, start: number, end: number) {
  return interpolate(frame, [start, end], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
}

export function rise(frame: number, fps: number, delay = 0, config = SPRING) {
  return spring({ frame: frame - delay, fps, config });
}

export function mix(a: string, b: string, t: number) {
  const x = hexToRgb(a);
  const y = hexToRgb(b);
  const c = x.map((v, i) => Math.round(v + (y[i] - v) * t));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

export function fmtInt(n: number) {
  return Math.round(n)
    .toString()
    .replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");
}

const MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avqust", "sentyabr", "oktyabr", "noyabr", "dekabr"];
export function fmtDate(iso: string) {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
}

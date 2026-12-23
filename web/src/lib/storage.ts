export const STORAGE = {
  theme: "mehelle-bali:theme",
  hexes: "mehelle-bali:hexes",
  onboarded: "mehelle-bali:onboarded",
  recent: "mehelle-bali:recent-searches",
  saved: "mehelle-bali:saved",
  basemap: "mehelle-bali:basemap",
  swFailed: "mehelle-bali:sw-failed",
} as const;

export function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export function writeJson(key: string, value: unknown) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {}
}

export function readFlag(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function writeFlag(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {}
}

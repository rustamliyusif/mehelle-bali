export const VIRIDIS: [number, string][] = [
  [0, "#440154"],
  [20, "#414487"],
  [40, "#2a788e"],
  [60, "#22a884"],
  [80, "#7ad151"],
  [100, "#fde725"],
];

export const MAP_STYLES = {
  light: "https://tiles.openfreemap.org/styles/positron",
  dark: "https://tiles.openfreemap.org/styles/dark",
} as const;

export const ARCGIS_IMAGERY_TILES =
  "https://static-map-tiles-api.arcgis.com/arcgis/rest/services/static-basemap-tiles-service/v1/arcgis/imagery/static/tile/{z}/{y}/{x}";

export const ESRI_ATTRIBUTION =
  '<a href="https://www.esri.com/" target="_blank" rel="noopener">Powered by Esri</a> | Source: Esri, Maxar, Earthstar Geographics';

export const OSM_ATTRIBUTION = '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>';

export const THEME_COLOR = { light: "#eef0f3", dark: "#0b1017" } as const;

export const IMAGE_COLORS = {
  ink: "#111827",
  muted: "#4b5563",
  paper: "#ffffff",
  track: "#e6e8ec",
  brand: "#14532d",
} as const;

export const SCORE_NA = "#9ca3af";
export const INK_DARK = "#000000";
export const INK_LIGHT = "#ffffff";

export const Z = {
  map: "var(--z-map)",
  overlay: "var(--z-overlay)",
  panel: "var(--z-panel)",
  header: "var(--z-header)",
  popover: "var(--z-popover)",
  modal: "var(--z-modal)",
  toast: "var(--z-toast)",
} as const;

export const DURATION_MS = { fast: 150, base: 200, slow: 320 } as const;

export function cssVar(name: string, fallback = ""): string {
  if (typeof window === "undefined") return fallback;
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
}

export function parseHex(color: string): [number, number, number] {
  const h = color.replace("#", "");
  const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h.slice(0, 6);
  const n = parseInt(full, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function cssNumber(name: string, fallback: number): number {
  const v = parseFloat(cssVar(name));
  return Number.isFinite(v) ? v : fallback;
}

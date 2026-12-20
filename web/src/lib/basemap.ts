import { ARCGIS_IMAGERY_TILES } from "@/styles/tokens";
import { STORAGE } from "./storage";

export type Basemap = "map" | "sat";

export const ARCGIS_KEY = (process.env.NEXT_PUBLIC_ARCGIS_KEY ?? "").trim();

export const satelliteAvailable = ARCGIS_KEY.length > 0;

export function imageryTileUrl(): string {
  return `${ARCGIS_IMAGERY_TILES}?token=${encodeURIComponent(ARCGIS_KEY)}`;
}

export function initialBasemap(params: URLSearchParams): Basemap {
  if (!satelliteAvailable) return "map";
  const q = params.get("base");
  if (q === "sat") return "sat";
  if (q === "map") return "map";
  try {
    return window.localStorage.getItem(STORAGE.basemap) === "sat" ? "sat" : "map";
  } catch {
    return "map";
  }
}

export function storeBasemap(b: Basemap) {
  try {
    window.localStorage.setItem(STORAGE.basemap, b);
  } catch {}
}

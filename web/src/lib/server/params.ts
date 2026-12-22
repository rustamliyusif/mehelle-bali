import type { LatLon } from "../api.ts";

export const LOOKUP_CACHE = "public, max-age=3600, s-maxage=86400";

export function pointFrom(params: URLSearchParams): LatLon | null {
  const a = params.get("lat");
  const b = params.get("lon");
  if (!a?.trim() || !b?.trim()) return null;
  const lat = Number(a);
  const lon = Number(b);
  if (!(Math.abs(lat) <= 90 && Math.abs(lon) <= 180)) return null;
  return { lat, lon };
}

import type { LatLon } from "./api";
import { weightsToParams, type Weights } from "./weights";

export function fmtCoord(v: number): string {
  return v.toFixed(5);
}

export function parsePoint(lat: string | null, lon: string | null): LatLon | null {
  if (lat === null || lon === null) return null;
  const a = Number(lat);
  const b = Number(lon);
  if (!Number.isFinite(a) || !Number.isFinite(b) || Math.abs(a) > 90 || Math.abs(b) > 180) return null;
  return { lat: a, lon: b };
}

export function parseCompare(v: string | null): LatLon[] {
  if (!v) return [];
  return v
    .split(";")
    .map((pair) => {
      const [a, b] = pair.split(",");
      return parsePoint(a ?? null, b ?? null);
    })
    .filter((p): p is LatLon => p !== null)
    .slice(0, 3);
}

export function formatCompare(points: LatLon[]): string {
  return points.map((p) => `${fmtCoord(p.lat)},${fmtCoord(p.lon)}`).join(";");
}

export function shareUrl(opts: { point?: LatLon | null; name?: string | null; compare?: LatLon[]; weights: Weights; defaults: Weights }): string {
  const p = weightsToParams(opts.weights, opts.defaults, new URLSearchParams());
  if (opts.compare && opts.compare.length) p.set("cmp", formatCompare(opts.compare));
  else if (opts.point) {
    p.set("lat", fmtCoord(opts.point.lat));
    p.set("lon", fmtCoord(opts.point.lon));
    if (opts.name) p.set("ad", opts.name);
  }
  const qs = p.toString();
  return `${window.location.origin}/yer${qs ? `?${qs}` : ""}`;
}

export function canNativeShare(): boolean {
  return typeof navigator !== "undefined" && typeof navigator.share === "function" && window.matchMedia("(pointer: coarse)").matches;
}

export async function shareOrCopy(url: string, title: string, text: string): Promise<"shared" | "copied" | "cancelled"> {
  if (canNativeShare()) {
    try {
      await navigator.share({ url, title, text });
      return "shared";
    } catch (e) {
      if ((e as Error).name === "AbortError") return "cancelled";
    }
  }
  await copyText(url);
  return "copied";
}

export async function copyText(text: string): Promise<void> {
  try {
    await navigator.clipboard.writeText(text);
    return;
  } catch {}
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.setAttribute("readonly", "");
  ta.style.position = "fixed";
  ta.style.opacity = "0";
  document.body.appendChild(ta);
  ta.select();
  document.execCommand("copy");
  ta.remove();
}

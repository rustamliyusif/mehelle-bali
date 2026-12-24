import { AREAS, AREAS_IN, HAS_SUMQAYIT } from "./coverage";

function resolveSiteUrl(): string {
  const explicit = process.env.NEXT_PUBLIC_SITE_URL?.trim();
  if (explicit) return explicit.replace(/\/$/, "");
  const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL?.trim();
  if (vercel) return `https://${vercel}`;
  return "http://localhost:3000";
}

export const SITE_URL = resolveSiteUrl();
export const SITE_NAME = "Məhəllə Balı";
export const SITE_TITLE = `Məhəllə Balı — ${HAS_SUMQAYIT ? AREAS : "Bakı"} məhəllələrinin şəffaf balı`;
export const SITE_DESCRIPTION =
  `${AREAS_IN} istənilən ünvan üçün 0–100 arası bal: nəqliyyat, təhsil, gündəlik ehtiyac, yaşıllıq, səs-küy və istilik. Açıq data: OpenStreetMap və peyk.`;
export const AUTHOR = "Yusif Rustamli";

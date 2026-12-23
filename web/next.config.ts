import type { NextConfig } from "next";
import { PHASE_PRODUCTION_BUILD } from "next/constants";
import moved from "./server-data/redirects.json";

const DATA_FILES = ["./server-data/**", "./public/data/**"];

function requireApiUrl(): void {
  const raw = process.env.NEXT_PUBLIC_API_URL?.trim();
  const help =
    "Vercel: Project → Settings → Environment Variables → NEXT_PUBLIC_API_URL = https://<railway-domain> (Production və Preview), sonra Redeploy. " +
    "Lokal: web/.env.local faylında NEXT_PUBLIC_API_URL=http://localhost:8000. Ətraflı: docs/10-deploy.md";
  if (!raw) {
    throw new Error(`NEXT_PUBLIC_API_URL təyin edilməyib. NEXT_PUBLIC_DATA_MODE=api rejimində frontend API ünvanını build zamanı brauzer koduna yazır. ${help}`);
  }
  let url: URL;
  try {
    url = new URL(raw);
  } catch {
    throw new Error(`NEXT_PUBLIC_API_URL düzgün URL deyil: "${raw}". ${help}`);
  }
  if (url.protocol !== "https:" && url.protocol !== "http:") {
    throw new Error(`NEXT_PUBLIC_API_URL http(s) ilə başlamalıdır: "${raw}". ${help}`);
  }
  if (process.env.VERCEL && url.protocol !== "https:") {
    throw new Error(`Vercel-də NEXT_PUBLIC_API_URL https olmalıdır, əks halda brauzer sorğunu bloklayır (mixed content): "${raw}". ${help}`);
  }
}

export default function config(phase: string): NextConfig {
  if (phase === PHASE_PRODUCTION_BUILD && process.env.NEXT_PUBLIC_DATA_MODE?.trim() === "api") requireApiUrl();
  return {
    cacheComponents: true,
    partialPrefetching: true,
    outputFileTracingIncludes: {
      "/api/search": DATA_FILES,
      "/api/place": DATA_FILES,
      "/api/card": DATA_FILES,
      "/yer": DATA_FILES,
    },
    async redirects() {
      return Object.entries(moved).map(([from, to]) => ({ source: `/mehelle/${from}`, destination: `/mehelle/${to}`, permanent: true }));
    },
    async headers() {
      return [
        { source: "/data/:name(.*-[0-9a-f]{10}\\.json)", headers: [{ key: "Cache-Control", value: "public, max-age=31536000, immutable" }] },
        { source: "/data/manifest.json", headers: [{ key: "Cache-Control", value: "public, max-age=0, must-revalidate" }] },
      ];
    },
    turbopack: {
      rules: {
        "*.css": {
          loaders: ["@tailwindcss/turbopack"],
          as: "*.css",
        },
      },
    },
  };
}

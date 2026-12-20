import type { Metadata } from "next";
import { Suspense } from "react";
import { connection } from "next/server";
import App from "@/components/App";
import { fetchScoreServer } from "@/lib/cardImage";
import { locationTitle, round } from "@/lib/format";
import { summarize } from "@/lib/explain";
import { SITE_DESCRIPTION, SITE_TITLE } from "@/lib/site";
import { COMPONENT_KEYS } from "@/lib/weights";

function Loading() {
  return (
    <div className="flex h-dvh w-full items-center justify-center gap-2 bg-bg text-sm text-fg-muted" role="status">
      <span className="spinner" aria-hidden="true" />
      Xəritə yüklənir…
    </div>
  );
}

function pick(v: string | string[] | undefined): string | null {
  return typeof v === "string" ? v : Array.isArray(v) ? (v[0] ?? null) : null;
}

export async function generateMetadata({ searchParams }: PageProps<"/">): Promise<Metadata> {
  const sp = await searchParams;
  const lat = pick(sp.lat);
  const lon = pick(sp.lon);
  if (!lat || !lon) {
    if (pick(sp.cmp)) {
      return { title: { absolute: "Ünvanların müqayisəsi — Məhəllə Balı" }, alternates: { canonical: "/" } };
    }
    return {};
  }
  const params = new URLSearchParams({ lat, lon });
  for (const k of COMPONENT_KEYS) {
    const w = pick(sp[`w_${k}`]);
    if (w) params.set(`w_${k}`, w);
  }
  const data = await fetchScoreServer(params);
  const image = `/api/card?${params}`;
  if (!data || !data.is_residential) {
    return {
      openGraph: { images: [{ url: image, width: 1200, height: 630 }] },
      twitter: { card: "summary_large_image", images: [image] },
    };
  }
  const title = `${locationTitle(data)}: Məhəllə Balı ${round(data.final_score)}/100`;
  const description = `${summarize(data.components, data.weights)} ${SITE_DESCRIPTION}`;
  return {
    title: { absolute: title },
    description,
    alternates: { canonical: "/" },
    openGraph: { title, description, images: [{ url: image, width: 1200, height: 630, alt: title }] },
    twitter: { card: "summary_large_image", title, description, images: [image] },
  };
}

async function Connection() {
  await connection();
  return null;
}

function DynamicMarker() {
  return (
    <Suspense fallback={null}>
      <Connection />
    </Suspense>
  );
}

export default function Page() {
  return (
    <>
      <h1 className="sr-only">{SITE_TITLE}</h1>
      <Suspense fallback={<Loading />}>
        <App />
      </Suspense>
      <DynamicMarker />
    </>
  );
}

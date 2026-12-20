import type { NextRequest } from "next/server";
import { fetchScoreServer, renderCard } from "@/lib/cardImage";

export async function GET(req: NextRequest) {
  const data = await fetchScoreServer(req.nextUrl.searchParams);
  const name = req.nextUrl.searchParams.get("ad")?.slice(0, 120) || null;
  const img = await renderCard(data, name);
  const headers = new Headers(img.headers);
  headers.set("Cache-Control", data ? "public, max-age=3600, s-maxage=86400" : "public, max-age=300");
  if (req.nextUrl.searchParams.get("download") === "1") {
    headers.set("Content-Disposition", `attachment; filename="mehelle-bali.png"`);
  }
  return new Response(img.body, { status: 200, headers });
}

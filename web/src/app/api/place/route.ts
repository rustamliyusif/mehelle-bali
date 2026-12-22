import type { NextRequest } from "next/server";
import { LOOKUP_CACHE, pointFrom } from "@/lib/server/params";
import { placeAt } from "@/lib/server/score";

export async function GET(req: NextRequest) {
  const p = pointFrom(req.nextUrl.searchParams);
  if (!p) return Response.json({ detail: "`lat` və `lon` tələb olunur" }, { status: 422 });
  return Response.json((await placeAt(p)) ?? {}, { headers: { "Cache-Control": LOOKUP_CACHE } });
}

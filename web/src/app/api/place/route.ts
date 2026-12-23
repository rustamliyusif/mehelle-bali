import type { NextRequest } from "next/server";
import { dataset } from "@/lib/server/dataset";
import { areaOfSearch, mehelleOfCell } from "@/lib/server/mehelle";
import { LOOKUP_CACHE, pointFrom } from "@/lib/server/params";
import { placeAt } from "@/lib/server/score";

export async function GET(req: NextRequest) {
  const p = pointFrom(req.nextUrl.searchParams);
  if (!p) return Response.json({ detail: "`lat` və `lon` tələb olunur" }, { status: 422 });
  const { id } = await (await dataset()).pick(p.lat, p.lon);
  const name = req.nextUrl.searchParams.get("ad")?.slice(0, 120);
  const [place, mehelle, area] = await Promise.all([placeAt(p), mehelleOfCell(id), name ? areaOfSearch(name, p) : null]);
  return Response.json({ ...place, ...(mehelle ? { mehelle } : {}), ...(area ? { area } : {}) }, { headers: { "Cache-Control": LOOKUP_CACHE } });
}

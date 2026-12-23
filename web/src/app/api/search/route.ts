import type { NextRequest } from "next/server";
import { LOOKUP_CACHE } from "@/lib/server/params";
import { withMehelle } from "@/lib/server/mehelle";
import { searchPlaces } from "@/lib/server/search";

export async function GET(req: NextRequest) {
  const q = req.nextUrl.searchParams.get("q") ?? "";
  const limit = Number(req.nextUrl.searchParams.get("limit") ?? 10);
  if (q.length < 2 || q.length > 100 || !Number.isInteger(limit) || limit < 1 || limit > 50) {
    return Response.json({ detail: "`q` 2–100 simvol, `limit` 1–50 olmalıdır" }, { status: 422 });
  }
  return Response.json({ query: q, results: await Promise.all((await searchPlaces(q, limit)).map(withMehelle)) }, { headers: { "Cache-Control": LOOKUP_CACHE } });
}

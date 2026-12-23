import json from "../../../server-data/mehelle.json";
import type { MehelleFile, Unit } from "./text";

export const MEHELLE = json as unknown as MehelleFile;
const BY_SLUG = new Map(MEHELLE.items.map((u) => [u.slug, u]));

export function unitBySlug(slug: string): Unit | undefined {
  return BY_SLUG.get(slug);
}

export function raionOf(u: Unit): Unit {
  return BY_SLUG.get(u.raion)!;
}

export function placesIn(raion: string): Unit[] {
  return MEHELLE.items.filter((u) => u.kind === "place" && u.raion === raion).sort((a, b) => b.score - a.score);
}

export function neighboursOf(u: Unit): Unit[] {
  return u.neighbours.flatMap((s) => BY_SLUG.get(s) ?? []);
}

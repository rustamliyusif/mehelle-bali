import type { AreaScore, LatLon, MehelleLink, SearchResult } from "../api.ts";
import { SUMQAYIT_SLUG } from "../region.ts";
import { meters, runAt } from "../static/dataset.ts";
import { dataset } from "./dataset.ts";
import { once, serverJson } from "./files.ts";
import { placesNamed } from "./search.ts";
import { normalize } from "./text.ts";

type Unit = MehelleLink & { key: string; lat: number; lon: number };

interface CellsFile {
  units: Unit[];
  cells: Record<string, (string | number)[]>;
}

const SAME_PLACE_M = 5000;
const SAME_POINT = 2e-5;
const MAX_RINGS = 60;
const SUFFIX = / qesebes?i?$/;
const load = once(async () => {
  const [h3, file, pages] = await Promise.all([
    import("h3-js"),
    serverJson<CellsFile>("mehelle-cells.json"),
    serverJson<{ items: { slug: string; raion: string; score: number }[] }>("mehelle.json"),
  ]);
  return { h3, file, pages: new Map(pages.items.map((i) => [i.slug, i])) };
});

export async function mehelleOfCell(id: string): Promise<MehelleLink | null> {
  const { h3, file } = await load();
  const parent = h3.cellToParent(id, 6);
  const at = runAt(file.cells[parent], h3.cellToChildPos(id, 6));
  if (at === null || at === ".") return null;
  const { slug, label } = file.units[Number(at)];
  return { slug, label };
}

function unitNamed(units: Unit[], label: string, p: LatLon): Unit | undefined {
  const key = normalize(label).replace(SUFFIX, "");
  return units
    .filter((u) => u.key === key)
    .map((u) => ({ u, d: meters(p.lat, p.lon, u.lat, u.lon) }))
    .filter(({ u, d }) => d <= SAME_PLACE_M || u.key.endsWith(" rayonu") || u.slug === SUMQAYIT_SLUG)
    .sort((a, b) => a.d - b.d)[0]?.u;
}

async function nearestScored(unit: Unit, p: LatLon): Promise<(LatLon & { moved_m: number }) | null> {
  const [{ h3, pages }, data] = await Promise.all([load(), dataset()]);
  const { own, hit } = await data.pick(p.lat, p.lon);
  if (hit) return null;
  let best: (LatLon & { moved_m: number }) | null = null;
  let last = MAX_RINGS;
  for (let k = 1; k <= last; k += 1) {
    for (const id of h3.gridRing(own, k)) {
      const link = await mehelleOfCell(id);
      if (!link || (link.slug !== unit.slug && pages.get(link.slug)?.raion !== unit.slug)) continue;
      const [a, b] = h3.cellToLatLng(id);
      const at = { lat: Number(a.toFixed(6)), lon: Number(b.toFixed(6)) };
      const d = meters(p.lat, p.lon, at.lat, at.lon);
      if (best && d >= best.moved_m) continue;
      const found = await data.pick(at.lat, at.lon);
      if (found.hit && found.id === id) {
        if (!best) last = Math.min(MAX_RINGS, Math.ceil(k * 1.2) + 1);
        best = { ...at, moved_m: Math.round(d) };
      }
    }
  }
  return best;
}

export async function withMehelle(r: SearchResult): Promise<SearchResult> {
  if (r.kind !== "place") return r;
  const unit = unitNamed((await load()).file.units, r.label, r);
  if (!unit) return r;
  const found = { ...r, mehelle: { slug: unit.slug, label: unit.label } };
  const to = await nearestScored(unit, r);
  if (!to) return found;
  const data = await dataset();
  const score = await data.score(to, data.manifest.info.config.weights.default);
  return { ...found, lat: to.lat, lon: to.lon, h3_id: score.h3_id!, is_residential: true, final_score: score.final_score };
}

export async function areaOfSearch(name: string, p: LatLon): Promise<AreaScore | null> {
  const { file, pages } = await load();
  const same = (a: LatLon) => Math.abs(a.lat - p.lat) <= SAME_POINT && Math.abs(a.lon - p.lon) <= SAME_POINT;
  for (const at of await placesNamed(name)) {
    const unit = unitNamed(file.units, name, at);
    if (!unit) continue;
    const to = same(at) ? null : await nearestScored(unit, at);
    if (!same(at) && !(to && same(to))) continue;
    return { slug: unit.slug, label: unit.label, score: pages.get(unit.slug)!.score, ...(to ? { moved_m: to.moved_m } : {}) };
  }
  return null;
}

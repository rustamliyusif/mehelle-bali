import type { MehelleLink, SearchResult } from "../api.ts";
import { meters, runAt } from "../static/dataset.ts";
import { once, serverJson } from "./files.ts";
import { normalize } from "./text.ts";

interface CellsFile {
  units: (MehelleLink & { key: string; lat: number; lon: number })[];
  cells: Record<string, (string | number)[]>;
}

const SAME_PLACE_M = 5000;
const SUFFIX = / qesebes?i?$/;
const load = once(async () => {
  const [h3, file] = await Promise.all([import("h3-js"), serverJson<CellsFile>("mehelle-cells.json")]);
  return { h3, file };
});

export async function mehelleOfCell(id: string): Promise<MehelleLink | null> {
  const { h3, file } = await load();
  const parent = h3.cellToParent(id, 6);
  const at = runAt(file.cells[parent], h3.cellToChildPos(id, 6));
  if (at === null || at === ".") return null;
  const { slug, label } = file.units[Number(at)];
  return { slug, label };
}

export async function withMehelle(r: SearchResult): Promise<SearchResult> {
  if (r.kind !== "place") return r;
  const { file } = await load();
  const key = normalize(r.label).replace(SUFFIX, "");
  const hit = file.units
    .filter((u) => u.key === key)
    .map((u) => ({ u, d: meters(r.lat, r.lon, u.lat, u.lon) }))
    .filter(({ u, d }) => d <= SAME_PLACE_M || u.key.endsWith(" rayonu"))
    .sort((a, b) => a.d - b.d)[0]?.u;
  return hit ? { ...r, mehelle: { slug: hit.slug, label: hit.label } } : r;
}

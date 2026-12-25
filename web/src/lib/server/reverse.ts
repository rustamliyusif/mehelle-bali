import type { PlaceInfo, PlaceLookup } from "../api.ts";
import { meters, runAt } from "../static/dataset.ts";
import { SUMQAYIT } from "../region.ts";
import { roundEven } from "../static/scoring.ts";
import { once, serverBytes, serverJson } from "./files.ts";
import { inside, locateRegion, type Region } from "./regions.ts";

interface ReverseMeta {
  config: {
    search_ring: number;
    poi_radius_m: number;
    address_radius_m: number;
    street_radius_m: number;
    near_suffix_m: number;
    region_band_m: number;
    priority: Record<string, number>;
  };
  kinds: string[];
  labels: string[];
  cells: number;
  rows: number;
  places: {
    label: string[];
    lat: number[];
    lon: number[];
    rank: number[];
    radius: number[];
    region: (string | null)[];
    region_src: (string | null)[];
    extent_m: (number | null)[];
    closed?: boolean[];
  };
}

interface Area {
  region: string | null;
  raion: string | null;
}

interface Hood {
  label: string;
  place: boolean;
  region: string | null;
  rings: Region["rings"];
}

export interface Located extends Area {
  around: Map<string, boolean>;
  neighbourhood: string | null;
  distance: number | null;
}

const AGG_RES = 9;
const CHUNK_RES = 6;
const NAMED = new Set(["metro", "poi", "building", "complex"]);

const load = once(async () => {
  const [h3, meta, bytes, regions, cells, hoods] = await Promise.all([
    import("h3-js"),
    serverJson<ReverseMeta>("reverse.json"),
    serverBytes("reverse.bin"),
    serverJson<Region[]>("regions.json"),
    serverJson<{ areas: [string | null, string | null][]; cells: Record<string, (string | number)[]> }>("cells.json"),
    serverJson<Hood[]>("hoods.json").catch((): Hood[] => []),
  ]);
  const buf = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength) as ArrayBuffer;
  let at = 0;
  const take = <T>(make: (b: ArrayBuffer, offset: number, length: number) => T, size: number, length: number): T => {
    const view = make(buf, at, length);
    at += size * length;
    return view;
  };
  const { cells: c, rows: n } = meta;
  return {
    h3,
    meta,
    regions,
    cells,
    hoods: hoods.map((x) => {
      const all = x.rings.flat();
      const span = (k: 0 | 1) => all.reduce(([a, b], p) => [Math.min(a, p[k]), Math.max(b, p[k])], [Infinity, -Infinity]);
      return { ...x, lon: span(0), lat: span(1) };
    }),
    complexes: new Set(hoods.flatMap((x) => (x.place ? [] : [x.label]))),
    ids: take((b, o, l) => new BigUint64Array(b, o, l), 8, c),
    lat: take((b, o, l) => new Int32Array(b, o, l), 4, n),
    lon: take((b, o, l) => new Int32Array(b, o, l), 4, n),
    label: take((b, o, l) => new Uint32Array(b, o, l), 4, n),
    radius: take((b, o, l) => new Float32Array(b, o, l), 4, n),
    start: take((b, o, l) => new Uint32Array(b, o, l), 4, c + 1),
    kind: take((b, o, l) => new Uint8Array(b, o, l), 1, n),
  };
});

type Index = Awaited<ReturnType<typeof load>>;

function search(ids: BigUint64Array, v: bigint): number {
  let lo = 0;
  let hi = ids.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (ids[mid] < v) lo = mid + 1;
    else hi = mid;
  }
  return lo < ids.length && ids[lo] === v ? lo : -1;
}

function areaOf(x: Index, h3Id: string): Area {
  const code = runAt(x.cells.cells[x.h3.cellToParent(h3Id, CHUNK_RES)], x.h3.cellToChildPos(h3Id, CHUNK_RES));
  if (code === null || code === ".") return { region: null, raion: null };
  const [region, raion] = x.cells.areas[code.charCodeAt(0) - 65];
  return { region, raion };
}

function locateIn(x: Index, lat: number, lon: number, own: Area): Located {
  const band = x.meta.config.region_band_m;
  const { found, dist } = locateRegion(x.regions, lat, lon);
  let region = found ?? own.region;
  const p = x.meta.places;
  const nearest = (skip?: boolean[]) => {
    let near = -1;
    let nearDist = Infinity;
    for (let i = 0; i < p.lat.length; i += 1) {
      if (skip?.[i]) continue;
      const d = meters(lat, lon, p.lat[i], p.lon[i]);
      if (d > p.radius[i]) continue;
      if (near < 0 || p.rank[i] < p.rank[near] || (p.rank[i] === p.rank[near] && d < nearDist)) {
        near = i;
        nearDist = d;
      }
    }
    return { near, nearDist };
  };
  const { near, nearDist } = nearest();
  const hoodRegion = near < 0 ? null : p.region[near];
  if (hoodRegion && hoodRegion !== region && dist.has(hoodRegion) && hoodRegion !== SUMQAYIT && region !== SUMQAYIT) {
    const within = nearDist <= (p.extent_m[near] ?? 0) + band;
    if (within && (p.region_src[near] === "osm" || dist.get(hoodRegion)! <= band)) region = hoodRegion;
  }
  const at = { region, raion: region === "Bakı" ? own.raion : null };
  const drawn = x.hoods.filter(
    (h) => lon >= h.lon[0] && lon <= h.lon[1] && lat >= h.lat[0] && lat <= h.lat[1] && (h.region === null || h.region === region) && inside(h.rings, lon, lat),
  );
  const around = new Map(drawn.map((h) => [h.label, h.place]));
  if (drawn.length) return { ...at, neighbourhood: drawn[0].label, distance: 0, around };
  const open = nearest(p.closed);
  const fits = open.near >= 0 && (!p.region[open.near] || p.region[open.near] === region);
  return { ...at, neighbourhood: fits ? p.label[open.near] : null, distance: fits ? open.nearDist : null, around };
}

export async function locate(lat: number, lon: number, own: Area): Promise<Located> {
  return locateIn(await load(), lat, lon, own);
}

export async function reverse(lat: number, lon: number, h3Id: string): Promise<PlaceLookup> {
  const x = await load();
  const rc = x.meta.config;
  const label = (i: number) => x.meta.labels[x.label[i]];
  const isHood = (i: number) => x.complexes.has(label(i));
  const loc = locateIn(x, lat, lon, areaOf(x, h3Id));
  const best = { named: -1, address: -1, street: -1 };
  const key = { named: Infinity, address: Infinity, street: Infinity };
  const dist = { named: 0, address: 0, street: 0 };
  const consider = (slot: keyof typeof best, i: number, k: number, d: number) => {
    if (k >= key[slot]) return;
    best[slot] = i;
    key[slot] = k;
    dist[slot] = d;
  };
  const cells = x.h3.gridDisk(x.h3.latLngToCell(lat, lon, AGG_RES), rc.search_ring).sort();
  for (const cell of cells) {
    const c = search(x.ids, BigInt(`0x${cell}`));
    if (c < 0) continue;
    for (let i = x.start[c]; i < x.start[c + 1]; i += 1) {
      const kind = x.meta.kinds[x.kind[i]];
      const d = meters(lat, lon, x.lat[i] / 1e6, x.lon[i] / 1e6);
      if (NAMED.has(kind)) {
        if (loc.around.size && kind === "complex" && isHood(i) && !loc.around.has(label(i))) continue;
        const edge = Math.max(d - x.radius[i], 0);
        if (edge <= rc.poi_radius_m) consider("named", i, roundEven(edge / 10) * 10 - (rc.priority[kind] ?? 0) * 5 + d * 1e-3, edge);
      } else if (kind === "address") {
        if (d <= rc.address_radius_m) consider("address", i, d, d);
      } else if (kind === "street" && d <= rc.street_radius_m) {
        consider("street", i, d, d);
      }
    }
  }
  let title: string | null = null;
  let base: string | null = null;
  let hood = loc.neighbourhood;
  let kind: PlaceInfo["kind"] = "raion";
  let distance: number | null = null;
  if (best.named >= 0 || best.address >= 0) {
    const slot = best.named >= 0 ? "named" : "address";
    title = label(best[slot]);
    kind = x.meta.kinds[x.kind[best[slot]]] as PlaceInfo["kind"];
    distance = dist[slot];
    base = title;
    const beside = kind === "complex" && isHood(best.named) && !loc.around.has(title);
    if (beside) hood = title;
    if (beside || distance > rc.near_suffix_m) title = `${title} yaxınlığı`;
  } else if (best.street >= 0) {
    base = label(best.street);
    title = `${base} yaxınlığı`;
    kind = "street";
    distance = dist.street;
  } else if (hood) {
    title = hood;
    base = title;
    kind = "place";
    distance = loc.distance;
  } else {
    title = loc.raion || loc.region;
  }
  const out: PlaceLookup = {
    ...(loc.region ? { region: loc.region } : {}),
    ...(loc.raion ? { raion: loc.raion } : {}),
    ...(hood ? { neighbourhood: hood } : {}),
  };
  if (!title) return out;
  const wider = hood === base ? [...loc.around].find(([name, place]) => place && name !== base)?.[0] : hood;
  const parts = [...new Set([wider, loc.raion, loc.region].filter((v): v is string => !!v && v !== title && v !== base))];
  return {
    ...out,
    place: {
      title,
      ...(parts.length ? { subtitle: parts.join(" · ") } : {}),
      kind,
      ...(distance === null ? {} : { distance_m: roundEven(distance) }),
    },
  };
}

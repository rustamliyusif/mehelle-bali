const M_PER_DEG = 111320;

export interface Region {
  name: string;
  rings: [number, number][][];
}

export function inside(rings: Region["rings"], lon: number, lat: number): boolean {
  let odd = false;
  for (const r of rings) {
    for (let i = 1; i < r.length; i += 1) {
      const [x0, y0] = r[i - 1];
      const [x1, y1] = r[i];
      if (y0 > lat !== y1 > lat && lon < x0 + ((lat - y0) * (x1 - x0)) / (y1 - y0)) odd = !odd;
    }
  }
  return odd;
}

function edgeDistance(rings: Region["rings"], lon: number, lat: number): number {
  const k = Math.cos((lat * Math.PI) / 180);
  let best = Infinity;
  for (const r of rings) {
    for (let i = 1; i < r.length; i += 1) {
      const ax = (r[i - 1][0] - lon) * M_PER_DEG * k;
      const ay = (r[i - 1][1] - lat) * M_PER_DEG;
      const dx = (r[i][0] - lon) * M_PER_DEG * k - ax;
      const dy = (r[i][1] - lat) * M_PER_DEG - ay;
      const ll = dx * dx + dy * dy;
      const t = ll > 0 ? Math.min(1, Math.max(0, -(ax * dx + ay * dy) / ll)) : 0;
      best = Math.min(best, Math.hypot(ax + t * dx, ay + t * dy));
    }
  }
  return best;
}

export function locateRegion(regions: Region[], lat: number, lon: number): { found: string | null; dist: Map<string, number> } {
  let found: string | null = null;
  const dist = new Map<string, number>();
  for (const { name, rings } of regions) {
    if (found === null && inside(rings, lon, lat)) {
      found = name;
      dist.set(name, 0);
    } else {
      dist.set(name, edgeDistance(rings, lon, lat));
    }
  }
  return { found, dist };
}

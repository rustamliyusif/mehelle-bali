import type { Loader, Manifest } from "../static/dataset.ts";
import { Dataset } from "../static/dataset.ts";
import { FinderEngine, type FinderFile } from "./engine.ts";

export async function openEngine(manifest: Manifest, load: Loader): Promise<FinderEngine> {
  const h3 = await import("h3-js");
  const [file, scores, agg] = await Promise.all([
    load<FinderFile>(`finder-${manifest.finder}.json`),
    load<{ s: number[][] }>(`scores-${manifest.scores}.json`),
    new Dataset(manifest, load, h3).agg(),
  ]);
  return new FinderEngine(
    {
      file,
      scores: scores.s,
      parents: agg.ids,
      counts: agg.n,
      estimateLevels: manifest.estimateLevels.map((l) => manifest.levels.indexOf(l)),
      weakest: manifest.info.config.weakest,
      config: manifest.finderConfig,
    },
    h3,
  );
}

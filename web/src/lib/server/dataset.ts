import { Dataset, type Manifest } from "../static/dataset.ts";
import { once, publicJson } from "./files.ts";

export const dataset = once(async () => {
  const [h3, manifest] = await Promise.all([import("h3-js"), publicJson<Manifest>("manifest.json")]);
  return new Dataset(manifest, publicJson, h3);
});

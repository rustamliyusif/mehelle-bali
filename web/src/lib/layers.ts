import type { LayerKey } from "./static/dataset";

export type { LayerKey, LayerValues } from "./static/dataset";

interface Bin {
  below: number;
  color: string;
  label: string;
}

interface MapLayer {
  label: string;
  title: string;
  note: string;
  source: string;
  bins: Bin[];
}

export const LAYER_KEYS: LayerKey[] = ["tree", "sea", "industry"];

export const LAYERS: Record<LayerKey, MapLayer> = {
  tree: {
    label: "Ağac örtüyü",
    title: "Ağac örtüyü",
    note: "3 m-dən hündür ağacların payı, ~200 m ətraf",
    source: "Meta/WRI Canopy Height v2 (CC BY 4.0)",
    bins: [
      { below: 1, color: "#d9f0d3", label: "<1%" },
      { below: 5, color: "#a6dba0", label: "1–5%" },
      { below: 10, color: "#5aae61", label: "5–10%" },
      { below: 20, color: "#1b7837", label: "10–20%" },
      { below: Infinity, color: "#00441b", label: "20%+" },
    ],
  },
  sea: {
    label: "Dənizə məsafə",
    title: "Dənizə məsafə",
    note: "Sahil xəttinə düz xətlə",
    source: "© OpenStreetMap contributors",
    bins: [
      { below: 501, color: "#08306b", label: "≤500 m" },
      { below: 1001, color: "#2171b5", label: "0,5–1 km" },
      { below: 2001, color: "#6baed6", label: "1–2 km" },
      { below: 5001, color: "#bdd7e7", label: "2–5 km" },
      { below: Infinity, color: "#eff3ff", label: ">5 km" },
    ],
  },
  industry: {
    label: "Sənaye zonası",
    title: "Sənaye zonasına məsafə",
    note: "Ən yaxın sənaye ərazisinə düz xətlə. Anbar və ofis əraziləri də daxildir",
    source: "© OpenStreetMap contributors",
    bins: [
      { below: 300, color: "#7f2704", label: "<300 m" },
      { below: 500, color: "#d94801", label: "300–500 m" },
      { below: 1000, color: "#fd8d3c", label: "0,5–1 km" },
      { below: 2000, color: "#fdd0a2", label: "1–2 km" },
      { below: Infinity, color: "#fff5eb", label: "≥2 km" },
    ],
  },
};

export function layerBin(key: LayerKey, value: number): Bin {
  return LAYERS[key].bins.find((b) => value < b.below)!;
}

export function layerFromParams(p: URLSearchParams): LayerKey | null {
  const v = p.get("qat");
  return LAYER_KEYS.find((k) => k === v) ?? null;
}

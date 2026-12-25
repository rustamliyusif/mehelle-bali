import { NO_METRO_TEXT } from "../region.ts";

export interface Facts {
  metro: number;
  metroName: string | null;
  bus: number;
  schools: number;
  kindergartens: number;
  school: number;
  markets: number;
  pharmacies: number;
  clinic: number;
  park: number;
  ndvi: number | null;
  noise: string | null;
  noiseM: number;
  lst: number | null;
  lstEst?: number;
  industry?: number | null;
  train?: number | null;
  trainName?: number;
  busGap?: number;
}

const OVER_HOUR = 61;
export const NO_METRO = -2;

function minutes(m: number): string {
  return m >= OVER_HOUR ? "60+ dəq" : `${m} dəq`;
}

export function explanationLines(f: Facts, windowMin: number, parkHa: number): string[] {
  const out: string[] = [];
  if (f.metro === NO_METRO) out.push(NO_METRO_TEXT);
  else if (f.metro < 0) out.push("Metroya piyada 60 dəqiqədən çox");
  else out.push(f.metroName ? `${f.metroName} metrosuna ${minutes(f.metro)} piyada` : `Metroya ${minutes(f.metro)} piyada`);
  out.push(`Avtobus dayanacağına ${minutes(f.bus)}`);
  out.push(`${windowMin} dəqiqədə ${f.schools} məktəb, ${f.kindergartens} bağça; ən yaxın məktəb ${minutes(f.school)}`);
  out.push(`${windowMin} dəqiqədə ${f.markets} market, ${f.pharmacies} aptek; poliklinikaya ${minutes(f.clinic)}`);
  out.push(`Ən yaxın böyük park (≥${parkHa} ha) ${minutes(f.park)}`);
  if (f.ndvi !== null) out.push(`Ətrafın yaşıllıq indeksi (NDVI) ${(f.ndvi / 100).toFixed(2)}`);
  if (f.noise !== null) out.push(`Ən yaxın səs-küy mənbəyi: ${f.noise}, ${f.noiseM} m`);
  out.push(f.lst !== null ? `Ətrafın yay səth temperaturu ${(f.lst / 10).toFixed(1)}°C${f.lstEst ? " (təxmini)" : ""}` : "Səth temperaturu: data yoxdur");
  return out;
}

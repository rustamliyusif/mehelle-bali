export const SUMQAYIT = "Sumqayıt";
export const SUMQAYIT_SLUG = "sumqayit";
export const NO_METRO_TEXT = "Sumqayıtda metro yoxdur, bal avtobus dayanacağına görə hesablanır";
export const BUS_GAP_TEXT = "Avtobus datası natamam ola bilər: bu ərazidə açıq datada dayanacaqlar tam deyil.";
export const BUS_LINE_TEXT = "Yaxınlıqdan avtobus xətti keçir, amma datamızda yaxın dayanacaq yoxdur. Nəqliyyat balı real vəziyyətdən aşağı ola bilər.";
export const BUS_LINE_SHORT = "Bu ərazinin xeyli hissəsində avtobus xətti keçir, amma datamızda yaxın dayanacaq yoxdur: nəqliyyat balı real vəziyyətdən aşağı ola bilər.";
export const NOT_IN_SCORE = "Bu məlumat bala daxil deyil.";
export const HEAT_GAP_TEXT = "İstilik datası olmadığı üçün başqa ünvanlarla müqayisə tam bərabər deyil.";
export const AIR_TEXT = "Hava keyfiyyəti ölçülmür.";

const CITY_BORDER = /sərhəd [^;]*$/;

export function citySources(sources: string): string {
  return sources.replace(CITY_BORDER, "sərhəd OpenStreetMap");
}

export function mixedSources(list: string[]): string | undefined {
  const all = [...new Set(list)];
  const other = all.find((s) => s !== citySources(s));
  return all.length > 1 && other ? `${other}, Sumqayıt üçün OpenStreetMap` : all[0];
}

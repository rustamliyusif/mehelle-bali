import coverage from "../../server-data/coverage.json";

export const HAS_SUMQAYIT: boolean = coverage.sumqayit;
export const AREAS = HAS_SUMQAYIT ? "Bakı, Abşeron və Sumqayıt" : "Bakı və Abşeron";
export const AREAS_IN = HAS_SUMQAYIT ? "Bakı, Abşeron və Sumqayıtda" : "Bakı və Abşeronda";
export const AREAS_OF = HAS_SUMQAYIT ? "Bakı, Abşeron və Sumqayıtın" : "Bakı və Abşeronun";

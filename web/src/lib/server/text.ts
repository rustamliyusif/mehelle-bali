const FROM = "əıöüşçğіабвгдежзийклмнопрстуфхцчшщъыьэюя";
const TO = ["e", "i", "o", "u", "s", "c", "g", "i", "a", "b", "v", "q", "d", "e", "j", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u", "f", "x", "ts", "c", "s", "s", "", "i", "", "e", "yu", "ya"];
const MAP = new Map([...FROM].map((ch, i) => [ch, TO[i]] as const).concat([["ё", "yo"]]));

export function normalize(s: string): string {
  const low = s.replaceAll("İ", "i").replaceAll("I", "ı").toLowerCase().replaceAll("ß", "ss");
  const mapped = [...low].map((ch) => MAP.get(ch) ?? ch).join("");
  return mapped
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .replace(/[^0-9a-z]+/g, " ")
    .trim();
}

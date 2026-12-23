const BACK = "aıou";
const FRONT = "əeiöü";
const POSSESSIVE = new Set(["rayonu", "qəsəbəsi", "bağları", "massivi", "məhəlləsi", "sahəsi", "yaylası", "küçəsi", "stansiyası", "prospekti", "dərəsi"]);
const DIGIT_WORDS = ["sıfır", "bir", "iki", "üç", "dörd", "beş", "altı", "yeddi", "səkkiz", "doqquz"];

interface Stem {
  head: string;
  tail: string;
  join: string;
  vowel: string;
  owned: boolean;
}

function stem(label: string): Stem {
  const [, head, tail] = label.match(/^(.*?)(\s*\([^)]*\))?$/)!;
  const last = head.split(" ").at(-1)!;
  const digit = /\d$/.test(last);
  const short = !digit && last.length > 1 && last === last.toLocaleUpperCase("az");
  const spoken = digit ? DIGIT_WORDS[Number(last.at(-1))] : short ? "e" : last.toLocaleLowerCase("az");
  const vowels = [...spoken].filter((c) => BACK.includes(c) || FRONT.includes(c));
  return {
    head,
    tail: tail ?? "",
    join: digit || short ? "-" : "",
    vowel: vowels.at(-1) ?? "ə",
    owned: POSSESSIVE.has(spoken),
  };
}

function two(s: Stem): string {
  return BACK.includes(s.vowel) ? "a" : "ə";
}

export function locative(label: string): string {
  const s = stem(label);
  return `${s.head}${s.join}${s.owned ? "n" : ""}d${two(s)}${s.tail}`;
}

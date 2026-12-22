const UNBASE_SCALE = 0.95;

function similarity(lcs: number, lensum: number): number {
  if (!lensum) return 100;
  return (1 - (lensum - 2 * lcs) / lensum) * 100;
}

const row = new Uint16Array(256);

function lcsLength(a: string, b: string): number {
  const n = b.length;
  row.fill(0, 0, n + 1);
  for (let i = 0; i < a.length; i += 1) {
    const ch = a.charCodeAt(i);
    let diag = 0;
    for (let j = 1; j <= n; j += 1) {
      const up = row[j];
      if (b.charCodeAt(j - 1) === ch) row[j] = diag + 1;
      else if (row[j - 1] > up) row[j] = row[j - 1];
      diag = up;
    }
  }
  return row[n];
}

export function ratio(a: string, b: string): number {
  return similarity(lcsLength(a, b), a.length + b.length);
}

const hstrand = new Int32Array(256);
const vstrand = new Int32Array(256);
const endCol = new Int32Array(256);
const startCol = new Int32Array(256);

function partialShorter(a: string, b: string): number {
  const n = a.length;
  const m = b.length;
  if (!n) return 0;
  for (let i = 0; i < n; i += 1) hstrand[i] = i;
  for (let j = 0; j < m; j += 1) vstrand[j] = n + j;
  for (let i = 0; i < n; i += 1) {
    const ch = a.charCodeAt(i);
    let h = hstrand[n - 1 - i];
    for (let j = 0; j < m; j += 1) {
      const v = vstrand[j];
      if (ch === b.charCodeAt(j) || h > v) {
        vstrand[j] = h;
        h = v;
      }
    }
    hstrand[n - 1 - i] = h;
  }
  endCol.fill(-1, 0, m);
  startCol.fill(-1, 0, m);
  for (let t = 0; t < m; t += 1) {
    const s = vstrand[t] - n;
    if (s >= 0) {
      startCol[t] = s;
      endCol[s] = t;
    }
  }
  let best = 0;
  let bestLen = n;
  const update = (lcs: number, len: number) => {
    if (lcs * (n + bestLen) > best * (n + len)) {
      best = lcs;
      bestLen = len;
    }
  };
  const within = (v: number, lo: number, hi: number) => (v >= lo && v < hi ? 1 : 0);
  let inside = 0;
  for (let k = 0; k < n; k += 1) {
    inside += within(endCol[k], 0, k + 1) + within(startCol[k], 0, k + 1) - (endCol[k] === k ? 1 : 0);
    update(k + 1 - inside, k + 1);
  }
  for (let i = 0; i < m - n; i += 1) {
    const j = i + n;
    inside -= within(endCol[i], i, j) + within(startCol[i], i, j) - (endCol[i] === i ? 1 : 0);
    inside += within(endCol[j], i + 1, j + 1) + within(startCol[j], i + 1, j + 1) - (endCol[j] === j ? 1 : 0);
    update(n - inside, n);
  }
  for (let k = m - n; k < m - 1; k += 1) {
    inside -= within(endCol[k], k, m) + within(startCol[k], k, m) - (endCol[k] === k ? 1 : 0);
    update(m - k - 1 - inside, m - k - 1);
  }
  return best ? similarity(best, n + bestLen) : 0;
}

export function partialRatio(a: string, b: string): number {
  if (!a.length && !b.length) return 100;
  const [s, l] = a.length <= b.length ? [a, b] : [b, a];
  const r = partialShorter(s, l);
  return r === 100 || a.length !== b.length ? r : Math.max(r, partialShorter(l, s));
}

export interface Tokens {
  text: string;
  sorted: string;
  count: number;
  set: string[];
}

export function tokenize(text: string): Tokens {
  const parts = text.split(" ").filter(Boolean).sort();
  return { text, sorted: parts.join(" "), count: parts.length, set: [...new Set(parts)] };
}

function difference(a: string[], b: string[]): string[] {
  return a.filter((t) => !b.includes(t));
}

function tokenRatio(a: Tokens, b: Tokens): number {
  const ab = difference(a.set, b.set);
  const ba = difference(b.set, a.set);
  const shared = a.set.length - ab.length;
  if (shared && (!ab.length || !ba.length)) return 100;
  const sort = ratio(a.sorted, b.sorted);
  const abText = ab.join(" ");
  const baText = ba.join(" ");
  const sect = shared ? a.set.reduce((n, t) => n + (b.set.includes(t) ? t.length + 1 : 0), -1) : 0;
  const gap = sect ? 1 : 0;
  const abLen = sect + gap + abText.length;
  const baLen = sect + gap + baText.length;
  const dist = abText.length + baText.length - 2 * lcsLength(abText, baText);
  const score = (d: number, total: number) => (total ? 100 - (100 * d) / total : 100);
  let set = score(dist, abLen + baLen);
  if (sect) set = Math.max(set, score(gap + abText.length, sect + abLen), score(gap + baText.length, sect + baLen));
  return Math.max(sort, set);
}

function partialTokenRatio(a: Tokens, b: Tokens): number {
  const ab = difference(a.set, b.set);
  if (ab.length < a.set.length) return 100;
  const r = partialRatio(a.sorted, b.sorted);
  if (a.count === a.set.length && b.count === b.set.length) return r;
  return Math.max(r, partialRatio(a.set.join(" "), b.set.join(" ")));
}

export function wRatio(a: Tokens, b: Tokens): number {
  const la = a.text.length;
  const lb = b.text.length;
  if (!la || !lb) return 0;
  const lenRatio = la > lb ? la / lb : lb / la;
  const base = ratio(a.text, b.text);
  if (lenRatio < 1.5) return Math.max(base, tokenRatio(a, b) * UNBASE_SCALE);
  const scale = lenRatio <= 8 ? 0.9 : 0.6;
  return Math.max(base, partialRatio(a.text, b.text) * scale, partialTokenRatio(a, b) * UNBASE_SCALE * scale);
}

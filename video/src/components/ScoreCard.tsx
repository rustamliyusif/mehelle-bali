import { DARK, FONT } from "../config";
import type { CardData } from "../lib/data";
import { prog, scoreColor } from "../lib/theme";
import { ScoreRing, Surface } from "./ui";

export function ScoreCard({ data, f, at, width, sheet = false }: { data: CardData; f: number; at: (x: number) => number; width: number; sheet?: boolean }) {
  const count = prog(f, at(0.44), at(0.64));
  const s = width / 700;
  const pad = 40 * s;
  return (
    <Surface
      style={{
        width,
        padding: pad,
        borderRadius: sheet ? `${36 * s}px ${36 * s}px 0 0` : 28 * s,
      }}
    >
      {sheet && <div style={{ width: 64 * s, height: 6 * s, borderRadius: 3 * s, background: DARK["c-surface-3"], margin: `${-14 * s}px auto ${22 * s}px` }} />}
      <div style={{ display: "flex", alignItems: "center", gap: 28 * s }}>
        <ScoreRing score={data.final} progress={count} size={150 * s} />
        <div style={{ minWidth: 0 }}>
          <div style={{ fontSize: 17 * s, fontWeight: 600, letterSpacing: "0.08em", color: DARK["c-fg-subtle"], textTransform: "uppercase" }}>Məhəllə Balı</div>
          <div style={{ fontSize: 46 * s, fontWeight: 700, letterSpacing: "-0.02em", marginTop: 4 * s }}>{data.title}</div>
          {data.subtitle && <div style={{ fontSize: 24 * s, color: DARK["c-fg-muted"], marginTop: 4 * s }}>{data.subtitle}</div>}
        </div>
      </div>
      <div style={{ marginTop: 30 * s, display: "flex", flexDirection: "column", gap: 20 * s }}>
        {data.components.map((c, i) => {
          const start = 0.5 + i * 0.055;
          const a = prog(f, at(start), at(start + 0.06));
          const b = prog(f, at(start), at(start + 0.14));
          const e = prog(f, at(start + 0.05), at(start + 0.13));
          const score = c.score ?? 0;
          return (
            <div key={c.key} style={{ opacity: a, transform: `translateY(${(1 - a) * 12 * s}px)` }}>
              <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", fontFamily: FONT }}>
                <span style={{ fontSize: 26 * s, fontWeight: 600 }}>{c.label}</span>
                <span style={{ fontSize: 28 * s, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>{Math.round(score * b)}</span>
              </div>
              <div style={{ marginTop: 8 * s, height: 10 * s, borderRadius: 5 * s, background: DARK["c-surface-3"] }}>
                <div style={{ width: `${score * b}%`, height: "100%", borderRadius: 5 * s, background: scoreColor(score * b) }} />
              </div>
              <div style={{ marginTop: 7 * s, fontSize: 19 * s, color: DARK["c-fg-muted"], opacity: e, lineHeight: 1.3 }}>
                {c.explain}
              </div>
            </div>
          );
        })}
      </div>
    </Surface>
  );
}

import { DARK, FONT, TEXT } from "../config";
import { ScoreRing, Surface } from "../components/ui";
import { type CardData, META } from "../lib/data";
import { mix, prog, rise, scoreColor, scoreRgb, textOn } from "../lib/theme";
import { Headline, SceneFade, type SceneProps, useScene } from "./common";

const TAGS = ["A", "B"];
const TAG_COLORS = [DARK["c-cmp-a"], DARK["c-cmp-b"]];

function Head({ d, i, s, t }: { d: CardData; i: number; s: number; t: number }) {
  return (
    <Surface
      style={{
        flex: 1,
        padding: 26 * s,
        borderRadius: 24 * s,
        border: `${3 * s}px solid ${TAG_COLORS[i]}`,
        display: "flex",
        alignItems: "center",
        gap: 22 * s,
        opacity: t,
        transform: `translateY(${(1 - t) * 30}px)`,
      }}
    >
      <ScoreRing score={d.final} size={118 * s} progress={t} />
      <div style={{ minWidth: 0 }}>
        <div style={{ fontSize: 20 * s, fontWeight: 700, color: TAG_COLORS[i] }}>{TAGS[i]}</div>
        <div style={{ fontSize: 30 * s, fontWeight: 700, lineHeight: 1.15, marginTop: 2 * s }}>{d.title}</div>
        <div style={{ fontSize: 21 * s, color: DARK["c-fg-muted"], marginTop: 6 * s }}>{d.subtitle}</div>
      </div>
    </Surface>
  );
}

function Pill({ v, win, glow, s, align }: { v: number; win: boolean; glow: number; s: number; align: "left" | "right" }) {
  const g = win ? glow : 0;
  const [r, gg, b] = scoreRgb(v);
  const bg = mix(DARK["c-surface-3"], `#${[r, gg, b].map((x) => x.toString(16).padStart(2, "0")).join("")}`, g);
  return (
    <div style={{ display: "flex", justifyContent: align === "left" ? "flex-end" : "flex-start", flex: 1 }}>
      <div
        style={{
          minWidth: 120 * s,
          height: 56 * s,
          borderRadius: 28 * s,
          background: bg,
          color: g > 0.5 ? textOn(v) : DARK["c-fg-muted"],
          fontSize: 28 * s,
          fontWeight: 700,
          fontVariantNumeric: "tabular-nums",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 8 * s,
          boxShadow: g > 0 ? `0 0 ${28 * s * g}px ${scoreColor(v).replace("rgb", "rgba").replace(")", `, ${0.35 * g})`)}` : undefined,
        }}
      >
        {Math.round(v)}
        {win && <span style={{ fontSize: 22 * s, opacity: g }}>★</span>}
      </div>
    </div>
  );
}

export function Compare({ dur }: SceneProps) {
  const { f, W, fps, isV, at, p } = useScene(dur);
  const [a, b] = META.compare;
  const width = isV ? W - 100 : 1320;
  const s = isV ? width / 1060 : 1;
  const rows = [{ key: "final", label: "Yekun bal", a: a.final, b: b.final }].concat(
    a.components.map((c, i) => ({ key: c.key, label: c.label, a: c.score ?? 0, b: b.components[i].score ?? 0 })),
  );
  const head = p(0, 0.14);
  return (
    <SceneFade dur={dur}>
      <div style={{ position: "absolute", left: (W - width) / 2, top: isV ? 130 : 80, width }}>
        <Headline size={isV ? 66 : 60} style={{ opacity: head, transform: `translateY(${(1 - head) * 16}px)`, marginBottom: 34 * (isV ? 1.2 : 1) }}>
          {TEXT.compare}
        </Headline>
        <div style={{ display: "flex", gap: 24 * s }}>
          {[a, b].map((d, i) => (
            <Head key={i} d={d} i={i} s={s} t={rise(f, fps, at(0.06 + i * 0.06))} />
          ))}
        </div>
        <div style={{ marginTop: 30 * s, display: "flex", flexDirection: "column", gap: (isV ? 16 : 10) * s }}>
          {rows.map((r, i) => {
            const st = 0.24 + i * 0.055;
            const t = prog(f, at(st), at(st + 0.08));
            const glow = prog(f, at(st + 0.08), at(st + 0.16));
            const aw = r.a > r.b;
            const bw = r.b > r.a;
            return (
              <div
                key={r.key}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 24 * s,
                  padding: `${8 * s}px ${14 * s}px`,
                  borderRadius: 20 * s,
                  background: i === 0 ? DARK["c-surface"] : "transparent",
                  opacity: t,
                  transform: `translateY(${(1 - t) * 14}px)`,
                  fontFamily: FONT,
                }}
              >
                <Pill v={r.a} win={aw} glow={glow} s={s} align="left" />
                <div style={{ width: 360 * s, textAlign: "center", fontSize: (i === 0 ? 30 : 27) * s, fontWeight: i === 0 ? 700 : 500, color: DARK["c-fg"] }}>
                  {r.label}
                </div>
                <Pill v={r.b} win={bw} glow={glow} s={s} align="right" />
              </div>
            );
          })}
        </div>
      </div>
    </SceneFade>
  );
}

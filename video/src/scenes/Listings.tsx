import { AbsoluteFill, interpolate } from "remotion";
import { BG, DARK, FONT, LIGHT, SPRING_SOFT, TEXT } from "../config";
import { mix, prog, rise } from "../lib/theme";
import { Headline, type SceneProps, useScene } from "./common";

function Photo({ w, h, variant }: { w: number; h: number; variant: number }) {
  const towers = [
    [0.08, 0.38, 0.22, 0.62],
    [0.34, 0.2, 0.3, 0.8],
    [0.7, 0.46, 0.22, 0.54],
  ];
  const tint = ["#dfe6ee", "#e6e2ea", "#e1e8e2"][variant];
  return (
    <svg width={w} height={h} viewBox="0 0 100 70" preserveAspectRatio="xMidYMax slice" style={{ display: "block" }}>
      <defs>
        <linearGradient id={`sky${variant}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor={tint} />
          <stop offset="1" stopColor="#f6f7f9" />
        </linearGradient>
      </defs>
      <rect width="100" height="70" fill={`url(#sky${variant})`} />
      {towers.map(([x, y, tw], i) => {
        const shift = ((variant + i) % 3) * 0.04;
        const top = (y + shift) * 70;
        const left = x * 100;
        const width = tw * 100;
        return (
          <g key={i}>
            <rect x={left} y={top} width={width} height={70 - top} fill={i === 1 ? "#c9ced6" : "#d5d9df"} />
            {Array.from({ length: Math.floor((70 - top - 4) / 6) }).map((_, r) =>
              Array.from({ length: Math.max(2, Math.floor(width / 5)) }).map((__, c) => (
                <rect key={`${r}-${c}`} x={left + 1.6 + c * 4.6} y={top + 3 + r * 6} width={2.4} height={3} fill="#eef1f5" />
              )),
            )}
          </g>
        );
      })}
    </svg>
  );
}

function ListingCard({ i, w, h }: { i: number; w: number; h: number }) {
  const L = TEXT.listings[i];
  const ph = h * 0.56;
  return (
    <div
      style={{
        width: w,
        height: h,
        background: LIGHT["c-surface"],
        borderRadius: 28,
        overflow: "hidden",
        boxShadow: "0 30px 70px rgba(17,24,39,0.18), 0 6px 16px rgba(17,24,39,0.08)",
        fontFamily: FONT,
        color: LIGHT["c-fg"],
      }}
    >
      <Photo w={w} h={ph} variant={i} />
      <div style={{ padding: `${h * 0.045}px ${w * 0.07}px` }}>
        <div style={{ fontSize: w * 0.085, fontWeight: 700, letterSpacing: "-0.02em" }}>{L.claim}</div>
        <div style={{ marginTop: h * 0.02, fontSize: w * 0.052, fontWeight: 600, color: LIGHT["c-fg"] }}>{L.price}</div>
        <div style={{ marginTop: h * 0.01, fontSize: w * 0.042, color: LIGHT["c-fg-muted"] }}>{L.meta}</div>
      </div>
    </div>
  );
}

function layout(W: number, H: number, isV: boolean) {
  if (isV) {
    const w = 600;
    const h = 620;
    return { w, h, pos: [[W / 2 - 120, 400, -4], [W / 2 + 110, 930, 3], [W / 2 - 90, 1460, -2]] };
  }
  const w = 470;
  const h = 580;
  return { w, h, pos: [[W / 2 - 540, H / 2 + 10, -5], [W / 2, H / 2 - 10, 2], [W / 2 + 540, H / 2 + 20, -3]] };
}

function Cards({ dur, mode, f, W, H, fps, isV }: { dur: number; mode: "in" | "out"; f: number; W: number; H: number; fps: number; isV: boolean }) {
  const { w, h, pos } = layout(W, H, isV);
  const blur = mode === "out" ? interpolate(f, [0, dur * 0.5], [0, 22], { extrapolateRight: "clamp" }) : 0;
  const fade = mode === "out" ? 1 - prog(f, dur * 0.08, dur * 0.5) : 1;
  const sink = mode === "out" ? 1 - 0.05 * prog(f, 0, dur * 0.5) : 1;
  return (
    <AbsoluteFill style={{ filter: blur ? `blur(${blur}px)` : undefined, opacity: fade, transform: `scale(${sink})` }}>
      {pos.map(([x, y, rot], i) => {
        const delay = mode === "in" ? i * dur * 0.17 : -1000;
        const s = rise(f, fps, delay, SPRING_SOFT);
        const dy = (1 - s) * H * 0.55;
        const dr = (1 - s) * (i % 2 ? -14 : 14);
        const q = mode === "in" ? rise(f, fps, delay + dur * 0.2, { damping: 14, mass: 0.6, stiffness: 160 }) : 1;
        const bob = Math.sin((f + i * 20) / 18) * 4;
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              left: x - w / 2,
              top: y - h / 2 + dy + bob,
              transform: `rotate(${rot + dr}deg)`,
              opacity: Math.min(1, s * 1.4),
            }}
          >
            <ListingCard i={i} w={w} h={h} />
            <div
              style={{
                position: "absolute",
                right: -28,
                top: -28,
                width: 92,
                height: 92,
                borderRadius: "50%",
                background: LIGHT["c-fg"],
                color: "#ffffff",
                fontSize: 58,
                fontWeight: 700,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                transform: `scale(${q})`,
                boxShadow: "0 10px 24px rgba(17,24,39,0.25)",
              }}
            >
              ?
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
}

export function Hook({ dur }: SceneProps) {
  const { f, W, H, fps, isV } = useScene(dur);
  return (
    <AbsoluteFill style={{ background: BG.light, opacity: prog(f, 0, 6) }}>
      <Cards dur={dur} mode="in" f={f} W={W} H={H} fps={fps} isV={isV} />
    </AbsoluteFill>
  );
}

export function Problem({ dur }: SceneProps) {
  const { f, W, H, fps, isV, p } = useScene(dur);
  const bg = mix(BG.light, BG.dark, p(0.12, 0.55));
  const t = p(0.32, 0.55);
  const t2 = p(0.5, 0.72);
  const out = 1 - p(0.9, 1);
  return (
    <AbsoluteFill style={{ background: bg }}>
      <Cards dur={dur} mode="out" f={f} W={W} H={H} fps={fps} isV={isV} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column", opacity: out, padding: 80 }}>
        <Headline size={isV ? 96 : 110} color={DARK["c-fg"]} style={{ opacity: t, transform: `translateY(${(1 - t) * 30}px)`, textAlign: "center" }}>
          {TEXT.problem}
        </Headline>
        <div
          style={{
            marginTop: 28,
            fontFamily: FONT,
            fontSize: isV ? 40 : 40,
            color: DARK["c-fg-muted"],
            opacity: t2,
            transform: `translateY(${(1 - t2) * 20}px)`,
            textAlign: "center",
          }}
        >
          {TEXT.problemSub}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
}

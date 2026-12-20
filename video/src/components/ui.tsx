import type { CSSProperties, ReactNode } from "react";
import { Img, staticFile } from "remotion";
import { DARK, FONT } from "../config";
import { scoreColor } from "../lib/theme";

export function ScoreRing({ score, size, progress = 1, track = DARK["c-surface-3"], color, label = true, fg = DARK["c-fg"], muted = DARK["c-fg-muted"] }: {
  score: number;
  size: number;
  progress?: number;
  track?: string;
  color?: string;
  label?: boolean;
  fg?: string;
  muted?: string;
}) {
  const sw = size * 0.085;
  const r = (size - sw) / 2;
  const c = 2 * Math.PI * r;
  const shown = score * progress;
  return (
    <div style={{ position: "relative", width: size, height: size, flexShrink: 0 }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth={sw} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color ?? scoreColor(shown)}
          strokeWidth={sw}
          strokeLinecap="round"
          strokeDasharray={`${(c * shown) / 100} ${c}`}
        />
      </svg>
      {label && (
        <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
          <div style={{ fontSize: size * 0.36, fontWeight: 700, color: fg, lineHeight: 1, fontVariantNumeric: "tabular-nums", letterSpacing: "-0.02em" }}>
            {Math.round(shown)}
          </div>
          <div style={{ fontSize: size * 0.11, color: muted, marginTop: size * 0.03 }}>/ 100</div>
        </div>
      )}
    </div>
  );
}

export function Surface({ children, style }: { children: ReactNode; style?: CSSProperties }) {
  return (
    <div
      style={{
        background: DARK["c-surface"],
        border: `1px solid ${DARK["c-border"]}`,
        borderRadius: 28,
        boxShadow: "0 24px 64px rgba(0,0,0,0.45), 0 4px 12px rgba(0,0,0,0.3)",
        color: DARK["c-fg"],
        fontFamily: FONT,
        ...style,
      }}
    >
      {children}
    </div>
  );
}

export function Logo({ size, color = DARK["c-accent"], draw = 1, fill = 1 }: { size: number; color?: string; draw?: number; fill?: number }) {
  const L = 60;
  return (
    <svg width={size} height={size} viewBox="0 0 24 24">
      <path
        d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z"
        fill={color}
        fillOpacity={fill}
        stroke={color}
        strokeWidth={1.2}
        strokeLinejoin="round"
        strokeDasharray={`${L} ${L}`}
        strokeDashoffset={L * (1 - draw)}
      />
    </svg>
  );
}

export function BrowserFrame({ src, width, style, crop }: { src: string; width: number; style?: CSSProperties; crop?: number }) {
  const bar = width * 0.034;
  const h = (width * 900) / 1440;
  return (
    <div
      style={{
        width,
        borderRadius: width * 0.014,
        overflow: "hidden",
        background: DARK["c-surface-2"],
        border: `1px solid ${DARK["c-border"]}`,
        boxShadow: "0 40px 100px rgba(0,0,0,0.55), 0 8px 24px rgba(0,0,0,0.35)",
        ...style,
      }}
    >
      <div style={{ height: bar, display: "flex", alignItems: "center", gap: bar * 0.28, padding: `0 ${bar * 0.5}px`, borderBottom: `1px solid ${DARK["c-border"]}` }}>
        {[0, 1, 2].map((i) => (
          <div key={i} style={{ width: bar * 0.3, height: bar * 0.3, borderRadius: "50%", background: DARK["c-surface-3"] }} />
        ))}
        <div
          style={{
            marginLeft: bar * 0.6,
            flex: 1,
            maxWidth: width * 0.42,
            height: bar * 0.58,
            borderRadius: bar,
            background: DARK["c-bg"],
            color: DARK["c-fg-muted"],
            fontFamily: FONT,
            fontSize: bar * 0.34,
            display: "flex",
            alignItems: "center",
            paddingLeft: bar * 0.4,
          }}
        >
          mehelle-bali.vercel.app
        </div>
      </div>
      <div style={{ width, height: crop ? h * crop : h, overflow: "hidden" }}>
        <Img src={staticFile(src)} style={{ width, height: h, display: "block" }} />
      </div>
    </div>
  );
}

export function PhoneFrame({ src, width, style }: { src: string; width: number; style?: CSSProperties }) {
  const h = (width * 844) / 390;
  const bezel = width * 0.035;
  return (
    <div
      style={{
        width: width + bezel * 2,
        padding: bezel,
        borderRadius: width * 0.16,
        background: "#05080c",
        border: `1px solid ${DARK["c-border"]}`,
        boxShadow: "0 40px 100px rgba(0,0,0,0.55), 0 8px 24px rgba(0,0,0,0.35)",
        ...style,
      }}
    >
      <div style={{ width, height: h, borderRadius: width * 0.13, overflow: "hidden" }}>
        <Img src={staticFile(src)} style={{ width, height: h, display: "block" }} />
      </div>
    </div>
  );
}

export function Attribution({ text, color = DARK["c-fg-subtle"], size = 18, style }: { text: string; color?: string; size?: number; style?: CSSProperties }) {
  return <div style={{ position: "absolute", fontFamily: FONT, fontSize: size, color, ...style }}>{text}</div>;
}

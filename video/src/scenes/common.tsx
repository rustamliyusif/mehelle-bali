import type { CSSProperties, ReactNode } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { DARK, FONT } from "../config";
import { prog } from "../lib/theme";

export type SceneProps = { dur: number };

export function useScene(dur: number) {
  const f = useCurrentFrame();
  const { width: W, height: H, fps } = useVideoConfig();
  const isV = H > W;
  const at = (x: number) => x * dur;
  const p = (a: number, b: number) => prog(f, at(a), at(b));
  return { f, W, H, fps, isV, at, p, dur };
}

export function SceneFade({ dur, children, fadeIn = true, fadeOut = true, bg = DARK["c-bg"], style }: {
  dur: number;
  children: ReactNode;
  fadeIn?: boolean;
  fadeOut?: boolean;
  bg?: string;
  style?: CSSProperties;
}) {
  const f = useCurrentFrame();
  const a = fadeIn ? prog(f, 0, 9) : 1;
  const b = fadeOut ? 1 - prog(f, dur - 10, dur) : 1;
  return (
    <AbsoluteFill style={{ background: bg, fontFamily: FONT, ...style }}>
      <AbsoluteFill style={{ opacity: Math.min(a, b) }}>{children}</AbsoluteFill>
    </AbsoluteFill>
  );
}

export function Headline({ children, size, color = DARK["c-fg"], style }: { children: ReactNode; size: number; color?: string; style?: CSSProperties }) {
  return (
    <div style={{ fontFamily: FONT, fontSize: size, fontWeight: 700, letterSpacing: "-0.025em", lineHeight: 1.08, color, ...style }}>{children}</div>
  );
}

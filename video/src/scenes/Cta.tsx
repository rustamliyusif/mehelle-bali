import { AbsoluteFill } from "remotion";
import { DARK, FONT, SITE, TEXT } from "../config";
import { BrowserFrame, Logo, PhoneFrame } from "../components/ui";
import { rise } from "../lib/theme";
import { Headline, SceneFade, type SceneProps, useScene } from "./common";

export function Cta({ dur }: SceneProps) {
  const { f, fps, isV, at, p } = useScene(dur);
  const shots = isV ? ["ui/mobile-card.jpg", "ui/mobile-compare.jpg"] : ["ui/desktop-card.jpg", "ui/desktop-weights-family.jpg", "ui/desktop-compare.jpg"];
  const seg = 0.9 / shots.length;
  const dev = rise(f, fps, at(0.1));
  const t1 = rise(f, fps, 0);
  const t2 = p(0.14, 0.34);
  const t3 = p(0.26, 0.46);
  const frame = (src: string, w: number) => (isV ? <PhoneFrame src={src} width={w} /> : <BrowserFrame src={src} width={w} />);
  const devices = (
    <div style={{ position: "relative" }}>
      {shots.map((src, i) => {
        const o = i === 0 ? 1 : p(seg * i, seg * i + 0.08);
        return (
          <div key={src} style={{ position: i === 0 ? "relative" : "absolute", inset: 0, opacity: o }}>
            {frame(src, isV ? 430 : 820)}
          </div>
        );
      })}
    </div>
  );
  const text = (
    <div style={{ display: "flex", flexDirection: "column", alignItems: isV ? "center" : "flex-start" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 26, opacity: t1, transform: `translateY(${(1 - t1) * 20}px)` }}>
        <Logo size={isV ? 92 : 104} draw={p(0, 0.18)} fill={p(0.12, 0.24)} />
        <Headline size={isV ? 96 : 112}>{TEXT.brand}</Headline>
      </div>
      <div
        style={{
          marginTop: isV ? 34 : 40,
          padding: isV ? "16px 34px" : "18px 36px",
          borderRadius: 999,
          background: DARK["c-accent"],
          color: DARK["c-accent-fg"],
          fontFamily: FONT,
          fontSize: isV ? 40 : 44,
          fontWeight: 700,
          opacity: t2,
          transform: `translateY(${(1 - t2) * 16}px)`,
        }}
      >
        {SITE}
      </div>
      <div style={{ marginTop: 22, fontFamily: FONT, fontSize: isV ? 32 : 32, color: DARK["c-fg-muted"], opacity: t3 }}>{TEXT.cta}</div>
    </div>
  );
  return (
    <SceneFade dur={dur} fadeOut={false}>
      {isV ? (
        <AbsoluteFill style={{ alignItems: "center", paddingTop: 170 }}>
          {text}
          <div style={{ marginTop: 70, opacity: Math.min(1, dev * 1.3), transform: `translateY(${(1 - dev) * 80}px)` }}>{devices}</div>
        </AbsoluteFill>
      ) : (
        <AbsoluteFill style={{ flexDirection: "row", alignItems: "center", paddingLeft: 130, gap: 80 }}>
          {text}
          <div style={{ opacity: Math.min(1, dev * 1.3), transform: `translateX(${(1 - dev) * 80}px)` }}>{devices}</div>
        </AbsoluteFill>
      )}
    </SceneFade>
  );
}

import { AbsoluteFill } from "remotion";
import { DARK, FONT, TEXT, VIRIDIS } from "../config";
import { HexMap, fitView } from "../components/HexMap";
import { Attribution, Logo } from "../components/ui";
import { FINAL, META, WAVE } from "../lib/data";
import { fmtInt, scoreColor } from "../lib/theme";
import { Headline, SceneFade, type SceneProps, useScene } from "./common";

export const FINAL_COLORS = FINAL.map((s) => scoreColor(s));

export function mapBox(W: number, H: number, isV: boolean) {
  return isV ? { w: W, h: H * 0.62, top: H * 0.1 } : { w: W, h: H, top: 0 };
}

export function Opening({ dur }: SceneProps) {
  const { W, H, isV, p } = useScene(dur);
  const box = mapBox(W, H, isV);
  const view = fitView(box.w, box.h, isV ? 0.96 : 0.9);
  const draw = p(0, 0.38);
  const fill = p(0.22, 0.78);
  const title = p(0.58, 0.8);
  const sub = p(0.66, 0.88);
  const dim = isV ? 1 : 1 - 0.55 * p(0.56, 0.8);
  const grad = `linear-gradient(to right, ${VIRIDIS.map(([s, c]) => `${c} ${s}%`).join(", ")})`;
  return (
    <SceneFade dur={dur}>
      <div style={{ position: "absolute", left: 0, top: box.top, width: box.w, height: box.h, opacity: dim }}>
        <HexMap
          width={box.w}
          height={box.h}
          view={view}
          boundary={{ progress: draw, color: DARK["c-border-strong"], opacity: 0.85 }}
          fill={(i) => FINAL_COLORS[i]}
          opacity={(i) => Math.max(0, Math.min(1, (fill * 1.18 - WAVE[i]) / 0.18)) * 0.95}
        />
      </div>
      <AbsoluteFill
        style={{
          alignItems: "center",
          justifyContent: isV ? "flex-end" : "center",
          flexDirection: "column",
          paddingBottom: isV ? 250 : 0,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 28, opacity: title, transform: `translateY(${(1 - title) * 24}px)` }}>
          <Logo size={isV ? 96 : 110} draw={p(0.56, 0.72)} fill={p(0.68, 0.8)} />
          <Headline size={isV ? 104 : 128}>{TEXT.brand}</Headline>
        </div>
        <div
          style={{
            marginTop: 24,
            fontFamily: FONT,
            fontSize: isV ? 36 : 40,
            color: DARK["c-fg-muted"],
            opacity: sub,
            transform: `translateY(${(1 - sub) * 16}px)`,
          }}
        >
          {TEXT.openingSub(fmtInt(META.residential))}
        </div>
        <div style={{ marginTop: 34, width: isV ? 520 : 560, opacity: sub }}>
          <div style={{ height: 12, borderRadius: 6, background: grad }} />
          <div style={{ display: "flex", justifyContent: "space-between", marginTop: 10, fontSize: 22, color: DARK["c-fg-subtle"], fontFamily: FONT }}>
            <span>0</span>
            <span>50</span>
            <span>100</span>
          </div>
        </div>
      </AbsoluteFill>
      <Attribution text={`${TEXT.attribution} · ${TEXT.boundaryAttribution}`} style={{ right: 40, bottom: 28, opacity: fill }} />
    </SceneFade>
  );
}

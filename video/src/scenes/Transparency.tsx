import { AbsoluteFill, Img, interpolate, staticFile } from "remotion";
import { DARK, FONT, TEXT } from "../config";
import { Attribution } from "../components/ui";
import { META } from "../lib/data";
import { fmtDate, rise } from "../lib/theme";
import { Headline, SceneFade, type SceneProps, useScene } from "./common";

function Icon({ kind, size, color }: { kind: string; size: number; color: string }) {
  const common = { fill: "none", stroke: color, strokeWidth: 1.8, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24">
      {kind === "map" && <path {...common} d="M9 4 3 6.5v13.5l6-2.5 6 2.5 6-2.5V4l-6 2.5zM9 4v13.5M15 6.5V20" />}
      {kind === "leaf" && <path {...common} d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14zM5 19l7-7" />}
      {kind === "sun" && (
        <g {...common}>
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8" />
        </g>
      )}
    </svg>
  );
}

function crop(W: number, H: number, isV: boolean) {
  const r = isV ? { x: 640, y: 120, w: 430, h: 700 } : { x: 0, y: 80, w: 1100, h: 620 };
  const k = Math.max(W / r.w, H / r.h);
  const left = -r.x * k + (W - r.w * k) / 2;
  const top = -r.y * k + (H - r.h * k) / 2;
  return { left, top, width: 1440 * k, height: 900 * k };
}

export function Transparency({ dur }: SceneProps) {
  const { f, W, H, fps, isV, at, p } = useScene(dur);
  const zoom = interpolate(f, [0, dur], [1.04, 1.12]);
  const head = p(0.02, 0.2);
  const width = isV ? W - 120 : 1180;
  return (
    <SceneFade dur={dur}>
      <AbsoluteFill style={{ overflow: "hidden" }}>
        <div style={{ position: "absolute", inset: 0, transform: `scale(${zoom})` }}>
          <Img src={staticFile("ui/desktop-satellite.jpg")} style={{ position: "absolute", ...crop(W, H, isV), filter: "saturate(0.8)" }} />
        </div>
        <AbsoluteFill style={{ background: "rgba(11,16,23,0.84)" }} />
      </AbsoluteFill>
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", flexDirection: "column" }}>
        <Headline size={isV ? 76 : 84} style={{ textAlign: "center", opacity: head, transform: `translateY(${(1 - head) * 18}px)`, maxWidth: width }}>
          {TEXT.transparency}
        </Headline>
        <div style={{ marginTop: isV ? 70 : 56, width, display: "flex", flexDirection: "column", gap: isV ? 26 : 20 }}>
          {TEXT.sources.map((src, i) => {
            const t = rise(f, fps, at(0.2 + i * 0.12));
            return (
              <div
                key={src.name}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 28,
                  padding: isV ? "28px 34px" : "24px 32px",
                  borderRadius: 24,
                  background: "rgba(20,27,37,0.78)",
                  border: `1px solid ${DARK["c-border"]}`,
                  opacity: Math.min(1, t * 1.3),
                  transform: `translateY(${(1 - t) * 40}px)`,
                  fontFamily: FONT,
                }}
              >
                <div
                  style={{
                    width: 64,
                    height: 64,
                    borderRadius: 18,
                    background: DARK["c-accent-soft"],
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    flexShrink: 0,
                  }}
                >
                  <Icon kind={src.icon} size={34} color={DARK["c-accent"]} />
                </div>
                <div>
                  <div style={{ fontSize: isV ? 36 : 36, fontWeight: 700, color: DARK["c-fg"] }}>{src.name}</div>
                  <div style={{ fontSize: isV ? 27 : 26, color: DARK["c-fg-muted"], marginTop: 4 }}>{src.what}</div>
                </div>
              </div>
            );
          })}
        </div>
        <div style={{ marginTop: isV ? 56 : 40, fontFamily: FONT, fontSize: 26, color: DARK["c-fg-subtle"], opacity: p(0.55, 0.75) }}>
          Hesablama tarixi: {fmtDate(META.computed_at)}
        </div>
      </AbsoluteFill>
      <Attribution
        text={`${TEXT.attribution} · Powered by Esri | Source: Esri, Maxar, Earthstar Geographics`}
        size={isV ? 17 : 18}
        style={{ left: 40, bottom: 28, right: 40, textAlign: isV ? "center" : "right" }}
      />
    </SceneFade>
  );
}

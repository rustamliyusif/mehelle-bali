import { interpolate } from "remotion";
import { DARK, FONT, TEXT } from "../config";
import { HexMap } from "../components/HexMap";
import { Attribution, Surface } from "../components/ui";
import { BALANCED, COMP_KEYS, FAMILY, META } from "../lib/data";
import { rise, scoreColor } from "../lib/theme";
import { Headline, SceneFade, type SceneProps, useScene } from "./common";

const LABELS: Record<string, string> = {
  transport: "Nəqliyyat",
  education: "Təhsil",
  daily: "Gündəlik ehtiyac",
  green: "Yaşıllıq",
  noise: "Səs-küy",
  heat: "İstilik",
};
const PROFILES = [
  { id: "balanced", label: "Balanslı" },
  { id: "family", label: "Ailə" },
  { id: "carfree", label: "Avtomobilsiz" },
  { id: "quiet", label: "Sakit həyat" },
];

export function Priority({ dur }: SceneProps) {
  const { f, W, H, fps, isV, at, p } = useScene(dur);
  const sw = rise(f, fps, at(0.38));
  const map = isV ? { left: 0, top: 220, w: W, h: 760 } : { left: 0, top: 0, w: W * 0.62, h: H };
  const k = isV ? W / 15500 : map.w / 17000;
  const [fx, fy] = META.focus;
  const view = { cx: fx + (isV ? 0 : 1200), cy: fy - (isV ? 1500 : 1200), k };
  const s = isV ? 1.3 : 1;
  const panelW = 600 * s;
  const cursorT = p(0.12, 0.34);
  const press = interpolate(f, [at(0.34), at(0.38), at(0.44)], [1, 0.82, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const ripple = p(0.37, 0.55);
  const head = p(0.02, 0.16);
  const chip = { x: 20 * s + (panelW - 40 * s - 12 * s) / 2 + 12 * s + 80 * s, y: 125 * s };
  const panel = isV ? { left: (W - panelW) / 2, top: 1010 } : { left: W - panelW - 110, top: (H - 860 * s) / 2 };
  const cx = panel.left + interpolate(cursorT, [0, 1], [panelW * 0.2, chip.x]);
  const cy = panel.top + interpolate(cursorT, [0, 1], [chip.y + 420 * s, chip.y]);
  return (
    <SceneFade dur={dur}>
      <div style={{ position: "absolute", left: map.left, top: map.top, width: map.w, height: map.h, overflow: "hidden" }}>
        <HexMap
          width={map.w}
          height={map.h}
          view={view}
          fill={(i) => scoreColor(BALANCED[i] + (FAMILY[i] - BALANCED[i]) * sw)}
          opacity={() => 0.95}
          stroke={DARK["c-bg"]}
          strokeOpacity={0.45}
        />
        {!isV && <div style={{ position: "absolute", inset: 0, background: `linear-gradient(to right, transparent 70%, ${DARK["c-bg"]})` }} />}
      </div>
      <Headline
        size={isV ? 66 : 64}
        style={{ position: "absolute", left: isV ? 60 : 110, top: isV ? 100 : 96, width: isV ? W - 120 : 900, opacity: head, transform: `translateY(${(1 - head) * 16}px)`, textShadow: "0 2px 24px rgba(11,16,23,0.85)" }}
      >
        {TEXT.priority}
      </Headline>
      <Surface style={{ position: "absolute", left: panel.left, top: panel.top, width: panelW, padding: 20 * s, borderRadius: 26 * s }}>
        <div style={{ fontSize: 30 * s, fontWeight: 700, padding: `${4 * s}px ${4 * s}px ${14 * s}px` }}>Çəkilər</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 * s }}>
          {PROFILES.map((pr) => {
            const on = pr.id === "balanced" ? 1 - sw : pr.id === "family" ? sw : 0;
            return (
              <div
                key={pr.id}
                style={{
                  height: 72 * s,
                  borderRadius: 16 * s,
                  display: "flex",
                  alignItems: "center",
                  paddingLeft: 20 * s,
                  fontSize: 24 * s,
                  fontWeight: 600,
                  border: `${2 * s}px solid ${on > 0.5 ? DARK["c-accent"] : DARK["c-border"]}`,
                  background: `rgba(18, 50, 31, ${on})`,
                  color: on > 0.5 ? DARK["c-accent-soft-fg"] : DARK["c-fg"],
                }}
              >
                {pr.label}
              </div>
            );
          })}
        </div>
        <div style={{ marginTop: 22 * s, display: "flex", flexDirection: "column", gap: 18 * s, padding: `0 ${6 * s}px ${8 * s}px` }}>
          {COMP_KEYS.map((key, i) => {
            const d = rise(f, fps, at(0.38) + i * 2);
            const v = META.weights.balanced[key] + (META.weights.family[key] - META.weights.balanced[key]) * d;
            const col = DARK[`c-comp-${key}`];
            return (
              <div key={key}>
                <div style={{ display: "flex", alignItems: "center", fontFamily: FONT, fontSize: 23 * s }}>
                  <span style={{ width: 14 * s, height: 14 * s, borderRadius: 4 * s, background: col, marginRight: 12 * s }} />
                  <span style={{ flex: 1 }}>{LABELS[key]}</span>
                  <span style={{ fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>{Math.round(v)}%</span>
                </div>
                <div style={{ position: "relative", marginTop: 10 * s, height: 8 * s, borderRadius: 4 * s, background: DARK["c-surface-3"] }}>
                  <div style={{ width: `${(v / 50) * 100}%`, height: "100%", borderRadius: 4 * s, background: col }} />
                  <div
                    style={{
                      position: "absolute",
                      left: `calc(${(v / 50) * 100}% - ${11 * s}px)`,
                      top: -7 * s,
                      width: 22 * s,
                      height: 22 * s,
                      borderRadius: "50%",
                      background: "#ffffff",
                      boxShadow: "0 2px 6px rgba(0,0,0,0.4)",
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </Surface>
      <div
        style={{
          position: "absolute",
          left: cx - 60 * s * ripple,
          top: cy - 60 * s * ripple,
          width: 120 * s * ripple,
          height: 120 * s * ripple,
          borderRadius: "50%",
          border: `${2 * s}px solid ${DARK["c-accent"]}`,
          opacity: ripple > 0 && ripple < 1 ? 1 - ripple : 0,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: cx - 16 * s,
          top: cy - 16 * s,
          width: 32 * s,
          height: 32 * s,
          borderRadius: "50%",
          background: "rgba(255,255,255,0.92)",
          border: `${3 * s}px solid rgba(11,16,23,0.6)`,
          transform: `scale(${press})`,
          opacity: p(0.08, 0.16) * (1 - p(0.7, 0.8)),
          boxShadow: "0 4px 14px rgba(0,0,0,0.45)",
        }}
      />
      <Attribution text={TEXT.attribution} style={isV ? { left: 40, top: map.top + map.h - 40 } : { left: 40, bottom: 28 }} />
    </SceneFade>
  );
}

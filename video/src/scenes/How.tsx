import { DARK, TEXT } from "../config";
import { HexMap, fitView, lerpView } from "../components/HexMap";
import { ScoreCard } from "../components/ScoreCard";
import { Attribution, BrowserFrame, PhoneFrame } from "../components/ui";
import { FOCUS_INDEX, META } from "../lib/data";
import { rise } from "../lib/theme";
import { Headline, SceneFade, type SceneProps, useScene } from "./common";
import { FINAL_COLORS, mapBox } from "./Opening";

export function How({ dur }: SceneProps) {
  const { f, W, H, fps, isV, at, p } = useScene(dur);
  const box = mapBox(W, H, isV);
  const full = fitView(box.w, box.h, isV ? 0.96 : 0.9);
  const k = isV ? 0.42 : 0.36;
  const [fx, fy] = META.focus;
  const target = isV
    ? { cx: fx, cy: fy + (box.h / 2 - H * 0.2 + box.top) / k, k }
    : { cx: fx + (W / 2 - W * 0.3) / k, cy: fy, k };
  const z = p(0.17, 0.46);
  const view = lerpView(full, target, z);
  const searchIn = rise(f, fps, 0);
  const searchOut = p(0.15, 0.21);
  const mapShow = 0.35 + 0.65 * p(0.14, 0.22);
  const hl = p(0.38, 0.46);
  const card = rise(f, fps, at(0.4));
  const marker = rise(f, fps, at(0.43), { damping: 12, mass: 0.5, stiffness: 180 });
  const head = p(0.42, 0.52);
  const [px, py] = META.card.point;
  const mx = box.w / 2 + (px - view.cx) * view.k;
  const my = box.top + box.h / 2 + (py - view.cy) * view.k;
  return (
    <SceneFade dur={dur} fadeIn={false}>
      <div style={{ position: "absolute", left: 0, top: box.top, width: box.w, height: box.h, opacity: mapShow }}>
        <HexMap
          width={box.w}
          height={box.h}
          view={view}
          fill={(i) => FINAL_COLORS[i]}
          opacity={(i) => (i === FOCUS_INDEX ? 0.95 : 0.95 - 0.25 * hl)}
          stroke={DARK["c-bg"]}
          strokeOpacity={0.5 * z}
          highlight={{ index: FOCUS_INDEX, color: "#ffffff", halo: DARK["c-bg"], progress: hl }}
        />
      </div>
      <div
        style={{
          position: "absolute",
          left: mx - 18,
          top: my - 18,
          width: 36,
          height: 36,
          borderRadius: "50%",
          background: DARK["c-marker"],
          border: `6px solid ${DARK["c-bg"]}`,
          transform: `scale(${marker})`,
          boxShadow: "0 4px 14px rgba(0,0,0,0.5)",
        }}
      />
      <Headline
        size={isV ? 64 : 60}
        style={{
          position: "absolute",
          left: isV ? 70 : 110,
          top: isV ? 110 : 100,
          opacity: head,
          transform: `translateY(${(1 - head) * 16}px)`,
          textShadow: "0 2px 24px rgba(11,16,23,0.8)",
        }}
      >
        {TEXT.howTitle}
      </Headline>
      <div
        style={{
          position: "absolute",
          ...(isV ? { left: 0, bottom: 0 } : { right: 110, top: (H - 960) / 2 }),
          opacity: Math.min(1, card * 1.3),
          transform: isV ? `translateY(${(1 - card) * 300}px)` : `translateX(${(1 - card) * 120}px)`,
        }}
      >
        <ScoreCard data={META.card} f={f} at={at} width={isV ? W : 720} sheet={isV} />
      </div>
      {searchOut < 1 && (
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            opacity: Math.min(searchIn, 1 - searchOut),
            transform: `scale(${0.96 + 0.04 * searchIn + 0.03 * searchOut})`,
          }}
        >
          {isV ? <PhoneFrame src="ui/mobile-search.jpg" width={640} /> : <BrowserFrame src="ui/desktop-search.jpg" width={1500} />}
        </div>
      )}
      <Attribution text={TEXT.attribution} style={isV ? { right: 40, top: 40, opacity: z } : { left: 40, bottom: 28, opacity: z }} />
    </SceneFade>
  );
}

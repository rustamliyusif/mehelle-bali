import { memo } from "react";
import { BOUNDARY_PATHS, HEX_BBOX, HEX_PATHS } from "../lib/data";

export type View = { cx: number; cy: number; k: number };

export function fitView(w: number, h: number, pad = 0.92): View {
  const [x0, y0, x1, y1] = HEX_BBOX;
  const k = Math.min((w * pad) / (x1 - x0), (h * pad) / (y1 - y0));
  return { cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, k };
}

export function lerpView(a: View, b: View, t: number): View {
  const k = Math.exp(Math.log(a.k) + (Math.log(b.k) - Math.log(a.k)) * t);
  const den = 1 / a.k - 1 / b.k;
  const u = Math.abs(den) < 1e-12 ? t : Math.min(1, Math.max(0, (1 / a.k - 1 / k) / den));
  return { cx: a.cx + (b.cx - a.cx) * u, cy: a.cy + (b.cy - a.cy) * u, k };
}

type Props = {
  width: number;
  height: number;
  view: View;
  fill: (i: number) => string;
  opacity?: (i: number) => number;
  stroke?: string;
  strokeOpacity?: number;
  boundary?: { progress: number; color: string; opacity?: number };
  highlight?: { index: number; color: string; halo: string; progress: number };
};

const Hexes = memo(function Hexes({ fill, opacity, stroke, strokeOpacity }: Pick<Props, "fill" | "opacity" | "stroke" | "strokeOpacity">) {
  return (
    <g stroke={stroke ?? "none"} strokeOpacity={strokeOpacity ?? 0} strokeWidth={1} vectorEffect="non-scaling-stroke">
      {HEX_PATHS.map((d, i) => {
        const o = opacity ? opacity(i) : 1;
        if (o <= 0.001) return null;
        return <path key={i} d={d} fill={fill(i)} fillOpacity={o} vectorEffect="non-scaling-stroke" />;
      })}
    </g>
  );
});

export function HexMap({ width, height, view, fill, opacity, stroke, strokeOpacity, boundary, highlight }: Props) {
  const t = `translate(${width / 2} ${height / 2}) scale(${view.k}) translate(${-view.cx} ${-view.cy})`;
  return (
    <svg width={width} height={height} style={{ position: "absolute", inset: 0, overflow: "hidden" }}>
      <g transform={t}>
        {boundary && boundary.progress > 0 && (
          <g fill="none" stroke={boundary.color} strokeOpacity={boundary.opacity ?? 1} strokeLinejoin="round" strokeLinecap="round">
            {BOUNDARY_PATHS.map((b, i) => (
              <path
                key={i}
                d={b.d}
                strokeWidth={1.6 / view.k}
                strokeDasharray={`${b.length} ${b.length}`}
                strokeDashoffset={b.length * (1 - boundary.progress)}
              />
            ))}
          </g>
        )}
        <Hexes fill={fill} opacity={opacity} stroke={stroke} strokeOpacity={strokeOpacity} />
        {highlight && highlight.progress > 0 && (
          <g opacity={highlight.progress} fill="none" strokeLinejoin="round">
            <path d={HEX_PATHS[highlight.index]} stroke={highlight.halo} strokeWidth={9 / view.k} />
            <path d={HEX_PATHS[highlight.index]} stroke={highlight.color} strokeWidth={4 / view.k} />
          </g>
        )}
      </g>
    </svg>
  );
}

import { COMPONENT_KEYS, COMPONENT_LABELS, type ComponentKey } from "@/lib/weights";

export interface RadarSeries {
  name: string;
  tone: string;
  values: Partial<Record<ComponentKey, number | null>>;
}

const SIZE = 300;
const R = 90;
const PAD = 44;
const C = SIZE / 2;

function pt(i: number, v: number): [number, number] {
  const a = (Math.PI * 2 * i) / COMPONENT_KEYS.length - Math.PI / 2;
  return [C + Math.cos(a) * R * (v / 100), C + Math.sin(a) * R * (v / 100)];
}

export default function Radar({ series }: { series: RadarSeries[] }) {
  const label = series
    .map((s) => `${s.name}: ${COMPONENT_KEYS.map((k) => `${COMPONENT_LABELS[k]} ${s.values[k] == null ? "data yoxdur" : Math.round(s.values[k]!)}`).join(", ")}`)
    .join(". ");
  return (
    <figure className="flex flex-col items-center" data-testid="radar">
      <svg viewBox={`${-PAD} 0 ${SIZE + PAD * 2} ${SIZE}`} className="h-auto w-full max-w-72" role="img" aria-label={`Radar diaqram. ${label}`}>
        {[25, 50, 75, 100].map((v) => (
          <polygon
            key={v}
            points={COMPONENT_KEYS.map((_, i) => pt(i, v).join(",")).join(" ")}
            fill="none"
            stroke="var(--c-border)"
            strokeWidth={v === 100 ? 1.5 : 1}
          />
        ))}
        {COMPONENT_KEYS.map((k, i) => {
          const [x, y] = pt(i, 100);
          const [lx, ly] = pt(i, 122);
          const anchor = Math.abs(lx - C) < 4 ? "middle" : lx > C ? "start" : "end";
          return (
            <g key={k}>
              <line x1={C} y1={C} x2={x} y2={y} stroke="var(--c-border)" />
              <text x={lx} y={ly} textAnchor={anchor} dominantBaseline="middle" fontSize="11" fill="var(--c-fg-muted)">
                {COMPONENT_LABELS[k]}
              </text>
            </g>
          );
        })}
        {series.map((s) => (
          <polygon
            key={s.name}
            points={COMPONENT_KEYS.map((k, i) => pt(i, s.values[k] ?? 0).join(",")).join(" ")}
            fill={`var(--c-${s.tone})`}
            fillOpacity={0.12}
            stroke={`var(--c-${s.tone})`}
            strokeWidth={2}
            strokeLinejoin="round"
          />
        ))}
        {series.map((s) =>
          COMPONENT_KEYS.map((k, i) => {
            const v = s.values[k];
            if (v == null) return null;
            const [x, y] = pt(i, v);
            return <circle key={`${s.name}-${k}`} cx={x} cy={y} r={3} fill={`var(--c-${s.tone})`} />;
          }),
        )}
      </svg>
      <figcaption className="mt-1 flex flex-wrap justify-center gap-3 text-xs text-fg-muted">
        {series.map((s) => (
          <span key={s.name} className="flex items-center gap-1">
            <span className="inline-block h-2 w-4 rounded-full" style={{ background: `var(--c-${s.tone})` }} aria-hidden="true" />
            {s.name}
          </span>
        ))}
      </figcaption>
    </figure>
  );
}

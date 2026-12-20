import { scoreColor } from "@/lib/colors";
import { round } from "@/lib/format";

export default function Gauge({ score, size = 96, stroke = 10 }: { score?: number | null; size?: number; stroke?: number }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const v = score === null || score === undefined || !Number.isFinite(score) ? 0 : Math.max(0, Math.min(100, score));
  const color = scoreColor(score);
  return (
    <div
      className="relative shrink-0"
      style={{ width: size, height: size }}
      role="img"
      aria-label={score === null || score === undefined ? "Bal yoxdur" : `Məhəllə Balı ${round(score)} / 100`}
      data-testid="final-score-gauge"
    >
      <svg viewBox={`0 0 ${size} ${size}`} width={size} height={size} className="-rotate-90" aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="var(--c-surface-3)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - v / 100)}
          className="gauge-arc"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center" aria-hidden="true">
        <span className="tnum text-3xl leading-none font-bold text-fg" data-testid="final-score">
          {round(score)}
        </span>
        <span className="tnum mt-1 text-2xs text-fg-subtle">/ 100</span>
      </div>
    </div>
  );
}

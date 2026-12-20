"use client";

import { formulaText, useConfig } from "@/lib/config";
import { COMPONENT_KEYS, COMPONENT_LABELS, isDefault, weightsSum, type ComponentKey, type Weights } from "@/lib/weights";

export default function WeightPanel({
  weights,
  onChange,
  onReset,
}: {
  weights: Weights;
  onChange: (k: ComponentKey, v: number) => void;
  onReset: () => void;
}) {
  const cfg = useConfig();
  const sum = weightsSum(weights);
  return (
    <div className="space-y-3" data-testid="weights">
      <div className="flex items-center justify-between pr-8">
        <h3 className="text-sm font-semibold text-fg">Çəkilər</h3>
        <button
          type="button"
          onClick={onReset}
          disabled={isDefault(weights, cfg.weights.default)}
          className="rounded-lg border border-border-strong px-3 py-1 text-xs font-medium text-fg hover:bg-surface-2 disabled:opacity-40"
        >
          Default-a qaytar
        </button>
      </div>
      {COMPONENT_KEYS.map((k) => {
        const share = sum > 0 ? Math.round((weights[k] / sum) * 100) : 0;
        return (
          <label key={k} className="block">
            <div className="flex justify-between text-xs text-fg-muted">
              <span>{COMPONENT_LABELS[k]}</span>
              <span className="tnum">
                {weights[k]} <span className="text-fg-subtle">({share}%)</span>
              </span>
            </div>
            <input
              type="range"
              min={cfg.weights.min}
              max={cfg.weights.max}
              step={1}
              value={weights[k]}
              onChange={(e) => onChange(k, Number(e.target.value))}
              aria-label={`${COMPONENT_LABELS[k]} çəkisi`}
              data-testid={`slider-${k}`}
              className="w-full accent-accent"
            />
          </label>
        );
      })}
      {sum === 0 ? (
        <p className="text-xs font-medium text-cmp-b">Ən azı bir komponentin çəkisi {cfg.weights.min}-dan böyük olmalıdır.</p>
      ) : (
        <p className="text-xs text-fg-muted" data-testid="formula-text">
          Çəkilər nisbidir: {formulaText(cfg)}. Link çəkiləri saxlayır.
        </p>
      )}
    </div>
  );
}

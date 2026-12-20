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
        <h3 className="text-sm font-semibold text-gray-900">Çəkilər</h3>
        <button
          type="button"
          onClick={onReset}
          disabled={isDefault(weights, cfg.weights.default)}
          className="rounded-lg border border-gray-300 px-2.5 py-1 text-xs font-medium text-gray-800 hover:bg-gray-50 disabled:opacity-40"
        >
          Default-a qaytar
        </button>
      </div>
      {COMPONENT_KEYS.map((k) => {
        const share = sum > 0 ? Math.round((weights[k] / sum) * 100) : 0;
        return (
          <label key={k} className="block">
            <div className="flex justify-between text-xs text-gray-700">
              <span>{COMPONENT_LABELS[k]}</span>
              <span className="tabular-nums">
                {weights[k]} <span className="text-gray-500">({share}%)</span>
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
              className="w-full accent-gray-900"
            />
          </label>
        );
      })}
      {sum === 0 ? (
        <p className="text-xs font-medium text-orange-700">Ən azı bir komponentin çəkisi {cfg.weights.min}-dan böyük olmalıdır.</p>
      ) : (
        <p className="text-xs text-gray-600" data-testid="formula-text">
          Çəkilər nisbidir: {formulaText(cfg)}. Link çəkiləri saxlayır.
        </p>
      )}
    </div>
  );
}

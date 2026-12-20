"use client";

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
  const sum = weightsSum(weights);
  return (
    <div className="space-y-3" data-testid="weights">
      <div className="flex items-center justify-between pr-8">
        <h3 className="text-sm font-semibold text-gray-900">Çəkilər</h3>
        <button
          type="button"
          onClick={onReset}
          disabled={isDefault(weights)}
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
              min={0}
              max={100}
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
        <p className="text-xs font-medium text-orange-700">Ən azı bir komponentin çəkisi 0-dan böyük olmalıdır.</p>
      ) : (
        <p className="text-xs text-gray-600">Çəkilər nisbidir: bal çəkili ortalama (80%) və ən zəif iki komponentin ortalamasından (20%) hesablanır. Link çəkiləri saxlayır.</p>
      )}
    </div>
  );
}

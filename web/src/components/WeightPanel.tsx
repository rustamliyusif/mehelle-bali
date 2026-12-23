"use client";

import { useEffect, useRef } from "react";
import { formulaText, useConfig } from "@/lib/config";
import { COMPONENT_KEYS, COMPONENT_LABELS, weightsSum, type ComponentKey, type Weights } from "@/lib/weights";

const ANIM_MS = 400;

function sameWeights(a: Weights, b: Weights) {
  return COMPONENT_KEYS.every((k) => Math.round(a[k]) === Math.round(b[k]));
}

export default function WeightPanel({
  weights,
  onChange,
  onSet,
}: {
  weights: Weights;
  onChange: (k: ComponentKey, v: number) => void;
  onSet: (w: Weights) => void;
}) {
  const cfg = useConfig();
  const sum = weightsSum(weights);
  const raf = useRef<number | null>(null);
  const active = cfg.profiles.find((p) => sameWeights(p.weights, weights));

  useEffect(() => () => {
    if (raf.current) cancelAnimationFrame(raf.current);
  }, []);

  const applyProfile = (target: Weights) => {
    if (raf.current) cancelAnimationFrame(raf.current);
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      onSet({ ...target });
      return;
    }
    const from = { ...weights };
    let t0: number | null = null;
    const step = (t: number) => {
      if (t0 === null) t0 = t;
      const x = Math.min(1, (t - t0) / ANIM_MS);
      const e = 1 - (1 - x) ** 3;
      const next = { ...from };
      for (const k of COMPONENT_KEYS) next[k] = Math.round(from[k] + (target[k] - from[k]) * e);
      onSet(next);
      if (x < 1) raf.current = requestAnimationFrame(step);
      else raf.current = null;
    };
    raf.current = requestAnimationFrame(step);
  };

  return (
    <div className="space-y-4" data-testid="weights">
      <h2 className="pr-14 text-base font-semibold md:pr-10 text-fg">Çəkilər</h2>

      <div role="radiogroup" aria-label="Hazır profillər" className="grid grid-cols-2 gap-2" data-testid="profiles">
        {cfg.profiles.map((p) => {
          const on = active?.id === p.id;
          return (
            <button
              key={p.id}
              type="button"
              role="radio"
              aria-checked={on}
              onClick={() => applyProfile(p.weights)}
              className={`flex min-h-11 flex-col items-start rounded-lg border px-3 py-2 text-left ${
                on ? "border-accent bg-accent-soft text-accent-soft-fg" : "border-border bg-surface text-fg hover:bg-surface-2"
              }`}
              data-testid={`profile-${p.id}`}
              title={p.description}
            >
              <span className="text-sm font-semibold">{p.label}</span>
              <span className={`text-2xs ${on ? "text-accent-soft-fg" : "text-fg-muted"}`}>{p.description}</span>
            </button>
          );
        })}
      </div>
      {!active && (
        <p className="text-xs text-fg-muted" data-testid="profile-custom">
          Fərdi çəkilər
        </p>
      )}

      <div>
        <div className="mb-1 flex items-baseline justify-between text-xs">
          <span className="font-medium text-fg">Yekun balda pay</span>
          <span className="tnum font-semibold text-fg" data-testid="weights-total">
            Cəmi {sum > 0 ? "100%" : "0%"}
          </span>
        </div>
        <div className="flex h-3 w-full overflow-hidden rounded-full bg-surface-3" role="img" aria-label={COMPONENT_KEYS.map((k) => `${COMPONENT_LABELS[k]} ${sum > 0 ? Math.round((weights[k] / sum) * 100) : 0}%`).join(", ")} data-testid="share-bar">
          {sum > 0 &&
            COMPONENT_KEYS.map((k) => (
              <div
                key={k}
                className="share-seg h-full"
                style={{ width: `${(weights[k] / sum) * 100}%`, background: `var(--c-comp-${k})` }}
              />
            ))}
        </div>
      </div>

      <div className="space-y-3">
        {COMPONENT_KEYS.map((k) => {
          const share = sum > 0 ? Math.round((weights[k] / sum) * 100) : 0;
          const id = `w-${k}`;
          return (
            <div key={k}>
              <div className="flex items-center justify-between text-sm text-fg">
                <label htmlFor={id} className="flex items-center gap-2">
                  <span className="inline-block h-3 w-3 rounded-xs" style={{ background: `var(--c-comp-${k})` }} aria-hidden="true" />
                  {COMPONENT_LABELS[k]}
                </label>
                <span className="tnum text-xs text-fg-muted">
                  <span className="font-semibold text-fg">{share}%</span> · {weights[k]}
                </span>
              </div>
              <input
                id={id}
                type="range"
                min={cfg.weights.min}
                max={cfg.weights.max}
                step={1}
                value={weights[k]}
                onChange={(e) => {
                  if (raf.current) cancelAnimationFrame(raf.current);
                  onChange(k, Number(e.target.value));
                }}
                aria-valuetext={`${weights[k]}, payı ${share}%`}
                data-testid={`slider-${k}`}
                className="range w-full"
              />
            </div>
          );
        })}
      </div>

      {sum === 0 ? (
        <p className="text-xs font-medium text-danger" role="alert">
          Ən azı bir komponentin çəkisi {cfg.weights.min}-dan böyük olmalıdır.
        </p>
      ) : (
        <p className="text-xs text-fg-muted" data-testid="formula-text">
          Çəkilər nisbidir: {formulaText(cfg)}. Dəyişiklik xəritədə dərhal görünür, link çəkiləri saxlayır.
        </p>
      )}
      <button
        type="button"
        onClick={() => applyProfile(cfg.weights.default)}
        disabled={sameWeights(weights, cfg.weights.default)}
        className="btn btn-secondary btn-sm"
        data-testid="weights-reset"
      >
        Default-a qaytar
      </button>
    </div>
  );
}

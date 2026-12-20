"use client";

import type { ScoreResponse } from "@/lib/api";
import { scoreColor, textOn } from "@/lib/colors";
import { formatDate, groupExplanations, locationTitle, RELIABILITY_AZ, round } from "@/lib/format";
import { COMPONENT_LABELS } from "@/lib/weights";
import { pct, useConfig } from "@/lib/config";

export function ScoreBadge({ score, size = "lg" }: { score?: number | null; size?: "lg" | "md" }) {
  const cls = size === "lg" ? "h-20 w-20 text-4xl" : "h-12 w-12 text-xl";
  return (
    <div
      className={`flex shrink-0 items-center justify-center rounded-2xl font-bold tabular-nums ${cls}`}
      style={{ background: scoreColor(score), color: textOn(score) }}
      data-testid="final-score"
    >
      {round(score)}
    </div>
  );
}

export function ComponentBar({ score, available }: { score?: number | null; available: boolean }) {
  if (!available || score === null || score === undefined) {
    return (
      <div className="flex h-2.5 w-full items-center rounded-full bg-[repeating-linear-gradient(45deg,#e5e7eb_0_4px,#f9fafb_4px_8px)]" />
    );
  }
  return (
    <div className="h-2.5 w-full overflow-hidden rounded-full bg-gray-200">
      <div className="h-full rounded-full" style={{ width: `${Math.max(2, score)}%`, background: scoreColor(score) }} />
    </div>
  );
}

export function EstimateBadge({ data }: { data: ScoreResponse }) {
  if (!data.is_estimate) return null;
  return (
    <span
      className="inline-flex items-center rounded-full border border-amber-500 bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-800"
      title="Bu ərazidə OSM-də bina və obyekt azdır, bal təxminidir"
    >
      təxmini
    </span>
  );
}

export function WeakestLine({ data }: { data: ScoreResponse }) {
  const cfg = useConfig();
  if (data.weakest_penalty === undefined || data.weakest_penalty === null || data.weakest_penalty <= 0) return null;
  const names = (data.weakest_components ?? []).map((k) => COMPONENT_LABELS[k] ?? k);
  return (
    <p
      className="flex items-baseline justify-between gap-2 rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-800"
      data-testid="weakest-penalty"
      title={`Çəkili ortalama ${data.weighted_mean?.toFixed(1)}; yekun bal = ${pct(1 - cfg.weakest.share)} çəkili ortalama + ${pct(cfg.weakest.share)} ən zəif ${cfg.weakest.n} komponentin ortalaması`}
    >
      <span>
        Zəif komponentlərə görə
        {names.length > 0 && <span className="text-xs text-gray-600"> ({names.join(", ")})</span>}
      </span>
      <span className="font-semibold tabular-nums">−{data.weakest_penalty.toFixed(1).replace(".", ",")} bal</span>
    </p>
  );
}

export function SourceFooter({ data }: { data: ScoreResponse }) {
  return (
    <div className="border-t border-gray-200 pt-3 text-[11px] leading-snug text-gray-600">
      <div>
        <span className="font-semibold text-gray-700">Mənbə:</span> {data.sources ?? "—"}
      </div>
      <div className="mt-1">
        <span className="font-semibold text-gray-700">Hesablanıb:</span> {formatDate(data.computed_at)}
        {data.h3_id && <span className="ml-2 font-mono text-gray-500">H3 {data.h3_id}</span>}
      </div>
    </div>
  );
}

export function NoScore({ data }: { data: ScoreResponse }) {
  return (
    <div className="rounded-xl bg-gray-50 p-4 text-sm text-gray-700">
      {data.message ?? "Bu nöqtə üçün bal yoxdur"}
    </div>
  );
}

export default function ScoreCard({ data, loading }: { data: ScoreResponse | null; loading: boolean }) {
  if (!data) {
    return <div className="p-4 text-sm text-gray-600">{loading ? "Yüklənir…" : "Xəritədə bir nöqtə seçin"}</div>;
  }
  const groups = groupExplanations(data.explanations);
  return (
    <div className={`space-y-4 ${loading ? "opacity-60" : ""}`} data-testid="score-card">
      <div className="flex items-start gap-4">
        <ScoreBadge score={data.final_score} />
        <div className="min-w-0 flex-1">
          <div className="text-xs font-medium tracking-wide text-gray-500 uppercase">Məhəllə Balı</div>
          <h2 className="truncate text-lg font-semibold text-gray-900">{locationTitle(data)}</h2>
          <div className="truncate text-sm text-gray-600">
            {[!data.raion && data.place && data.place !== locationTitle(data) ? `${data.place} yaxınlığı` : null, data.region]
              .filter(Boolean)
              .join(" · ")}
          </div>
          {data.is_residential && (
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <EstimateBadge data={data} />
              {data.reliability && (
                <span className="text-xs text-gray-600">Etibarlılıq: {RELIABILITY_AZ[data.reliability]}</span>
              )}
            </div>
          )}
        </div>
      </div>

      {!data.is_residential || !data.components ? (
        <NoScore data={data} />
      ) : (
        <ul className="space-y-3">
          {data.components.map((c) => (
            <li
              key={c.key}
              data-testid={`comp-${c.key}`}
              data-zero-weight={data.weights?.[c.key] === 0 ? "1" : undefined}
              className={data.weights?.[c.key] === 0 ? "opacity-40" : undefined}
              title={data.weights?.[c.key] === 0 ? "Bu komponentin çəkisi 0-dır, yekun bala təsir etmir" : undefined}
            >
              <div className="mb-1 flex items-baseline justify-between gap-2">
                <span className="text-sm font-medium text-gray-900">{COMPONENT_LABELS[c.key] ?? c.label}</span>
                <span className="text-sm tabular-nums text-gray-900">
                  {c.available ? (
                    <>
                      <span className="font-semibold">{round(c.score)}</span>
                      <span className="ml-1 text-xs text-gray-500">· çəki {Math.round(c.weight_pct)}%</span>
                    </>
                  ) : (
                    <span className="rounded bg-gray-100 px-1.5 py-0.5 text-xs font-medium text-gray-600">data yoxdur</span>
                  )}
                </span>
              </div>
              <ComponentBar score={c.score} available={c.available} />
              {groups[c.key] && <p className="mt-1 text-xs text-gray-600">{groups[c.key]!.join(" · ")}</p>}
            </li>
          ))}
        </ul>
      )}
      {data.is_residential && <WeakestLine data={data} />}
      {data.missing_components && data.missing_components.length > 0 && (
        <p className="text-xs text-gray-600">
          Data olmayan komponentlərin çəkisi qalanlara mütənasib paylanıb: {data.missing_components.join(", ")}.
        </p>
      )}
      <SourceFooter data={data} />
    </div>
  );
}

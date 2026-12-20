"use client";

import type { ScoreResponse } from "@/lib/api";
import { scoreColor, textOn } from "@/lib/colors";
import { formatDate, groupExplanations, locationTitle, RELIABILITY_AZ, round } from "@/lib/format";
import { COMPONENT_LABELS } from "@/lib/weights";
import { pct, useConfig } from "@/lib/config";
import StateMessage, { networkMessage } from "./StateMessage";
import { ScoreCardSkeleton } from "./Skeleton";

export function ScoreBadge({ score, size = "lg" }: { score?: number | null; size?: "lg" | "md" }) {
  const cls = size === "lg" ? "h-20 w-20 text-4xl" : "h-12 w-12 text-xl";
  return (
    <div
      className={`flex shrink-0 items-center justify-center rounded-2xl font-bold tnum ${cls}`}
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
      <div className="flex h-2 w-full items-center rounded-full pattern-na" />
    );
  }
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-surface-3">
      <div className="h-full rounded-full" style={{ width: `${Math.max(2, score)}%`, background: scoreColor(score) }} />
    </div>
  );
}

export function EstimateBadge({ data }: { data: ScoreResponse }) {
  if (!data.is_estimate) return null;
  return (
    <span
      className="inline-flex items-center rounded-full border border-warning-border bg-warning-soft px-2 py-1 text-xs font-semibold text-warning"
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
      className="flex items-baseline justify-between gap-2 rounded-lg bg-surface-2 px-3 py-2 text-sm text-fg"
      data-testid="weakest-penalty"
      title={`Çəkili ortalama ${data.weighted_mean?.toFixed(1)}; yekun bal = ${pct(1 - cfg.weakest.share)} çəkili ortalama + ${pct(cfg.weakest.share)} ən zəif ${cfg.weakest.n} komponentin ortalaması`}
    >
      <span>
        Zəif komponentlərə görə
        {names.length > 0 && <span className="text-xs text-fg-muted"> ({names.join(", ")})</span>}
      </span>
      <span className="font-semibold tnum">−{data.weakest_penalty.toFixed(1).replace(".", ",")} bal</span>
    </p>
  );
}

export function SourceFooter({ data }: { data: ScoreResponse }) {
  return (
    <div className="border-t border-border pt-3 text-2xs text-fg-muted">
      <div>
        <span className="font-semibold text-fg-muted">Mənbə:</span> {data.sources ?? "—"}
      </div>
      <div className="mt-1">
        <span className="font-semibold text-fg-muted">Hesablanıb:</span> {formatDate(data.computed_at)}
        {data.h3_id && <span className="ml-2 font-mono text-fg-subtle">H3 {data.h3_id}</span>}
      </div>
    </div>
  );
}

export function NoScore({ data }: { data: ScoreResponse }) {
  if (!data.in_coverage) {
    return (
      <StateMessage
        kind="outside"
        title="Bu nöqtə əhatə xaricindədir"
        body="Məhəllə Balı hazırda yalnız Bakı və Abşeron üçün hesablanır. Xəritədə rənglənmiş əraziyə klikləyin və ya ünvan axtarın."
      />
    );
  }
  return (
    <StateMessage
      kind="nonresidential"
      title="Burada yaşayış ərazisi yoxdur"
      body="Bu hexagonda yaşayış binası qeydə alınmayıb (sənaye, park, su və ya boş ərazi), ona görə bal verilmir. Yaxınlıqdakı rəngli hexagonu seçin."
    />
  );
}

export default function ScoreCard({
  data,
  loading,
  error,
  onRetry,
}: {
  data: ScoreResponse | null;
  loading: boolean;
  error?: unknown;
  onRetry?: () => void;
}) {
  if (error) {
    const m = networkMessage(error);
    return <StateMessage kind={m.kind} title={m.title} body={m.body} onRetry={onRetry} />;
  }
  if (!data) {
    return loading ? <ScoreCardSkeleton /> : <div className="p-4 text-sm text-fg-muted">Xəritədə bir nöqtə seçin</div>;
  }
  const groups = groupExplanations(data.explanations);
  return (
    <div className={`space-y-4 transition-opacity duration-(--dur-base) ${loading ? "opacity-60" : ""}`} data-testid="score-card" aria-busy={loading}>
      <div className="flex items-start gap-4">
        <ScoreBadge score={data.final_score} />
        <div className="min-w-0 flex-1">
          <div className="text-xs font-medium tracking-wide text-fg-subtle uppercase">Məhəllə Balı</div>
          <h2 className="truncate text-lg font-semibold text-fg">{locationTitle(data)}</h2>
          <div className="truncate text-sm text-fg-muted">
            {[!data.raion && data.place && data.place !== locationTitle(data) ? `${data.place} yaxınlığı` : null, data.region]
              .filter(Boolean)
              .join(" · ")}
          </div>
          {data.is_residential && (
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <EstimateBadge data={data} />
              {data.reliability && (
                <span className="text-xs text-fg-muted">Etibarlılıq: {RELIABILITY_AZ[data.reliability]}</span>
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
                <span className="text-sm font-medium text-fg">{COMPONENT_LABELS[c.key] ?? c.label}</span>
                <span className="text-sm tnum text-fg">
                  {c.available ? (
                    <>
                      <span className="font-semibold">{round(c.score)}</span>
                      <span className="ml-1 text-xs text-fg-subtle">· çəki {Math.round(c.weight_pct)}%</span>
                    </>
                  ) : (
                    <span className="rounded bg-surface-2 px-2 py-1 text-xs font-medium text-fg-muted">data yoxdur</span>
                  )}
                </span>
              </div>
              <ComponentBar score={c.score} available={c.available} />
              {groups[c.key] && <p className="mt-1 text-xs text-fg-muted">{groups[c.key]!.join(" · ")}</p>}
            </li>
          ))}
        </ul>
      )}
      {data.is_residential && <WeakestLine data={data} />}
      {data.missing_components && data.missing_components.length > 0 && (
        <p className="text-xs text-fg-muted">
          Data olmayan komponentlərin çəkisi qalanlara mütənasib paylanıb: {data.missing_components.join(", ")}.
        </p>
      )}
      <SourceFooter data={data} />
    </div>
  );
}

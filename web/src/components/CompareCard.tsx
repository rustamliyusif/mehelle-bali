"use client";

import type { LatLon, ScoreResponse } from "@/lib/api";
import { scoreColor } from "@/lib/colors";
import { locationSubtitle, locationTitle, round } from "@/lib/format";
import { COMPONENT_KEYS, COMPONENT_LABELS, type ComponentKey } from "@/lib/weights";
import { EstimateBadge, NamePending, ScoreBadge, SourceFooter } from "./ScoreCard";
import StateMessage, { networkMessage } from "./StateMessage";
import Radar from "./Radar";
import { Skeleton } from "./Skeleton";

import { mixedSources, NO_METRO_TEXT } from "@/lib/region";
import { CMP_TAGS, CMP_TONES } from "@/lib/compare";

function compScore(d: ScoreResponse | null, k: ComponentKey | "final"): number | null {
  if (!d || !d.is_residential) return null;
  if (k === "final") return d.final_score ?? null;
  const c = d.components?.find((x) => x.key === k);
  return c && c.available ? (c.score ?? null) : null;
}

function winners(data: (ScoreResponse | null)[], k: ComponentKey | "final"): Set<number> {
  const vals = data.map((d) => compScore(d, k));
  const present = vals.filter((v): v is number => v !== null).map((v) => Math.round(v));
  if (present.length < 2) return new Set();
  const best = Math.max(...present);
  if (present.every((v) => v === best)) return new Set();
  return new Set(vals.flatMap((v, i) => (v !== null && Math.round(v) === best ? [i] : [])));
}

function Cell({ v, win, estimated }: { v: number | null; win: boolean; estimated: boolean }) {
  return (
    <td className={`px-2 py-2 ${win ? "bg-accent-soft font-bold text-accent-soft-fg" : "text-fg"}`} data-win={win ? "1" : undefined}>
      <span className="flex items-center gap-2">
        <span className="inline-block h-3 w-3 shrink-0 rounded-xs" style={{ background: scoreColor(v) }} aria-hidden="true" />
        <span className="tnum">{v === null ? "—" : round(v)}</span>
        {win && <span className="sr-only">(qalib)</span>}
        {win && (
          <svg viewBox="0 0 24 24" className="h-3 w-3" aria-hidden="true">
            <path d="M12 3l2.6 5.6 6.1.6-4.6 4.1 1.3 6-5.4-3.1-5.4 3.1 1.3-6L3.3 9.2l6.1-.6z" fill="currentColor" />
          </svg>
        )}
      </span>
      {estimated && <span className="block text-2xs font-normal">təxmini</span>}
    </td>
  );
}

export default function CompareCard({
  points,
  data,
  loading,
  error,
  onRetry,
  onRemove,
  onShare,
  names = [],
  max,
  hasMap = true,
}: {
  points: LatLon[];
  data: (ScoreResponse | null)[];
  loading: boolean;
  error?: unknown;
  onRetry?: () => void;
  onRemove: (i: number) => void;
  onShare: () => void;
  names?: (string | null)[];
  max: number;
  hasMap?: boolean;
}) {
  const header = (
    <div className="pr-14 md:pr-10">
      <h2 className="text-base font-semibold text-fg">Müqayisə</h2>
      <p className="text-sm text-fg-muted" data-testid="compare-hint">
        {points.length === 0
          ? `${hasMap ? "Xəritəyə klikləyin və ya axtarın" : "Yuxarıdakı axtarışdan yer seçin"}: ${max} yerə qədər əlavə edə bilərsiniz.`
          : points.length < max
            ? `Daha bir yer əlavə etmək üçün ${hasMap ? "xəritəyə klikləyin" : "axtarışdan yer seçin"} (${points.length}/${max}).`
            : `Maksimum ${max} yer. Yenisi üçün birini silin.`}
      </p>
    </div>
  );
  if (error) {
    const m = networkMessage(error);
    return (
      <div className="space-y-4">
        {header}
        <StateMessage kind={m.kind} title={m.title} body={m.body} onRetry={onRetry} />
      </div>
    );
  }
  const ready = data.length === points.length && points.length > 0;
  if (!ready) {
    return (
      <div className="space-y-4" data-testid={points.length ? "compare-loading" : undefined}>
        {header}
        {points.length > 0 && loading && (
          <div className="grid grid-cols-3 gap-3" role="status" aria-busy="true" aria-label="Müqayisə yüklənir">
            {points.map((_, i) => (
              <Skeleton key={i} className="h-24" />
            ))}
          </div>
        )}
      </div>
    );
  }
  const noHeat = data.flatMap((d, i) => (d?.components?.some((c) => c.key === "heat" && !c.available) ? [CMP_TAGS[i]] : []));
  const noMetro = data.flatMap((d, i) => (d?.explanations?.includes(NO_METRO_TEXT) ? [CMP_TAGS[i]] : []));
  const rows: (ComponentKey | "final")[] = ["final", ...COMPONENT_KEYS];
  const scored = data.map((d, i) => ({ d, i })).filter((x) => x.d && x.d.is_residential);
  return (
    <div className={`space-y-4 transition-opacity duration-(--dur-base) ${loading ? "opacity-60" : ""}`} data-testid="compare-card" aria-busy={loading}>
      {header}
      <div className={`grid gap-2 ${points.length === 1 ? "grid-cols-1" : points.length === 2 ? "grid-cols-2" : "grid-cols-3"}`}>
        {data.map((d, i) => (
          <div key={i} className="relative min-w-0 rounded-xl border-2 p-2" style={{ borderColor: `var(--c-${CMP_TONES[i]})` }} data-testid={`compare-col-${CMP_TAGS[i]}`}>
            <button
              type="button"
              onClick={() => onRemove(i)}
              className="hit-44 absolute top-1 right-1 flex h-9 w-9 items-center justify-center rounded-lg text-fg-subtle hover:bg-surface-2 hover:text-fg"
              aria-label={`${CMP_TAGS[i]} yerini müqayisədən sil`}
              data-testid={`compare-remove-${CMP_TAGS[i]}`}
            >
              ×
            </button>
            <div className="text-xs font-bold" style={{ color: `var(--c-${CMP_TONES[i]})` }}>
              {CMP_TAGS[i]}
            </div>
            <div className="flex flex-col items-center gap-1 pt-1 text-center">
              {d?.is_residential ? <ScoreBadge score={d.final_score} size="md" /> : <div className="flex h-14 items-center text-xs text-fg-muted">bal yoxdur</div>}
              <div className="line-clamp-2 w-full text-sm leading-tight font-semibold text-fg" title={d ? locationTitle(d, names[i]) : ""} data-testid={`compare-title-${CMP_TAGS[i]}`}>
                {d?.place_pending && !names[i] ? <NamePending className="mx-auto h-4 w-20" /> : d ? locationTitle(d, names[i]) : "—"}
              </div>
              {d && (
                <div className="line-clamp-2 w-full text-xs leading-tight text-fg-muted">{locationSubtitle(d, names[i])}</div>
              )}
              {d && <EstimateBadge data={d} />}
            </div>
          </div>
        ))}
      </div>

      {scored.length >= 1 && (
        <Radar
          series={scored.map(({ d, i }) => ({
            name: `${CMP_TAGS[i]}: ${locationTitle(d!, names[i])}`,
            tone: CMP_TONES[i],
            values: Object.fromEntries(COMPONENT_KEYS.map((k) => [k, compScore(d, k)])),
          }))}
        />
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm" data-testid="compare-table">
          <caption className="sr-only">Komponentlər üzrə müqayisə, hər sətirdə qalib vurğulanıb</caption>
          <thead>
            <tr className="text-left text-xs text-fg-subtle">
              <th scope="col" className="px-2 py-1 font-medium">
                Komponent
              </th>
              {data.map((_, i) => (
                <th key={i} scope="col" className="px-2 py-1 font-bold" style={{ color: `var(--c-${CMP_TONES[i]})` }}>
                  {CMP_TAGS[i]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {rows.map((k) => {
              const win = winners(data, k);
              return (
                <tr key={k} className={k === "final" ? "font-semibold" : undefined} data-testid={`compare-row-${k}`}>
                  <th scope="row" className="px-2 py-2 text-left font-medium text-fg">
                    {k === "final" ? "Yekun bal" : COMPONENT_LABELS[k]}
                  </th>
                  {data.map((d, i) => (
                    <Cell key={i} v={compScore(d, k)} win={win.has(i)} estimated={k === "heat" && !!d?.components?.some((c) => c.key === k && c.estimated)} />
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {noMetro.length > 0 && (
        <p className="text-xs text-fg-muted" data-testid="compare-no-metro">
          {noMetro.join(", ")}: {NO_METRO_TEXT}.
        </p>
      )}
      {noHeat.length > 0 && (
        <p className="text-xs text-fg-muted" data-testid="compare-no-heat">
          {noHeat.join(", ")}: istilik datası yoxdur, müqayisə tam bərabər deyil.
        </p>
      )}
      {data.some((d) => d && !d.is_residential) && (
        <p className="text-xs text-fg-muted">Bəzi nöqtələr yaşayış ərazisi deyil və ya əhatə xaricindədir, onlar üçün bal yoxdur.</p>
      )}
      <div className="flex flex-wrap gap-2">
        <button type="button" className="btn btn-primary btn-sm" onClick={onShare} data-testid="compare-share">
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7M16 6l-4-4-4 4M12 2v13" />
          </svg>
          Müqayisəni paylaş
        </button>
      </div>
      {data.find((d) => d?.sources) && <SourceFooter data={data.find((d) => d?.sources)!} sources={mixedSources(data.flatMap((d) => d?.sources ?? []))} />}
    </div>
  );
}

"use client";

import Link from "next/link";
import { useState } from "react";
import type { AreaScore, ScoreResponse } from "@/lib/api";
import { scoreColor } from "@/lib/colors";
import { decimal, distance, formatDate, groupExplanations, locationSubtitle, locationTitle, RELIABILITY_AZ, round } from "@/lib/format";
import { COMPONENT_KEYS, COMPONENT_LABELS, type ComponentKey } from "@/lib/weights";
import { pct, useConfig } from "@/lib/config";
import { componentInfo } from "@/lib/explain";
import { summarize } from "@/lib/summary";
import { AREAS } from "@/lib/coverage";
import { AIR_TEXT, BUS_GAP_TEXT, BUS_LINE_TEXT, HEAT_GAP_TEXT, NOT_IN_SCORE } from "@/lib/region";
import { useSaved } from "@/lib/saved";
import StateMessage, { networkMessage } from "./StateMessage";
import { ScoreCardSkeleton, Skeleton } from "./Skeleton";
import Gauge from "./Gauge";
import InfoPopover from "./InfoPopover";

export function ScoreBadge({ score, size = "md" }: { score?: number | null; size?: "lg" | "md" | "sm" }) {
  const px = size === "lg" ? 96 : size === "md" ? 56 : 44;
  return <Gauge score={score} size={px} stroke={size === "lg" ? 10 : 6} />;
}

export function ComponentBar({ score, available }: { score?: number | null; available: boolean }) {
  if (!available || score === null || score === undefined) {
    return <div className="pattern-na h-2 w-full rounded-full" aria-hidden="true" />;
  }
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-surface-3" aria-hidden="true">
      <div className="bar-fill h-full rounded-full" style={{ width: `${Math.max(2, score)}%`, background: scoreColor(score) }} />
    </div>
  );
}

const badge = "hit-44 inline-flex min-h-7 items-center gap-1 rounded-full border px-2 text-xs font-semibold";

export function EstimateBadge({ data }: { data: ScoreResponse }) {
  if (!data.is_estimate) return null;
  return (
    <InfoPopover
      label="Təxmini bal: izah"
      title="Təxmini bal"
      triggerClassName={`${badge} border-warning-border bg-warning-soft text-warning`}
      trigger={
        <>
          təxmini
          <span aria-hidden="true">ⓘ</span>
        </>
      }
      testId="estimate-badge"
    >
      <p>Bu ərazidə OpenStreetMap-də bina və obyekt azdır, ona görə bal real vəziyyətdən fərqli ola bilər.</p>
      <p>Xəritədə belə hexagonlar zolaqlı və daha şəffaf göstərilir.</p>
    </InfoPopover>
  );
}

function NoDataBadge({ label }: { label: string }) {
  return (
    <InfoPopover
      label={`${label}: data yoxdur, izah`}
      title="Data yoxdur"
      triggerClassName={`${badge} border-border bg-surface-2 text-fg-muted`}
      trigger={
        <>
          data yoxdur
          <span aria-hidden="true">ⓘ</span>
        </>
      }
      testId="nodata-badge"
    >
      <p>Bu nöqtə üçün {label.toLocaleLowerCase("az")} datası yoxdur (məsələn, peyk məhsulunda boşluq).</p>
      <p>Bu komponentin çəkisi qalan komponentlərə mütənasib paylanıb, yekun bal ondan asılı deyil.</p>
    </InfoPopover>
  );
}

function HeatEstimateBadge({ industry }: { industry?: boolean }) {
  return (
    <InfoPopover
      label="İstilik təxminidir: izah"
      title="Təxmini istilik"
      triggerClassName={`${badge} border-warning-border bg-warning-soft text-warning`}
      trigger={
        <>
          təxmini
          <span aria-hidden="true">ⓘ</span>
        </>
      }
      testId="heat-estimate"
    >
      <p>Bu ərazidə Landsat-ın hazır temperatur məhsulu boşdur və ya boşluğun kənarında etibarsızdır. Dəyər eyni şəkillərin istilik siqnalından hesablanıb.</p>
      <p>Rəsmi datası olan yerlərdə bu üsul orta hesabla 0,4 °C fərqlənir.</p>
      {industry && <p data-testid="heat-near-industry">Ən yaxın sənaye zonası 250 m-dən yaxındadır, sənaye zonasının yanında bu təxmin daha az dəqiqdir.</p>}
    </InfoPopover>
  );
}

export function WeakestLine({ data }: { data: ScoreResponse }) {
  const cfg = useConfig();
  if (data.weakest_penalty === undefined || data.weakest_penalty === null || data.weakest_penalty <= 0) return null;
  const names = (data.weakest_components ?? []).map((k) => COMPONENT_LABELS[k] ?? k);
  return (
    <div className="flex items-start justify-between gap-2 rounded-lg bg-surface-2 px-3 py-2 text-sm text-fg" data-testid="weakest-penalty">
      <span>
        Zəif komponentlərə görə
        {names.length > 0 && <span className="text-xs text-fg-muted"> ({names.join(", ")})</span>}
        <InfoPopover label="Zəif komponent cəzası: izah" title="Niyə bal azalır?">
          <p>
            Yekun bal = {pct(1 - cfg.weakest.share)} çəkili ortalama + {pct(cfg.weakest.share)} ən zəif {cfg.weakest.n} komponentin ortalaması.
          </p>
          <p>Çəkili ortalama burada {data.weighted_mean?.toFixed(1).replace(".", ",")}. Bir pis tərəf (məsələn, magistral yaxınlığı) belə balda hiss olunur.</p>
        </InfoPopover>
      </span>
      <span className="tnum font-semibold whitespace-nowrap">−{data.weakest_penalty.toFixed(1).replace(".", ",")} bal</span>
    </div>
  );
}

export function SourceFooter({ data, sources = data.sources }: { data: ScoreResponse; sources?: string }) {
  return (
    <div className="border-t border-border pt-3 text-2xs text-fg-muted">
      <div>
        <span className="font-semibold text-fg-muted">Mənbə:</span> {sources ?? "—"}
      </div>
      <div className="mt-1">
        <span className="font-semibold text-fg-muted">Hesablanıb:</span> <span className="tnum">{formatDate(data.computed_at)}</span>
        {data.h3_id && <span className="ml-2 font-mono text-fg-subtle">H3 {data.h3_id}</span>}
      </div>
    </div>
  );
}

const NEARBY: ComponentKey[] = ["transport", "education", "daily", "green"];

function Nonresidential({ data }: { data: ScoreResponse }) {
  const lines = groupExplanations(data.explanations);
  return (
    <div className="space-y-4">
      <StateMessage
        kind="nonresidential"
        title="Bura yaşayış ərazisi deyil"
        body="Bu hexagonun çoxu vağzal, bazar, sənaye, park və ya başqa qeyri-yaşayış yeridir, ona görə bal verilmir. Aşağıda yalnız yaxındakı obyektlər göstərilir."
      />
      <ul className="space-y-3" aria-label="Nəqliyyat və yaxın obyektlər" data-testid="nonres-nearby">
        {NEARBY.map((k) => {
          const own = (lines[k] ?? []).filter((x) => !x.includes("NDVI"));
          return own.length ? (
            <li key={k} data-testid={`nearby-${k}`}>
              <p className="text-sm font-medium text-fg">{COMPONENT_LABELS[k]}</p>
              {own.map((x) => (
                <p key={x} className="mt-1 text-xs text-fg-muted">
                  {x}
                </p>
              ))}
            </li>
          ) : null;
        })}
      </ul>
    </div>
  );
}

export function NoScore({ data }: { data: ScoreResponse }) {
  if (!data.in_coverage) {
    return (
      <StateMessage
        kind="outside"
        title="Bu nöqtə əhatə xaricindədir"
        body={`Məhəllə Balı hazırda yalnız ${AREAS} üçün hesablanır. Xəritədə rənglənmiş əraziyə klikləyin və ya ünvan axtarın.`}
      />
    );
  }
  if (data.nonres) return <Nonresidential data={data} />;
  return (
    <StateMessage
      kind="nonresidential"
      title="Burada yaşayış ərazisi yoxdur"
      body="Bu hexagonda yaşayış binası qeydə alınmayıb (sənaye, park, su və ya boş ərazi), ona görə bal verilmir. Yaxınlıqdakı rəngli hexagonu seçin."
    />
  );
}

function IndustryNote({ m }: { m?: number }) {
  if (m === undefined) return null;
  return (
    <p className="rounded-lg bg-surface-2 px-3 py-2 text-xs text-pretty text-fg-muted" data-testid="industry-note">
      Ən yaxın sənaye zonası: {m < 100 ? "100 m-dən yaxın" : `~${distance(m)}`} (düz xətlə). {AIR_TEXT} {NOT_IN_SCORE}
    </p>
  );
}

function TrainNote({ train }: { train: ScoreResponse["train"] }) {
  if (!train) return null;
  return (
    <p className="rounded-lg bg-surface-2 px-3 py-2 text-xs text-pretty text-fg-muted" data-testid="train-note">
      Ən yaxın qatar stansiyası: {train.name}, {train.m < 100 ? "100 m-dən yaxın" : `~${distance(train.m)}`} (düz xətlə). {NOT_IN_SCORE}
    </p>
  );
}

function AreaLine({ data, area }: { data: ScoreResponse; area: AreaScore }) {
  const base = useConfig().weights.default;
  const total = Object.values(base).reduce((a, b) => a + b, 0);
  const custom = COMPONENT_KEYS.some((k) => Math.abs((data.weights?.[k] ?? (base[k] / total) * 100) - (base[k] / total) * 100) > 0.1);
  return (
    <div className="rounded-xl bg-surface-2 p-3 text-sm text-fg" data-testid="area-score">
      <p>
        {area.label} üzrə orta bal: <strong className="tnum font-semibold">{decimal(area.score)}</strong>
        {custom && " (standart çəkilərlə)"}.
        {data.is_residential && data.final_score !== undefined && (
          <>
            {" "}
            Bu nöqtənin balı: <strong className="tnum font-semibold">{decimal(data.final_score)}</strong>.
          </>
        )}
      </p>
      {area.moved_m !== undefined && (
        <p className="mt-1 text-xs text-pretty text-fg-muted" data-testid="area-moved">
          Xəritədə bu adın nöqtəsi yaşayış ərazisi deyil, ona görə {area.label} daxilində ən yaxın bal alan yer göstərilir (~{area.moved_m} m).
        </p>
      )}
      <Link href={`/mehelle/${area.slug}`} prefetch={false} className="mt-1 inline-flex min-h-8 items-center font-medium text-accent underline underline-offset-3" data-testid="mehelle-page-link">
        {area.label}: ümumi göstəricilər
      </Link>
    </div>
  );
}

export function NamePending({ className }: { className: string }) {
  return (
    <>
      <span className="sr-only">Yerin adı yüklənir</span>
      <span className={`skeleton block rounded-md ${className}`} aria-hidden="true" />
    </>
  );
}

function SaveControl({ data, title, subtitle, pending }: { data: ScoreResponse; title: string; subtitle: string; pending: boolean }) {
  const { find, add, remove } = useSaved();
  const point = data.query ?? data.center;
  const existing = find(point, data.h3_id);
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(title);
  if (!point) return null;
  if (existing) {
    return (
      <button type="button" className="btn btn-secondary btn-sm" onClick={() => remove(existing.id)} aria-pressed="true" data-testid="save-toggle">
        <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
          <path d="M6 3h12v18l-6-4-6 4z" fill="currentColor" />
        </svg>
        Saxlanılıb
      </button>
    );
  }
  if (editing) {
    return (
      <form
        className="flex w-full items-center gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          add({ name: name.trim() || title, subtitle: subtitle || undefined, point, score: data.final_score ?? null, h3_id: data.h3_id, heat_est: data.components?.find((c) => c.key === "heat" && c.estimated)?.score ?? undefined });
          setEditing(false);
        }}
        data-testid="save-form"
      >
        <label className="sr-only" htmlFor="save-name">
          Yerin adı
        </label>
        <input
          id="save-name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          maxLength={60}
          autoFocus
          className="h-11 min-w-0 flex-1 rounded-lg border border-border-strong bg-surface px-3 text-base text-fg"
        />
        <button type="submit" className="btn btn-primary btn-sm min-h-11">
          Saxla
        </button>
        <button type="button" className="btn btn-ghost btn-sm min-h-11" onClick={() => setEditing(false)}>
          Ləğv et
        </button>
      </form>
    );
  }
  return (
    <button type="button" className="btn btn-secondary btn-sm" onClick={() => setEditing(true)} disabled={pending} aria-pressed="false" data-testid="save-toggle">
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true">
        <path d="M6 3h12v18l-6-4-6 4z" />
      </svg>
      Saxla
    </button>
  );
}

export interface CardActions {
  onShare: () => void;
  onDownload: () => void;
  downloading: boolean;
}

export default function ScoreCard({
  data,
  name,
  loading,
  error,
  onRetry,
  actions,
}: {
  data: ScoreResponse | null;
  name?: string | null;
  loading: boolean;
  error?: unknown;
  onRetry?: () => void;
  actions?: CardActions;
}) {
  const cfg = useConfig();
  if (error) {
    const m = networkMessage(error);
    return <StateMessage kind={m.kind} title={m.title} body={m.body} onRetry={onRetry} />;
  }
  if (!data) {
    return loading ? <ScoreCardSkeleton /> : <div className="p-4 text-sm text-fg-muted">Xəritədə bir nöqtə seçin</div>;
  }
  const groups = groupExplanations(data.explanations);
  const title = locationTitle(data, name);
  const sub = locationSubtitle(data, name);
  const naming = !!data.place_pending;
  const dist = !name && data.place?.distance_m && data.place.title.endsWith(" yaxınlığı") ? data.place.distance_m : null;
  const metroLine = data.explanations?.find((e) => e.includes(" metrosuna "));
  const summary = data.is_residential ? summarize(data.components, data.weights) : "";
  return (
    <article
      className={`space-y-4 transition-opacity duration-(--dur-base) ${loading ? "opacity-60" : ""}`}
      data-testid="score-card"
      aria-busy={loading}
      aria-labelledby="score-title"
    >
      <div className="flex items-start gap-4">
        {data.is_residential ? <ScoreBadge score={data.final_score} size="lg" /> : null}
        <div className="min-w-0 flex-1 pr-14 md:pr-10">
          <div className="text-xs font-semibold tracking-wide text-fg-subtle uppercase">Məhəllə Balı</div>
          <h2 id="score-title" data-kind={name ? "search" : (data.place?.kind ?? "")} className="line-clamp-2 text-lg leading-snug break-words font-semibold text-fg" title={naming && !name ? undefined : title}>
            {naming && !name ? <NamePending className="h-5 w-40" /> : title}
            {dist !== null && (
              <span className="tnum ml-1.5 align-middle text-xs font-medium text-fg-muted" data-testid="place-distance">
                ~{dist} m
              </span>
            )}
          </h2>
          {naming && <Skeleton className="mt-1.5 h-4 w-48" />}
          {!naming && sub && (
            <div className="mt-0.5 text-sm leading-snug text-pretty break-words text-fg-muted" data-testid="place-subtitle">
              {sub.split(" · ").map((part, i) => (
                <span key={i}>
                  {i > 0 && "\u00a0· "}
                  {part}
                </span>
              ))}
            </div>
          )}
          {data.is_residential && (
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <EstimateBadge data={data} />
              {data.reliability && <span className="text-xs text-fg-muted">Etibarlılıq: {RELIABILITY_AZ[data.reliability]}</span>}
            </div>
          )}
          {data.mehelle && !data.area && (
            <Link href={`/mehelle/${data.mehelle.slug}`} prefetch={false} className="mt-1 inline-flex min-h-8 items-center text-sm font-medium text-accent underline underline-offset-3" data-testid="mehelle-page-link">
              {data.mehelle.label}: ümumi göstəricilər
            </Link>
          )}
          {data.is_residential && data.snap_m !== undefined && (
            <p className="mt-1 text-xs text-pretty text-fg-muted" data-testid="snap-note">
              Bu nöqtədə yaşayış binası yoxdur, ən yaxın yaşayış hexagonunun (~{data.snap_m} m) balı göstərilir.
            </p>
          )}
        </div>
      </div>

      {data.area && <AreaLine data={data} area={data.area} />}

      {summary && (
        <p className="text-sm font-medium text-fg" data-testid="score-summary">
          {summary}
          {metroLine && (
            <span className="mt-1 flex items-center gap-1.5 font-normal text-fg-muted" data-testid="metro-line">
              <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" aria-hidden="true">
                <path d="M4 19 9 5l3 8 3-8 5 14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              {metroLine}
            </span>
          )}
        </p>
      )}

      {!data.is_residential || !data.components ? (
        <NoScore data={data} />
      ) : (
        <ul className="space-y-3" aria-label="Komponentlər">
          {data.components.map((c) => {
            const label = COMPONENT_LABELS[c.key] ?? c.label;
            const zero = data.weights?.[c.key] === 0;
            const info = componentInfo(c.key, cfg);
            return (
              <li
                key={c.key}
                data-testid={`comp-${c.key}`}
                data-zero-weight={zero ? "1" : undefined}
                className={zero ? "opacity-50" : undefined}
                aria-label={`${label}: ${c.available ? `${round(c.score)} bal${c.estimated ? " (təxmini)" : ""}, çəki ${Math.round(c.weight_pct)}%` : "data yoxdur"}${zero ? ", çəkisi 0" : ""}`}
              >
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1 text-sm font-medium text-fg">
                    {label}
                    <InfoPopover label={`${label} necə hesablanır`} title={label} testId={`info-${c.key}`}>
                      <p>
                        <span className="font-medium text-fg">Nə ölçür: </span>
                        {info.measures}
                      </p>
                      <p>
                        <span className="font-medium text-fg">Necə hesablanır: </span>
                        {info.how}
                      </p>
                    </InfoPopover>
                  </span>
                  <span className="tnum text-sm text-fg">
                    {c.available ? (
                      <>
                        {c.estimated && (
                          <span className="mr-1.5">
                            <HeatEstimateBadge industry={data.heat_near_industry} />
                          </span>
                        )}
                        <span className="font-semibold">{round(c.score)}</span>
                        <span className="ml-1 text-xs text-fg-muted">· çəki {Math.round(c.weight_pct)}%</span>
                      </>
                    ) : (
                      <NoDataBadge label={label} />
                    )}
                  </span>
                </div>
                <ComponentBar score={c.score} available={c.available} />
                {groups[c.key] && <p className="mt-1 text-xs text-fg-muted">{groups[c.key]!.join(" · ")}</p>}
                {c.key === "transport" && data.bus_line && (
                  <p className="mt-1 rounded-lg bg-surface-2 px-3 py-2 text-xs text-pretty text-fg" data-testid="bus-line">
                    {BUS_LINE_TEXT}
                  </p>
                )}
                {zero && <p className="mt-1 text-xs text-fg-subtle">Çəkisi 0-dır, yekun bala təsir etmir</p>}
              </li>
            );
          })}
        </ul>
      )}
      {data.is_residential && <WeakestLine data={data} />}
      {data.bus_gap && (
        <p className="rounded-lg bg-surface-2 px-3 py-2 text-xs text-pretty text-fg" data-testid="bus-gap">
          {BUS_GAP_TEXT}
        </p>
      )}
      <TrainNote train={data.train} />
      <IndustryNote m={data.industry_m} />
      {data.missing_components && data.missing_components.length > 0 && (
        <p className="text-xs text-fg-muted" data-testid="missing-note">
          Data olmayan komponentlərin çəkisi qalanlara mütənasib paylanıb: {data.missing_components.join(", ")}.{data.components?.some((c) => c.key === "heat" && !c.available) && ` ${HEAT_GAP_TEXT}`}
        </p>
      )}
      {actions && (
        <div className="flex flex-wrap gap-2" data-testid="card-actions">
          <button type="button" className="btn btn-primary btn-sm" onClick={actions.onShare} data-testid="share">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M4 12v7a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-7M16 6l-4-4-4 4M12 2v13" />
            </svg>
            Paylaş
          </button>
          {data.is_residential && (
            <button type="button" className="btn btn-secondary btn-sm" onClick={actions.onDownload} disabled={actions.downloading} aria-busy={actions.downloading} data-testid="download-png">
              {actions.downloading ? (
                <span className="spinner" aria-hidden="true" />
              ) : (
                <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M12 3v12M7 10l5 5 5-5M4 19h16" />
                </svg>
              )}
              PNG
            </button>
          )}
          {data.is_residential && <SaveControl key={`${data.h3_id}|${title}`} data={data} title={title} subtitle={sub} pending={naming} />}
        </div>
      )}
      <SourceFooter data={data} />
    </article>
  );
}

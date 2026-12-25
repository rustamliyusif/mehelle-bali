"use client";

import { useId, useRef } from "react";
import { scoreColor, textOn } from "@/lib/colors";
import { FINDER } from "@/lib/finder/client";
import type { Area, Reason } from "@/lib/finder/engine";
import type { FinderReply } from "@/lib/finder/host";
import { num } from "@/lib/format";
import { DISTANCE_KEYS, effective, hasRules, isDistance, isMinute, MINUTE_KEYS, NO_RULES, onlySumqayit, sameLimits, SCORE_KEYS, SCORE_STEP, withLimit, type ConditionKey, type DistanceKey, type LimitKey, type MinuteKey, type Rules, type ScoreKey } from "@/lib/finder/rules";
import { SUMQAYIT_SLUG } from "@/lib/region";
import { COMPONENT_LABELS } from "@/lib/weights";
import StateMessage from "./StateMessage";
import { Skeleton } from "./Skeleton";

const PLACE: Record<MinuteKey, { label: string; to: string }> = {
  metro: { label: "Metro", to: "metroya" },
  bus: { label: "Avtobus", to: "avtobusa" },
  school: { label: "Məktəb", to: "məktəbə" },
  kindergarten: { label: "Bağça", to: "bağçaya" },
  market: { label: "Market", to: "marketə" },
  pharmacy: { label: "Aptek", to: "aptekə" },
  clinic: { label: "Poliklinika", to: "poliklinikaya" },
  park: { label: "Park", to: "parka" },
  university: { label: "Universitet", to: "universitetə" },
  hospital: { label: "Xəstəxana", to: "xəstəxanaya" },
};
const DISTANCE: Record<DistanceKey, { label: string; rule: string; name: string }> = {
  sea: { label: "Dənizə ən çox", rule: "dənizə ən çox", name: "dənizə məsafə" },
  industry: { label: "Sənaye zonasından ən azı", rule: "sənaye zonasından ən azı", name: "sənaye zonasından uzaqlıq" },
};
const SCORE: Record<ScoreKey, { label: string; name: string }> = {
  quiet: { label: "Sakitlik", name: "sakitlik" },
  green: { label: "Yaşıllıq", name: "yaşıllıq" },
  heat: { label: "İstilik (yüksək bal = daha sərin)", name: "istilik" },
  min: { label: "Yekun bal (öz çəkilərinizlə)", name: "yekun bal" },
};
const MAX_SCORE = 95;

function span(r: Reason): string {
  const lo = Math.round(r.lo);
  const hi = Math.round(r.hi);
  return lo === hi ? String(lo) : `${lo}–${hi}`;
}

const FAR_M = 6300;

function metres(m: number): string {
  return m < 1000 ? `${m} m` : `${String(m / 1000).replace(".", ",")} km`;
}

function distanceText(r: Reason): string {
  const top = r.hi >= FAR_M ? "+" : "";
  if (r.lo === r.hi) return `${metres(r.lo)}${top}`;
  return r.hi < 1000 ? `${r.lo}–${r.hi} m` : `${metres(r.lo)} – ${metres(r.hi)}${top}`;
}

function reasonText(r: Reason): string {
  if (isMinute(r.key)) return `${PLACE[r.key].to} ${span(r)} dəq`;
  if (r.key === "sea") return `dənizə ${distanceText(r)}`;
  if (r.key === "industry") return `sənaye zonasına ${distanceText(r)}`;
  return `${SCORE[r.key as ScoreKey].name} ${span(r)}`;
}

function limitText(k: ConditionKey, v: number): string {
  return isDistance(k) ? metres(v) : String(v);
}

function why(a: Area): string {
  const parts = a.reasons.map((r) => (r.key === "heat" && a.heatEstimated ? `${reasonText(r)} (təxmini)` : reasonText(r)));
  if (parts.length < 2) parts.push(`güclü tərəfi: ${a.strengths.map((s) => `${COMPONENT_LABELS[s.key].toLocaleLowerCase("az")} ${Math.round(s.value)}`).join(", ")}`);
  return parts.join(" · ");
}

function conditionName(k: ConditionKey): string {
  if (k === "raion") return "ərazi seçimi";
  if (k === "est") return "«təxmini əraziləri gizlət»";
  if (isDistance(k)) return DISTANCE[k].name;
  return isMinute(k) ? `${PLACE[k].to} piyada vaxt` : `minimum ${SCORE[k].name}`;
}

function softer(rules: Rules, key: ConditionKey, to: number | null): Rules {
  if (key === "raion") return { ...rules, raions: [] };
  if (key === "est") return { ...rules, hideEstimates: false };
  return withLimit(rules, key as LimitKey, to);
}

function MinuteRow({ k, value, off, onPick }: { k: MinuteKey; value: number | undefined; off?: string; onPick: (v: number | null) => void }) {
  const id = useId();
  return (
    <div className="flex items-center justify-between gap-2" role="group" aria-labelledby={id}>
      <span id={id} className="text-sm text-fg">
        {PLACE[k].label}
      </span>
      <span className="flex gap-1">
        {FINDER.minutes.map((m) => {
          const on = value === m && !off;
          return (
            <button
              key={m}
              type="button"
              disabled={!!off}
              aria-describedby={off}
              aria-pressed={on}
              aria-label={`${PLACE[k].to} ən çox ${m} dəqiqə`}
              onClick={() => onPick(on ? null : m)}
              className={`tnum h-11 w-11 rounded-lg border text-sm font-medium disabled:cursor-not-allowed disabled:opacity-50 ${on ? "border-accent bg-accent text-accent-fg" : "border-border-strong bg-surface text-fg hover:bg-surface-2"}`}
              data-testid={`finder-${k}-${m}`}
            >
              {m}
            </button>
          );
        })}
      </span>
    </div>
  );
}

function DistanceRow({ k, value, onPick }: { k: DistanceKey; value: number | undefined; onPick: (v: number | null) => void }) {
  const id = useId();
  return (
    <div className="space-y-1" role="group" aria-labelledby={id}>
      <span id={id} className="text-sm text-fg">
        {DISTANCE[k].label}
      </span>
      <span className="grid grid-cols-4 gap-1">
        {FINDER.distances[k].map((m) => {
          const on = value === m;
          return (
            <button
              key={m}
              type="button"
              aria-pressed={on}
              aria-label={`${DISTANCE[k].rule} ${metres(m)}`}
              onClick={() => onPick(on ? null : m)}
              className={`tnum h-11 rounded-lg border text-sm font-medium ${on ? "border-accent bg-accent text-accent-fg" : "border-border-strong bg-surface text-fg hover:bg-surface-2"}`}
              data-testid={`finder-${k}-${m}`}
            >
              {metres(m)}
            </button>
          );
        })}
      </span>
    </div>
  );
}

function ScoreRow({ k, value, onPick }: { k: ScoreKey; value: number | undefined; onPick: (v: number | null) => void }) {
  const id = `finder-${k}`;
  return (
    <div>
      <div className="flex items-center justify-between text-sm text-fg">
        <label htmlFor={id}>{SCORE[k].label}</label>
        <span className="tnum text-xs font-semibold">{value === undefined ? "fərqi yoxdur" : `≥ ${value}`}</span>
      </div>
      <input
        id={id}
        type="range"
        min={0}
        max={MAX_SCORE}
        step={SCORE_STEP}
        value={value ?? 0}
        onChange={(e) => onPick(Number(e.target.value) || null)}
        aria-valuetext={value === undefined ? "fərqi yoxdur" : `ən azı ${value}`}
        className="range w-full"
        data-testid={id}
      />
    </div>
  );
}

function AreaRow({ a, i, onArea, onScore, onCompare }: { a: Area; i: number; onArea: (a: Area) => void; onScore: (a: Area) => void; onCompare: (a: Area) => void }) {
  return (
    <li className="py-2" data-testid="finder-area">
      <button type="button" className="flex w-full items-start gap-3 rounded-lg p-1 text-left hover:bg-surface-2" onClick={() => onArea(a)} data-testid="finder-area-open">
        <span
          className="tnum flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-sm font-bold"
          style={{ background: scoreColor(a.score), color: textOn(a.score) }}
        >
          <span className="sr-only">orta bal </span>
          {Math.round(a.score)}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block text-sm font-semibold text-fg">
            {i + 1}. {a.name}
          </span>
          <span className="tnum block text-xs text-fg-muted">
            {a.name === a.raion ? "" : `${a.raion} · `}
            {num(a.cells)} hexagon
          </span>
          <span className="tnum mt-0.5 block text-xs text-fg" data-testid="finder-why">
            {why(a)}
          </span>
        </span>
      </button>
      <div className="mt-1 flex gap-2 pl-14">
        <button type="button" className="btn btn-secondary btn-sm min-h-11" onClick={() => onScore(a)} aria-label={`${a.name}: ən yüksək ballı nöqtənin bal kartı`}>
          Bal kartı
        </button>
        <button type="button" className="btn btn-secondary btn-sm min-h-11" onClick={() => onCompare(a)} aria-label={`${a.name}: müqayisəyə əlavə et`} data-testid="finder-compare">
          + Müqayisə
        </button>
      </div>
    </li>
  );
}

export default function FinderPanel({
  rules,
  onChange,
  reply,
  pending,
  failed,
  onRetry,
  onArea,
  onScore,
  onCompare,
  onShare,
}: {
  rules: Rules;
  onChange: (r: Rules) => void;
  reply: FinderReply | null;
  pending: boolean;
  failed: boolean;
  onRetry: () => void;
  onArea: (a: Area) => void;
  onScore: (a: Area) => void;
  onCompare: (a: Area) => void;
  onShare: () => void;
}) {
  const results = useRef<HTMLHeadingElement>(null);
  const active = hasRules(rules);
  const raions = reply?.raions ?? [];
  const noMetro = onlySumqayit(rules);
  const toggleRaion = (id: string) => onChange({ ...rules, raions: rules.raions.includes(id) ? rules.raions.filter((r) => r !== id) : [...rules.raions, id].sort() });
  const relax = active && reply?.cells === 0 ? reply.relax : null;

  return (
    <div className="space-y-4" data-testid="finder" data-ready={reply && !pending ? "1" : "0"} data-ms={reply ? reply.ms.toFixed(1) : undefined}>
      <h2 className="pr-14 text-base font-semibold text-fg md:pr-10">Mənə uyğun yer tap</h2>

      <div className="sticky top-0 z-1 -mx-4 flex min-h-12 items-center justify-between gap-2 border-y border-border bg-surface-2 px-4 md:-top-4">
        <p role="status" className="tnum text-xs text-fg" data-testid="finder-count">
          {failed ? (
            "Süzgəc datası yüklənmədi"
          ) : !reply ? (
            "Data yüklənir…"
          ) : !active ? (
            "Şərt seçin və ya hazır profildən başlayın"
          ) : (
            <>
              <strong>{num(reply.areas)} ərazi</strong> uyğundur <span className="text-fg-muted">({num(reply.cells)} hexagon)</span>
            </>
          )}
        </p>
        {active && reply && (
          <button
            type="button"
            className="btn btn-ghost btn-sm min-h-11 shrink-0"
            onClick={() => {
              results.current?.scrollIntoView({ block: "start" });
              results.current?.focus({ preventScroll: true });
            }}
            data-testid="finder-to-list"
          >
            {reply.cells ? "Siyahı" : "Nəyi yumşaltmalı?"}
          </button>
        )}
      </div>

      {failed && <StateMessage kind="network" title="Süzgəc datası yüklənmədi" body="İnternet bağlantısını yoxlayıb yenidən cəhd edin." onRetry={onRetry} />}

      <div role="group" aria-label="Hazır profillər" className="grid grid-cols-2 gap-2">
        {FINDER.profiles.map((p) => {
          const on = sameLimits(p.rules, rules.limits);
          return (
            <button
              key={p.id}
              type="button"
              aria-pressed={on}
              onClick={() => onChange({ ...rules, limits: { ...p.rules } })}
              className={`flex min-h-11 flex-col items-start rounded-lg border px-3 py-2 text-left ${
                on ? "border-accent bg-accent-soft text-accent-soft-fg" : "border-border bg-surface text-fg hover:bg-surface-2"
              }`}
              data-testid={`finder-profile-${p.id}`}
            >
              <span className="text-sm font-semibold">{p.label}</span>
              <span className={`text-2xs ${on ? "text-accent-soft-fg" : "text-fg-muted"}`}>{p.description}</span>
            </button>
          );
        })}
      </div>

      <section aria-label="Piyada vaxt" className="space-y-1.5">
        <h3 className="text-xs font-semibold text-fg-muted">Ən çox neçə dəqiqə piyada</h3>
        {MINUTE_KEYS.map((k) => (
          <MinuteRow key={k} k={k} value={rules.limits[k]} off={k === "metro" && noMetro ? "finder-no-metro" : undefined} onPick={(v) => onChange(withLimit(rules, k, v))} />
        ))}
        {noMetro ? (
          <p id="finder-no-metro" className="rounded-lg bg-surface-2 px-3 py-2 text-xs text-fg" data-testid="finder-no-metro">
            Yalnız Sumqayıt seçilib. Sumqayıtda metro yoxdur, ona görə metro şərti nəzərə alınmır{rules.limits.metro === undefined ? "" : ", qalan şərtlər işləyir"}.
          </p>
        ) : (
          rules.limits.metro !== undefined &&
          raions.some((r) => r.id === SUMQAYIT_SLUG) && (
            <p className="text-2xs text-fg-muted" data-testid="finder-metro-note">
              Metro şərti seçildiyi üçün Sumqayıt nəticələrə düşmür: orada metro yoxdur.
            </p>
          )
        )}
        <p className="text-2xs text-fg-muted">Park sahəsi ən azı 0,5 ha olan parkdır. Dəqiqələr bal kartındakı ilə eynidir.</p>
      </section>

      <section aria-label="Məsafə" className="space-y-2">
        <h3 className="text-xs font-semibold text-fg-muted">Məsafə (düz xətlə)</h3>
        {DISTANCE_KEYS.map((k) => (
          <DistanceRow key={k} k={k} value={rules.limits[k]} onPick={(v) => onChange(withLimit(rules, k, v))} />
        ))}
        <p className="text-2xs text-fg-muted">OpenStreetMap-dəki sahil xətti və sənaye əraziləri. Anbar və ofis əraziləri də sənaye sayılır. Universitet, xəstəxana və məsafələr bala daxil deyil.</p>
      </section>

      <section aria-label="Minimum bal" className="space-y-2">
        <h3 className="text-xs font-semibold text-fg-muted">Ən azı neçə bal</h3>
        {SCORE_KEYS.map((k) => (
          <ScoreRow key={k} k={k} value={rules.limits[k]} onPick={(v) => onChange(withLimit(rules, k, v))} />
        ))}
      </section>

      <section aria-label="Ərazi" className="space-y-2">
        <h3 className="text-xs font-semibold text-fg-muted">Ərazi {rules.raions.length ? `(${rules.raions.length} seçilib)` : "(hamısı)"}</h3>
        <div className="flex flex-wrap gap-1.5" data-testid="finder-raions">
          {raions.map((r) => {
            const on = rules.raions.includes(r.id);
            return (
              <button
                key={r.id}
                type="button"
                aria-pressed={on}
                onClick={() => toggleRaion(r.id)}
                className={`min-h-11 rounded-lg border px-2.5 text-xs font-medium ${on ? "border-accent bg-accent text-accent-fg" : "border-border-strong bg-surface text-fg hover:bg-surface-2"}`}
                data-testid={`finder-raion-${r.id}`}
              >
                {r.label.replace(/ rayonu$/, "")}
              </button>
            );
          })}
        </div>
        <label className="flex min-h-11 items-center gap-2 text-sm text-fg">
          <input
            type="checkbox"
            checked={rules.hideEstimates}
            onChange={(e) => onChange({ ...rules, hideEstimates: e.target.checked })}
            className="h-5 w-5 accent-(--c-accent)"
            data-testid="finder-est"
          />
          Təxmini əraziləri gizlət (az data)
        </label>
      </section>

      <div className="flex flex-wrap gap-2">
        <button type="button" className="btn btn-secondary btn-sm min-h-11" onClick={() => onChange(NO_RULES)} disabled={!active} data-testid="finder-reset">
          Şərtləri təmizlə
        </button>
        <button type="button" className="btn btn-secondary btn-sm min-h-11" onClick={onShare} disabled={!active} data-testid="finder-share">
          Linki paylaş
        </button>
      </div>

      {active && (
        <section aria-label="Nəticələr" className="border-t border-border pt-3" data-testid="finder-results">
          <h3 ref={results} tabIndex={-1} className="scroll-mt-14 text-sm font-semibold text-fg outline-none">
            {reply && reply.areas > reply.top.length ? `Ən yaxşı ${reply.top.length} ərazi` : "Uyğun ərazilər"}
          </h3>
          {!reply && !failed && <Skeleton className="mt-2 h-24 w-full" />}
          {reply && reply.missing > 0 && (
            <p className="tnum mt-1 text-xs text-fg-muted" data-testid="finder-missing">
              {num(reply.missing)} hexagon qalan şərtlərə uyğundur, amma {reply.missingKeys.map((k) => SCORE[k as ScoreKey].name).join(", ")} datası olmadığı üçün çıxarılıb.
            </p>
          )}
          {reply && reply.cells === 0 && (
            <div className="mt-2 space-y-2 rounded-lg border border-border bg-surface-2 p-3 text-sm text-fg" data-testid="finder-empty">
              <p className="font-medium">Bu şərtlərin hamısına uyğun yer yoxdur.</p>
              {relax ? (
                <>
                  <p className="tnum" data-testid="finder-relax-text">
                    Ən çox yer açan dəyişiklik: {conditionName(relax.key)}
                    {relax.from === null ? " ləğv edilsin" : relax.to === null ? ` şərti (${limitText(relax.key, relax.from)}) ləğv edilsin` : ` ${limitText(relax.key, relax.from)} → ${limitText(relax.key, relax.to)}${isMinute(relax.key) ? " dəq" : ""}`}. Onda {num(relax.opens)} hexagon uyğun olur.
                  </p>
                  <button type="button" className="btn btn-primary btn-sm min-h-11" onClick={() => onChange(softer(effective(rules), relax.key, relax.to))} data-testid="finder-relax">
                    Bu şərti yumşalt
                  </button>
                </>
              ) : (
                <p>Tək bir şərti dəyişmək kifayət etmir. Bir neçə şərti yumşaldın və ya təmizləyin.</p>
              )}
            </div>
          )}
          {!!reply?.top.length && (
            <ol className="divide-y divide-border">
              {reply.top.map((a, i) => (
                <AreaRow key={a.id} a={a} i={i} onArea={onArea} onScore={onScore} onCompare={onCompare} />
              ))}
            </ol>
          )}
        </section>
      )}
    </div>
  );
}

"use client";

import type { CompareResponse, ScoreResponse } from "@/lib/api";
import { scoreColor } from "@/lib/colors";
import { locationTitle, round } from "@/lib/format";
import { COMPONENT_KEYS, COMPONENT_LABELS, type ComponentKey } from "@/lib/weights";
import StateMessage, { networkMessage } from "./StateMessage";
import { EstimateBadge, ScoreBadge, SourceFooter } from "./ScoreCard";

function compScore(d: ScoreResponse, k: ComponentKey) {
  const c = d.components?.find((x) => x.key === k);
  return c && c.available ? c.score ?? null : null;
}

function Diff({ v }: { v?: number | null }) {
  if (v === null || v === undefined) return <span className="text-fg-subtle">—</span>;
  const r = Math.round(v);
  if (r === 0) return <span className="text-fg-muted">0</span>;
  return (
    <span className={r > 0 ? "font-semibold text-cmp-a" : "font-semibold text-cmp-b"}>
      {r > 0 ? `▲ A +${r}` : `▼ B +${-r}`}
    </span>
  );
}

function Cell({ v }: { v: number | null }) {
  return (
    <div className="flex items-center gap-2">
      <span className="inline-block h-3 w-3 shrink-0 rounded-sm" style={{ background: scoreColor(v) }} />
      <span className="tnum">{v === null ? "data yoxdur" : round(v)}</span>
    </div>
  );
}

function Head({ tag, d }: { tag: string; d: ScoreResponse }) {
  return (
    <div className="flex min-w-0 items-center gap-2">
      <ScoreBadge score={d.final_score} size="md" />
      <div className="min-w-0">
        <div className="text-xs font-bold text-fg-subtle">{tag}</div>
        <div className="truncate text-sm font-semibold text-fg">{locationTitle(d)}</div>
        {d.is_residential ? <EstimateBadge data={d} /> : <div className="text-xs text-fg-muted">bal yoxdur</div>}
      </div>
    </div>
  );
}

export default function CompareCard({
  data,
  loading,
  hasA,
  error,
  onRetry,
}: {
  data: CompareResponse | null;
  loading: boolean;
  hasA: boolean;
  error?: unknown;
  onRetry?: () => void;
}) {
  if (error) {
    const m = networkMessage(error);
    return <StateMessage kind={m.kind} title={m.title} body={m.body} onRetry={onRetry} />;
  }
  if (!data) {
    return (
      <div className="space-y-2 p-1 text-sm text-fg-muted" data-testid="compare-hint">
        <p className="font-semibold">Müqayisə rejimi</p>
        <p>{hasA ? "İndi ikinci nöqtəni (B) seçin." : "Xəritəyə klikləyin və ya axtarın: əvvəl A, sonra B nöqtəsi."}</p>
        {loading && <p className="text-fg-subtle">Yüklənir…</p>}
      </div>
    );
  }
  const { a, b, diff_a_minus_b: diff } = data;
  return (
    <div className={`space-y-4 ${loading ? "opacity-60" : ""}`} data-testid="compare-card">
      <div className="grid grid-cols-2 gap-3">
        <Head tag="A" d={a} />
        <Head tag="B" d={b} />
      </div>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-fg-subtle">
            <th className="py-1 font-medium">Komponent</th>
            <th className="py-1 font-medium">A</th>
            <th className="py-1 font-medium">B</th>
            <th className="py-1 text-right font-medium">Fərq</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          <tr className="font-semibold">
            <td className="py-2">Yekun bal</td>
            <td>
              <Cell v={a.final_score ?? null} />
            </td>
            <td>
              <Cell v={b.final_score ?? null} />
            </td>
            <td className="text-right text-xs">
              <Diff v={diff?.final_score} />
            </td>
          </tr>
          {COMPONENT_KEYS.map((k) => (
            <tr key={k}>
              <td className="py-2 text-fg">{COMPONENT_LABELS[k]}</td>
              <td>
                <Cell v={compScore(a, k)} />
              </td>
              <td>
                <Cell v={compScore(b, k)} />
              </td>
              <td className="text-right text-xs">
                <Diff v={diff?.[k]} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      {(!a.is_residential || !b.is_residential) && (
        <p className="text-xs text-fg-muted">{(!a.is_residential ? a : b).message}</p>
      )}
      <SourceFooter data={a.sources ? a : b} />
    </div>
  );
}

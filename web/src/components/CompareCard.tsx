"use client";

import type { CompareResponse, ScoreResponse } from "@/lib/api";
import { scoreColor } from "@/lib/colors";
import { locationTitle, round } from "@/lib/format";
import { COMPONENT_KEYS, COMPONENT_LABELS, type ComponentKey } from "@/lib/weights";
import { EstimateBadge, ScoreBadge, SourceFooter } from "./ScoreCard";

function compScore(d: ScoreResponse, k: ComponentKey) {
  const c = d.components?.find((x) => x.key === k);
  return c && c.available ? c.score ?? null : null;
}

function Diff({ v }: { v?: number | null }) {
  if (v === null || v === undefined) return <span className="text-gray-400">—</span>;
  const r = Math.round(v);
  if (r === 0) return <span className="text-gray-600">0</span>;
  return (
    <span className={r > 0 ? "font-semibold text-blue-700" : "font-semibold text-orange-700"}>
      {r > 0 ? `▲ A +${r}` : `▼ B +${-r}`}
    </span>
  );
}

function Cell({ v }: { v: number | null }) {
  return (
    <div className="flex items-center gap-2">
      <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-sm" style={{ background: scoreColor(v) }} />
      <span className="tabular-nums">{v === null ? "data yoxdur" : round(v)}</span>
    </div>
  );
}

function Head({ tag, d }: { tag: string; d: ScoreResponse }) {
  return (
    <div className="flex min-w-0 items-center gap-2">
      <ScoreBadge score={d.final_score} size="md" />
      <div className="min-w-0">
        <div className="text-xs font-bold text-gray-500">{tag}</div>
        <div className="truncate text-sm font-semibold text-gray-900">{locationTitle(d)}</div>
        {d.is_residential ? <EstimateBadge data={d} /> : <div className="text-xs text-gray-600">bal yoxdur</div>}
      </div>
    </div>
  );
}

export default function CompareCard({
  data,
  loading,
  hasA,
}: {
  data: CompareResponse | null;
  loading: boolean;
  hasA: boolean;
}) {
  if (!data) {
    return (
      <div className="space-y-2 p-1 text-sm text-gray-700" data-testid="compare-hint">
        <p className="font-semibold">Müqayisə rejimi</p>
        <p>{hasA ? "İndi ikinci nöqtəni (B) seçin." : "Xəritəyə klikləyin və ya axtarın: əvvəl A, sonra B nöqtəsi."}</p>
        {loading && <p className="text-gray-500">Yüklənir…</p>}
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
          <tr className="text-left text-xs text-gray-500">
            <th className="py-1 font-medium">Komponent</th>
            <th className="py-1 font-medium">A</th>
            <th className="py-1 font-medium">B</th>
            <th className="py-1 text-right font-medium">Fərq</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          <tr className="font-semibold">
            <td className="py-1.5">Yekun bal</td>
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
              <td className="py-1.5 text-gray-800">{COMPONENT_LABELS[k]}</td>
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
        <p className="text-xs text-gray-600">{(!a.is_residential ? a : b).message}</p>
      )}
      <SourceFooter data={a.sources ? a : b} />
    </div>
  );
}

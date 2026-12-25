"use client";

import { HAS_SUMQAYIT } from "@/lib/coverage";
import { citySources, mixedSources } from "@/lib/region";
import { useEffect, useState } from "react";
import { fetchInfo, isAbort, type Info } from "@/lib/api";
import { DATA_MODE } from "@/lib/dataMode";
import { formulaText, pct } from "@/lib/config";
import { formatDate } from "@/lib/format";
import { COMPONENT_KEYS, COMPONENT_LABELS } from "@/lib/weights";
import { Skeleton } from "../Skeleton";
import StateMessage, { networkMessage } from "../StateMessage";

const TAU_LABELS: Record<string, string> = {
  metro: "Metro",
  bus_stop: "Avtobus dayanacağı",
  school: "Məktəb",
  kindergarten: "Bağça",
  market: "Market",
  pharmacy: "Aptek",
  clinic: "Poliklinika",
  park: "Park",
};

export default function LiveMethod() {
  const [info, setInfo] = useState<Info | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const ctrl = new AbortController();
    fetchInfo(ctrl.signal)
      .then(setInfo)
      .catch((e) => {
        if (!isAbort(e)) setError(e);
      });
    return () => ctrl.abort();
  }, [attempt]);

  if (error && !info) {
    const m = networkMessage(error);
    return (
      <StateMessage
        kind={m.kind}
        title="Cari parametrləri yükləmək alınmadı"
        body={DATA_MODE === "api" ? `${m.body} Server yatıbsa, oyanması ~50 saniyə çəkir.` : m.body}
        onRetry={() => {
          setError(null);
          setAttempt((a) => a + 1);
        }}
      />
    );
  }
  if (!info) {
    return (
      <div className="space-y-2" aria-busy="true" aria-label="Parametrlər yüklənir">
        {Array.from({ length: 7 }, (_, i) => (
          <Skeleton key={i} className="h-6 w-full" />
        ))}
      </div>
    );
  }
  const c = info.config;
  const total = COMPONENT_KEYS.reduce((a, k) => a + c.weights.default[k], 0);
  return (
    <div className="space-y-6" data-testid="live-method">
      <div className="overflow-x-auto">
        <table className="tnum w-full text-left text-sm">
          <caption className="sr-only">Default çəkilər</caption>
          <thead className="text-xs text-fg-subtle">
            <tr>
              <th scope="col" className="py-2 font-medium">Komponent</th>
              <th scope="col" className="py-2 text-right font-medium">Çəki</th>
              <th scope="col" className="py-2 text-right font-medium">Pay</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {COMPONENT_KEYS.map((k) => (
              <tr key={k}>
                <th scope="row" className="py-2 font-medium text-fg">{COMPONENT_LABELS[k]}</th>
                <td className="py-2 text-right">{c.weights.default[k]}</td>
                <td className="py-2 text-right text-fg-muted">{pct(c.weights.default[k] / total)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-fg-muted">
        Çəkiləri xəritədə {c.weights.min}–{c.weights.max} aralığında dəyişmək olar: {formulaText(c)}.
      </p>
      <div>
        <h3 className="mb-2 text-sm font-semibold text-fg">Piyada vaxtına görə azalma (τ, dəqiqə)</h3>
        <ul className="tnum grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
          {Object.entries(c.decay_tau_min).map(([k, v]) => (
            <li key={k} className="rounded-lg bg-surface-2 px-3 py-2">
              <span className="block text-xs text-fg-subtle">{TAU_LABELS[k] ?? k}</span>
              <span className="font-semibold text-fg">{v} dəq</span>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-xs text-fg-muted">
          Vaxt balı = 100 × e<sup>−t/τ</sup>; say balı {c.count_window_min} dəqiqəlik radiusda hesablanır; vaxt və say {pct(c.mix.time)} / {pct(c.mix.count)} qarışdırılır.
          Avtobus metroya nisbətən {c.bus_factor} əmsalı ilə sayılır.
        </p>
      </div>
      <dl className="grid gap-2 text-sm sm:grid-cols-2">
        <div className="rounded-lg bg-surface-2 px-3 py-2">
          <dt className="text-xs text-fg-subtle">Hesablanma tarixi</dt>
          <dd className="tnum font-semibold text-fg" data-testid="computed-at">{formatDate(info.computed_at)}</dd>
        </div>
        <div className="rounded-lg bg-surface-2 px-3 py-2">
          <dt className="text-xs text-fg-subtle">Hexagon sayı</dt>
          <dd className="tnum font-semibold text-fg">
            {info.hexagons.toLocaleString("az")} (yaşayış: {info.residential.toLocaleString("az")}), H3 resolution {info.resolution ?? 9}, hər biri ~{(info.resolution ?? 9) >= 10 ? "0.016" : "0.11"} km²
          </dd>
        </div>
        <div className="rounded-lg bg-surface-2 px-3 py-2 sm:col-span-2">
          <dt className="text-xs text-fg-subtle">Mənbələr</dt>
          <dd className="text-fg">{mixedSources(HAS_SUMQAYIT ? [info.sources, citySources(info.sources)] : [info.sources])}</dd>
        </div>
      </dl>
    </div>
  );
}

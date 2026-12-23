"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { UnitList, type Row } from "./parts";

export interface Group {
  raion: Row;
  places: Row[];
}

const ORDERS = [
  { id: "raion", label: "Rayonlar üzrə" },
  { id: "high", label: "Bal: yüksəkdən" },
  { id: "low", label: "Bal: aşağıdan" },
] as const;

function fold(s: string): string {
  return s
    .toLocaleLowerCase("az")
    .replace(/ə/g, "e")
    .replace(/ı/g, "i")
    .normalize("NFKD")
    .replace(/[^a-z0-9 ]/g, "");
}

export default function MehelleList({ groups }: { groups: Group[] }) {
  const [query, setQuery] = useState("");
  const [order, setOrder] = useState<(typeof ORDERS)[number]["id"]>("raion");
  const term = fold(query.trim());
  const shown = useMemo(
    () =>
      groups.flatMap((g) => {
        const whole = fold(g.raion.label).includes(term);
        const places = g.places.filter((p) => whole || fold(p.label).includes(term));
        return whole || places.length ? [{ raion: g.raion, whole, places }] : [];
      }),
    [groups, term],
  );
  const count = shown.reduce((n, g) => n + g.places.length + Number(g.whole), 0);
  const flat = useMemo(() => {
    const all = shown.flatMap((g) => g.places);
    return all.sort((a, b) => (order === "low" ? a.score - b.score : b.score - a.score));
  }, [shown, order]);

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <label className="block text-sm font-medium text-fg">
          Məhəllə və ya rayon axtar
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Məsələn: Binə"
            className="mt-1 h-11 w-full rounded-lg border border-border-strong bg-surface px-3 text-base text-fg"
            data-testid="mehelle-search"
          />
        </label>
        <div role="group" aria-label="Sıralama" className="flex flex-wrap gap-2">
          {ORDERS.map((o) => (
            <button
              key={o.id}
              type="button"
              aria-pressed={order === o.id}
              onClick={() => setOrder(o.id)}
              className={`min-h-11 rounded-lg border px-3 text-sm font-medium ${order === o.id ? "border-accent bg-accent text-accent-fg" : "border-border-strong bg-surface text-fg hover:bg-surface-2"}`}
              data-testid={`mehelle-order-${o.id}`}
            >
              {o.label}
            </button>
          ))}
        </div>
        <p role="status" className="tnum text-sm text-fg-muted" data-testid="mehelle-count">
          {count ? `${order === "raion" ? count : flat.length} səhifə` : `«${query.trim()}» üzrə səhifə yoxdur. Xəritədəki axtarış istənilən ünvanı tapır.`}
        </p>
      </div>

      {order === "raion"
        ? shown.map((g) => (
            <section key={g.raion.slug} aria-labelledby={g.raion.slug} className="space-y-3">
              <h2 id={g.raion.slug} className="text-xl font-bold text-fg">
                <Link href={`/mehelle/${g.raion.slug}`} prefetch={false} className="inline-flex min-h-8 items-center underline underline-offset-4 hover:text-accent">
                  {g.raion.label}
                </Link>
                <span className="tnum ml-2 text-base font-medium text-fg-muted">orta bal {Math.round(g.raion.score)}</span>
              </h2>
              {g.places.length > 0 && <UnitList units={g.places} />}
            </section>
          ))
        : flat.length > 0 && <UnitList units={flat} testId="mehelle-flat" />}
    </div>
  );
}

import Link from "next/link";
import { scoreColor, textOn } from "@/lib/colors";
import { SITE_URL } from "@/lib/site";
import type { Unit } from "@/lib/mehelle/text";

export interface Crumb {
  href: string;
  label: string;
}

export function Breadcrumbs({ items }: { items: Crumb[] }) {
  const ld = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map((c, i) => ({ "@type": "ListItem", position: i + 1, name: c.label, item: `${SITE_URL}${c.href}` })),
  };
  return (
    <nav aria-label="Səhifə yolu" className="text-sm text-fg-muted">
      <ol className="flex flex-wrap items-center gap-x-2">
        {items.map((c, i) => (
          <li key={c.href} className="flex items-center gap-2">
            {i > 0 && <span aria-hidden="true">/</span>}
            {i === items.length - 1 ? (
              <span aria-current="page">{c.label}</span>
            ) : (
              <Link href={c.href} prefetch={false} className="inline-flex min-h-8 items-center underline underline-offset-3 hover:text-fg">
                {c.label}
              </Link>
            )}
          </li>
        ))}
      </ol>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld).replace(/</g, "\\u003c") }} />
    </nav>
  );
}

export function ScoreTag({ score, className = "h-10 w-10 text-sm" }: { score: number; className?: string }) {
  return (
    <span className={`tnum flex shrink-0 items-center justify-center rounded-lg font-bold ${className}`} style={{ background: scoreColor(score), color: textOn(score) }}>
      <span className="sr-only">orta bal </span>
      {Math.round(score)}
    </span>
  );
}

export type Row = Pick<Unit, "slug" | "label" | "score">;

export function UnitList({ units, testId }: { units: Row[]; testId?: string }) {
  return (
    <ul className="grid gap-2 sm:grid-cols-2" data-testid={testId}>
      {units.map((u) => (
        <li key={u.slug}>
          <Link href={`/mehelle/${u.slug}`} prefetch={false} className="flex min-h-14 items-center gap-3 rounded-xl border border-border bg-surface p-2 hover:bg-surface-2" data-testid="mehelle-link">
            <ScoreTag score={u.score} />
            <span className="min-w-0 text-sm font-medium text-fg">{u.label}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

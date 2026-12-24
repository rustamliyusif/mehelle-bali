"use client";

import { HAS_SUMQAYIT } from "@/lib/coverage";

export const SAMPLE_QUERIES = ["28 May", "Nərimanov", "Xırdalan", ...(HAS_SUMQAYIT ? ["Sumqayıt"] : [])];

export default function SampleSearches({ onPick, busy, hasMap = true }: { onPick: (q: string) => void; busy: string | null; hasMap?: boolean }) {
  return (
    <div className="pointer-events-auto rounded-xl border border-border bg-surface/95 p-3 shadow-md backdrop-blur" data-testid="samples">
      <p className="mb-2 text-sm text-fg-muted">{hasMap ? "Xəritəyə klik et və ya nümunəyə bax:" : "Ünvan axtar və ya nümunəyə bax:"}</p>
      <div className="flex flex-wrap gap-2">
        {SAMPLE_QUERIES.map((q) => (
          <button
            key={q}
            type="button"
            className="btn btn-secondary btn-sm min-h-11 rounded-full"
            onClick={() => onPick(q)}
            disabled={busy !== null}
            aria-busy={busy === q}
            data-testid={`sample-${q}`}
          >
            {busy === q && <span className="spinner" aria-hidden="true" />}
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}

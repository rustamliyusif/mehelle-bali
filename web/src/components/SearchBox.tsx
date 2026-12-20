"use client";

import { useEffect, useId, useRef, useState } from "react";
import { fetchSearch, type SearchResult } from "@/lib/api";
import { scoreColor, textOn } from "@/lib/colors";
import { SearchSkeleton } from "./Skeleton";

const KIND_LABELS: Record<SearchResult["kind"], string> = {
  place: "Yer",
  metro: "Metro stansiyası",
  street: "Küçə",
  poi: "Obyekt",
  address: "Ünvan",
};

function subtitle(r: SearchResult): string {
  const parts = [KIND_LABELS[r.kind]];
  if (r.kind === "place" && r.subtype === "rayon") parts[0] = "Rayon";
  const where = r.near_place && r.near_place !== r.label ? r.near_place : r.raion || r.region;
  if (where) parts.push(where);
  return parts.join(" · ");
}

export default function SearchBox({ onSelect }: { onSelect: (r: SearchResult) => void }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [status, setStatus] = useState<"idle" | "loading" | "error" | "empty">("idle");
  const [retry, setRetry] = useState(0);
  const listId = useId();
  const boxRef = useRef<HTMLDivElement>(null);
  const chosenRef = useRef<string | null>(null);

  useEffect(() => {
    const term = q.trim();
    if (term.length < 2 || chosenRef.current === q) return;
    const ctrl = new AbortController();
    const t = setTimeout(() => {
      setStatus("loading");
      setOpen(true);
      fetchSearch(term, ctrl.signal)
        .then((r) => {
          setResults(r.results);
          setActive(r.results.length ? 0 : -1);
          setStatus(r.results.length ? "idle" : "empty");
          setOpen(true);
        })
        .catch((e) => {
          if (e.name !== "AbortError") {
            setStatus("error");
            setOpen(true);
          }
        });
    }, 250);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [q, retry]);

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, []);

  const choose = (r: SearchResult) => {
    chosenRef.current = r.label;
    setQ(r.label);
    setOpen(false);
    onSelect(r);
  };

  const onChange = (v: string) => {
    chosenRef.current = null;
    setQ(v);
    if (v.trim().length < 2) {
      setResults([]);
      setStatus("idle");
      setOpen(false);
    }
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setOpen(true);
      setActive((a) => Math.min(results.length - 1, a + 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => Math.max(0, a - 1));
    } else if (e.key === "Enter") {
      if (open && active >= 0 && results[active]) {
        e.preventDefault();
        choose(results[active]);
      }
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  };

  const showList = open && (results.length > 0 || status !== "idle");

  return (
    <div ref={boxRef} className="relative w-full">
      <input
        type="search"
        value={q}
        onChange={(e) => onChange(e.target.value)}
        onFocus={() => results.length && setOpen(true)}
        onKeyDown={onKeyDown}
        placeholder="Ünvan, küçə, metro və ya məhəllə axtar…"
        aria-label="Ünvan axtarışı"
        role="combobox"
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        className="h-11 w-full rounded-xl border border-border-strong bg-surface px-4 pr-10 text-base text-fg shadow-md placeholder:text-fg-subtle focus-visible:border-focus focus-visible:outline-2 focus-visible:outline-focus"
      />
      {status === "loading" && (
        <span className="absolute top-3 right-3 h-5 w-5 animate-spin rounded-full border-2 border-border-strong border-t-fg" />
      )}
      {showList && (
        <ul
          id={listId}
          role="listbox"
          className="absolute z-(--z-header) mt-1 max-h-80 w-full overflow-auto rounded-xl border border-border bg-surface py-1 shadow-xl"
        >
          {status === "loading" && results.length === 0 && <SearchSkeleton />}
          {status === "error" && (
            <li className="flex items-center justify-between gap-3 px-4 py-3 text-sm text-fg-muted" data-testid="search-error">
              <span>Axtarış alınmadı. Bağlantını yoxlayın.</span>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => setRetry((n) => n + 1)}
              >
                Yenidən cəhd et
              </button>
            </li>
          )}
          {status === "empty" && (
            <li className="px-4 py-3 text-sm text-fg-muted" data-testid="search-empty">
              «{q.trim()}» üzrə heç nə tapılmadı. Rayon, metro, məhəllə və ya küçə adını yoxlayın.
            </li>
          )}
          {results.map((r, i) => (
            <li
              key={`${r.h3_id}-${r.label}-${i}`}
              role="option"
              aria-selected={i === active}
              onMouseDown={(e) => {
                e.preventDefault();
                choose(r);
              }}
              onMouseEnter={() => setActive(i)}
              className={`flex cursor-pointer items-center gap-3 px-4 py-2 ${i === active ? "bg-surface-2" : ""}`}
            >
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium text-fg">{r.label}</div>
                <div className="truncate text-xs text-fg-muted">{subtitle(r)}</div>
              </div>
              {r.final_score !== undefined && r.final_score !== null ? (
                <span
                  className="rounded-md px-2 py-1 text-xs font-semibold tnum"
                  style={{ background: scoreColor(r.final_score), color: textOn(r.final_score) }}
                >
                  {Math.round(r.final_score)}
                </span>
              ) : (
                <span className="text-xs text-fg-subtle">—</span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

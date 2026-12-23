"use client";

import Link from "next/link";
import { forwardRef, useCallback, useEffect, useId, useImperativeHandle, useRef, useState } from "react";
import { fetchSearch, isAbort, type SearchResult } from "@/lib/api";
import { scoreColor, textOn } from "@/lib/colors";
import { highlight, KIND_LABELS, kindOf, pushRecent } from "@/lib/search";
import { readJson, STORAGE, writeJson } from "@/lib/storage";
import { SearchSkeleton } from "./Skeleton";
import KindIcon from "./KindIcon";

const DEBOUNCE_MS = 250;

function subtitle(r: SearchResult): string {
  const parts: string[] = [KIND_LABELS[kindOf(r)]];
  const hood = r.neighbourhood && r.neighbourhood !== r.label ? r.neighbourhood : null;
  const area = r.raion && r.raion !== r.label ? r.raion : r.region && r.region !== r.label ? r.region : null;
  for (const w of [hood, area]) if (w && !parts.includes(w)) parts.push(w);
  return parts.join(" · ");
}

function isTyping(t: EventTarget | null): boolean {
  if (!(t instanceof HTMLElement)) return false;
  return t.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName);
}

export interface SearchBoxHandle {
  focus: () => void;
  setText: (v: string) => void;
}

type Status = "idle" | "loading" | "error" | "empty";

const SearchBox = forwardRef<SearchBoxHandle, { onSelect: (r: SearchResult) => void }>(function SearchBox({ onSelect }, ref) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [recent, setRecent] = useState<SearchResult[]>(() => readJson<SearchResult[]>(STORAGE.recent, []));
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [status, setStatus] = useState<Status>("idle");
  const [retry, setRetry] = useState(0);
  const listId = useId();
  const optId = (i: number) => `${listId}-opt-${i}`;
  const boxRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const chosenRef = useRef<string | null>(null);

  useImperativeHandle(ref, () => ({
    focus: () => inputRef.current?.focus(),
    setText: (v: string) => {
      chosenRef.current = v;
      setQ(v);
      setOpen(false);
    },
  }));

  const term = q.trim();
  const showRecent = term.length < 2;
  const items = showRecent ? recent : results;

  useEffect(() => {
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
        })
        .catch((e) => {
          if (isAbort(e)) return;
          setStatus("error");
        });
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [q, term, retry]);

  useEffect(() => {
    const onDoc = (e: PointerEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || isTyping(e.target)) return;
      if (document.querySelector("dialog[open]")) return;
      e.preventDefault();
      inputRef.current?.focus();
      inputRef.current?.select();
    };
    document.addEventListener("pointerdown", onDoc);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("pointerdown", onDoc);
      window.removeEventListener("keydown", onKey);
    };
  }, []);

  const saveRecent = useCallback((list: SearchResult[]) => {
    setRecent(list);
    writeJson(STORAGE.recent, list);
  }, []);

  const choose = (r: SearchResult) => {
    chosenRef.current = r.label;
    setQ(r.label);
    setOpen(false);
    setActive(-1);
    saveRecent(pushRecent(recent, r));
    onSelect(r);
  };

  const removeRecent = (i: number) => {
    const next = recent.filter((_, j) => j !== i);
    saveRecent(next);
    setActive((a) => Math.min(a, next.length - 1));
    inputRef.current?.focus();
  };

  const onChange = (v: string) => {
    chosenRef.current = null;
    setQ(v);
    setOpen(true);
    if (v.trim().length < 2) {
      setResults([]);
      setStatus("idle");
      setActive(-1);
    }
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setOpen(true);
      setActive((a) => (items.length ? (a + 1) % items.length : -1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setOpen(true);
      setActive((a) => (items.length ? (a <= 0 ? items.length - 1 : a - 1) : -1));
    } else if (e.key === "Enter") {
      if (open && active >= 0 && items[active]) {
        e.preventDefault();
        choose(items[active]);
      }
    } else if (e.key === "Escape") {
      if (open) {
        e.preventDefault();
        setOpen(false);
      } else if (q) {
        e.preventDefault();
        onChange("");
      } else {
        inputRef.current?.blur();
      }
    } else if (e.key === "Delete" && showRecent && open && active >= 0) {
      e.preventDefault();
      removeRecent(active);
    }
  };

  const showList = open && (showRecent ? recent.length > 0 : results.length > 0 || status !== "idle");
  const pages = [...new Map(results.flatMap((r) => (r.mehelle ? [[r.mehelle.slug, r.mehelle]] : []))).values()].slice(0, 3);
  const activeId = showList && active >= 0 && items[active] ? optId(active) : undefined;

  return (
    <div ref={boxRef} className="relative w-full min-w-0 md:min-w-56" data-testid="search">
      <svg viewBox="0 0 24 24" className="pointer-events-none absolute top-1/2 left-3 h-5 w-5 -translate-y-1/2 text-fg-subtle" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
        <path d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3" />
      </svg>
      <input
        ref={inputRef}
        id="search-input"
        type="search"
        value={q}
        onChange={(e) => onChange(e.target.value)}
        onFocus={() => setOpen(true)}
        onKeyDown={onKeyDown}
        placeholder="Ünvan, metro, məhəllə axtar…"
        aria-label="Ünvan axtarışı"
        aria-keyshortcuts="/"
        role="combobox"
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={activeId}
        enterKeyHint="search"
        autoComplete="off"
        spellCheck={false}
        className="h-11 w-full rounded-xl border border-border-strong bg-surface pr-12 pl-10 text-base text-ellipsis text-fg shadow-md placeholder:text-fg-subtle focus-visible:border-focus"
        data-testid="search-input"
      />
      {status === "loading" ? (
        <span className="spinner absolute top-1/2 right-4 -translate-y-1/2" aria-hidden="true" />
      ) : q ? (
        <button
          type="button"
          aria-label="Axtarışı təmizlə"
          onClick={() => {
            onChange("");
            inputRef.current?.focus();
          }}
          className="hit-44 absolute top-1/2 right-1 flex h-9 w-9 -translate-y-1/2 items-center justify-center rounded-lg text-fg-subtle hover:bg-surface-2 hover:text-fg"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
            <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </button>
      ) : (
        <kbd className="pointer-events-none absolute top-1/2 right-3 hidden -translate-y-1/2 rounded-md border border-border px-2 text-xs text-fg-subtle md:block" aria-hidden="true">
          /
        </kbd>
      )}
      <div className="sr-only" aria-live="polite">
        {status === "loading" ? "Axtarılır" : status === "empty" ? "Heç nə tapılmadı" : !showRecent && results.length ? `${results.length} nəticə` : ""}
      </div>
      {showList && (
        <div className="absolute z-(--z-popover) mt-1 w-full min-w-[min(22rem,calc(100vw-1.5rem))] overflow-hidden rounded-xl border border-border bg-surface shadow-xl" data-testid="search-list">
          {showRecent && (
            <div className="flex items-center justify-between px-4 pt-2 text-xs text-fg-subtle">
              <span id={`${listId}-recent`}>Son axtarışlar</span>
              <button
                type="button"
                className="hit-44 btn btn-ghost btn-sm min-h-9"
                onPointerDown={(e) => e.preventDefault()}
                onClick={() => {
                  saveRecent([]);
                  inputRef.current?.focus();
                }}
                data-testid="recent-clear"
              >
                Hamısını sil
              </button>
            </div>
          )}
          <ul
            id={listId}
            role="listbox"
            aria-label={showRecent ? "Son axtarışlar" : "Axtarış nəticələri"}
            className="max-h-80 overflow-auto py-1 overscroll-contain"
          >
            {!showRecent && status === "loading" && results.length === 0 && <SearchSkeleton />}
            {!showRecent && status === "error" && (
              <li className="flex items-center justify-between gap-3 px-4 py-3 text-sm text-fg-muted" data-testid="search-error">
                <span>Axtarış alınmadı. Bağlantını yoxlayın.</span>
                <button type="button" className="btn btn-secondary btn-sm" onPointerDown={(e) => e.preventDefault()} onClick={() => setRetry((n) => n + 1)}>
                  Yenidən cəhd et
                </button>
              </li>
            )}
            {!showRecent && status === "empty" && (
              <li className="px-4 py-3 text-sm text-fg-muted" data-testid="search-empty">
                «{term}» üzrə heç nə tapılmadı. Rayon, metro, məhəllə və ya küçə adını yoxlayın.
              </li>
            )}
            {items.map((r, i) => {
              const kind = kindOf(r);
              return (
                <li
                  key={`${r.h3_id}-${r.label}-${i}`}
                  id={optId(i)}
                  role="option"
                  aria-selected={i === active}
                  onPointerDown={(e) => e.preventDefault()}
                  onClick={() => choose(r)}
                  onPointerEnter={() => setActive(i)}
                  className={`flex min-h-12 cursor-pointer items-center gap-3 px-4 py-2 ${i === active ? "bg-surface-2" : ""}`}
                  data-testid={showRecent ? "recent-item" : "search-result"}
                  data-kind={kind}
                >
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-surface-3 text-fg-muted" title={KIND_LABELS[kind]}>
                    <KindIcon kind={showRecent ? "recent" : kind} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="line-clamp-2 text-sm font-medium break-words text-fg" title={r.label} data-testid="result-name">
                      {showRecent
                        ? r.label
                        : highlight(r.label, term).map((part, j) =>
                            part.hit ? (
                              <mark key={j} className="rounded-xs bg-accent-soft px-px font-semibold text-accent-soft-fg">
                                {part.text}
                              </mark>
                            ) : (
                              <span key={j}>{part.text}</span>
                            ),
                          )}
                    </div>
                    <div className="truncate text-xs text-fg-muted">{subtitle(r)}</div>
                  </div>
                  {r.final_score !== undefined && r.final_score !== null ? (
                    <span
                      className="tnum rounded-md px-2 py-1 text-xs font-semibold"
                      style={{ background: scoreColor(r.final_score), color: textOn(r.final_score) }}
                      aria-label={`bal ${Math.round(r.final_score)}`}
                    >
                      {Math.round(r.final_score)}
                    </span>
                  ) : (
                    <span className="text-xs text-fg-subtle" aria-label="bal yoxdur">
                      —
                    </span>
                  )}
                  {showRecent && (
                    <button
                      type="button"
                      tabIndex={-1}
                      aria-label={`${r.label} son axtarışlardan sil`}
                      className="hit-44 flex h-9 w-9 items-center justify-center rounded-lg text-fg-subtle hover:bg-surface-3 hover:text-fg"
                      onPointerDown={(e) => e.preventDefault()}
                      onClick={(e) => {
                        e.stopPropagation();
                        removeRecent(i);
                      }}
                      data-testid="recent-remove"
                    >
                      <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
                        <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
                      </svg>
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
          {!showRecent && pages.length > 0 && (
            <nav aria-label="Məhəllə səhifələri" className="flex flex-wrap items-center gap-x-3 border-t border-border px-4 py-1 text-xs text-fg-muted" data-testid="search-pages">
              <span>Ümumi göstəricilər:</span>
              {pages.map((m) => (
                <Link key={m.slug} href={`/mehelle/${m.slug}`} prefetch={false} className="inline-flex min-h-11 items-center text-sm font-medium text-accent underline underline-offset-3" data-testid="search-page-link">
                  {m.label}
                </Link>
              ))}
            </nav>
          )}
        </div>
      )}
    </div>
  );
});

export default SearchBox;

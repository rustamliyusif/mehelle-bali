"use client";

import { useState } from "react";
import type { LatLon } from "@/lib/api";
import { scoreColor, textOn } from "@/lib/colors";
import { formatDate, round } from "@/lib/format";
import { useSaved, type SavedPlace } from "@/lib/saved";

function Row({ item, onOpen }: { item: SavedPlace; onOpen: (p: LatLon) => void }) {
  const { rename, remove } = useSaved();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(item.name);
  return (
    <li className="flex items-center gap-3 py-2" data-testid="saved-item">
      <span
        className="tnum flex h-10 w-10 shrink-0 items-center justify-center rounded-lg text-sm font-bold"
        style={{ background: scoreColor(item.score), color: textOn(item.score) }}
        aria-label={item.score === null ? "bal yoxdur" : `bal ${Math.round(item.score)}`}
      >
        {item.score === null ? "—" : Math.round(item.score)}
      </span>
      {editing ? (
        <form
          className="flex min-w-0 flex-1 gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            rename(item.id, name.trim() || item.name);
            setEditing(false);
          }}
        >
          <label className="sr-only" htmlFor={`rename-${item.id}`}>
            Yeni ad
          </label>
          <input
            id={`rename-${item.id}`}
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={60}
            autoFocus
            className="h-11 min-w-0 flex-1 rounded-lg border border-border-strong bg-surface px-3 text-base text-fg"
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                e.stopPropagation();
                setEditing(false);
              }
            }}
          />
          <button type="submit" className="btn btn-primary btn-sm min-h-11">
            Yadda saxla
          </button>
        </form>
      ) : (
        <>
          <button type="button" className="min-h-11 min-w-0 flex-1 rounded-lg px-1 text-left hover:bg-surface-2" onClick={() => onOpen(item.point)}>
            <span className="block truncate text-sm font-medium text-fg">{item.name}</span>
            {item.subtitle && (
              <span className="block truncate text-xs text-fg-muted" data-testid="saved-subtitle">
                {item.subtitle}
              </span>
            )}
            {item.heat_est !== undefined && (
              <span className="tnum block text-xs text-fg-muted" data-testid="saved-heat">
                İstilik {round(item.heat_est)} (təxmini)
              </span>
            )}
            <span className="tnum block text-xs text-fg-muted">Saxlanılıb: {formatDate(item.savedAt)}</span>
          </button>
          <button type="button" className="btn btn-ghost btn-icon" aria-label={`${item.name}: adını dəyiş`} onClick={() => setEditing(true)}>
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M4 20h4L19 9l-4-4L4 16zM14 6l4 4" />
            </svg>
          </button>
          <button type="button" className="btn btn-ghost btn-icon" aria-label={`${item.name}: sil`} onClick={() => remove(item.id)} data-testid="saved-remove">
            <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" />
            </svg>
          </button>
        </>
      )}
    </li>
  );
}

export default function SavedPanel({ onOpen }: { onOpen: (p: LatLon) => void }) {
  const { items } = useSaved();
  return (
    <div className="space-y-2" data-testid="saved-panel">
      <h2 className="pr-14 text-base font-semibold md:pr-10 text-fg">Saxlanılanlar</h2>
      {items.length === 0 ? (
        <p className="text-sm text-fg-muted">
          Hələ yer saxlamamısınız. Bal kartında «Saxla» düyməsini basın. Siyahı yalnız bu brauzerdə saxlanılır.
        </p>
      ) : (
        <ul className="divide-y divide-border">
          {items.map((it) => (
            <Row key={it.id} item={it} onOpen={onOpen} />
          ))}
        </ul>
      )}
    </div>
  );
}

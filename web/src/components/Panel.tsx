"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { MOBILE_QUERY, useMedia } from "@/lib/useMedia";

export type Snap = "peek" | "half" | "full";
const ORDER: Snap[] = ["peek", "half", "full"];
const PEEK_PX = 168;
const CLOSE_PX = 80;
const SNAP_LABEL: Record<Snap, string> = { peek: "kiçik", half: "yarım", full: "tam" };

function snapHeights(): Record<Snap, number> {
  const vh = window.visualViewport?.height ?? window.innerHeight;
  const header = document.querySelector("[data-app-header]")?.getBoundingClientRect().bottom ?? 64;
  const top = header + 8;
  return { peek: Math.min(PEEK_PX, vh * 0.35), half: Math.round(vh * 0.55), full: Math.max(vh - top, vh * 0.6) };
}

function BottomSheet({
  label,
  onClose,
  initial,
  halfSeq = 0,
  children,
  testId,
}: {
  label: string;
  onClose: () => void;
  initial: Snap;
  halfSeq?: number;
  children: React.ReactNode;
  testId?: string;
}) {
  const [snap, setSnap] = useState<Snap>(initial);
  const [seenHalf, setSeenHalf] = useState(halfSeq);
  if (seenHalf !== halfSeq) {
    setSeenHalf(halfSeq);
    setSnap("half");
  }
  const [drag, setDrag] = useState<number | null>(null);
  const [heights, setHeights] = useState<Record<Snap, number> | null>(() => (typeof window === "undefined" ? null : snapHeights()));
  const start = useRef<{ y: number; h: number; t: number } | null>(null);
  const last = useRef<{ y: number; t: number } | null>(null);

  useEffect(() => {
    const update = () => setHeights(snapHeights());
    const vv = window.visualViewport;
    window.addEventListener("resize", update);
    vv?.addEventListener("resize", update);
    return () => {
      window.removeEventListener("resize", update);
      vv?.removeEventListener("resize", update);
    };
  }, []);

  const h = heights ? (drag ?? heights[snap]) : 0;

  const onPointerDown = (e: React.PointerEvent) => {
    if (!heights) return;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    start.current = { y: e.clientY, h: heights[snap], t: e.timeStamp };
    last.current = { y: e.clientY, t: e.timeStamp };
  };
  const onPointerMove = (e: React.PointerEvent) => {
    if (!start.current || !heights) return;
    const next = Math.max(0, Math.min(heights.full, start.current.h + (start.current.y - e.clientY)));
    last.current = { y: e.clientY, t: e.timeStamp };
    if (Math.abs(start.current.y - e.clientY) > 4) setDrag(next);
  };
  const finish = useCallback(
    (e: React.PointerEvent) => {
      const s = start.current;
      start.current = null;
      if (!s || !heights) return;
      const moved = Math.abs(s.y - e.clientY);
      if (moved <= 4) {
        setDrag(null);
        const i = ORDER.indexOf(snap);
        setSnap(ORDER[(i + 1) % ORDER.length]);
        return;
      }
      const cur = Math.max(0, s.h + (s.y - e.clientY));
      const dt = Math.max(1, e.timeStamp - (last.current?.t ?? s.t));
      const v = ((last.current?.y ?? e.clientY) - e.clientY) / dt;
      setDrag(null);
      if (cur < heights.peek - CLOSE_PX || (v < -1.2 && snap === "peek")) {
        onClose();
        return;
      }
      const projected = cur + v * 180;
      let best: Snap = "peek";
      for (const k of ORDER) if (Math.abs(heights[k] - projected) < Math.abs(heights[best] - projected)) best = k;
      setSnap(best);
    },
    [heights, snap, onClose],
  );

  const onKeyDown = (e: React.KeyboardEvent) => {
    const i = ORDER.indexOf(snap);
    if (e.key === "ArrowUp") {
      e.preventDefault();
      setSnap(ORDER[Math.min(ORDER.length - 1, i + 1)]);
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      if (i === 0) onClose();
      else setSnap(ORDER[i - 1]);
    } else if (e.key === "Escape") {
      e.preventDefault();
      onClose();
    }
  };

  return (
    <section
      aria-label={label}
      className={`sheet fixed inset-x-0 bottom-0 z-(--z-panel) flex flex-col rounded-t-2xl border-t border-border bg-surface shadow-xl ${drag === null ? "sheet-anim" : ""}`}
      style={{ height: heights ? h : undefined, visibility: heights ? "visible" : "hidden" }}
      data-testid={testId}
      data-snap={snap}
      data-sheet="1"
      onKeyDown={(e) => {
        if (e.key === "Escape") onClose();
      }}
    >
      <button
        type="button"
        className="sheet-handle flex h-11 w-full shrink-0 cursor-grab touch-none items-center justify-center active:cursor-grabbing"
        aria-label={`${label}: hündürlük ${SNAP_LABEL[snap]}. Dəyişmək üçün toxunun və ya sürüşdürün, yuxarı/aşağı oxlar`}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={finish}
        onPointerCancel={() => {
          start.current = null;
          setDrag(null);
        }}
        onKeyDown={onKeyDown}
        data-testid="sheet-handle"
      >
        <span className="h-1 w-10 rounded-full bg-border-strong" aria-hidden="true" />
      </button>
      <div className={`sheet-body min-h-0 flex-1 px-4 ${snap === "peek" && drag === null ? "overflow-hidden" : "overflow-y-auto overscroll-contain"}`}>
        {children}
      </div>
    </section>
  );
}

export default function Panel({
  label,
  onClose,
  desktopClassName,
  initialSnap = "half",
  halfSeq,
  closeLabel,
  children,
  testId,
}: {
  label: string;
  onClose: () => void;
  desktopClassName: string;
  initialSnap?: Snap;
  halfSeq?: number;
  closeLabel: string;
  children: React.ReactNode;
  testId?: string;
}) {
  const mobile = useMedia(MOBILE_QUERY);
  const close = (
    <button type="button" onClick={onClose} className="btn btn-ghost btn-icon absolute top-2 right-2 z-1" aria-label={closeLabel} data-testid="panel-close">
      <svg viewBox="0 0 24 24" className="h-5 w-5" aria-hidden="true">
        <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      </svg>
    </button>
  );
  if (mobile) {
    return (
      <BottomSheet label={label} onClose={onClose} initial={initialSnap} halfSeq={halfSeq} testId={testId}>
        <div className="relative pb-[calc(var(--safe-bottom)+16px)]">
          {close}
          {children}
        </div>
      </BottomSheet>
    );
  }
  return (
    <aside
      aria-label={label}
      className={`absolute z-(--z-panel) max-h-[calc(100dvh-6rem)] overflow-y-auto overscroll-contain rounded-2xl border border-border bg-surface p-4 shadow-xl ${desktopClassName}`}
      data-testid={testId}
      onKeyDown={(e) => {
        if (e.key === "Escape" && !(e.target instanceof HTMLInputElement)) onClose();
      }}
    >
      {close}
      {children}
    </aside>
  );
}

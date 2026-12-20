"use client";

import { useId, useRef } from "react";

const HIDE_DELAY_MS = 200;

export default function InfoPopover({
  label,
  title,
  children,
  trigger,
  triggerClassName,
  testId,
}: {
  label: string;
  title?: string;
  children: React.ReactNode;
  trigger?: React.ReactNode;
  triggerClassName?: string;
  testId?: string;
}) {
  const id = useId();
  const btn = useRef<HTMLButtonElement>(null);
  const pop = useRef<HTMLDivElement>(null);
  const hideTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const hoverOpened = useRef(false);
  const cancelHide = () => {
    if (hideTimer.current) clearTimeout(hideTimer.current);
    hideTimer.current = null;
  };
  const scheduleHide = () => {
    if (!hoverOpened.current) return;
    cancelHide();
    hideTimer.current = setTimeout(() => {
      hoverOpened.current = false;
      pop.current?.hidePopover?.();
    }, HIDE_DELAY_MS);
  };
  const place = () => {
    const b = btn.current;
    const p = pop.current;
    if (!b || !p) return;
    const r = b.getBoundingClientRect();
    const w = Math.min(320, window.innerWidth - 16);
    p.style.width = `${w}px`;
    const left = Math.max(8, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 8));
    const below = r.bottom + 8;
    const h = p.offsetHeight;
    const top = below + h > window.innerHeight - 8 ? Math.max(8, r.top - h - 8) : below;
    p.style.left = `${left}px`;
    p.style.top = `${top}px`;
  };
  return (
    <>
      <button
        ref={btn}
        type="button"
        popoverTarget={id}
        popoverTargetAction="show"
        onClick={() => {
          hoverOpened.current = false;
          cancelHide();
        }}
        aria-label={label}
        className={
          triggerClassName ??
          "hit-44 inline-flex h-7 w-7 items-center justify-center rounded-full text-fg-subtle hover:bg-surface-2 hover:text-fg"
        }
        onPointerEnter={(e) => {
          if (e.pointerType !== "mouse") return;
          cancelHide();
          if (!pop.current?.matches(":popover-open")) {
            hoverOpened.current = true;
            pop.current?.showPopover?.();
          }
        }}
        onPointerLeave={(e) => {
          if (e.pointerType === "mouse") scheduleHide();
        }}
        data-testid={testId}
      >
        {trigger ?? (
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 11v5M12 8h.01" />
          </svg>
        )}
      </button>
      <div
        ref={pop}
        id={id}
        popover="auto"
        role="tooltip"
        onPointerEnter={cancelHide}
        onPointerLeave={scheduleHide}
        onToggle={(e) => {
          if ((e as unknown as ToggleEvent).newState === "open") place();
        }}
        className="info-pop m-0 rounded-xl border border-border bg-surface p-3 text-left text-sm text-fg shadow-xl"
        data-testid={testId ? `${testId}-pop` : undefined}
      >
        {title && <p className="mb-1 font-semibold">{title}</p>}
        <div className="space-y-1 text-fg-muted">{children}</div>
      </div>
    </>
  );
}

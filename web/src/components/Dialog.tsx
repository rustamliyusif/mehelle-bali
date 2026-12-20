"use client";

import { useEffect, useId, useRef } from "react";

export default function Dialog({
  open,
  onClose,
  title,
  children,
  className = "",
  testId,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  className?: string;
  testId?: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) {
      d.showModal();
      d.querySelector<HTMLElement>("[data-autofocus]")?.focus();
    }
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
      className={`dialog m-auto w-[calc(100%-2rem)] max-w-md rounded-2xl border border-border bg-surface p-0 text-fg shadow-xl ${className}`}
      data-testid={testId}
    >
      {open && (
        <div className="relative p-6">
          <h2 id={titleId} className="pr-10 text-lg font-bold text-fg">
            {title}
          </h2>
          <button type="button" onClick={onClose} aria-label="Bağla" className="btn btn-ghost btn-icon absolute top-3 right-3">
            <svg viewBox="0 0 24 24" className="h-5 w-5" aria-hidden="true">
              <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
          </button>
          <div className="mt-3">{children}</div>
        </div>
      )}
    </dialog>
  );
}

"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";

export type ToastKind = "info" | "success" | "error";

export interface ToastInput {
  text: string;
  kind?: ToastKind;
  action?: { label: string; onClick: () => void };
  duration?: number;
}

interface Toast extends ToastInput {
  id: number;
  kind: ToastKind;
}

const ToastContext = createContext<((t: ToastInput) => void) | null>(null);

export function useToast() {
  const c = useContext(ToastContext);
  if (!c) throw new Error("ToastProvider yoxdur");
  return c;
}

function ToastItem({ t, onClose }: { t: Toast; onClose: () => void }) {
  useEffect(() => {
    const ms = t.duration ?? (t.kind === "error" ? 8000 : 3500);
    const timer = setTimeout(onClose, ms);
    return () => clearTimeout(timer);
  }, [t, onClose]);
  const tone =
    t.kind === "error"
      ? "border-danger text-fg"
      : t.kind === "success"
        ? "border-success text-fg"
        : "border-border text-fg";
  return (
    <div
      className={`toast-in pointer-events-auto flex min-h-11 w-full max-w-sm items-center gap-3 rounded-xl border-l-4 bg-surface px-4 py-2 text-sm shadow-lg ${tone}`}
      data-testid="toast"
      data-kind={t.kind}
    >
      <span className="flex-1">{t.text}</span>
      {t.action && (
        <button
          type="button"
          className="hit-44 min-h-9 rounded-lg px-2 text-sm font-semibold text-accent hover:bg-surface-2"
          onClick={() => {
            t.action!.onClick();
            onClose();
          }}
        >
          {t.action.label}
        </button>
      )}
      <button type="button" aria-label="Bildirişi bağla" className="hit-44 flex h-9 w-9 items-center justify-center rounded-lg text-fg-muted hover:bg-surface-2 hover:text-fg" onClick={onClose}>
        <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
          <path d="M6 6l12 12M18 6 6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        </svg>
      </button>
    </div>
  );
}

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const seq = useRef(0);
  const push = useCallback((t: ToastInput) => {
    seq.current += 1;
    const id = seq.current;
    setToasts((all) => [...all.filter((x) => x.text !== t.text).slice(-2), { ...t, id, kind: t.kind ?? "info" }]);
  }, []);
  const close = useCallback((id: number) => setToasts((all) => all.filter((x) => x.id !== id)), []);
  const polite = useMemo(() => toasts.filter((t) => t.kind !== "error"), [toasts]);
  const assertive = useMemo(() => toasts.filter((t) => t.kind === "error"), [toasts]);
  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="toast-region pointer-events-none fixed inset-x-0 z-(--z-toast) flex flex-col items-center gap-2 px-3">
        <div role="status" aria-live="polite" className="flex w-full flex-col items-center gap-2">
          {polite.map((t) => (
            <ToastItem key={t.id} t={t} onClose={() => close(t.id)} />
          ))}
        </div>
        <div role="alert" aria-live="assertive" className="flex w-full flex-col items-center gap-2">
          {assertive.map((t) => (
            <ToastItem key={t.id} t={t} onClose={() => close(t.id)} />
          ))}
        </div>
      </div>
    </ToastContext.Provider>
  );
}

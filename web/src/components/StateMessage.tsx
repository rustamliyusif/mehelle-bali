export type StateKind = "network" | "outside" | "nonresidential" | "server" | "empty";

const ICONS: Record<StateKind, React.ReactNode> = {
  network: <path d="M2 8.5a15 15 0 0 1 20 0M5 12a10 10 0 0 1 14 0M8.5 15.5a5 5 0 0 1 7 0M12 19h.01M3 3l18 18" />,
  server: <path d="M4 5h16v6H4zM4 13h16v6H4zM8 8h.01M8 16h.01" />,
  outside: <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11zM9.5 7.5l5 5M14.5 7.5l-5 5" />,
  nonresidential: <path d="M3 21h18M5 21V9l7-5 7 5v12M10 21v-5h4v5M8 8l8 8" />,
  empty: <path d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3" />,
};

export default function StateMessage({
  kind,
  title,
  body,
  onRetry,
  retryLabel = "Yenidən cəhd et",
  children,
}: {
  kind: StateKind;
  title: string;
  body?: string;
  onRetry?: () => void;
  retryLabel?: string;
  children?: React.ReactNode;
}) {
  const tone = kind === "network" || kind === "server" ? "text-danger" : "text-fg-muted";
  return (
    <div className="flex flex-col items-start gap-3 rounded-xl bg-surface-2 p-4" data-testid={`state-${kind}`} role={kind === "network" || kind === "server" ? "alert" : undefined}>
      <div className="flex items-start gap-3">
        <svg viewBox="0 0 24 24" className={`mt-1 h-5 w-5 shrink-0 ${tone}`} aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          {ICONS[kind]}
        </svg>
        <div className="space-y-1">
          <p className="text-sm font-semibold text-fg">{title}</p>
          {body && <p className="text-sm text-fg-muted">{body}</p>}
        </div>
      </div>
      {children}
      {onRetry && (
        <button type="button" onClick={onRetry} className="btn btn-secondary" data-testid="retry">
          {retryLabel}
        </button>
      )}
    </div>
  );
}

export function networkMessage(e: unknown): { kind: StateKind; title: string; body: string } {
  const status = (e as { status?: number | null })?.status ?? null;
  if (typeof navigator !== "undefined" && !navigator.onLine) {
    return { kind: "network", title: "İnternet bağlantısı yoxdur", body: "Bağlantını yoxlayın və yenidən cəhd edin." };
  }
  if (status && status >= 500) {
    return { kind: "server", title: "Server xətası", body: "Server sorğunu emal edə bilmədi. Bir az sonra yenidən cəhd edin." };
  }
  return { kind: "network", title: "Serverə qoşulmaq alınmadı", body: "Şəbəkə xətası baş verdi. Bağlantını yoxlayıb yenidən cəhd edin." };
}

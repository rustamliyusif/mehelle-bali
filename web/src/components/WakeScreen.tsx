"use client";

import { useEffect, useRef, useState } from "react";

export const WAKE_EXPECTED_MS = 50000;

export default function WakeScreen({ waking }: { waking: boolean }) {
  const since = useRef(0);
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    if (!since.current) since.current = performance.now();
    if (!waking) return;
    const t = setInterval(() => setElapsed(performance.now() - since.current), 250);
    return () => clearInterval(t);
  }, [waking]);
  const progress = Math.min(95, Math.round((elapsed / WAKE_EXPECTED_MS) * 100));
  const left = Math.max(0, Math.ceil((WAKE_EXPECTED_MS - elapsed) / 1000));
  return (
    <div className="flex h-dvh w-full flex-col items-center justify-center gap-4 bg-bg px-6 text-center" data-testid={waking ? "wake-screen" : "config-loading"}>
      <div className="flex items-center gap-2 text-lg font-bold text-fg">
        <svg viewBox="0 0 24 24" className="h-6 w-6 text-accent" aria-hidden="true">
          <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="currentColor" />
        </svg>
        Məhəllə Balı
      </div>
      {waking ? (
        <div className="w-full max-w-sm space-y-3" aria-live="polite">
          <p className="text-base font-semibold text-fg">Server oyanır, bir dəqiqəyə hazır olacaq</p>
          <p className="text-sm text-fg-muted">Pulsuz serverimiz istifadə olunmayanda yatır. İlk açılış ~50 saniyə çəkə bilər, sonra hər şey sürətli işləyir.</p>
          <div
            className="h-2 w-full overflow-hidden rounded-full bg-surface-3"
            role="progressbar"
            aria-label="Serverin oyanması"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progress}
          >
            <div className="h-full rounded-full bg-accent transition-[width] duration-(--dur-slow)" style={{ width: `${progress}%` }} />
          </div>
          <p className="tnum text-xs text-fg-subtle">{left > 0 ? `Təxminən ${left} saniyə` : "Az qalıb…"}</p>
        </div>
      ) : (
        <div className="flex items-center gap-2 text-sm text-fg-muted" role="status">
          <span className="spinner" aria-hidden="true" />
          Xəritə yüklənir…
        </div>
      )}
    </div>
  );
}

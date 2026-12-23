"use client";

export type MapFailure = "webgl" | "load";

const TEXT: Record<MapFailure, { title: string; body: string }> = {
  webgl: {
    title: "Xəritəni göstərmək mümkün deyil",
    body: "Brauzerinizdə WebGL2 söndürülüb və ya dəstəklənmir, xəritə isə onsuz çəkilmir. Brauzerin parametrlərində aparat sürətləndirməsini (hardware acceleration) yandırın, brauzeri yeniləyin və ya başqa brauzer sınayın.",
  },
  load: {
    title: "Xəritə yüklənmədi",
    body: "Xəritə faylları açılmadı. İnternet bağlantısını yoxlayıb səhifəni yeniləyin.",
  },
};

export default function MapFallback({ reason, onLocate, locating }: { reason: MapFailure; onLocate: () => void; locating: boolean }) {
  const t = TEXT[reason];
  return (
    <div className="absolute inset-0 overflow-y-auto bg-surface-2" data-testid="map-fallback" data-reason={reason}>
      <div className="mx-auto flex min-h-full max-w-md flex-col items-center justify-center gap-4 px-6 pt-76 pb-24 text-center md:pt-48">
        <svg viewBox="0 0 24 24" className="h-12 w-12 text-fg-subtle" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M9 4 3 6.5v13L9 17l6 2.5 6-2.5V4l-6 2.5zM9 4v13M15 6.5v13M2 2l20 20" />
        </svg>
        <div role="status" className="space-y-2">
          <p className="text-lg font-semibold text-fg">{t.title}</p>
          <p className="text-sm text-fg-muted">{t.body}</p>
          <p className="text-sm font-medium text-fg">Axtarış, bal kartı və müqayisə işləyir: yuxarıdakı xanaya ünvan, metro və ya məhəllə adı yazın.</p>
        </div>
        <div className="flex flex-wrap justify-center gap-2">
          <button type="button" className="btn btn-primary" onClick={onLocate} disabled={locating} aria-busy={locating}>
            Mənim yerim
          </button>
          <button type="button" className="btn btn-secondary" onClick={() => window.location.reload()}>
            Səhifəni yenilə
          </button>
        </div>
      </div>
    </div>
  );
}

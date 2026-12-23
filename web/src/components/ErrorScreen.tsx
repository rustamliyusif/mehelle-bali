"use client";

export default function ErrorScreen({ onRetry }: { onRetry: () => void }) {
  return (
    <main id="main" className="mx-auto flex min-h-dvh w-full max-w-xl flex-col items-center justify-center gap-5 px-4 py-16 text-center" data-testid="error-page">
      <svg viewBox="0 0 24 24" className="h-16 w-16 text-accent" aria-hidden="true">
        <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M12 7.5v5.5M12 16.2v.1" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
      <h1 className="text-3xl font-bold text-fg">Səhifə açılmadı</h1>
      <p className="text-base text-fg-muted" role="alert">
        Gözlənilməz xəta baş verdi. Yenidən cəhd edin, kömək etməsə, ana səhifəni açın.
      </p>
      <div className="flex flex-wrap justify-center gap-3">
        <button type="button" className="btn btn-primary" onClick={onRetry}>
          Yenidən cəhd et
        </button>
        <button type="button" className="btn btn-secondary" onClick={() => window.location.replace("/")}>
          Ana səhifə
        </button>
      </div>
    </main>
  );
}

import Link from "next/link";

export default function AppShell() {
  return (
    <div className="relative h-dvh w-full overflow-hidden bg-bg" data-testid="config-loading" aria-busy="true">
      <div className="skeleton absolute inset-0 rounded-none opacity-40" aria-hidden="true" />
      <div className="safe-top absolute inset-x-0 top-0 flex flex-col gap-2 p-3 md:flex-row md:items-start md:p-4">
        <div className="flex items-center gap-2 md:min-w-0 md:max-w-[30rem] md:flex-1">
          <Link href="/haqqinda" className="hidden h-11 shrink-0 items-center gap-2 rounded-xl bg-surface px-3 text-sm font-bold text-fg shadow-md sm:flex">
            <svg viewBox="0 0 24 24" className="h-4 w-4 text-accent" aria-hidden="true">
              <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="currentColor" />
            </svg>
            <span className="md:max-xl:sr-only">Məhəllə Balı</span>
          </Link>
          <div className="relative flex h-11 w-full items-center rounded-xl border border-border-strong bg-surface pr-12 pl-10 text-base text-fg-subtle shadow-md">
            <svg viewBox="0 0 24 24" className="absolute top-1/2 left-3 h-5 w-5 -translate-y-1/2 text-fg-subtle" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3" />
            </svg>
            <span className="truncate">Ünvan, metro, məhəllə axtar…</span>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-2" aria-hidden="true">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-11 w-11 rounded-xl bg-surface shadow-md xl:w-28" />
          ))}
        </div>
      </div>
      <div className="absolute inset-0 flex items-center justify-center gap-2 text-sm text-fg-muted" role="status">
        <span className="spinner" aria-hidden="true" />
        Xəritə yüklənir…
      </div>
    </div>
  );
}

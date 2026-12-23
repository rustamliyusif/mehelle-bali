import Link from "next/link";

export default function PageHeader() {
  return (
    <header className="sticky top-0 z-(--z-header) border-b border-border bg-surface/95 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">
        <Link href="/" prefetch={false} className="flex min-h-11 items-center gap-2 font-bold text-fg">
          <svg viewBox="0 0 24 24" className="h-5 w-5 text-accent" aria-hidden="true">
            <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="currentColor" />
          </svg>
          Məhəllə Balı
        </Link>
        <Link href="/" prefetch={false} className="btn btn-secondary btn-sm">
          Xəritəyə qayıt
        </Link>
      </div>
    </header>
  );
}

import type { Metadata } from "next";
import Link from "next/link";
import Footer from "@/components/Footer";

export const metadata: Metadata = {
  title: "Səhifə tapılmadı",
  robots: { index: false },
};

export default function NotFound() {
  return (
    <div className="flex min-h-dvh flex-col bg-bg">
      <main id="main" className="mx-auto flex w-full max-w-xl flex-1 flex-col items-center justify-center gap-5 px-4 py-16 text-center" data-testid="not-found">
        <svg viewBox="0 0 24 24" className="h-16 w-16 text-accent" aria-hidden="true">
          <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
          <text x="12" y="15.5" textAnchor="middle" fontSize="7" fontWeight="700" fill="currentColor">
            404
          </text>
        </svg>
        <h1 className="text-3xl font-bold text-fg">Səhifə tapılmadı</h1>
        <p className="text-base text-fg-muted">Axtardığınız səhifə yoxdur və ya köçürülüb. Xəritəyə qayıdıb ünvan axtara və ya istənilən nöqtəyə klik edə bilərsiniz.</p>
        <div className="flex flex-wrap justify-center gap-3">
          <Link href="/" className="btn btn-primary">
            Xəritəyə qayıt
          </Link>
          <Link href="/haqqinda" className="btn btn-secondary">
            Haqqında
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}

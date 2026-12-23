import Link from "next/link";
import { AUTHOR } from "@/lib/site";

const LINKS = [
  { href: "/mehelle", label: "Məhəllələr" },
  { href: "/haqqinda", label: "Haqqında" },
  { href: "/haqqinda#sources", label: "Data mənbələri" },
];

export default function Footer({ compact = false, className = "" }: { compact?: boolean; className?: string }) {
  if (compact) {
    return (
      <footer className={`flex items-center gap-1 rounded-lg border border-border bg-surface px-1 text-xs text-fg-muted shadow-sm ${className}`} data-testid="footer">
        {LINKS.map((l) => (
          <Link key={l.href} href={l.href} className="footer-link">
            {l.label}
          </Link>
        ))}
        <span className="px-1.5">© {AUTHOR}</span>
      </footer>
    );
  }
  return (
    <footer className={`border-t border-border bg-surface ${className}`} data-testid="footer">
      <div className="mx-auto flex max-w-3xl flex-wrap items-center justify-between gap-3 px-4 py-6 text-sm text-fg-muted">
        <nav aria-label="Alt menyu" className="flex flex-wrap gap-1">
          <Link href="/" className="footer-link">
            Xəritə
          </Link>
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} className="footer-link">
              {l.label}
            </Link>
          ))}
        </nav>
        <p>
          © {AUTHOR} · Xəritə datası © OpenStreetMap contributors
        </p>
      </div>
    </footer>
  );
}

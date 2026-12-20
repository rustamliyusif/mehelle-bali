import type { KindKey } from "@/lib/search";

const PATHS: Record<KindKey | "recent", React.ReactNode> = {
  rayon: <path d="M4 6l5-2 6 2 5-2v14l-5 2-6-2-5 2zM9 4v14M15 6v14" />,
  metro: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M7.5 16V8.5L12 13l4.5-4.5V16" />
    </>
  ),
  place: <path d="M3 21h18M5 21V10l4-3 4 3v11M13 21V6l3-2 3 2v15M8 14h2M8 17h2M16 10h1M16 14h1" />,
  street: <path d="M7 21 10 3M17 21 14 3M12 6v2M12 11v2M12 16v2" />,
  poi: <path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11zM12 7.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z" />,
  address: <path d="M3 11 12 4l9 7M5 10v10h14V10M10 20v-5h4v5" />,
  recent: <path d="M12 7v5l3 2M3.5 12a8.5 8.5 0 1 0 2.5-6M3 4v4h4" />,
};

export default function KindIcon({ kind, className = "h-4 w-4" }: { kind: KindKey | "recent"; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[kind]}
    </svg>
  );
}

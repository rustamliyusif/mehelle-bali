"use client";

import { useTheme, type ThemePref } from "@/lib/theme";

const OPTIONS: { value: ThemePref; label: string; icon: React.ReactNode }[] = [
  {
    value: "system",
    label: "Sistem",
    icon: (
      <path d="M4 5h16v11H4zM9 20h6M12 16v4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    ),
  },
  {
    value: "light",
    label: "Açıq",
    icon: (
      <g fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
      </g>
    ),
  },
  {
    value: "dark",
    label: "Tünd",
    icon: <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />,
  },
];

export default function ThemeSwitcher({ className = "" }: { className?: string }) {
  const { pref, setPref } = useTheme();
  return (
    <div
      role="radiogroup"
      aria-label="Tema"
      className={`flex h-11 items-center gap-1 rounded-xl border border-border bg-surface p-1 shadow-md ${className}`}
      data-testid="theme-switcher"
    >
      {OPTIONS.map((o) => {
        const on = pref === o.value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={on}
            aria-label={`Tema: ${o.label}`}
            title={o.label}
            onClick={() => setPref(o.value)}
            data-testid={`theme-${o.value}`}
            className={`flex h-9 min-w-9 items-center justify-center rounded-lg px-2 ${on ? "bg-accent text-accent-fg" : "text-fg-muted hover:bg-surface-2 hover:text-fg"}`}
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden="true">
              {o.icon}
            </svg>
          </button>
        );
      })}
    </div>
  );
}

"use client";

import type { Basemap } from "@/lib/basemap";

const OPTIONS: { value: Basemap; label: string; icon: React.ReactNode }[] = [
  {
    value: "map",
    label: "Xəritə",
    icon: <path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2zM9 4v14M15 6v14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />,
  },
  {
    value: "sat",
    label: "Peyk",
    icon: (
      <g fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="m13 7 4-4 4 4-4 4zM3 17l4-4 4 4-4 4zM9.5 9.5l5 5" />
        <path d="M15 21a6 6 0 0 0 6-6" />
      </g>
    ),
  },
];

export default function BasemapSwitch({ value, onChange, className = "" }: { value: Basemap; onChange: (b: Basemap) => void; className?: string }) {
  return (
    <div
      role="radiogroup"
      aria-label="Xəritə fonu"
      className={`flex items-center rounded-xl border border-border bg-surface p-0.5 shadow-md max-md:flex-col ${className}`}
      data-testid="basemap-switch"
    >
      {OPTIONS.map((o) => {
        const on = value === o.value;
        return (
          <button
            key={o.value}
            type="button"
            role="radio"
            aria-checked={on}
            aria-label={`Fon: ${o.label}`}
            title={`${o.label} (B)`}
            onClick={() => onChange(o.value)}
            data-testid={`basemap-${o.value}`}
            className={`flex h-11 min-w-11 items-center justify-center gap-1.5 rounded-lg px-2.5 text-sm font-semibold md:h-9 md:px-3 ${on ? "bg-accent text-accent-fg" : "text-fg-muted hover:bg-surface-2 hover:text-fg"}`}
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" aria-hidden="true">
              {o.icon}
            </svg>
            <span className="max-md:sr-only">{o.label}</span>
          </button>
        );
      })}
    </div>
  );
}

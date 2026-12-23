"use client";

import Dialog from "./Dialog";
import { satelliteAvailable } from "@/lib/basemap";

const GROUPS: { title: string; items: { keys: string[]; label: string }[] }[] = [
  {
    title: "Ümumi",
    items: [
      { keys: ["/"], label: "Axtarışa fokus" },
      { keys: ["?"], label: "Bu siyahını aç" },
      { keys: ["Esc"], label: "Pəncərəni, siyahını və ya paneli bağla" },
    ],
  },
  {
    title: "Xəritə",
    items: [
      { keys: ["H"], label: "Hexagon qatını göstər / gizlət" },
      { keys: ["F"], label: "Mənə uyğun yer tap" },
      { keys: ["W"], label: "Çəkilər paneli" },
      { keys: ["C"], label: "Müqayisə rejimi" },
      { keys: ["S"], label: "Saxlanılanlar" },
      ...(satelliteAvailable ? [{ keys: ["B"], label: "Fon: Xəritə / Peyk" }] : []),
      { keys: ["L"], label: "Mənim yerim" },
      { keys: ["Enter"], label: "Xəritə fokusdadırsa, mərkəzdəki nöqtəni seç" },
      { keys: ["+", "−"], label: "Yaxınlaşdır / uzaqlaşdır" },
      { keys: ["←", "↑", "→", "↓"], label: "Xəritəni sürüşdür" },
    ],
  },
  {
    title: "Axtarış",
    items: [
      { keys: ["↑", "↓"], label: "Nəticələr arasında seçim" },
      { keys: ["Enter"], label: "Seçilmiş nəticəyə get" },
      { keys: ["Delete"], label: "Seçilmiş son axtarışı sil" },
    ],
  },
];

export default function ShortcutsDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <Dialog open={open} onClose={onClose} title="Klaviatura qısayolları" testId="shortcuts" className="max-h-[85dvh] overflow-y-auto">
      <div className="space-y-4">
        {GROUPS.map((g) => (
          <section key={g.title} aria-label={g.title}>
            <h3 className="mb-1.5 text-xs font-semibold tracking-wide text-fg-subtle uppercase">{g.title}</h3>
            <dl className="divide-y divide-border">
              {g.items.map((it) => (
                <div key={it.label} className="flex items-center justify-between gap-3 py-1.5">
                  <dt className="text-sm text-fg">{it.label}</dt>
                  <dd className="flex shrink-0 gap-1">
                    {it.keys.map((k) => (
                      <kbd key={k} className="kbd">
                        {k}
                      </kbd>
                    ))}
                  </dd>
                </div>
              ))}
            </dl>
          </section>
        ))}
      </div>
      <button type="button" className="btn btn-primary mt-5 w-full" onClick={onClose}>
        Bağla
      </button>
    </Dialog>
  );
}

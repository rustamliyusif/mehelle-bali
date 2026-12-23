"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Dialog from "./Dialog";

const STEPS = [
  {
    title: "Ünvan axtar və ya xəritəyə klik et",
    body: "Yuxarıdakı axtarışa rayon, metro, məhəllə və ya küçə adı yaz. Ya da xəritədə istənilən nöqtəyə toxun.",
    icon: <path d="M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-4.3-4.3" />,
  },
  {
    title: "Balı və onun səbəbini gör",
    body: "Hər ünvan 0–100 arası bal alır. Kartda nəqliyyat, təhsil, gündəlik ehtiyac, yaşıllıq, səs-küy və istilik ayrıca göstərilir: məsələn, «metroya 7 dəq piyada».",
    icon: <path d="M12 3a9 9 0 1 0 9 9M12 3v9h9" />,
  },
  {
    title: "Özünə uyğunlaşdır və müqayisə et",
    body: "«Çəkilər» panelində sənin üçün vacib olanı artır (ailə, avtomobilsiz, sakit həyat). «Müqayisə et» ilə 3 yerə qədər ünvanı yan-yana qoy.",
    icon: <path d="M4 7h10M18 7h2M4 17h4M12 17h8M16 5v4M10 15v4" />,
  },
];

export default function Onboarding({ open, onClose, onShown }: { open: boolean; onClose: () => void; onShown: () => () => void }) {
  const [step, setStep] = useState(0);
  useEffect(() => onShown(), [onShown]);
  const s = STEPS[step];
  const last = step === STEPS.length - 1;
  return (
    <Dialog open={open} onClose={onClose} title="Məhəllə Balına xoş gəldin" testId="onboarding">
      <div className="space-y-4">
        <div className="flex gap-4" aria-live="polite">
          <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-accent-soft text-accent-soft-fg">
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              {s.icon}
            </svg>
          </div>
          <div className="space-y-1">
            <p className="text-xs font-semibold tracking-wide text-fg-subtle uppercase">
              Addım {step + 1} / {STEPS.length}
            </p>
            <p className="text-base font-semibold text-fg">{s.title}</p>
            <p className="text-sm text-fg-muted">{s.body}</p>
            {last && (
              <Link href="/haqqinda" className="inline-block pt-1 text-sm font-medium text-fg underline underline-offset-2">
                Bal necə hesablanır?
              </Link>
            )}
          </div>
        </div>
        <div className="flex items-center justify-between gap-2">
          <div className="flex gap-2" aria-hidden="true">
            {STEPS.map((_, i) => (
              <span key={i} className={`h-2 rounded-full transition-all duration-(--dur-base) ${i === step ? "w-6 bg-accent" : "w-2 bg-border"}`} />
            ))}
          </div>
          <div className="flex gap-2">
            {!last && (
              <button type="button" className="btn btn-ghost" onClick={onClose} data-testid="onboarding-skip">
                Keç
              </button>
            )}
            {step > 0 && (
              <button type="button" className="btn btn-secondary" onClick={() => setStep(step - 1)}>
                Geri
              </button>
            )}
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => (last ? onClose() : setStep(step + 1))}
              data-testid="onboarding-next"
              data-autofocus
            >
              {last ? "Başla" : "Növbəti"}
            </button>
          </div>
        </div>
      </div>
    </Dialog>
  );
}

import type { Metadata } from "next";
import Footer from "@/components/Footer";
import MehelleList from "@/components/mehelle/MehelleList";
import { Breadcrumbs } from "@/components/mehelle/parts";
import PageHeader from "@/components/PageHeader";
import { AREAS } from "@/lib/coverage";
import { SUMQAYIT_SLUG } from "@/lib/region";
import { formatDate, num } from "@/lib/format";
import { MEHELLE, placesIn } from "@/lib/mehelle/data";
import { percent } from "@/lib/mehelle/text";

const row = ({ slug, label, score }: { slug: string; label: string; score: number }) => ({ slug, label, score });
const GROUPS = MEHELLE.items.filter((u) => u.kind === "raion").map((u) => ({ raion: row(u), places: placesIn(u.slug).map(row) }));
const PLACES = MEHELLE.items.filter((u) => u.kind === "place").length;
const RAIONS = GROUPS.filter((g) => g.raion.slug !== SUMQAYIT_SLUG).length;
const DESCRIPTION = `${MEHELLE.sumqayit ? `Bakı və Abşeronun ${RAIONS} rayonu, Sumqayıt şəhəri` : `Bakı və Abşeronun ${RAIONS} rayonu`} və ${PLACES} məhəlləsi üzrə orta bal: nəqliyyat, təhsil, gündəlik ehtiyac, yaşıllıq, səs-küy və istilik. Açıq data əsasında.`;
const HEADING = MEHELLE.sumqayit ? `${AREAS} məhəllələri` : "Bakı məhəllələri və rayonları";
const TITLE = `${HEADING}: orta ballar — Məhəllə Balı`;

export const metadata: Metadata = {
  title: { absolute: TITLE },
  description: DESCRIPTION,
  alternates: { canonical: "/mehelle" },
  openGraph: { type: "website", locale: "az_AZ", siteName: "Məhəllə Balı", title: TITLE, description: DESCRIPTION, url: "/mehelle", images: [{ url: "/api/card", width: 1200, height: 630, alt: TITLE }] },
  twitter: { card: "summary_large_image", title: TITLE, description: DESCRIPTION, images: ["/api/card"] },
};

export default function MehelleIndex() {
  return (
    <div className="flex min-h-dvh flex-col bg-bg">
      <PageHeader />
      <main id="main" className="mx-auto w-full max-w-3xl flex-1 space-y-6 px-4 py-6">
        <Breadcrumbs items={[{ href: "/", label: "Xəritə" }, { href: "/mehelle", label: "Məhəllələr" }]} />
        <div className="space-y-3">
          <h1 className="text-3xl font-bold text-fg">{HEADING}</h1>
          <p className="text-base text-fg-muted">
            Hər yerin balı onun yaşayış hexagonlarının orta balıdır. Bakı ortası {Math.round(MEHELLE.city.score)} baldır ({num(MEHELLE.city.cells)} hexagon, 12 rayon).
            {MEHELLE.sumqayit && ` Sumqayıt ortası ${Math.round(MEHELLE.sumqayit.score)} baldır (${num(MEHELLE.sumqayit.cells)} hexagon).`}
          </p>
        </div>
        <MehelleList groups={GROUPS} />
        <p className="border-t border-border pt-4 text-sm text-fg-muted">
          {MEHELLE.skipped} yer üçün səhifə yoxdur, çünki yaşayış hexagonlarının {percent(MEHELLE.max_low_share)}-dən çoxunda data azdır. {MEHELLE.min_cells} hexagondan kiçik yerlər də siyahıya düşmür.
          Həmin ünvanların balı xəritədə görünür. Hesablanıb: {formatDate(MEHELLE.computed_at)}.
        </p>
      </main>
      <Footer />
    </div>
  );
}

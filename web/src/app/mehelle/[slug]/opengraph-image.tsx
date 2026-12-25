import { notFound } from "next/navigation";
import { CARD_SIZE, renderPlaceCard } from "@/lib/cardImage";
import { MEHELLE, raionOf, unitBySlug } from "@/lib/mehelle/data";
import { SUMQAYIT_SLUG } from "@/lib/region";
import { heatMostlyEstimated, versus } from "@/lib/mehelle/text";

export const size = CARD_SIZE;
export const contentType = "image/png";
export const alt = "Məhəllənin orta balı və 6 komponenti";

export function generateStaticParams() {
  return MEHELLE.items.map(({ slug }) => ({ slug }));
}

export default async function Image({ params }: { params: Promise<{ slug: string }> }) {
  const u = unitBySlug((await params).slug);
  if (!u) notFound();
  const text = versus(u, MEHELLE);
  return renderPlaceCard(
    { score: u.score, title: u.label, subtitle: u.slug === SUMQAYIT_SLUG ? "Şəhər üzrə orta bal" : u.kind === "raion" ? "Rayon üzrə orta bal" : `${raionOf(u).label} · orta bal`, note: `${text[0].toLocaleUpperCase("az")}${text.slice(1)}.`, components: u.components, heatEstimated: heatMostlyEstimated(u) },
    MEHELLE.computed_at,
  );
}

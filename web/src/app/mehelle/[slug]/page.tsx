import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import Footer from "@/components/Footer";
import { Breadcrumbs, ScoreTag, UnitList } from "@/components/mehelle/parts";
import PageHeader from "@/components/PageHeader";
import { locative } from "@/lib/az";
import { scoreColor } from "@/lib/colors";
import { formatDate, num } from "@/lib/format";
import { MEHELLE, neighboursOf, placesIn, raionOf, unitBySlug } from "@/lib/mehelle/data";
import { BUS_LINE_SHORT, SUMQAYIT_SLUG } from "@/lib/region";
import { baseOf, borderText, countsText, description, heatText, industryText, intro, metroText, noSideText, partText, reliabilityText, sides, sideText, title, trainText, type Side, type Unit } from "@/lib/mehelle/text";
import { COMPONENT_KEYS, COMPONENT_LABELS } from "@/lib/weights";

export const ensureStatic = "navigation";

export function generateStaticParams() {
  return MEHELLE.items.map(({ slug }) => ({ slug }));
}

export async function generateMetadata({ params }: PageProps<"/mehelle/[slug]">): Promise<Metadata> {
  const u = unitBySlug((await params).slug);
  if (!u) return { title: "Səhifə tapılmadı", robots: { index: false } };
  const text = { title: title(u, raionOf(u).label), description: description(u, MEHELLE) };
  const url = `/mehelle/${u.slug}`;
  return {
    title: { absolute: text.title },
    description: text.description,
    alternates: { canonical: url },
    openGraph: { type: "website", locale: "az_AZ", siteName: "Məhəllə Balı", url, ...text },
    twitter: { card: "summary_large_image", ...text },
  };
}

function mapHref(lat: number, lon: number): string {
  return `/?lat=${lat.toFixed(5)}&lon=${lon.toFixed(5)}`;
}

function Section({ id, heading, children }: { id: string; heading: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={id} className="space-y-3">
      <h2 id={id} className="text-xl font-bold text-fg">
        {heading}
      </h2>
      {children}
    </section>
  );
}

function Components({ u }: { u: Unit }) {
  const base = baseOf(u, MEHELLE);
  return (
    <ul className="space-y-3" data-testid="mehelle-components">
      {COMPONENT_KEYS.map((k, j) => {
        const own = u.components[j];
        const city = base.mean.components[j];
        return (
          <li key={k} data-component={k}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="font-medium text-fg">{COMPONENT_LABELS[k]}</span>
              <span className="tnum text-fg">
                {own === null ? "data yoxdur" : <strong>{Math.round(own)}</strong>}
                {city !== null && <span className="ml-2 text-xs text-fg-muted">{base.name} {Math.round(city)}</span>}
              </span>
            </div>
            <div className="relative mt-1 h-2.5 rounded-full bg-surface-3" aria-hidden="true">
              {own !== null && <div className="h-full rounded-full" style={{ width: `${Math.max(1, own)}%`, background: scoreColor(own) }} />}
              {city !== null && <div className="absolute -top-1 h-4.5 w-0.5 bg-fg" style={{ left: `${city}%` }} />}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

function Sides({ items, from, none, testId }: { items: Side[]; from: string; none: string; testId: string }) {
  if (!items.length) return <p className="text-sm text-fg-muted" data-testid={testId}>{none}</p>;
  return (
    <ul className="list-disc space-y-1 pl-5 text-sm text-fg" data-testid={testId}>
      {items.map((s) => (
        <li key={s.key}>{sideText(s, from)}</li>
      ))}
    </ul>
  );
}

function Extreme({ heading, score, name, href }: { heading: string; score: number; name: string; href: string }) {
  return (
    <Link href={href} prefetch={false} className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3 hover:bg-surface-2">
      <ScoreTag score={score} />
      <span className="min-w-0">
        <span className="block text-xs text-fg-muted">{heading}</span>
        <span className="block text-sm font-medium text-fg">{name}</span>
      </span>
    </Link>
  );
}

export default async function MehellePage({ params }: PageProps<"/mehelle/[slug]">) {
  const u = unitBySlug((await params).slug);
  if (!u) notFound();
  const raion = raionOf(u);
  const isRaion = u.kind === "raion";
  const inside = isRaion ? placesIn(u.slug) : [];
  const near = neighboursOf(u);
  const { strong, weak } = sides(u, MEHELLE);
  const heat = heatText(u);
  const base = baseOf(u, MEHELLE);
  const isCity = u.slug === SUMQAYIT_SLUG;
  const industry = industryText(u);
  const train = trainText(u);
  const crumbs = [
    { href: "/", label: "Xəritə" },
    { href: "/mehelle", label: "Məhəllələr" },
    ...(isRaion ? [] : [{ href: `/mehelle/${raion.slug}`, label: raion.label }]),
    { href: `/mehelle/${u.slug}`, label: u.label },
  ];
  return (
    <div className="flex min-h-dvh flex-col bg-bg">
      <PageHeader />
      <main id="main" className="mx-auto w-full max-w-3xl flex-1 space-y-8 px-4 py-6" data-testid="mehelle-page">
        <Breadcrumbs items={crumbs} />
        <div className="space-y-4">
          <div className="flex items-center gap-4">
            <ScoreTag score={u.score} className="h-16 w-16 text-3xl" />
            <div>
              <h1 className="text-3xl leading-tight font-bold text-fg">{u.label}</h1>
              {!isRaion && <p className="text-sm text-fg-muted">{raion.label}</p>}
            </div>
          </div>
          <p className="text-base text-fg" data-testid="mehelle-intro">
            {intro(u, MEHELLE)}
          </p>
          <div className="flex flex-wrap gap-2">
            <Link href={mapHref(...u.center)} prefetch={false} className="btn btn-primary" data-testid="mehelle-map">
              Xəritədə aç
            </Link>
            {isRaion && (
              <Link href={`/?uygun=raion:${u.slug.replace(/-rayonu$/, "")}`} prefetch={false} className="btn btn-secondary">
                {isCity ? "Bu şəhərdə" : "Bu rayonda"} uyğun yer tap
              </Link>
            )}
          </div>
        </div>

        <Section id="components" heading="6 komponent">
          <Components u={u} />
          <p className="text-xs text-fg-muted">
            Şaquli xətt {base.name}dır: {base.mean === MEHELLE.city ? "12 rayonun" : "Sumqayıtın"} bütün yaşayış hexagonları. Səs-küy və istilikdə yüksək bal daha sakit və daha sərin deməkdir.{heat && ` ${heat}`}
          </p>
        </Section>

        <div className="grid gap-8 sm:grid-cols-2">
          <Section id="strong" heading="Güclü tərəflər">
            <Sides items={strong} from={base.from} none={noSideText(u, MEHELLE, "yüksək")} testId="mehelle-strong" />
          </Section>
          <Section id="weak" heading="Zəif tərəflər">
            <Sides items={weak} from={base.from} none={noSideText(u, MEHELLE, "aşağı")} testId="mehelle-weak" />
          </Section>
        </div>

        <Section id="transport" heading={u.bus ? "Nəqliyyat, məktəb və market" : "Metro, məktəb və market"}>
          <p className="text-sm text-fg" data-testid="mehelle-metro">
            {metroText(u)}
          </p>
          {u.bus_line !== undefined && (
            <p className="text-sm text-fg" data-testid="mehelle-bus-line">
              {BUS_LINE_SHORT}
            </p>
          )}
          {train && (
            <p className="text-sm text-fg" data-testid="mehelle-train">
              {train}
            </p>
          )}
          <p className="text-sm text-fg" data-testid="mehelle-counts">
            {countsText(u, MEHELLE)}
          </p>
        </Section>

        {industry && (
          <Section id="industry" heading="Sənaye zonası və hava">
            <p className="text-sm text-fg" data-testid="mehelle-industry">
              {industry}
            </p>
          </Section>
        )}

        {(u.parts || inside.length > 1) && (
          <Section id="parts" heading="Ən yaxşı və ən zəif hissə">
            <div className="grid gap-2 sm:grid-cols-2" data-testid="mehelle-parts">
              {u.parts && <Extreme heading="Ən yaxşı hissə" score={u.parts[0].score} name={partText(u.parts[0])} href={mapHref(u.parts[0].lat, u.parts[0].lon)} />}
              {u.parts && <Extreme heading="Ən zəif hissə" score={u.parts[1].score} name={partText(u.parts[1])} href={mapHref(u.parts[1].lat, u.parts[1].lon)} />}
              {inside.length > 1 && <Extreme heading="Orta balı ən yüksək məhəllə" score={inside[0].score} name={inside[0].label} href={`/mehelle/${inside[0].slug}`} />}
              {inside.length > 1 && <Extreme heading="Orta balı ən aşağı məhəllə" score={inside.at(-1)!.score} name={inside.at(-1)!.label} href={`/mehelle/${inside.at(-1)!.slug}`} />}
            </div>
            {u.parts && <p className="text-xs text-fg-muted">Hissə bir hexagon və onun bu ərazidəki qonşularıdır, bal onların ortasıdır.</p>}
          </Section>
        )}

        {inside.length > 0 && (
          <Section id="inside" heading={`${locative(u.label)} məhəllələr`}>
            <UnitList units={inside} testId="mehelle-inside" />
          </Section>
        )}

        {near.length > 0 && (
          <Section id="near" heading={isCity || near.some((x) => x.slug === SUMQAYIT_SLUG) ? "Yaxın rayon və şəhərlər" : isRaion ? "Yaxın rayonlar" : "Yaxın məhəllələr"}>
            <UnitList units={near} testId="mehelle-near" />
          </Section>
        )}

        <Section id="data" heading="Data haqqında">
          <div className="space-y-2 text-sm text-fg-muted" data-testid="mehelle-data">
            <p>
              Göstəricilər {num(u.cells)} yaşayış hexagonundan hesablanıb. {reliabilityText(u)}
            </p>
            <p>{borderText(u, MEHELLE)}</p>
            <p>
              Hesablanıb: <time dateTime={MEHELLE.computed_at}>{formatDate(MEHELLE.computed_at)}</time>. Mənbələr: © OpenStreetMap contributors, Overture Maps, opendata.az (Elm və Təhsil Nazirliyi, Ekologiya və Təbii Sərvətlər Nazirliyi{MEHELLE.bus_note === undefined ? "" : ", AYNA, «Avtobusların hərəkət trayektoriyası», CC0"}){MEHELLE.methods?.includes("bakubus_stops") ? ", BakuBus dayanacaqları, opendata.az (yalnız bal hesablamasında, lisenziya dəqiqləşdirilir)" : ""}, Copernicus DEM, Sentinel-2, Landsat, {u.slug === SUMQAYIT_SLUG || u.raion === SUMQAYIT_SLUG ? "sərhəd OpenStreetMap" : "geoBoundaries"}.{" "}
              <Link href="/haqqinda" prefetch={false} className="underline underline-offset-3 hover:text-fg">
                Bal necə hesablanır
              </Link>
            </p>
          </div>
        </Section>
      </main>
      <Footer />
    </div>
  );
}

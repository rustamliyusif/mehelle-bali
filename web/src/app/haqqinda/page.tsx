import type { Metadata } from "next";
import Link from "next/link";
import Footer from "@/components/Footer";
import LiveMethod from "@/components/about/LiveMethod";

export const metadata: Metadata = {
  title: "Haqqında və metodologiya",
  description:
    "Məhəllə Balı necə hesablanır: komponentlər, çəkilər, data mənbələri (OpenStreetMap, Overture Maps, Sentinel-2, Landsat), lisenziyalar və məhdudiyyətlər.",
  alternates: { canonical: "/haqqinda" },
};

const COMPONENTS = [
  {
    name: "Nəqliyyat",
    text: "Ən yaxın metro və avtobus dayanacağına piyada vaxtı. Vaxt OSM yol şəbəkəsi üzərində piyada marşrutu ilə ölçülür (düz xətt deyil). Metro və avtobusdan güclüsü götürülür, avtobus bir az aşağı əmsalla.",
  },
  {
    name: "Təhsil",
    text: "Ən yaxın məktəb və bağçaya vaxt, həmçinin 15 dəqiqəlik piyada radiusda onların sayı.",
  },
  {
    name: "Gündəlik ehtiyac",
    text: "Market, aptek və poliklinikaya vaxt və yaxınlıqdakı sayı.",
  },
  {
    name: "Yaşıllıq",
    text: "Ən yaxın parka (minimum sahə ilə) piyada vaxt və Sentinel-2 peyk şəkillərindən ətrafın (~200 m) yaşıllıq indeksi (NDVI).",
  },
  {
    name: "Səs-küy",
    text: "Magistral, əsas yollar və dəmiryoluna məsafə. Hər mənbə üçün ayrıca hesablanır, ən pisi götürülür. Bu ölçülmüş səs deyil, yol tipinə görə proksidir.",
  },
  {
    name: "İstilik",
    text: "Landsat 8/9 peyklərinin son iki yayın (iyun–avqust) səth temperaturu, ünvanın ətrafı (~200 m) üzrə ortalanmış. Havanın deyil, asfalt və damların temperaturudur.",
  },
];

const SOURCES = [
  ["OpenStreetMap", "Yollar, binalar, metro, məktəb, bağça, market, aptek, poliklinika, park", "ODbL 1.0, © OpenStreetMap contributors"],
  ["Overture Maps places", "OSM-də olmayan məktəb, bağça, market, aptek, poliklinika, park, metro və avtobus nöqtələri (confidence ≥ 0.6)", "© Overture Maps Foundation, CDLA-Permissive 2.0; Foursquare qeydləri Apache 2.0, AllThePlaces qeydləri CC0 1.0"],
  ["Overture Maps buildings", "OSM-də çəkilməmiş binalar: yaşayış maskası və etibarlılıq", "ODbL 1.0, © Overture Maps Foundation, © OpenStreetMap contributors (mənbələr: OpenStreetMap, Microsoft ML Buildings)"],
  ["Sentinel-2 L2A (Copernicus)", "NDVI yaşıllıq indeksi, 10 m", "Copernicus Sentinel data, pulsuz və açıq"],
  ["Landsat 8/9 Collection 2 L2 (USGS)", "Səth temperaturu (LST), 30 m", "İctimai mülkiyyət (USGS)"],
  ["Microsoft Planetary Computer", "Peyk şəkillərinin əldə edilməsi", "Mənbə lisenziyaları qüvvədədir"],
  ["geoBoundaries gbOpen", "Bakı və Abşeron sərhədi", "CC BY-SA 3.0"],
  ["OpenFreeMap / OpenMapTiles", "Fon xəritəsi və kafellər", "© OpenMapTiles, © OpenStreetMap contributors"],
  ["Esri World Imagery", "Peyk fonu (ArcGIS World Imagery tile service)", "Powered by Esri. Source: Esri, Maxar, Earthstar Geographics; Esri istifadə şərtləri"],
];

const LIMITS = [
  "Yalnız Bakı və Abşeron əhatə olunur. Bakıdan kənarda OSM datası zəifdir.",
  "Bal OpenStreetMap və Overture Maps datasında olanı ölçür: hər ikisində olmayan məktəb və ya market bala düşmür. Az datalı ərazilər «təxmini» kimi işarələnir.",
  "Səs-küy ölçülmüş desibel deyil, yol tipinə və məsafəyə görə proksidir.",
  "İstilik səth temperaturudur, hava temperaturu deyil. Xırdalan, Masazır və Binəqədinin qərbində Landsat temperatur məhsulu boşdur, orada istilik komponenti çıxarılır.",
  "Bal mənzilin özünü (təmir, mərtəbə, qiymət) deyil, ətrafını qiymətləndirir.",
  "Bal hər H3 hexagonu üçün bir dəfə hesablanır. Eyni hexagondakı ünvanlar eyni balı alır. Uzaq zoom-da xəritə daha iri hexagonların ortalamasını göstərir.",
];

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={id} className="space-y-3">
      <h2 id={id} className="text-xl font-bold text-fg">
        {title}
      </h2>
      {children}
    </section>
  );
}

export default function AboutPage() {
  return (
    <div className="min-h-dvh bg-bg">
      <header className="sticky top-0 z-(--z-header) border-b border-border bg-surface/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-3xl items-center justify-between px-4">
          <Link href="/" className="flex items-center gap-2 font-bold text-fg">
            <svg viewBox="0 0 24 24" className="h-5 w-5 text-accent" aria-hidden="true">
              <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="currentColor" />
            </svg>
            Məhəllə Balı
          </Link>
          <Link href="/" className="btn btn-secondary btn-sm">
            Xəritəyə qayıt
          </Link>
        </div>
      </header>
      <main id="main" className="mx-auto max-w-3xl space-y-10 px-4 py-8">
        <div className="space-y-3">
          <h1 className="text-3xl font-bold text-fg">Haqqında və metodologiya</h1>
          <p className="text-base text-fg-muted">
            Bakıda mənzil elanları qiyməti, otaq sayını və şəkilləri göstərir, amma «metroya neçə dəqiqədir?», «yaxında məktəb, park varmı?», «küçə
            səs-küylüdürmü?» suallarına cavab vermir. Məhəllə Balı Bakı və Abşeronun istənilən nöqtəsinə açıq datadan hesablanmış 0–100 arası şəffaf bal
            verir və hər komponentin necə alındığını izah edir.
          </p>
        </div>

        <Section id="how" title="Bal necə hesablanır">
          <ol className="list-decimal space-y-2 pl-5 text-sm text-fg-muted">
            <li>Bakı və Abşeron H3 hexagonlarına bölünür (ölçüsü aşağıdakı «Hexagon sayı» sətrindədir). Yalnız yaşayış binası olan hexagonlar bal alır.</li>
            <li>Hər hexagonun mərkəzindən OSM piyada şəbəkəsi üzrə ən yaxın obyektlərə vaxt hesablanır.</li>
            <li>Vaxt eksponensial azalma ilə 0–100 bala çevrilir: obyekt nə qədər yaxındırsa, bal o qədər yüksəkdir, amma heç vaxt kəskin sıfırlanmır.</li>
            <li>Komponentlər çəkili ortalama ilə birləşir. Ən zəif komponentlərin kiçik əlavə payı bir pis tərəfin (məsələn, magistral yanında olmaq) balda hiss olunmasını təmin edir.</li>
            <li>Data olmayan komponentin çəkisi qalanlara mütənasib paylanır və kartda «data yoxdur» kimi göstərilir.</li>
          </ol>
        </Section>

        <Section id="components" title="Komponentlər">
          <dl className="grid gap-3 sm:grid-cols-2">
            {COMPONENTS.map((c) => (
              <div key={c.name} className="rounded-xl border border-border bg-surface p-4">
                <dt className="font-semibold text-fg">{c.name}</dt>
                <dd className="mt-1 text-sm text-fg-muted">{c.text}</dd>
              </div>
            ))}
          </dl>
        </Section>

        <Section id="weights" title="Çəkilər və cari parametrlər">
          <p className="text-sm text-fg-muted">Aşağıdakı rəqəmlər birbaşa xəritənin istifadə etdiyi data faylından oxunur, ona görə həmişə xəritədəki hesablamaya uyğundur.</p>
          <LiveMethod />
        </Section>

        <Section id="sources" title="Data mənbələri və lisenziyalar">
          <div tabIndex={0} role="region" aria-label="Data mənbələri cədvəli" className="overflow-x-auto rounded-xl border border-border bg-surface">
            <table className="w-full text-left text-sm">
              <thead className="bg-surface-2 text-xs text-fg-subtle">
                <tr>
                  <th scope="col" className="px-3 py-2 font-medium">Mənbə</th>
                  <th scope="col" className="px-3 py-2 font-medium">Nə üçün</th>
                  <th scope="col" className="px-3 py-2 font-medium">Lisenziya</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {SOURCES.map(([a, b, c]) => (
                  <tr key={a}>
                    <th scope="row" className="px-3 py-2 font-medium text-fg">{a}</th>
                    <td className="px-3 py-2 text-fg-muted">{b}</td>
                    <td className="px-3 py-2 text-fg-muted">{c}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-sm text-fg-muted">
            Xəritə datası{" "}
            <a className="font-medium text-fg underline underline-offset-2" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">
              © OpenStreetMap contributors
            </a>
            , ODbL lisenziyası ilə. POI və binaların bir hissəsi{" "}
            <a className="font-medium text-fg underline underline-offset-2" href="https://docs.overturemaps.org/attribution/" target="_blank" rel="noopener">
              © Overture Maps Foundation
            </a>
            -dandır.
          </p>
        </Section>

        <Section id="limits" title="Məhdudiyyətlər">
          <ul className="list-disc space-y-2 pl-5 text-sm text-fg-muted">
            {LIMITS.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </Section>

        <Section id="privacy" title="Məxfilik">
          <p className="text-sm text-fg-muted">
            Tətbiq şəxsi data toplamır, hesab və ya qeydiyyat yoxdur, ünvan sorğuları istifadəçiyə bağlanmır. Tema, son axtarışlar və saxlanılan yerlər yalnız sizin
            brauzerinizdə (localStorage) saxlanılır.
          </p>
          <p className="text-sm text-fg-muted" data-testid="privacy-hosting">
            Sayt Vercel serverlərində yerləşir. Hər veb-sayt kimi, səhifəni açanda, axtarış edəndə və ya xəritəyə klikləyəndə Vercel-in texniki sorğu
            jurnalına IP ünvanı, vaxt, brauzer məlumatı və sorğunun ünvanı (axtarış mətni və ya nöqtənin koordinatı daxil) düşə bilər. Axtarış və yer adı
            cavabları Vercel-in keşində 24 saata qədər qala bilər. Məhəllə Balı bu məlumatları ayrıca bazada saxlamır və hesabla əlaqələndirmir.
          </p>
        </Section>
      </main>
      <Footer />
    </div>
  );
}

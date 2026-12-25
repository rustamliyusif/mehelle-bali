import type { Metadata } from "next";
import Footer from "@/components/Footer";
import PageHeader from "@/components/PageHeader";
import LiveMethod from "@/components/about/LiveMethod";
import { AREAS, AREAS_OF, HAS_SUMQAYIT } from "@/lib/coverage";
import { AIR_TEXT, NO_METRO_TEXT, SUMQAYIT_SLUG } from "@/lib/region";
import { MEHELLE } from "@/lib/mehelle/data";

const cityHeat = !(MEHELLE.items.find((u) => u.slug === SUMQAYIT_SLUG)?.heat_gap);
const has = (method: string) => MEHELLE.methods?.includes(method) ?? false;

export const metadata: Metadata = {
  title: "Haqqında və metodologiya",
  description:
    "Məhəllə Balı necə hesablanır: komponentlər, çəkilər, data mənbələri (OpenStreetMap, Overture Maps, Sentinel-2, Landsat), lisenziyalar və məhdudiyyətlər.",
  alternates: { canonical: "/haqqinda" },
};

const COMPONENTS = [
  {
    name: "Nəqliyyat",
    text: "Ən yaxın metro və avtobus dayanacağına piyada vaxtı. Vaxt OSM yol şəbəkəsi üzərində piyada marşrutu ilə ölçülür (düz xətt deyil), yoxuşda vaxt artır. Metro və avtobusdan güclüsü götürülür, avtobus bir az aşağı əmsalla.",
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
    text: `Magistral, əsas yollar və dəmiryoluna məsafə. Hər mənbə üçün ayrıca hesablanır, ən pisi götürülür. ${has("noise_mean") ? "Bal hexagonun içindəki 49 nöqtənin ortasıdır, ona görə tək mərkəz nöqtəsinin yola yaxın düşməsi nəticəni təyin etmir. " : ""}Bu ölçülmüş səs deyil, yol tipinə görə proksidir.`,
  },
  {
    name: "İstilik",
    text: `Landsat 8/9 peyklərinin son iki yayın (iyun–avqust) səth temperaturu, ünvanın ətrafı (~200 m) üzrə ortalanmış. Havanın deyil, asfalt və damların temperaturudur.${has("heat_fill") ? " Hazır temperatur məhsulu boş olan yerdə və boşluğun kənarında dəyər təxmin edilir və kartda «təxmini» yazılır." : ""}`,
  },
];

const SOURCES = [
  ["OpenStreetMap", `Yollar, binalar, metro, məktəb, bağça, market, aptek, poliklinika, park${HAS_SUMQAYIT ? ", Sumqayıtın sərhədi" : ""}`, "ODbL 1.0, © OpenStreetMap contributors"],
  ["Overture Maps places", "OSM-də olmayan məktəb, bağça, market, aptek, poliklinika, park, metro və avtobus nöqtələri (confidence ≥ 0.6; 0.4–0.6 arası yalnız sərt ad süzgəcindən keçəndə), universitet və xəstəxana", "© Overture Maps Foundation, CDLA-Permissive 2.0; Foursquare qeydləri Apache 2.0, AllThePlaces qeydləri CC0 1.0"],
  ["Overture Maps buildings", "OSM-də çəkilməmiş binalar: yaşayış maskası və etibarlılıq", "ODbL 1.0, © Overture Maps Foundation, © OpenStreetMap contributors (mənbələr: OpenStreetMap, Microsoft ML Buildings)"],
  ["Elm və Təhsil Nazirliyi, opendata.az", "Rəsmi məktəb və bağça siyahıları: yoxlama və ünvanla tapılan yeni bağçalar", "CC0"],
  ["Ekologiya və Təbii Sərvətlər Nazirliyi, opendata.az", "Rəsmi siyahı ilə təsdiqlənən məktəb, bağça və poliklinikaların koordinatı", "CC BY"],
  ...(MEHELLE.bus_note === undefined
    ? []
    : [["Azərbaycan Yerüstü Nəqliyyat Agentliyi (AYNA), opendata.az", "«Avtobusların hərəkət trayektoriyası»: yaxınlıqdan xətt keçən, amma datada dayanacağı olmayan yerlər üçün qeyd (bala daxil deyil)", "CC0"]]),
  ...(has("bakubus_stops") ? [["BakuBus dayanacaqları, opendata.az", "Avtobus dayanacağına piyada vaxt. Yalnız bal hesablamasında istifadə olunur, siyahı yayımlanmır", "Lisenziya dəqiqləşdirilir"]] : []),
  ["Copernicus DEM GLO-90", "Yoxuşa görə piyada vaxtı (yoxlama: SRTM 30 m, ictimai mülkiyyət)", "© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved"],
  ["Meta/WRI Canopy Height v2", "«Ağac örtüyü» qatı (bala daxil deyil)", "CC BY 4.0, © Meta və World Resources Institute"],
  ["Sentinel-2 L2A (Copernicus)", "NDVI yaşıllıq indeksi, 10 m", "Copernicus Sentinel data, pulsuz və açıq"],
  ["Landsat 8/9 Collection 2 L2 (USGS)", "Səth temperaturu (LST), 30 m", "İctimai mülkiyyət (USGS)"],
  ["Microsoft Planetary Computer", "Peyk şəkillərinin əldə edilməsi", "Mənbə lisenziyaları qüvvədədir"],
  ["geoBoundaries gbOpen", "Bakı və Abşeron sərhədi", "CC BY-SA 3.0"],
  ["OpenFreeMap / OpenMapTiles", "Fon xəritəsi və kafellər", "© OpenMapTiles, © OpenStreetMap contributors"],
  ["Esri World Imagery", "Peyk fonu (ArcGIS World Imagery tile service)", "Powered by Esri. Source: Esri, Maxar, Earthstar Geographics; Esri istifadə şərtləri"],
];

const LIMITS = [
  `Yalnız ${AREAS} əhatə olunur. Bakıdan kənarda OSM datası zəifdir.`,
  ...(HAS_SUMQAYIT
    ? [
        `${NO_METRO_TEXT}. Avtobus əmsalı Bakıdakı ilə eynidir, ona görə Sumqayıtda nəqliyyat balı 80-dən yuxarı ola bilmir.`,
        `${AIR_TEXT} Sumqayıt ünvanlarında ən yaxın sənaye zonasına məsafə yalnız məlumat üçün göstərilir və bala daxil deyil.`,
        "Sumqayıtda ən yaxın qatar stansiyası da yalnız məlumatdır.",
        cityHeat
          ? "Sumqayıtın təxminən üçdə ikisində istilik təxminidir. Rəsmi datası olan hexagonlarda yoxlamada orta fərq 0,5 °C, sənaye zonasına 250 m-dən yaxın yerlərdə 0,8 °C-dir."
          : "İstilik datası Sumqayıtın təxminən yarısında yoxdur: orada bal qalan komponentlərdən hesablanır və müqayisə tam bərabər deyil.",
      ]
    : []),
  "Bal açıq mənbələrdə (OpenStreetMap, Overture Maps, opendata.az) olanı ölçür: heç birində olmayan məktəb və ya market bala düşmür. Az datalı ərazilər «təxmini» kimi işarələnir.",
  "Səs-küy ölçülmüş desibel deyil, yol tipinə və məsafəyə görə proksidir.",
  has("heat_fill")
    ? `İstilik səth temperaturudur, hava temperaturu deyil. Xırdalan, Masazır və Binəqədinin qərbində${HAS_SUMQAYIT && cityHeat ? ", həmçinin Sumqayıtın bir hissəsində" : ""} Landsat-ın hazır temperatur məhsulu boşdur, çünki orada səthin şüalanma əmsalı (emissivlik) datası yoxdur. Həmin yerlərdə və boşluğa bitişik bir hexagonluq zolaqda (orada hazır məhsul etibarsızdır) temperatur eyni şəkillərin istilik siqnalından hesablanır, əmsal isə bitki örtüyünə və səthin rənginə görə təxmin edilir. Rəsmi datası olan yerlərdə yoxlamada orta fərq 0,4 °C-dir. Belə nöqtələr «təxmini» kimi işarələnir.`
    : "İstilik səth temperaturudur, hava temperaturu deyil. Xırdalan, Masazır və Binəqədinin qərbində Landsat temperatur məhsulu boşdur, orada istilik komponenti çıxarılır.",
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
      <PageHeader />
      <main id="main" className="mx-auto max-w-3xl space-y-10 px-4 py-8">
        <div className="space-y-3">
          <h1 className="text-3xl font-bold text-fg">Haqqında və metodologiya</h1>
          <p className="text-base text-fg-muted">
            Bakıda mənzil elanları qiyməti, otaq sayını və şəkilləri göstərir, amma «metroya neçə dəqiqədir?», «yaxında məktəb, park varmı?», «küçə
            səs-küylüdürmü?» suallarına cavab vermir. Məhəllə Balı {AREAS_OF} istənilən nöqtəsinə açıq datadan hesablanmış 0–100 arası şəffaf bal
            verir və hər komponentin necə alındığını izah edir.
          </p>
        </div>

        <Section id="how" title="Bal necə hesablanır">
          <ol className="list-decimal space-y-2 pl-5 text-sm text-fg-muted">
            <li>{AREAS} H3 hexagonlarına bölünür (ölçüsü aşağıdakı «Hexagon sayı» sətrindədir). Yalnız yaşayış binası olan hexagonlar bal alır.</li>
            <li>Hər hexagonun mərkəzindən OSM piyada şəbəkəsi üzrə ən yaxın obyektlərə vaxt hesablanır. Düz yolda sürət 4,8 km/saatdır, yoxuş və enişdə Tobler funksiyası ilə azalır.</li>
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

        {has("nonres_hide") && (
          <Section id="nonresidential" title="Bal verilməyən yerlər">
            <div className="space-y-2 text-sm text-fg-muted" data-testid="nonres-method">
              <p>
                Vağzal, bazar, zavod, qəbiristanlıq, hərbi hissə, böyük park və tarla kimi yerlərdə bal verilmir. Belə hexagon xəritədə rənglənmir, «Uyğun yer»
                axtarışına, müqayisəyə və məhəllə ortalamalarına düşmür. Üstünə klikləyəndə yalnız nəqliyyat və yaxındakı obyektlər görünür.
              </p>
              <p>
                Hexagon o halda qeyri-yaşayış sayılır ki, sahəsinin ən azı yarısı OpenStreetMap-də belə obyektdir və orada yaşayış binasına oxşayan heç nə
                yoxdur. Şübhə olanda bal saxlanılır: məsələn, adında «bağ», «qəsəbə», «kənd», «massiv» və ya «yaşayış» olan yerlər və içində ev boyda bina olan
                parklar və tarlalar.
              </p>
              <p>Səhv təsnif edilən yerlər peyk şəklinə baxılaraq əl ilə düzəldilir, bu düzəliş avtomatik qaydadan üstündür.</p>
            </div>
          </Section>
        )}

        <Section id="layers" title="Bala daxil olmayan qatlar">
          <p className="text-sm text-fg-muted" data-testid="extra-layers">
            Xəritədəki rəng seçimində üç əlavə qat var: ağac örtüyü (3 m-dən hündür ağacların ~200 m ətrafdakı payı), dənizə məsafə və ən yaxın sənaye
            zonasına məsafə. Məsafələr düz xətlə hexagon mərkəzindən ölçülür və 100 m dəqiqliklə göstərilir. OpenStreetMap-də sənaye kimi işarələnən ərazilərə
            anbar və ofislər də düşür. «Uyğun yer» süzgəcində dənizə məsafə, sənaye zonasından uzaqlıq, universitet və xəstəxanaya piyada vaxt şərt kimi seçilə
            bilər. Bunların heç biri balı dəyişmir.
          </p>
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

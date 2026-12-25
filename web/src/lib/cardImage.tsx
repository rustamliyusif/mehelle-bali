import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { ImageResponse } from "next/og";
import { API_URL, type ScoreResponse } from "./api";
import { scoreColor, textOn } from "./colors";
import { formatDate, locationSubtitle, locationTitle } from "./format";
import { AREAS, HAS_SUMQAYIT } from "./coverage";
import { DATA_MODE } from "./dataMode";
import { pointFrom } from "./server/params";
import { scoreAt } from "./server/score";
import { COMPONENT_KEYS, COMPONENT_LABELS, type Weights } from "./weights";
import { summarize } from "./summary";
import { IMAGE_COLORS } from "@/styles/tokens";

export const CARD_SIZE = { width: 1200, height: 630 };

const { ink: INK, muted: MUTED, paper: PAPER, track: TRACK, brand: BRAND } = IMAGE_COLORS;

let fontsPromise: Promise<{ name: string; data: Buffer; weight: 400 | 700; style: "normal" }[]> | null = null;

function loadFonts() {
  if (!fontsPromise) {
    const dir = join(process.cwd(), "src/assets/fonts");
    const f = (file: string) => readFile(join(dir, file));
    fontsPromise = Promise.all([
      f("inter-latin-400-normal.woff"),
      f("inter-latin-ext-400-normal.woff"),
      f("inter-latin-700-normal.woff"),
      f("inter-latin-ext-700-normal.woff"),
    ]).then(([a, b, c, d]) => [
      { name: "Inter", data: a, weight: 400, style: "normal" },
      { name: "Inter", data: b, weight: 400, style: "normal" },
      { name: "Inter", data: c, weight: 700, style: "normal" },
      { name: "Inter", data: d, weight: 700, style: "normal" },
    ]);
  }
  return fontsPromise;
}

export async function fetchScoreServer(params: URLSearchParams, timeoutMs = 8000): Promise<ScoreResponse | null> {
  const p = pointFrom(params);
  if (!p) return null;
  const override: Partial<Weights> = {};
  for (const k of COMPONENT_KEYS) {
    const v = params.get(`w_${k}`);
    if (v !== null && /^\d+(\.\d+)?$/.test(v)) override[k] = Number(v);
  }
  try {
    if (DATA_MODE === "static") return await scoreAt({ lat: Number(p.lat.toFixed(6)), lon: Number(p.lon.toFixed(6)) }, override);
    const q = new URLSearchParams({ lat: p.lat.toFixed(6), lon: p.lon.toFixed(6) });
    for (const [k, v] of Object.entries(override)) q.set(`w_${k}`, String(v));
    const res = await fetch(`${API_URL}/score?${q}`, { signal: AbortSignal.timeout(timeoutMs) });
    if (!res.ok) return null;
    return (await res.json()) as ScoreResponse;
  } catch {
    return null;
  }
}

function Brand() {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
      <svg width="40" height="40" viewBox="0 0 24 24">
        <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill={BRAND} />
      </svg>
      <div style={{ display: "flex", fontSize: 32, fontWeight: 700, color: INK }}>Məhəllə Balı</div>
    </div>
  );
}

function Frame({ date, children }: { date?: string; children: React.ReactNode }) {
  return (
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", background: PAPER, padding: "48px 64px", fontFamily: "Inter" }}>
      <Brand />
      <div style={{ display: "flex", flex: 1, marginTop: 24 }}>{children}</div>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 20, color: MUTED }}>
        <div style={{ display: "flex" }}>{date ? `Hesablanıb: ${formatDate(date)} · OSM, Overture, opendata.az, Copernicus, Landsat` : "OSM, Overture, opendata.az, Copernicus, Landsat"}</div>
        <div style={{ display: "flex" }}>© OpenStreetMap contributors</div>
      </div>
    </div>
  );
}

interface CardBody {
  score: number;
  title: string;
  subtitle: string;
  note: string;
  components: (number | null)[];
  heatEstimated?: boolean;
}

function Scored({ score, title, subtitle, note, components, heatEstimated }: CardBody) {
  return (
    <div style={{ display: "flex", flex: 1, gap: 56, alignItems: "center" }}>
      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 16, width: 300 }}>
        <div
          style={{
            width: 260,
            height: 260,
            borderRadius: 130,
            background: scoreColor(score),
            color: textOn(score),
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <div style={{ display: "flex", fontSize: 120, fontWeight: 700, lineHeight: 1 }}>{Math.round(score)}</div>
          <div style={{ display: "flex", fontSize: 28 }}>/ 100</div>
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", flex: 1, gap: 14 }}>
        <div style={{ display: "flex", fontSize: 52, fontWeight: 700, color: INK, lineHeight: 1.1 }}>{title}</div>
        <div style={{ display: "flex", fontSize: 24, color: MUTED }}>{subtitle}</div>
        <div style={{ display: "flex", fontSize: 26, color: MUTED, marginBottom: 8 }}>{note}</div>
        {COMPONENT_KEYS.map((k, j) => {
          const v = components[j];
          return (
            <div key={k} style={{ display: "flex", alignItems: "center", gap: 16 }}>
              <div style={{ display: "flex", width: 230, fontSize: 24, color: INK }}>{heatEstimated && k === "heat" ? `${COMPONENT_LABELS[k]} (təxmini)` : COMPONENT_LABELS[k]}</div>
              <div style={{ display: "flex", flex: 1, height: 16, borderRadius: 8, background: TRACK }}>
                {v !== null && <div style={{ display: "flex", width: `${Math.max(2, v)}%`, height: 16, borderRadius: 8, background: scoreColor(v) }} />}
              </div>
              <div style={{ display: "flex", width: 60, textAlign: "right", fontSize: 24, fontWeight: 700, color: INK }}>{v !== null ? Math.round(v) : "—"}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export async function renderCard(data: ScoreResponse | null, name?: string | null): Promise<ImageResponse> {
  const fonts = await loadFonts();
  const scored = data && data.is_residential && data.final_score !== undefined && data.final_score !== null;
  const body = scored ? (
    <Scored
      score={data.final_score!}
      title={locationTitle(data, name)}
      subtitle={locationSubtitle(data, name)}
      note={summarize(data.components, data.weights)}
      components={COMPONENT_KEYS.map((k) => data.components?.find((x) => x.key === k && x.available)?.score ?? null)}
      heatEstimated={data.components?.some((x) => x.key === "heat" && x.estimated)}
    />
  ) : (
    <div style={{ display: "flex", flex: 1, flexDirection: "column", justifyContent: "center", gap: 20 }}>
      <div style={{ display: "flex", fontSize: 64, fontWeight: 700, color: INK, lineHeight: 1.1 }}>
        {data ? locationTitle(data, name) : `${HAS_SUMQAYIT ? AREAS : "Bakı"} məhəllələrinin şəffaf balı`}
      </div>
      <div style={{ display: "flex", fontSize: 32, color: MUTED }}>
        Nəqliyyat, təhsil, gündəlik ehtiyac, yaşıllıq, səs-küy və istilik: istənilən ünvan üçün 0–100 arası bal, açıq datadan.
      </div>
    </div>
  );
  return new ImageResponse(<Frame date={data?.computed_at}>{body}</Frame>, { ...CARD_SIZE, fonts });
}

export async function renderPlaceCard(card: CardBody, date: string): Promise<ImageResponse> {
  return new ImageResponse(
    (
      <Frame date={date}>
        <Scored {...card} />
      </Frame>
    ),
    { ...CARD_SIZE, fonts: await loadFonts() },
  );
}

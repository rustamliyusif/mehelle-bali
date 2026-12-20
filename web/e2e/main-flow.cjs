const { chromium } = require("playwright");
const path = require("path");

const BASE = process.env.WEB_URL || "http://localhost:3000";
const API = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");
const OUT = path.resolve(__dirname, "../../docs/08-frontend");

function assert(cond, msg) {
  if (!cond) throw new Error(`FAIL: ${msg}`);
  console.log(`ok - ${msg}`);
}

async function waitHexes(page) {
  await page.waitForResponse((r) => r.url().includes("/hexes?") && r.ok(), { timeout: 30000 });
}

async function waitTiles(page) {
  const idle = () => page.waitForSelector('[data-testid="map"][data-idle="1"]', { timeout: 30000 });
  await idle();
  await page.waitForTimeout(1500);
  await page.waitForLoadState("networkidle").catch(() => {});
  await idle();
  await page.waitForTimeout(500);
}

(async () => {
  const browser = await chromium.launch();
  const errors = [];

  const desktop = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2, locale: "az-AZ" });
  const page = await desktop.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const infoResp = page.waitForResponse((r) => r.url() === `${API}/` && r.ok());
  const hexesLoaded = waitHexes(page);
  await page.goto(BASE);
  const info = await (await infoResp).json();
  await hexesLoaded;
  assert(info.config && info.config.weights && info.config.weakest, "konfiqurasiya GET / cavabından yükləndi");
  assert(true, "hexagon qatı /hexes ilə yükləndi");

  const attrib = await page.locator(".maplibregl-ctrl-attrib").innerText();
  assert(attrib.includes("© OpenStreetMap contributors") && attrib.includes("© OpenFreeMap"), "atribusiya xəritədədir");
  assert(await page.getByTestId("legend").isVisible(), "leqenda görünür");

  const search = page.getByRole("combobox", { name: "Ünvan axtarışı" });
  await search.fill("Nerimanov");
  const first = page.getByRole("option").first();
  await first.waitFor({ timeout: 15000 });
  assert((await first.innerText()).includes("Nərimanov"), "autocomplete 'Nerimanov' üçün Nərimanov qaytarır");
  const scoreResp = page.waitForResponse((r) => r.url().includes("/score?") && r.ok());
  await first.click();
  await scoreResp;
  const card = page.getByTestId("score-card");
  await card.waitFor();
  const before = Number(await card.getByTestId("final-score").innerText());
  assert(Number.isFinite(before) && before >= 0 && before <= 100, `bal kartı açıldı, yekun bal ${before}`);
  for (const k of ["transport", "education", "daily", "green", "noise", "heat"]) {
    assert(await card.getByTestId(`comp-${k}`).isVisible(), `komponent ${k} kartda`);
  }
  assert((await card.innerText()).includes("Mənbə:"), "data mənbəyi və tarix kartda");
  const wp = card.getByTestId("weakest-penalty");
  assert((await wp.isVisible()) && /Zəif komponentlərə görə[\s\S]*−\d+,\d bal/.test(await wp.innerText()), `zəif komponent sətri: ${(await wp.innerText()).replace(/\s+/g, " ")}`);

  await page.getByTestId("toggle-weights").click();
  {
    const cfg = info.config;
    const pct = (x) => `${Math.round(x * 100)}%`;
    const ft = await page.getByTestId("formula-text").innerText();
    assert(ft.includes(pct(1 - cfg.weakest.share)) && ft.includes(pct(cfg.weakest.share)) && ft.includes(`ən zəif ${cfg.weakest.n}`), `düstur mətni config-dən: ${ft}`);
    const sl = page.getByTestId("slider-transport");
    assert(Number(await sl.getAttribute("max")) === cfg.weights.max && Number(await sl.getAttribute("min")) === cfg.weights.min, "slayder hədləri config-dən");
    assert(Number(await sl.inputValue()) === cfg.weights.default.transport, "default çəki config-dən");
  }
  const rescored = page.waitForResponse((r) => r.url().includes("/score?") && r.url().includes("w_transport=0"));
  const rehexed = page.waitForResponse((r) => r.url().includes("/hexes?") && r.url().includes("w_transport=0"));
  await page.getByTestId("slider-transport").fill("0");
  await page.getByTestId("slider-green").fill("60");
  await Promise.all([rescored, rehexed]);
  await page.waitForFunction(() => location.search.includes("w_transport=0") && location.search.includes("w_green=60"));
  assert(true, "slayder dəyişəndə /score və /hexes yeni çəkilərlə çağırıldı, URL yeniləndi");
  await page.waitForTimeout(600);
  const after = Number(await card.getByTestId("final-score").innerText());
  assert((await card.getByTestId("comp-transport").getAttribute("data-zero-weight")) === "1", "çəkisi 0 olan komponent solğundur");
  assert((await card.getByTestId("comp-education").getAttribute("data-zero-weight")) === null, "çəkisi olan komponent normaldır");
  assert(after !== before, `yekun bal çəki ilə dəyişdi: ${before} → ${after}`);
  await waitTiles(page);
  await page.screenshot({ path: path.join(OUT, "01-desktop-card-weights.png") });

  const shared = page.url();
  const p2 = await desktop.newPage();
  await p2.goto(shared);
  await p2.getByTestId("toggle-weights").click();
  assert((await p2.getByTestId("slider-transport").inputValue()) === "0", "paylaşılan link çəkiləri bərpa edir");
  await p2.getByRole("button", { name: "Default-a qaytar" }).click();
  await p2.waitForFunction(() => !location.search.includes("w_"));
  assert(true, "Default-a qaytar URL-i təmizləyir");
  await p2.close();

  await page.getByTestId("toggle-compare").click();
  const hint = page.getByTestId("compare-hint");
  await hint.waitFor();
  assert((await hint.innerText()).includes("ikinci nöqtəni (B)"), "müqayisə rejimi: əvvəlki nöqtə A oldu");
  await search.fill("Gənclik");
  const cmpResp = page.waitForResponse((r) => r.url().includes("/compare?") && r.ok());
  await page.getByRole("option").first().click();
  const cmpJson = await (await cmpResp).json();
  await page.getByTestId("compare-card").waitFor();
  assert(cmpJson.a && cmpJson.b, "müqayisə: iki nöqtə üçün /compare cavabı və yan-yana kart");

  const mobile = await browser.newContext({ ...require("playwright").devices["iPhone 13"], locale: "az-AZ" });
  const m = await mobile.newPage();
  m.on("pageerror", (e) => errors.push(e.message));
  const mh = waitHexes(m);
  await m.goto(BASE);
  await mh;
  await m.getByRole("combobox", { name: "Ünvan axtarışı" }).fill("Yasamal");
  const mf = m.getByRole("option").first();
  await mf.waitFor();
  const ms = m.waitForResponse((r) => r.url().includes("/score?") && r.ok());
  await mf.click();
  await ms;
  await m.getByTestId("score-card").waitFor();
  await m.waitForTimeout(800);
  assert((await m.getByRole("option").count()) === 0, "seçimdən sonra autocomplete bağlanır");
  const box = await m.locator("aside").boundingBox();
  const vp = m.viewportSize();
  assert(box && Math.abs(box.y + box.height - vp.height) < 2 && box.width === vp.width, "mobil: kart aşağıdan panel kimi");
  await waitTiles(m);
  await m.screenshot({ path: path.join(OUT, "02-mobile-bottom-sheet.png") });

  assert(errors.length === 0, `brauzerdə JS xətası yoxdur ${errors.join("; ")}`);
  await browser.close();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});

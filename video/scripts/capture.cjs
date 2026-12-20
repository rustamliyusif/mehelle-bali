const { chromium, devices } = require("playwright");
const path = require("path");
const { execFileSync } = require("child_process");

const SITE = (process.env.SITE_URL || "https://mehelle-bali.vercel.app").replace(/\/$/, "");
const API = (process.env.API_URL || "https://mehelle-bali.onrender.com").replace(/\/$/, "");
const OUT = path.resolve(__dirname, "../public/ui");
const MAY = { lat: 40.379862, lon: 49.848636 };
const CMP = "40.40930,49.86750;40.45317,49.74546";

async function wake() {
  for (let i = 0; i < 20; i++) {
    try {
      const j = JSON.parse(execFileSync("curl", ["-sf", "-m", "30", `${API}/health`], { encoding: "utf8" }));
      console.log(`API hazırdır: commit ${j.commit}, ${j.residential} yaşayış hexagonu`);
      return;
    } catch {}
    console.log("API oyanır...");
    await new Promise((r) => setTimeout(r, 5000));
  }
  throw new Error("API oyanmadı");
}

async function idle(page) {
  await page.waitForSelector('[data-testid="map"][data-idle="1"]:not([data-theme-loading])', { timeout: 60000 });
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(1200);
}

async function shot(page, name) {
  const file = path.join(OUT, `${name}.jpg`);
  await page.screenshot({ path: file, type: "jpeg", quality: 90 });
  console.log("ok", path.relative(process.cwd(), file));
}

async function run(browser, kind, opts) {
  const ctx = await browser.newContext({ ...opts, colorScheme: "dark" });
  await ctx.addInitScript(() => {
    localStorage.setItem("mehelle-bali:onboarded", "1");
    localStorage.setItem("mehelle-bali:theme", "dark");
  });
  const page = await ctx.newPage();
  await page.goto(SITE);
  await idle(page);
  await page.click("#search-input");
  await page.keyboard.type("28 May", { delay: 60 });
  await page.waitForSelector('[data-testid="search-result"][data-kind="metro"]');
  await page.waitForTimeout(500);
  await shot(page, `${kind}-search`);
  await page.click('[data-testid="search-result"][data-kind="metro"] >> nth=0');
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 60000 });
  await idle(page);
  await shot(page, `${kind}-card`);
  await page.click('[data-testid="toggle-weights"]');
  await page.waitForSelector('[data-testid="profile-family"]');
  await idle(page);
  await shot(page, `${kind}-weights-balanced`);
  await page.click('[data-testid="profile-family"]');
  await page.waitForTimeout(1500);
  await idle(page);
  await shot(page, `${kind}-weights-family`);
  await page.goto(`${SITE}/?cmp=${CMP}`);
  await page.waitForSelector('[data-testid="compare-table"]', { timeout: 60000 });
  await idle(page);
  await shot(page, `${kind}-compare`);
  await page.goto(`${SITE}/?lat=${MAY.lat}&lon=${MAY.lon}&ad=28%20May&base=sat`);
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 60000 });
  await idle(page);
  await page.waitForTimeout(2500);
  await shot(page, `${kind}-satellite`);
  await ctx.close();
}

(async () => {
  await wake();
  const browser = await chromium.launch();
  try {
    await run(browser, "desktop", { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
    await run(browser, "mobile", { ...devices["iPhone 13"] });
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.message || e);
  process.exit(1);
});

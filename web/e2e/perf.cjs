const { chromium, devices } = require("playwright");

const BASE = (process.env.WEB_URL || "http://localhost:3000").replace(/\/$/, "");
const RUNS = Number(process.env.RUNS || 3);
const POINT = "lat=40.40930&lon=49.86750";
const median = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];

const PROFILES = {
  masaustu: { opts: { viewport: { width: 1280, height: 800 } }, net: null, cpu: 1 },
  mobil: { opts: { ...devices["iPhone 13"] }, net: { offline: false, latency: 150, downloadThroughput: 1.6e6 / 8, uploadThroughput: 0.75e6 / 8 }, cpu: 4 },
};

async function once(browser, p, path, done) {
  const ctx = await browser.newContext({ ...p.opts, serviceWorkers: "block" });
  await ctx.addInitScript(() => localStorage.setItem("mehelle-bali:onboarded", "1"));
  const page = await ctx.newPage();
  const cdp = await ctx.newCDPSession(page);
  await cdp.send("Network.enable");
  if (p.net) await cdp.send("Network.emulateNetworkConditions", p.net);
  if (p.cpu > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: p.cpu });
  const urls = new Map();
  const bytes = { own: 0, map: 0, data: 0 };
  cdp.on("Network.responseReceived", (e) => urls.set(e.requestId, e.response.url));
  cdp.on("Network.loadingFinished", (e) => {
    const u = new URL(urls.get(e.requestId) || "about:blank");
    const isData = u.pathname.startsWith("/data/") || u.pathname.startsWith("/api/") || u.host.endsWith("onrender.com") || u.port === "8000";
    bytes[isData ? "data" : u.origin === new URL(BASE).origin ? "own" : "map"] += e.encodedDataLength;
  });
  const t = Date.now();
  await page.goto(`${BASE}${path}`, { waitUntil: "commit" });
  await page.waitForFunction(done, null, { timeout: 180000, polling: 50 });
  const ms = Date.now() - t;
  const snap = { ...bytes };
  await ctx.close();
  return { ms, ...snap };
}

(async () => {
  const browser = await chromium.launch();
  const out = {};
  const only = process.env.ONLY;
  for (const [name, p] of Object.entries(PROFILES)) {
    for (const [what, path, done] of [
      ["xerite", "/", () => Number(document.querySelector('[data-testid="map"]')?.getAttribute("data-hex-count")) > 0],
      ["kart", `/?${POINT}`, () => !!document.querySelector('[data-testid="final-score"]')],
    ]) {
      if (only && only !== `${name}/${what}`) continue;
      const r = [];
      for (let i = 0; i < RUNS; i += 1) r.push(await once(browser, p, path, done));
      const m = (k) => median(r.map((x) => x[k]));
      out[`${name}/${what}`] = { ms: m("ms"), hamisi: r.map((x) => x.ms), kb: { sayt: Math.round(m("own") / 1024), data: Math.round(m("data") / 1024), xerite: Math.round(m("map") / 1024) } };
    }
  }
  await browser.close();
  console.log(JSON.stringify(out, null, 1));
})().catch((e) => {
  console.error(e);
  process.exit(1);
});

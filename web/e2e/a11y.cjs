const { chromium, devices } = require("playwright");

const BASE = process.env.WEB_URL || "http://localhost:3000";
const AXE = require.resolve("axe-core/axe.min.js");
const CITY = require("../server-data/coverage.json").sumqayit;
const FAIL_ON = new Set((process.env.AXE_FAIL_ON || "critical,serious").split(","));

async function audit(page, name) {
  await page.addScriptTag({ path: AXE });
  const r = await page.evaluate(async () => {
    const res = await window.axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] },
      exclude: [[".maplibregl-canvas"]],
    });
    return res.violations.map((v) => ({ id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.slice(0, 3).map((n) => n.target.join(" ")) }));
  });
  const bad = r.filter((v) => FAIL_ON.has(v.impact));
  console.log(`${bad.length ? "FAIL" : "OK  "} ${name}: ${r.length} pozuntu (${r.map((v) => `${v.id}:${v.impact}`).join(", ") || "yoxdur"})`);
  for (const v of bad) console.log(`     ${v.id} [${v.impact}] ${v.help} → ${v.nodes.join(" | ")}`);
  return bad.length;
}

async function ready(page) {
  await page.waitForSelector('[data-testid=map][data-idle="1"]', { timeout: 60000 });
}

(async () => {
  const browser = await chromium.launch();
  let failures = 0;
  const check = async (page, name) => {
    const bad = await audit(page, name);
    failures += bad;
  };
  const jobs = [];
  for (const theme of ["light", "dark"]) {
    for (const [label, opts] of [
      ["1440", { viewport: { width: 1440, height: 900 } }],
      ["1024", { viewport: { width: 1024, height: 768 } }],
      ["375", { ...devices["iPhone 13"], viewport: { width: 375, height: 812 } }],
    ]) jobs.push(async () => {
      const ctx = await browser.newContext({ ...opts, colorScheme: theme });
      const page = await ctx.newPage();
      await page.goto(BASE + "/");
      await page.waitForSelector("[data-testid=onboarding][open]");
      await check(page, `${theme}/${label}: onboarding`);
      await page.click("[data-testid=onboarding-skip]");
      await ready(page);
      await check(page, `${theme}/${label}: boş xəritə`);
      await page.goto(BASE + "/?lat=40.37986&lon=49.84864");
      await page.waitForSelector("[data-testid=score-card]");
      await check(page, `${theme}/${label}: bal kartı`);
      await page.click("[data-testid=toggle-weights]");
      await page.waitForSelector("[data-testid=weights]");
      await check(page, `${theme}/${label}: çəkilər`);
      await page.goto(BASE + "/?qat=tree");
      await page.waitForSelector('[data-testid=map][data-tint=tree]');
      await check(page, `${theme}/${label}: ağac qatı`);
      await page.goto(BASE + "/?uygun=metro:15,market:5,min:50");
      await page.waitForSelector('[data-testid=finder][data-ready="1"]');
      await check(page, `${theme}/${label}: süzgəc nəticəsi`);
      await page.goto(BASE + "/?uygun=metro:5,quiet:95,green:95,heat:90");
      await page.waitForSelector("[data-testid=finder-relax]");
      await check(page, `${theme}/${label}: süzgəc boş nəticə`);
      await page.goto(BASE + "/?cmp=40.40276,49.84307;40.38969,49.82933");
      await page.waitForSelector("[data-testid=compare-card]");
      await check(page, `${theme}/${label}: müqayisə`);
      if (CITY) {
        await page.goto(BASE + "/?lat=40.59364&lon=49.67626");
        await page.waitForSelector("[data-testid=score-card]");
        await check(page, `${theme}/${label}: Sumqayıt bal kartı`);
        await page.goto(BASE + "/?uygun=metro:15,bus:5,raion:sumqayit");
        await page.waitForSelector('[data-testid=finder][data-ready="1"]');
        await check(page, `${theme}/${label}: Sumqayıt süzgəci`);
      }
      await page.goto(BASE + "/haqqinda");
      await page.waitForSelector("[data-testid=live-method]");
      await check(page, `${theme}/${label}: haqqında`);
      await page.goto(BASE + "/mehelle");
      await page.waitForSelector("[data-testid=mehelle-search]");
      await check(page, `${theme}/${label}: məhəllə siyahısı`);
      for (const slug of ["bine", "nesimi-rayonu", ...(CITY ? ["sumqayit"] : [])]) {
        await page.goto(`${BASE}/mehelle/${slug}`);
        await page.waitForSelector("[data-testid=mehelle-page]");
        await check(page, `${theme}/${label}: məhəllə səhifəsi ${slug}`);
      }
      await ctx.close();
    });
  }
  await Promise.all([0, 1, 2].map(async () => {
    while (jobs.length) await jobs.shift()();
  }));
  await browser.close();
  console.log(failures ? `\n${failures} kritik/ciddi pozuntu` : "\nKritik və ciddi pozuntu yoxdur");
  process.exit(failures ? 1 : 0);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});

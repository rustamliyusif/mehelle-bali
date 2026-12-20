const { chromium, devices } = require("playwright");
const path = require("path");

const BASE = process.env.WEB_URL || "http://localhost:3000";
const AXE = require.resolve("axe-core/axe.min.js");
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
  for (const theme of ["light", "dark"]) {
    for (const [label, opts] of [
      ["masaüstü", { viewport: { width: 1280, height: 860 } }],
      ["mobil", { ...devices["iPhone 13"] }],
    ]) {
      const ctx = await browser.newContext({ ...opts, colorScheme: theme });
      const page = await ctx.newPage();
      await page.goto(BASE + "/");
      await page.waitForSelector("[data-testid=onboarding][open]");
      failures += await audit(page, `${theme}/${label}: onboarding`);
      await page.click("[data-testid=onboarding-skip]");
      await ready(page);
      failures += await audit(page, `${theme}/${label}: boş xəritə`);
      await page.goto(BASE + "/?lat=40.37986&lon=49.84864");
      await page.waitForSelector("[data-testid=score-card]");
      failures += await audit(page, `${theme}/${label}: bal kartı`);
      await page.click("[data-testid=toggle-weights]");
      await page.waitForSelector("[data-testid=weights]");
      failures += await audit(page, `${theme}/${label}: çəkilər`);
      await page.goto(BASE + "/?cmp=40.40276,49.84307;40.38969,49.82933");
      await page.waitForSelector("[data-testid=compare-card]");
      failures += await audit(page, `${theme}/${label}: müqayisə`);
      await page.goto(BASE + "/haqqinda");
      await page.waitForSelector("[data-testid=live-method]");
      failures += await audit(page, `${theme}/${label}: haqqında`);
      await ctx.close();
    }
  }
  await browser.close();
  console.log(failures ? `\n${failures} kritik/ciddi pozuntu` : "\nKritik və ciddi pozuntu yoxdur");
  process.exit(failures ? 1 : 0);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});

const { chromium, devices } = require("playwright");
const path = require("path");
const fs = require("fs");

const BASE = (process.env.WEB_URL || "http://localhost:3000").replace(/\/$/, "");
const OUT = path.resolve(__dirname, "../../docs/08-frontend");
const SHOTS = process.env.SHOTS !== "0";
const ONBOARDED = () => localStorage.setItem("mehelle-bali:onboarded", "1");

const subText = async (p) => (await p.textContent('[data-testid="place-subtitle"]')).replace(/\u00a0/g, " ");

const CITY = JSON.parse(fs.readFileSync(path.join(__dirname, "../server-data/coverage.json"), "utf8")).sumqayit;
const pageUnits = JSON.parse(fs.readFileSync(path.join(__dirname, "../server-data/mehelle.json"), "utf8")).items;
const BUS_NOTE = JSON.parse(fs.readFileSync(path.join(__dirname, "../server-data/mehelle.json"), "utf8")).bus_note;
const NO_METRO = "Sumqayıtda metro yoxdur, bal avtobus dayanacağına görə hesablanır";
const API_MODE = process.env.E2E_DATA_MODE === "api";
const BACKEND = /onrender\.com|:8000\//;
const backendCalls = [];

async function withoutBackend(browser) {
  const open = browser.newContext.bind(browser);
  browser.newContext = async (opts) => {
    const ctx = await open(opts);
    ctx.on("request", (r) => {
      if (BACKEND.test(r.url())) backendCalls.push(r.url());
    });
    if (!API_MODE) await ctx.route(BACKEND, (route) => route.abort());
    return ctx;
  };
}

let passed = 0;
function assert(cond, msg) {
  if (!cond) throw new Error(`FAIL: ${msg}`);
  passed += 1;
  console.log(`ok - ${msg}`);
}

async function mapIdle(page) {
  await page.waitForSelector('[data-testid="map"][data-idle="1"]:not([data-theme-loading])', { timeout: 30000 });
}

async function settle(page) {
  await mapIdle(page);
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(800);
  await mapIdle(page);
}

async function toastWith(page, text) {
  await page.waitForFunction((t) => [...document.querySelectorAll('[data-testid="toast"]')].some((n) => n.textContent.includes(t)), text, { timeout: 10000 });
}

async function busNote(browser, errors) {
  const h3 = require("h3-js");
  const dir = path.join(__dirname, "../public/data");
  const chunks = JSON.parse(fs.readFileSync(path.join(dir, "manifest.json"), "utf8")).r10;
  const [key, digest] = Object.entries(chunks)
    .map(([k, v]) => [k, v[0]])
    .find(([k, d]) => JSON.parse(fs.readFileSync(path.join(dir, `r10/${k.slice(0, 7)}-${d}.json`), "utf8")).facts.busLine);
  const file = JSON.parse(fs.readFileSync(path.join(dir, `r10/${key.slice(0, 7)}-${digest}.json`), "utf8"));
  let sum = 0;
  const pos = file.pos.map((d) => (sum += d));
  const at = (v) => h3.cellToLatLng(h3.childPosToCell(pos[file.facts.busLine.indexOf(v)], key, 10));
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const open = async ([lat, lon]) => {
    await page.goto(`${BASE}/?lat=${lat}&lon=${lon}`);
    await page.waitForSelector('[data-testid="score-card"][aria-busy="false"]', { timeout: 30000 });
  };
  await open(at(1));
  assert((await page.textContent('[data-testid="comp-transport"] [data-testid="bus-line"]')) === "Yaxınlıqdan avtobus xətti keçir, amma datamızda yaxın dayanacaq yoxdur. Nəqliyyat balı real vəziyyətdən aşağı ola bilər.", "avtobus: qeyd kartın nəqliyyat bölməsindədir");
  assert((await page.textContent('[data-testid="score-card"]')).includes("opendata.az (CC0)"), "avtobus: AYNA kartın mənbələrindədir");
  if (file.facts.busLine.includes(0)) {
    await open(at(0));
    assert((await page.locator('[data-testid="bus-line"]').count()) === 0, "avtobus: boşluğu olmayan yerdə qeyd yoxdur");
  }
  const own = pageUnits.find((u) => u.bus_line);
  for (const [u, n] of [[own, 1], [pageUnits.find((x) => !x.bus_line), 0]]) {
    if (!u) continue;
    await page.goto(`${BASE}/mehelle/${u.slug}`);
    assert((await page.locator('[data-testid="mehelle-bus-line"]').count()) === n, `avtobus: ${u.slug} səhifəsində qeyd ${n ? "var" : "yoxdur"}`);
  }
  await page.goto(`${BASE}/haqqinda`);
  assert((await page.textContent("main")).includes("«Avtobusların hərəkət trayektoriyası»"), "avtobus: AYNA /haqqinda mənbələrindədir");
  await ctx.close();
}

async function search(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(BASE);
  await mapIdle(page);

  await page.keyboard.press("/");
  assert(await page.evaluate(() => document.activeElement?.id === "search-input"), "axtarış: '/' qısayolu inputa fokus verir");

  await page.keyboard.type("nərim");
  await page.waitForSelector('[data-testid="search-result"]');
  const count = await page.locator('[data-testid="search-result"]').count();
  assert(count > 0, `axtarış: "nərim" üçün ${count} nəticə`);
  assert((await page.locator('[data-testid="search-result"] mark').count()) > 0, "axtarış: uyğun hissə vurğulanır");
  assert(!!(await page.getAttribute('[data-testid="search-result"] >> nth=0', "data-kind")), "axtarış: nəticədə tip var");

  await page.keyboard.press("ArrowDown");
  const activeId = await page.getAttribute("#search-input", "aria-activedescendant");
  assert(!!activeId, "axtarış: ↓ ilə nəticə seçilir");
  await page.keyboard.press("Enter");
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  assert(true, "axtarış: Enter seçilmiş yerə gedir və bal kartı açılır");

  await page.click("#search-input");
  await page.fill("#search-input", "");
  await page.waitForSelector('[data-testid="recent-item"]');
  assert((await page.locator('[data-testid="recent-item"]').count()) >= 1, "axtarış: son axtarışlar boş inputda görünür");
  await page.keyboard.press("Escape");
  assert(!(await page.isVisible('[data-testid="recent-item"]')), "axtarış: Esc siyahını bağlayır");
  await ctx.close();
}

async function cardAndShare(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ["clipboard-read", "clipboard-write"] });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${BASE}/?lat=40.39410&lon=49.85230`);
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });

  const final = Number(await page.textContent('[data-testid="final-score"]'));
  assert(final >= 0 && final <= 100, `kart: yekun bal ${final}`);
  assert((await page.textContent('[data-testid="score-summary"]')).trim().length > 10, "kart: bir cümləlik xülasə var");
  assert((await page.locator('[data-testid^="comp-"]').count()) === 6, "kart: 6 komponent");

  await page.click('[data-testid="info-transport"]');
  await page.waitForSelector('[data-testid="info-transport-pop"]:popover-open');
  assert(true, "kart: ⓘ popover açılır");
  await page.evaluate(() => document.querySelector('[data-testid="info-transport-pop"]').hidePopover());

  await page.click('[data-testid="share"]');
  await toastWith(page, "kopyalandı");
  const url = await page.evaluate(() => navigator.clipboard.readText());
  assert(/\/yer\?.*lat=40\.394/.test(url), `paylaşma: link kopyalandı (${url.replace(BASE, "")})`);

  const q = await ctx.newPage();
  await q.goto(url);
  await q.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  const final2 = Number(await q.textContent('[data-testid="final-score"]'));
  assert(final2 === final, "paylaşma: link eyni yeri və balı açır");
  const og = await q.getAttribute('meta[property="og:image"]', "content");
  assert(!!og && og.includes("/api/card"), "paylaşma: dinamik OG şəkli");
  const ogRes = await q.request.get(og);
  assert(ogRes.ok() && ogRes.headers()["content-type"] === "image/png", "paylaşma: OG şəkli PNG qaytarır");

  await page.click('[data-testid="save-toggle"]');
  await page.fill("#save-name", "Test yeri");
  await page.keyboard.press("Enter");
  await page.click('[data-testid="toggle-saved"]');
  await page.waitForSelector('[data-testid="saved-item"]');
  assert((await page.textContent('[data-testid="saved-item"]')).includes("Test yeri"), "kart: yer adla saxlanılanlara düşür");
  await ctx.close();
}

async function emptyCompare(page) {
  await page.goto(`${BASE}/?lat=40.4093&lon=49.8671&z=12`);
  await page.waitForSelector('[data-testid="score-card"][aria-busy="false"]', { timeout: 30000 });
  await page.click('[data-testid="toggle-compare"]');
  await page.click('[data-testid="compare-remove-A"]');
  await page.waitForSelector('[data-testid^="compare-col-"]', { state: "detached" });
  await mapIdle(page);
}

async function placeNames(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ["clipboard-read", "clipboard-write"] });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const title = async (p) => (await p.locator("#score-title").evaluate((n) => n.firstChild?.textContent ?? "")).trim();
  const kind = (p) => p.getAttribute("#score-title", "data-kind");

  await page.goto(BASE);
  await mapIdle(page);
  await page.click("#search-input");
  await page.keyboard.type("Avtovağzal");
  await page.waitForSelector('[data-testid="search-result"][data-kind="metro"]');
  await page.click('[data-testid="search-result"][data-kind="metro"] >> nth=0');
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  await page.waitForFunction(() => document.querySelector("#score-title")?.textContent.startsWith("Avtovağzal"), null, { timeout: 15000 });
  assert((await title(page)) === "Avtovağzal", "yer adı: Avtovağzal axtarışı → başlıq \"Avtovağzal\"");
  const sub = await subText(page);
  assert(sub.endsWith("Binəqədi rayonu · Bakı"), `yer adı: alt sətirdə məhəllə/rayon (${sub})`);
  assert(new URL(page.url()).searchParams.get("ad") === "Avtovağzal", "yer adı: seçilmiş ad URL-də (ad=) saxlanılır");
  const metro = await page.textContent('[data-testid="metro-line"]');
  assert(/metrosuna \d+ dəq/.test(metro), `yer adı: xülasədə ən yaxın metro (${metro.trim()})`);

  await page.click('[data-testid="share"]');
  await toastWith(page, "kopyalandı");
  const url = await page.evaluate(() => navigator.clipboard.readText());
  assert(url.includes("ad="), "yer adı: paylaşılan link adı daşıyır");
  const q = await ctx.newPage();
  await q.goto(url);
  await q.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  assert((await title(q)) === "Avtovağzal", "yer adı: /yer linki eyni başlığı göstərir");
  assert((await q.title()).startsWith("Avtovağzal:"), "yer adı: səhifə başlığı və OG adı istifadə edir");
  const og = await q.getAttribute('meta[property="og:image"]', "content");
  assert(og.includes("ad="), "yer adı: OG şəkli adı alır");
  await q.close();

  await page.click('[data-testid="save-toggle"]');
  assert((await page.inputValue("#save-name")) === "Avtovağzal", "yer adı: saxlama adı standart olaraq yer adıdır");
  await page.keyboard.press("Enter");
  await page.click('[data-testid="toggle-saved"]');
  await page.waitForSelector('[data-testid="saved-item"]');
  assert((await page.textContent('[data-testid="saved-item"]')).includes("Avtovağzal"), "yer adı: Saxlanılanlarda yer adı");

  for (const q of ["Hökməli", "Xırdalan", "Masazır"]) {
    await page.goto(BASE);
    await mapIdle(page);
    await page.click("#search-input");
    await page.keyboard.type(q);
    await page.waitForSelector('[data-testid="search-result"][data-kind="place"]');
    await page.click('[data-testid="search-result"][data-kind="place"] >> nth=0');
    await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
    await page.waitForFunction((t) => document.querySelector("#score-title")?.textContent.startsWith(t), q, { timeout: 15000 });
    const s = await subText(page);
    assert(s.endsWith("Abşeron rayonu") && !s.split(" · ").includes("Bakı") && !s.split(" · ").includes(q), `region: ${q} → "${s}"`);
    if (q === "Masazır") {
      await page.click('[data-testid="share"]');
      await toastWith(page, "kopyalandı");
      const u = await page.evaluate(() => navigator.clipboard.readText());
      const y = await ctx.newPage();
      await y.goto(u);
      await y.waitForSelector('[data-testid="place-subtitle"]', { timeout: 30000 });
      assert((await subText(y)) === s, "region: /yer linki eyni alt sətri göstərir");
      const ogUrl = await y.getAttribute('meta[property="og:image"]', "content");
      assert((await y.request.get(ogUrl)).ok(), "region: OG şəkli yaranır");
      await y.close();
      await page.click('[data-testid="save-toggle"]');
      await page.keyboard.press("Enter");
      await page.click('[data-testid="toggle-saved"]');
      await page.waitForSelector('[data-testid="saved-subtitle"]');
      const ss = await page.locator('[data-testid="saved-item"]', { hasText: "Masazır" }).locator('[data-testid="saved-subtitle"]').textContent();
      assert(ss === s, `region: Saxlanılanlarda alt sətir (${ss})`);
      await page.keyboard.press("Escape");
    }
  }

  await page.goto(`${BASE}/?lat=40.379862&lon=49.848636`);
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  await page.waitForFunction(() => document.querySelector("#score-title")?.dataset.kind, null, { timeout: 15000 });
  assert((await title(page)) === "28 May" && (await kind(page)) === "metro", "yer adı: 28 May metrosu yanında klik → metro adı");
  assert((await subText(page)) === "Nəsimi rayonu · Bakı", "region: 28 May → \"Nəsimi rayonu · Bakı\"");

  await page.goto(`${BASE}/?lat=40.40930&lon=49.86750`);
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  await page.waitForFunction(() => document.querySelector("#score-title")?.dataset.kind, null, { timeout: 15000 });
  const rk = await kind(page);
  const rt = await title(page);
  assert(["address", "street", "place", "building", "complex"].includes(rk) && !/rayonu$/.test(rt), `yer adı: yaşayış məhəlləsində klik → ${rk} (${rt})`);
  if (rt.endsWith(" yaxınlığı") && rk !== "street") assert(await page.isVisible('[data-testid="place-distance"]'), "yer adı: 30 m-dən uzaqda \"~N m\" göstərilir");
  assert((await subText(page)).includes("rayonu"), "yer adı: alt sətirdə rayon");

  await page.goto(`${BASE}/?lat=40.3925&lon=49.8195`);
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  await page.waitForFunction(() => document.querySelector("#score-title")?.dataset.kind, null, { timeout: 15000 });
  assert((await title(page)) === "Yasamal rayonu" && (await kind(page)) === "raion", "yer adı: heç nə tapılmasa rayon adına qayıdır");

  await emptyCompare(page);
  await page.mouse.click(520, 480);
  await page.waitForTimeout(300);
  await page.mouse.click(620, 420);
  await page.waitForSelector('[data-testid="compare-table"]', { timeout: 30000 });
  await page.waitForFunction(() => [...document.querySelectorAll('[data-testid^="compare-title-"]')].every((n) => n.textContent.trim() && !n.querySelector(".skeleton")), null, { timeout: 15000 });
  const cols = await page.locator('[data-testid^="compare-title-"]').allTextContents();
  assert(cols.length === 2 && cols.every((t) => t.trim() && t !== "Seçilmiş nöqtə"), `yer adı: müqayisə sütunlarında dəqiq ad (${cols.join(" | ")})`);
  await ctx.close();
}

async function subtitleWrap(browser, errors) {
  const long = "Şuşa qəsəbəsi \\ Kürdəxanı · Sabunçu rayonu · Bakı";
  for (const [label, opts] of [
    ["desktop", { viewport: { width: 1280, height: 800 } }],
    ["mobil", { ...devices["iPhone 13"] }],
  ]) {
    const ctx = await browser.newContext(opts);
    await ctx.addInitScript(ONBOARDED);
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(`${BASE}/?lat=40.54732&lon=49.88247`);
    await page.waitForSelector('[data-testid="place-subtitle"]', { timeout: 30000 });
    if (label === "mobil") await page.waitForSelector('[data-testid="card-panel"][data-snap]');
    const m = await page.$eval('[data-testid="place-subtitle"]', (n) => {
      const cs = getComputedStyle(n);
      const lh = parseFloat(cs.lineHeight);
      return { text: n.textContent.replace(/\u00a0/g, " "), over: n.scrollWidth - n.clientWidth, ellipsis: cs.textOverflow, ws: cs.whiteSpace, lines: Math.round(n.getBoundingClientRect().height / lh) };
    });
    assert(m.text === long, `alt sətir (${label}): tam mətn "${m.text}"`);
    assert(m.over <= 0 && m.ellipsis !== "ellipsis" && m.ws !== "nowrap", `alt sətir (${label}): kəsilmir, ellipsis yoxdur`);
    if (label === "mobil") assert(m.lines >= 2, `alt sətir (mobil): uzun ad ${m.lines} sətrə keçir`);
    await ctx.close();
  }
}

async function toggleAndTheme(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: "light" });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(BASE);
  await mapIdle(page);

  const btn = page.locator('[data-testid="toggle-hexes"]');
  const before = await btn.getAttribute("aria-pressed");
  await btn.click();
  assert((await btn.getAttribute("aria-pressed")) !== before, "toggle: hexagon düyməsi vəziyyətini dəyişir");
  assert((await page.evaluate(() => localStorage.getItem("mehelle-bali:hexes"))) === (before === "true" ? "0" : "1"), "toggle: seçim localStorage-də saxlanılır");
  await page.keyboard.press("h");
  assert((await btn.getAttribute("aria-pressed")) === before, "toggle: H qısayolu işləyir");

  assert((await page.getAttribute("html", "data-theme")) === "light", "tema: sistem rejimi açıq temanı götürür");
  const darkStyle = page.waitForResponse((r) => r.url().includes("/styles/dark"));
  await page.click('[data-testid="theme-dark"]');
  await darkStyle;
  assert((await page.getAttribute("html", "data-theme")) === "dark", "tema: tünd tema aktivdir");
  assert(true, "tema: xəritə tünd stilə keçir");
  await mapIdle(page);

  await page.reload();
  const first = await page.evaluate(() => document.documentElement.getAttribute("data-theme"));
  assert(first === "dark", "tema: seçim reload-dan sonra qalır (flash yoxdur)");
  await page.click('[data-testid="theme-system"]');
  assert((await page.getAttribute("html", "data-theme")) === "light", "tema: sistem rejiminə qayıdır");
  await ctx.close();
}

async function compare(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ["clipboard-read", "clipboard-write"] });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await emptyCompare(page);
  for (const [x, y] of [
    [520, 480],
    [620, 420],
    [450, 600],
  ]) {
    await page.mouse.click(x, y);
    await page.waitForTimeout(300);
  }
  await page.waitForSelector('[data-testid="compare-table"]', { timeout: 30000 });
  assert((await page.locator('[data-testid^="compare-col-"]').count()) === 3, "müqayisə: 3 sütun");
  assert((await page.locator("[data-win]").count()) > 0, "müqayisə: qaliblər vurğulanır");
  assert(await page.isVisible('[data-testid="radar"]'), "müqayisə: radar diaqram");

  await page.mouse.click(700, 650);
  await toastWith(page, "Ən çox");
  assert((await page.locator('[data-testid^="compare-col-"]').count()) === 3, "müqayisə: 4-cü yer əlavə olunmur, bildiriş çıxır");

  await page.click('[data-testid="compare-share"]');
  await toastWith(page, "Müqayisə linki");
  const url = await page.evaluate(() => navigator.clipboard.readText());
  assert(url.includes("cmp="), "müqayisə: link kopyalandı");
  const q = await ctx.newPage();
  await q.goto(url);
  await q.waitForSelector('[data-testid="compare-table"]', { timeout: 30000 });
  assert((await q.locator('[data-testid^="compare-col-"]').count()) === 3, "müqayisə: link 3 yeri bərpa edir");
  await q.click('[data-testid="compare-remove-B"]');
  assert((await q.locator('[data-testid^="compare-col-"]').count()) === 2, "müqayisə: yer silinir");
  await ctx.close();
}

async function mobileSheet(browser, errors) {
  const ctx = await browser.newContext({ ...devices["iPhone 13"] });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(BASE);
  await mapIdle(page);

  await page.tap('[data-testid="map"]', { position: { x: 200, y: 450 } });
  await page.waitForSelector('[data-testid="card-panel"][data-snap="half"]');
  assert(true, "mobil: kart bottom sheet kimi yarım hündürlükdə açılır");

  const drag = async (dy) => {
    const box = await page.locator('[data-testid="sheet-handle"]').boundingBox();
    const x = box.x + box.width / 2;
    const y = box.y + box.height / 2;
    await page.mouse.move(x, y);
    await page.mouse.down();
    for (let i = 1; i <= 10; i += 1) await page.mouse.move(x, y + (dy * i) / 10);
    await page.mouse.up();
    await page.waitForTimeout(450);
  };
  await drag(-400);
  assert((await page.getAttribute('[data-testid="card-panel"]', "data-snap")) === "full", "mobil: yuxarı sürüşdürmə tam hündürlük");
  await drag(330);
  assert((await page.getAttribute('[data-testid="card-panel"]', "data-snap")) !== "full", "mobil: aşağı sürüşdürmə kiçildir");
  await drag(250);
  await page.waitForTimeout(200);
  assert((await page.locator('[data-testid="card-panel"]').count()) === 0, "mobil: aşağı çəkib bağlamaq");

  const small = await page.$$eval("button, a, input, [role=option]", (els) =>
    els
      .filter((e) => {
        const r = e.getBoundingClientRect();
        if (!r.width || !r.height || e.closest(".maplibregl-ctrl-attrib")) return false;
        const after = getComputedStyle(e, "::after");
        const w = Math.max(r.width, parseFloat(after.width) || 0);
        const h = Math.max(r.height, parseFloat(after.height) || 0);
        return w < 44 || h < 44;
      })
      .map((e) => (e.getAttribute("aria-label") || e.textContent || "").trim().slice(0, 30)),
  );
  assert(small.length === 0, `mobil: 44px-dən kiçik toxunma hədəfi yoxdur${small.length ? ` (${small.join(", ")})` : ""}`);
  await ctx.close();
}

const SAT = process.env.E2E_ARCGIS === "1";
const TILE = fs.readFileSync(path.resolve(__dirname, "../public/icons/icon-512.png"));

async function basemap(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const tiles = [];
  await ctx.route(/ibasemaps-api\.arcgis\.com/, (route) => {
    tiles.push(route.request().url());
    return route.fulfill({ status: 200, contentType: "image/png", body: TILE });
  });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const map = page.locator('[data-testid="map"]');

  if (!SAT) {
    await page.goto(`${BASE}/?base=sat`);
    await mapIdle(page);
    assert((await page.locator('[data-testid="basemap-switch"]').count()) === 0, "fon: açar yoxdursa 'Peyk' düyməsi gizlidir");
    assert((await map.getAttribute("data-basemap")) === "map", "fon: açarsız ?base=sat nəzərə alınmır, xəritə fonu qalır");
    assert(tiles.length === 0, "fon: açarsız peyk sorğusu getmir");
    await ctx.close();
    return;
  }

  await page.goto(BASE);
  await mapIdle(page);
  assert(await page.isVisible('[data-testid="basemap-switch"]'), "fon: açar varsa düymə görünür");
  assert((await map.getAttribute("data-basemap")) === "map", "fon: default 'Xəritə'");
  assert(tiles.length === 0, "fon: 'Peyk' seçilməyənə qədər peyk sorğusu yoxdur (lazy)");
  const mapOpacity = Number(await map.getAttribute("data-hex-opacity"));

  await page.click('[data-testid="basemap-sat"]');
  await page.waitForSelector('[data-testid="map"][data-basemap="sat"]');
  await mapIdle(page);
  assert(tiles.length > 0, `fon: peyk tile-ları yüklənir (${tiles.length} sorğu)`);
  assert(tiles.every((u) => /^https:\/\/ibasemaps-api\.arcgis\.com\/arcgis\/rest\/services\/World_Imagery\/MapServer\/tile\/\d+\/\d+\/\d+\?token=/.test(u)), "fon: tile URL-i World Imagery map tile service formatındadır (z/y/x)");
  assert((await page.getAttribute('[data-testid="basemap-sat"]', "aria-checked")) === "true", "fon: 'Peyk' seçilib");
  const satOpacity = Number(await map.getAttribute("data-hex-opacity"));
  assert(satOpacity === 0.45 && satOpacity < mapOpacity, `fon: peykdə hexagon şəffaflığı ${mapOpacity} → ${satOpacity}`);
  const attrib = await page.textContent(".maplibregl-ctrl-attrib");
  assert(attrib.includes("Powered by Esri") && attrib.includes("Maxar") && attrib.includes("OpenStreetMap contributors"), "fon: Esri və OSM atribusiyası");
  assert(new URL(page.url()).searchParams.get("base") === "sat", "fon: URL-də ?base=sat");
  assert((await page.evaluate(() => localStorage.getItem("mehelle-bali:basemap"))) === "sat", "fon: seçim localStorage-də");

  await page.click('[data-testid="toggle-hexes"]');
  assert((await map.getAttribute("data-hex-visibility")) === "none", "fon: peykdə hexagon toggle gizlədir");
  await page.click('[data-testid="toggle-hexes"]');
  assert((await map.getAttribute("data-hex-visibility")) === "visible", "fon: peykdə hexagon toggle göstərir");

  const q = await ctx.newPage();
  await q.goto(BASE);
  await q.waitForSelector('[data-testid="map"][data-basemap="sat"]');
  assert(true, "fon: localStorage seçimi yeni səhifədə bərpa olunur");
  await q.close();

  await page.keyboard.press("b");
  await page.waitForSelector('[data-testid="map"][data-basemap="map"]');
  assert(!new URL(page.url()).searchParams.has("base"), "fon: B qısayolu 'Xəritə'yə qaytarır, URL təmizlənir");
  await ctx.close();
}

async function zoomTiers(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const calls = [];
  const files = [];
  const chunks = () => files.filter((f) => f.startsWith("/data/r10/"));
  page.on("request", (r) => {
    const u = new URL(r.url());
    if (u.pathname === "/hexes" && r.method() === "GET") calls.push({ zoom: Number(u.searchParams.get("zoom")), bbox: u.searchParams.get("bbox").split(",").map(Number) });
    if (u.pathname.startsWith("/data/")) files.push(u.pathname);
  });
  const layer = API_MODE ? page.waitForResponse((r) => new URL(r.url()).pathname === "/hexes") : null;
  await page.goto(BASE);
  const native = API_MODE ? ((await (await page.request.get(`${new URL((await layer).url()).origin}/health`)).json()).resolution ?? 9) : 10;
  const map = page.locator('[data-testid="map"]');
  await settle(page);
  if (API_MODE) assert(calls.length > 0 && calls.every((c) => c.zoom < 13), "zoom: uzaq görünüşdə yalnız zoom<13 sorğusu gedir");
  else assert(files.length === 1 && files[0].startsWith("/data/agg-"), `zoom: uzaq görünüşdə yalnız res 9 aqreqatı yüklənir (${files.join(", ")})`);
  assert((await map.getAttribute("data-hex-res")) === "9", "zoom: uzaq görünüşdə res 9 hexagonları");

  const far = calls.length;
  const { x, y, width, height } = await map.boundingBox();
  await page.mouse.move(x + width / 2, y + height / 2);
  const steps = CITY ? 20 : 12;
  for (let i = 0; i < steps; i++) await page.mouse.wheel(0, -120);
  await page.waitForFunction((n) => document.querySelector('[data-testid="map"]').getAttribute("data-hex-res") === n, String(native), { timeout: 15000 });
  await settle(page);
  if (API_MODE) {
  const near = calls.slice(far).filter((c) => c.zoom >= 13);
  assert(near.length >= 1 && near.length <= 3, `zoom: yaxınlaşdıqda sorğular debounce olunur (${steps} təkər addımı, ${near.length} sorğu)`);
  const last = near[near.length - 1].bbox;
  assert(last[2] - last[0] < 0.25 && last[3] - last[1] < 0.15, "zoom: yaxın görünüşdə yalnız görünən ərazi istənilir");
  } else {
    const n = chunks().length;
    assert(n >= 1 && n <= 12 && new Set(chunks()).size === n, `zoom: yaxın görünüşdə yalnız görünən hissələr, hərəsi bir dəfə yüklənir (${n} / 76)`);
  }
  assert(Number(await map.getAttribute("data-hex-count")) > 0, `zoom: yaxın görünüşdə res ${native} hexagonları görünür`);

  for (let i = 0; i < 24; i++) await page.mouse.wheel(0, 120);
  await page.waitForFunction(() => document.querySelector('[data-testid="map"]').getAttribute("data-hex-res") === "9", null, { timeout: 15000 });
  assert(true, "zoom: uzaqlaşdıqda res 9 aqreqatı qayıdır");
  await ctx.close();
}

async function staticData(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  let release;
  const gate = new Promise((r) => (release = r));
  await page.route("**/api/place?*", async (route) => {
    await gate;
    await route.continue();
  });
  await page.goto(`${BASE}/?lat=40.379862&lon=49.848636`);
  await page.waitForSelector('[data-testid="final-score"]', { timeout: 30000 });
  assert((await page.locator("#score-title .skeleton").count()) === 1 && (await page.locator('[data-testid^="comp-"]').count()) === 6, "statik: kart yer adını gözləmədən açılır");
  release();
  await page.waitForFunction(() => document.querySelector("#score-title")?.dataset.kind === "metro", null, { timeout: 15000 });
  assert((await page.locator("#score-title").textContent()).startsWith("28 May"), "statik: yer adı sonra gəlir");

  await page.unroute("**/api/place?*");
  await page.route("**/api/place?*", (route) => route.abort());
  await page.goto(`${BASE}/?lat=40.40930&lon=49.86750`);
  await page.waitForSelector('[data-testid="final-score"]', { timeout: 30000 });
  await page.waitForFunction(() => !document.querySelector("#score-title .skeleton"), null, { timeout: 15000 });
  assert(await page.isVisible('[data-testid="final-score"]'), "statik: ad xidməti cavab verməsə də bal qalır");

  await page.unroute("**/api/place?*");
  let missing = 0;
  await page.route("**/data/agg-*.json", (route) => {
    missing += 1;
    return missing === 1 ? route.fulfill({ status: 404, body: "" }) : route.continue();
  });
  const again = page.waitForRequest((r) => r.url().includes("/data/manifest.json"));
  await page.goto(BASE);
  await again;
  await page.waitForFunction(() => Number(document.querySelector('[data-testid="map"]')?.getAttribute("data-hex-count")) > 0, null, { timeout: 30000 });
  assert(true, "statik: köhnə fayl silinibsə, manifest yenidən oxunur və xəritə açılır");

  const heavy = page.waitForResponse((r) => r.url().includes("/data/scores-"));
  await page.goto(`${BASE}/?w_transport=0&w_education=0&w_daily=0&w_green=50&w_noise=50&w_heat=0`);
  assert((await heavy).ok(), "statik: öz çəkilərində res 9 balı res 10 ballarından dəqiq hesablanır");

  await page.goto(`${BASE}/?lat=41.2&lon=48.0`);
  await page.waitForSelector('[data-testid="state-outside"]', { timeout: 30000 });
  assert(true, "statik: əhatə xaricindəki nöqtə tanınır");
  await ctx.close();
}

async function narrowSearch(browser, errors) {
  for (const width of [768, 1024, 1280]) {
    const ctx = await browser.newContext({ viewport: { width, height: 760 } });
    await ctx.addInitScript(ONBOARDED);
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(BASE);
    await page.fill("#search-input", "nərimanov");
    await page.waitForSelector('[data-testid="search-result"]');
    const m = await page.evaluate(() => {
      const w = (s) => document.querySelector(s).getBoundingClientRect();
      const names = [...document.querySelectorAll('[data-testid="result-name"]')].map((n) => ({ text: n.textContent, w: n.getBoundingClientRect().width, clipped: n.scrollWidth > n.clientWidth + 1 }));
      return { input: w("#search-input").width, list: w('[data-testid="search-list"]'), theme: w('[data-testid="theme-switcher"]').right, names, scroll: document.documentElement.scrollWidth };
    });
    assert(m.input >= 224, `${width} px: axtarış xanası ${Math.round(m.input)} px`);
    assert(m.list.width >= 320 && m.list.right <= width, `${width} px: siyahı ${Math.round(m.list.width)} px, ekrana sığır`);
    assert(m.names.length > 0 && m.names.every((n) => n.text.length > 2 && n.w >= 120 && !n.clipped), `${width} px: bütün ${m.names.length} nəticənin adı görünür`);
    assert(m.theme <= width && m.scroll <= width, `${width} px: alət düymələri ekrandan çıxmır`);
    for (const id of ["weights", "hexes", "compare", "saved"]) {
      const name = (await page.textContent(`[data-testid="toggle-${id}"]`)).trim();
      if (!name) throw new Error(`FAIL: ${width} px: ${id} düyməsinin adı yoxdur`);
    }
    await ctx.close();
  }
}

async function mobileTitle(browser, errors) {
  const ctx = await browser.newContext({ ...devices["iPhone 13"], viewport: { width: 375, height: 812 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const overlap = () =>
    page.evaluate(() => {
      const c = document.querySelector('[data-testid="panel-close"]').getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(document.querySelector("#score-title"));
      return [...range.getClientRects()].some((r) => r.right > c.left && r.left < c.right && r.bottom > c.top && r.top < c.bottom);
    });
  for (const ad of ["Məmməd Əmin Rəsulzadə küçəsi ilə Üzeyir Hacıbəyli prospektinin kəsişməsi", "Azərbaycandövlətiqtisaduniversitetininyataqxanası", "Nərimanov"]) {
    await page.goto(`${BASE}/?lat=40.39410&lon=49.85230&ad=${encodeURIComponent(ad)}`);
    await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
    assert(!(await overlap()), `375 px: "${ad.slice(0, 24)}…" adı × düyməsi ilə üst-üstə düşmür`);
  }
  await ctx.close();
}

async function fallbackBeside(page, what) {
  const m = await page.evaluate(() => {
    const box = (id) => document.querySelector(`[data-testid="${id}"]`)?.getBoundingClientRect();
    const left = box("weights-panel")?.right ?? 0;
    const right = box("card-panel").left;
    const parts = [...document.querySelector('[data-testid="map-fallback-body"]').querySelectorAll("p, button, svg")].map((n) => n.getBoundingClientRect());
    return { left, right, min: Math.min(...parts.map((r) => r.left)), max: Math.max(...parts.map((r) => r.right)) };
  });
  const off = Math.abs((m.min + m.max) / 2 - (m.left + m.right) / 2);
  assert(m.min >= m.left && m.max <= m.right && off <= 12, `WebGL yoxdur: izah boş sahənin ortasındadır (${what}, fərq ${Math.round(off)} px)`);
}

async function noWebgl(_browser, errors) {
  const nb = await chromium.launch({ args: ["--disable-3d-apis"] });
  await withoutBackend(nb);
  try {
    for (const opts of [{ viewport: { width: 1280, height: 800 } }, { ...devices["iPhone 13"] }]) {
      const tag = opts.isMobile ? "mobil" : "masaüstü";
      const ctx = await nb.newContext(opts);
      await ctx.addInitScript(ONBOARDED);
      const page = await ctx.newPage();
      page.on("pageerror", (e) => errors.push(e.message));
      await page.goto(BASE);
      await page.waitForSelector('[data-testid="map-fallback"][data-reason="webgl"]', { timeout: 30000 });
      assert((await page.textContent('[data-testid="map-fallback"]')).includes("WebGL2"), `WebGL yoxdur (${tag}): xəritə yerinə izah göstərilir`);
      await page.fill("#search-input", "nərimanov");
      await page.waitForSelector('[data-testid="search-result"]');
      await page.keyboard.press("Enter");
      await page.waitForSelector('[data-testid="final-score"]');
      assert(Number(await page.textContent('[data-testid="final-score"]')) > 0, `WebGL yoxdur (${tag}): axtarış və bal kartı işləyir`);
      if (!opts.isMobile) await fallbackBeside(page, "bal kartı");
      await page.click('[data-testid="toggle-compare"]');
      await page.fill("#search-input", "28 may");
      await page.waitForFunction(() => document.querySelector('[data-testid="search-result"]')?.textContent.includes("28 May"));
      await page.keyboard.press("Enter");
      await page.waitForSelector('[data-testid="compare-col-B"]');
      assert(Number(await page.locator('[data-testid="compare-row-final"] td').nth(1).locator(".tnum").textContent()) > 0, `WebGL yoxdur (${tag}): müqayisə işləyir`);
      if (!opts.isMobile) {
        await fallbackBeside(page, "müqayisə");
        await page.click('[data-testid="toggle-weights"]');
        await page.waitForSelector('[data-testid="weights-panel"]');
        await fallbackBeside(page, "müqayisə və çəkilər");
        await page.click('[data-testid="toggle-weights"]');
        await page.setViewportSize({ width: 768, height: 800 });
        await fallbackBeside(page, "müqayisə, 768 px");
      }
      await ctx.close();
    }
  } finally {
    await nb.close();
  }
}

async function errorPage(browser) {
  for (const [tag, all] of [["səhifə", false], ["ümumi", true]]) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    await ctx.addInitScript(ONBOARDED);
    await ctx.addInitScript((everything) => {
      const real = window.matchMedia.bind(window);
      window.matchMedia = (q) => {
        if (everything || q === "(max-width: 767px)") throw new Error("e2e");
        return real(q);
      };
    }, all);
    const page = await ctx.newPage();
    await page.goto(BASE);
    await page.waitForSelector('[data-testid="error-page"]', { timeout: 15000 });
    const text = await page.textContent("body");
    assert(text.includes("Səhifə açılmadı") && text.includes("Yenidən cəhd et") && !/couldn.t load|Reload/.test(text), `xəta səhifəsi Azərbaycancadır (${tag})`);
    await ctx.close();
  }
}

async function firstVisit(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(BASE);
  await page.waitForSelector('[data-testid="onboarding"][open]', { timeout: 15000 });
  await page.waitForFunction(() => Number(document.querySelector('[data-testid="map"]')?.getAttribute("data-hex-count")) > 0, null, { timeout: 30000 });
  assert(await page.isVisible('[data-testid="onboarding"][open]'), "ilk giriş: pəncərə açıq ikən xəritə və hexagonlar arxada yüklənir");
  await page.click('[data-testid="onboarding-skip"]');
  await page.waitForSelector('[data-testid="onboarding"]', { state: "detached" });
  assert(Number(await page.getAttribute('[data-testid="map"]', "data-hex-count")) > 0, "ilk giriş: pəncərə bağlananda xəritə hazırdır");
  await page.reload();
  await mapIdle(page);
  assert((await page.locator('[data-testid="onboarding"]').count()) === 0, "ilk giriş: pəncərə ikinci dəfə çıxmır");
  await ctx.close();
}

async function mapLabels(browser, errors) {
  for (const theme of ["dark", "light"]) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: theme });
    await ctx.addInitScript(ONBOARDED);
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(BASE);
    await mapIdle(page);
    assert((await page.getAttribute('[data-testid="map"]', "data-labels-on-top")) === "1", `yazılar hexagonların üstündədir (${theme})`);
    if (theme === "dark" && process.env.E2E_ARCGIS) {
      await page.click('[data-testid="basemap-sat"]');
      await page.waitForSelector('[data-testid="map"][data-basemap="sat"]');
      assert((await page.getAttribute('[data-testid="map"]', "data-labels-on-top")) === "1", "yazılar hexagonların üstündədir (peyk)");
    }
    await ctx.close();
  }
}

async function aboutPage(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${BASE}/haqqinda`);
  assert((await page.title()).split("Məhəllə Balı").length === 2, `haqqında: başlıqda ad bir dəfədir (${await page.title()})`);
  const text = await page.textContent("main");
  assert(text.includes("Bal açıq mənbələrdə (OpenStreetMap, Overture Maps, opendata.az) olanı ölçür") && !text.includes("Bal OSM-də olanı ölçür"), "haqqında: bal açıq mənbələr ilə izah olunur");
  assert(/Vercel.*IP ünvanı/s.test(await page.textContent('[data-testid="privacy-hosting"]')), "haqqında: hostinqin sorğu jurnalı izah olunur");
  await ctx.close();
}

async function serviceWorker(browser, errors) {
  for (const blocked of [false, true]) {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
    await ctx.addInitScript(ONBOARDED);
    if (blocked) await ctx.route("**/sw.js", (r) => r.abort());
    const page = await ctx.newPage();
    const logs = [];
    page.on("console", (m) => logs.push(m.text()));
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(BASE);
    if (!blocked) await page.waitForFunction(async () => !!(await navigator.serviceWorker.getRegistration("/"))?.active, null, { timeout: 15000 });
    await mapIdle(page);
    await page.reload();
    await mapIdle(page);
    await page.waitForTimeout(1500);
    assert(!logs.some((l) => /fetching the script|ServiceWorker/i.test(l)), `service worker: ${blocked ? "sw.js əlçatmaz olanda" : "adi halda"} konsolda qeydiyyat xətası yoxdur`);
    await ctx.close();
  }
}

async function serviceWorkerRejected(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  await ctx.addInitScript(() => {
    window.__rejections = [];
    window.addEventListener("unhandledrejection", (e) => window.__rejections.push(String(e.reason)));
  });
  let attempts = 0;
  await ctx.route("**/sw.js", (r) => {
    if (r.request().headers()["service-worker"] !== "script") return r.continue();
    attempts += 1;
    return r.abort();
  });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(BASE);
  await page.waitForFunction(() => !!localStorage.getItem("mehelle-bali:sw-failed"), null, { timeout: 15000 });
  const first = attempts;
  assert(first > 0 && (await page.evaluate(() => window.__rejections.length)) === 0, "service worker: sw.js açılır, register uğursuzdur, xəta tutulur");
  await page.reload();
  await mapIdle(page);
  await page.waitForTimeout(1500);
  assert(attempts === first, "service worker: uğursuz qeydiyyat növbəti açılışda təkrarlanmır");
  await page.fill("#search-input", "nərimanov");
  await page.waitForSelector('[data-testid="search-result"]');
  await page.keyboard.press("Enter");
  await page.waitForSelector('[data-testid="final-score"]');
  assert((await page.evaluate(() => window.__rejections.length)) === 0, "service worker: qeydiyyatsız xəritə, axtarış və bal kartı işləyir");
  await ctx.close();
}

async function weightsShareDownload(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1024, height: 800 }, permissions: ["clipboard-read", "clipboard-write"], acceptDownloads: true });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(`${BASE}/?lat=40.39410&lon=49.85230`);
  await page.waitForSelector('[data-testid="final-score"]', { timeout: 30000 });
  await page.waitForFunction(() => !document.querySelector('[data-testid="save-toggle"]').disabled);
  const before = await page.textContent('[data-testid="final-score"]');
  await page.click('[data-testid="toggle-weights"]');
  const slider = page.locator('[data-testid="weights-panel"] input[type="range"]').first();
  await slider.focus();
  await page.keyboard.press("End");
  await page.waitForFunction((b) => document.querySelector('[data-testid="final-score"]')?.textContent !== b, before, { timeout: 15000 });
  const after = await page.textContent('[data-testid="final-score"]');
  assert(/w_/.test(page.url()), `çəkilər paneli: slayder balı dəyişir (${before} → ${after})`);
  await page.click('[data-testid="share"]');
  await toastWith(page, "kopyalandı");
  const url = await page.evaluate(() => navigator.clipboard.readText());
  const q = await ctx.newPage();
  await q.goto(url);
  await q.waitForSelector('[data-testid="final-score"]', { timeout: 30000 });
  assert((await q.textContent('[data-testid="final-score"]')) === after, "paylaşma linki öz çəkilərini və eyni balı saxlayır");
  const [file] = await Promise.all([page.waitForEvent("download", { timeout: 30000 }), page.click('[data-testid="download-png"]')]);
  const buf = fs.readFileSync(await file.path());
  assert(/^mehelle-bali-.+\.png$/.test(file.suggestedFilename()) && buf.subarray(1, 4).toString() === "PNG" && buf.readUInt32BE(16) === 1200, `PNG yüklənir (${file.suggestedFilename()}, ${Math.round(buf.length / 1024)} KB)`);
  await ctx.close();
}

async function finder(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ["clipboard-read", "clipboard-write"] });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const files = [];
  ctx.on("request", (r) => /\/data\/finder-/.test(r.url()) && files.push(r.url()));
  const ready = () => page.waitForSelector('[data-testid="finder"][data-ready="1"]', { timeout: 30000 });
  const count = async () => Number((await page.textContent('[data-testid="finder-count"]')).match(/\(([\d\s\u00a0]+) hexagon/)?.[1].replace(/\D/g, "") ?? -1);
  const settled = async () => {
    await page.waitForTimeout(150);
    await ready();
  };
  await page.goto(BASE);
  await mapIdle(page);
  assert(files.length === 0, "süzgəc: panel açılmayınca dəqiqələr faylı yüklənmir");
  await page.keyboard.press("f");
  await ready();
  assert(files.length === 1, "süzgəc: F qısayolu paneli açır, dəqiqələr faylı bir dəfə yüklənir");
  assert((await page.locator('[data-testid^="finder-raion-"]').count()) === (CITY ? 14 : 13) && !(await page.isVisible('[data-testid="finder-results"]')), "süzgəc: bütün ərazilərin seçimi var, şərtsiz nəticə göstərilmir");
  await page.click('[data-testid="finder-profile-carfree"]');
  await settled();
  const all = await count();
  assert(all > 0 && (await page.getAttribute('[data-testid="finder-metro-15"]', "aria-pressed")) === "true", `süzgəc: «Maşınsız həyat» şərtləri doldurur (${all} hexagon)`);
  await page.waitForFunction(() => Number(document.querySelector('[data-testid="map"]').dataset.dimmed) > 0);
  assert(true, "süzgəc: uyğun olmayan hexagonlar xəritədə solğunlaşır");
  assert((await page.locator('[data-testid="finder-area"]').count()) === 10 && /metroya \d+(–\d+)? dəq/.test(await page.textContent('[data-testid="finder-why"] >> nth=0')), "süzgəc: ən yaxşı 10 ərazi və səbəbi göstərilir");
  await page.click('[data-testid="finder-metro-5"]');
  await settled();
  const near = await count();
  assert(near < all, `süzgəc: metro 15 → 5 dəq nəticəni daraldır (${all} → ${near})`);
  assert(/uygun=metro(:|%3A)5/.test(page.url()), "süzgəc: şərtlər URL-dədir");
  await page.click('[data-testid="finder-share"]');
  await toastWith(page, "kopyalandı");
  const other = await ctx.newPage();
  await other.goto(await page.evaluate(() => navigator.clipboard.readText()));
  await other.waitForSelector('[data-testid="finder"][data-ready="1"]', { timeout: 30000 });
  assert((await other.textContent('[data-testid="finder-count"]')) === (await page.textContent('[data-testid="finder-count"]')), "süzgəc: paylaşılan link eyni nəticəni açır");
  await other.close();
  const seq = await page.evaluate(() => document.querySelector('[data-testid="map"]').dataset.hexCount);
  await page.click('[data-testid="finder-area-open"] >> nth=0');
  await page.waitForFunction((n) => document.querySelector('[data-testid="map"]').dataset.hexCount !== n && document.querySelector('[data-testid="map"]').dataset.hexRes === "10", seq, { timeout: 20000 });
  assert(true, "süzgəc: əraziyə klik xəritəni ora aparır");
  await page.click('[data-testid="finder-compare"] >> nth=0');
  await page.click('[data-testid="finder-compare"] >> nth=1');
  await page.waitForFunction(() => /cmp=.+(;|%3B)/.test(location.search));
  await page.waitForSelector('[data-testid="compare-card"]');
  assert(true, "süzgəc: iki ərazi müqayisəyə əlavə olunur");
  await page.click('[data-testid="finder-reset"]');
  await page.fill('[data-testid="finder-heat"]', "50");
  await settled();
  const filled = (await (await page.request.get(`${BASE}/data/manifest.json`)).json()).info.config.methods?.includes("heat_fill");
  await page.waitForFunction(() => document.querySelector('[data-testid="finder-results"]') && !document.querySelector('[data-testid="finder-results"] .skeleton'), null, { timeout: 15000 });
  const gaps = CITY && pageUnits.some((u) => u.heat_gap);
  if (filled && !gaps) assert((await page.locator('[data-testid="finder-missing"]').count()) === 0, "süzgəc: istilik hər yerdə var, çıxarılan hexagon yoxdur");
  else assert(/\d hexagon qalan şərtlərə uyğundur, amma istilik datası olmadığı üçün/.test(await page.textContent('[data-testid="finder-missing"]')), "süzgəc: data olmayan hexagonlar uyğun sayılmır, sayı göstərilir");
  await page.goto(`${BASE}/?uygun=metro:5,quiet:95,green:95,heat:90`);
  await ready();
  assert(/→|ləğv/.test(await page.textContent('[data-testid="finder-relax-text"]')), "süzgəc: boş nəticədə ən çox yer açan şərt deyilir");
  await page.click('[data-testid="finder-relax"]');
  await settled();
  assert((await count()) > 0, "süzgəc: təklif olunan yumşaltma nəticə verir");
  await page.goto(`${BASE}/?uygun=metro:7,foo:3,quiet:abc,raion:<x>`);
  await mapIdle(page);
  assert(!/uygun/.test(page.url()), "süzgəc: yanlış URL parametrləri atılır");
  await ctx.close();

  const m = await browser.newContext({ ...devices["iPhone 13"], reducedMotion: "reduce" });
  await m.addInitScript(ONBOARDED);
  const phone = await m.newPage();
  phone.on("pageerror", (e) => errors.push(e.message));
  const cdp = await m.newCDPSession(phone);
  await phone.goto(BASE);
  await mapIdle(phone);
  await phone.tap('[data-testid="toggle-finder"]');
  await phone.waitForSelector('[data-testid="finder"][data-ready="1"]', { timeout: 30000 });
  assert((await phone.getAttribute('[data-testid="finder-panel"]', "data-sheet")) === "1", "süzgəc mobil: aşağıdan vərəq açılır");
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  const slow = [];
  for (const id of ["family", "calm", "carfree", "student"]) {
    await phone.evaluate((k) => document.querySelector(`[data-testid="finder-profile-${k}"]`).click(), id);
    await phone.waitForTimeout(500);
    await phone.waitForSelector('[data-testid="finder"][data-ready="1"]');
    slow.push(Number(await phone.getAttribute('[data-testid="finder"]', "data-ms")));
  }
  assert(Math.max(...slow) < 200, `süzgəc mobil: hesablama 200 ms-dən tezdir (${slow.join(", ")} ms)`);
  await phone.evaluate(() => document.querySelector('[data-testid="finder-area-open"]').click());
  await phone.waitForTimeout(600);
  assert((await phone.getAttribute('[data-testid="finder-panel"]', "data-snap")) === "half", "süzgəc mobil: ərazi seçiləndə xəritə görünən qalır");
  assert(await phone.evaluate(() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll("header nav > *, header [data-testid=toggle-finder]")].every((n) => n.getBoundingClientRect().right <= innerWidth)), "süzgəc mobil: alət düymələri ekrana sığır");
  await m.close();
}

async function layers(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const files = [];
  ctx.on("request", (r) => /\/data\/layers-/.test(r.url()) && files.push(r.url()));
  await page.goto(BASE);
  await mapIdle(page);
  assert(files.length === 0 && (await page.getAttribute('[data-testid="legend"]', "data-layer")) === "score", "qatlar: seçilməyincə fayl yüklənmir, xəritə balı göstərir");
  for (const [key, source] of [["tree", "Meta/WRI"], ["sea", "OpenStreetMap"], ["industry", "OpenStreetMap"]]) {
    await page.selectOption('[data-testid="layer-select"]', key);
    await page.waitForSelector(`[data-testid="map"][data-tint="${key}"]`, { timeout: 20000 });
    const text = await page.textContent('[data-testid="legend"]');
    assert(text.includes(source) && /hesablanıb/.test(text) && /Bala daxil deyil/.test(text) && page.url().includes(`qat=${key}`), `qatlar: ${key} rənglənir, mənbə və tarix görünür`);
  }
  assert(files.length === 1, "qatlar: üç qat üçün bir fayl bir dəfə yüklənir");
  const other = await ctx.newPage();
  await other.goto(`${BASE}/?qat=sea&uygun=sea:1000,industry:500,university:20`);
  await other.waitForSelector('[data-testid="map"][data-tint="sea"]', { timeout: 30000 });
  await other.waitForSelector('[data-testid="finder"][data-ready="1"]', { timeout: 30000 });
  assert((await other.getAttribute('[data-testid="finder-sea-1000"]', "aria-pressed")) === "true", "qatlar: link qatı və məsafə şərtlərini açır");
  assert(/dənizə .* m.*sənaye zonasına/.test(await other.textContent('[data-testid="finder-why"] >> nth=0')), "süzgəc: məsafə səbəbi göstərilir");
  await other.close();
  await page.selectOption('[data-testid="layer-select"]', "");
  await page.waitForSelector('[data-testid="map"][data-tint=""]');
  assert(!/qat=/.test(page.url()), "qatlar: bala qayıtmaq olur");
  await ctx.route(/\/data\/layers-/, (r) => r.abort());
  const bad = await ctx.newPage();
  await bad.goto(BASE);
  await mapIdle(bad);
  await bad.selectOption('[data-testid="layer-select"]', "tree");
  await toastWith(bad, "qatı yüklənmədi");
  assert((await bad.getAttribute('[data-testid="legend"]', "data-layer")) === "score", "qatlar: yüklənməsə, xəritə bala qayıdır");
  await ctx.close();
}

async function mehelle(browser, errors) {
  const file = JSON.parse(fs.readFileSync(path.join(__dirname, "../server-data/mehelle.json"), "utf8"));
  const by = Object.fromEntries(file.items.map((u) => [u.slug, u]));
  const ctx = await browser.newContext({ viewport: { width: 375, height: 812 }, reducedMotion: "reduce" });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const heavy = [];
  page.on("request", (r) => /maplibre|\/data\/|openfreemap/.test(r.url()) && heavy.push(r.url()));
  const comma = (v) => v.toFixed(1).replace(/\.0$/, "").replace(".", ",");
  const titles = new Set();
  const slugs = ["bine", "xirdalan", "sebail-rayonu", "abseron-rayonu", "iceri-seher", "dernegul", "qala-2", "cilov", "motodrom-ys", "4-cu-mikrorayon"].filter((s) => by[s]);
  assert(slugs.length === 10, "məhəllə: yoxlanan 10 səhifə datada var");
  const moved = Object.entries(JSON.parse(fs.readFileSync(path.join(__dirname, "../server-data/redirects.json"), "utf8")));
  for (const [from, to] of moved) {
    const r = await ctx.request.get(`${BASE}/mehelle/${from}`, { maxRedirects: 0 });
    const end = await ctx.request.get(`${BASE}/mehelle/${to}`, { maxRedirects: 0 });
    assert(r.status() === 308 && new URL(r.headers().location, BASE).pathname === `/mehelle/${to}` && end.status() === 200, `məhəllə: /${from} 308 ilə /${to} səhifəsinə yönlənir`);
  }
  for (const slug of slugs) {
    const u = by[slug];
    await page.goto(`${BASE}/mehelle/${slug}`);
    const got = await page.evaluate(() => ({
      h1: document.querySelector("h1").textContent,
      intro: document.querySelector('[data-testid="mehelle-intro"]').textContent,
      counts: document.querySelector('[data-testid="mehelle-counts"]').textContent,
      metro: document.querySelector('[data-testid="mehelle-metro"]').textContent,
      parts: document.querySelector('[data-testid="mehelle-parts"]')?.textContent ?? "",
      comps: [...document.querySelectorAll('[data-testid="mehelle-components"] li')].map((n) => n.querySelector("strong")?.textContent ?? null),
      canonical: document.querySelector("link[rel=canonical]").href,
      description: document.querySelector("meta[name=description]").content,
      og: document.querySelector('meta[property="og:image"]').content,
      crumbs: JSON.parse(document.querySelector('script[type="application/ld+json"]').textContent).itemListElement.length,
      links: [...document.querySelectorAll('[data-testid="mehelle-near"] a')].map((n) => n.getAttribute("href").split("/").pop()),
      wide: document.documentElement.scrollWidth > innerWidth,
    }));
    titles.add(await page.title()).add(got.description);
    const ok =
      got.h1 === u.label &&
      got.intro.includes(`100 üzərindən ${Math.round(u.score)} baldır`) &&
      got.intro.includes(`${Math.round(u.min)} ilə ${Math.round(u.max)} arasında`) &&
      got.counts.includes(`hesabla ${comma(u.schools)} məktəb və ${comma(u.markets)} market`) &&
      got.metro.includes(u.metro.name) &&
      got.metro.includes(u.metro.mean === undefined ? `${comma(u.metro.km)} km` : `${Math.round(u.metro.mean)} dəqiqə`) &&
      u.components.every((v, i) => got.comps[i] === (v === null ? null : String(Math.round(v)))) &&
      (u.parts ?? []).every((p) => got.parts.includes(String(Math.round(p.score)))) &&
      got.links.join() === u.neighbours.join() &&
      new URL(got.canonical).pathname === `/mehelle/${slug}` &&
      got.crumbs === (u.kind === "raion" ? 3 : 4) &&
      !got.wide;
    assert(ok, `məhəllə: ${u.label} səhifəsi data ilə uyğundur`);
    if (slug === "bine") {
      const og = await page.request.get(new URL(new URL(got.og).pathname, BASE).href);
      assert(og.ok() && og.headers()["content-type"] === "image/png", "məhəllə: OG şəkli açılır");
    }
  }
  assert(titles.size === slugs.length * 2, "məhəllə: başlıq və təsvirlər təkrarlanmır");
  assert(heavy.length === 0, `məhəllə: səhifə xəritə kitabxanasını və datasını yükləmir${heavy.length ? ` (${heavy[0]})` : ""}`);
  assert((await page.request.get(`${BASE}/mehelle/bele-yer-yoxdur`)).status() === 404, "məhəllə: naməlum ünvan 404 qaytarır");
  const map = await (await page.request.get(`${BASE}/sitemap.xml`)).text();
  assert(file.items.every((u) => map.includes(`/mehelle/${u.slug}<`)) && map.includes("/mehelle<"), "məhəllə: sitemap bütün səhifələri göstərir");
  assert(/Sitemap:/.test(await (await page.request.get(`${BASE}/robots.txt`)).text()), "məhəllə: robots.txt sitemap-ı göstərir");

  await page.goto(`${BASE}/mehelle`);
  await page.waitForLoadState("networkidle");
  assert((await page.locator('[data-testid="mehelle-link"]').count()) === file.items.filter((u) => u.kind === "place").length, "siyahı: bütün məhəllələr var");
  await page.click('[data-testid="mehelle-order-high"]');
  const best = file.items.filter((u) => u.kind === "place").sort((a, b) => b.score - a.score)[0];
  assert((await page.getAttribute('[data-testid="mehelle-link"]', "href")) === `/mehelle/${best.slug}`, `siyahı: bala görə birinci ${best.label}`);
  await page.fill('[data-testid="mehelle-search"]', "xirdalan");
  await page.waitForTimeout(200);
  assert((await page.locator('[data-testid="mehelle-link"]').allTextContents()).every((t) => t.includes("Xırdalan")), "siyahı: axtarış i/ı fərqinə baxmır");
  await page.fill('[data-testid="mehelle-search"]', "qwxz");
  assert((await page.textContent('[data-testid="mehelle-count"]')).includes("səhifə yoxdur"), "siyahı: nəticəsiz axtarış izah olunur");

  const bine = by.bine.center;
  await page.goto(`${BASE}/mehelle/bine`);
  await page.click('[data-testid="mehelle-map"]');
  await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
  assert(page.url().includes(`lat=${bine[0].toFixed(5)}`), "məhəllə: «Xəritədə aç» ərazinin mərkəzini açır");
  await page.waitForSelector('[data-testid="mehelle-page-link"]', { state: "attached", timeout: 30000 });
  assert((await page.getAttribute('[data-testid="mehelle-page-link"]', "href")) === "/mehelle/bine", "bal kartı: məhəllə səhifəsinə link var");
  await ctx.close();

  const wide = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await wide.addInitScript(ONBOARDED);
  const desk = await wide.newPage();
  desk.on("pageerror", (e) => errors.push(e.message));
  await desk.goto(BASE);
  await desk.fill("#search-input", "Xırdalan");
  await desk.waitForSelector('[data-testid="search-page-link"]', { timeout: 30000 });
  await desk.click('[data-testid="search-page-link"]');
  await desk.waitForURL("**/mehelle/xirdalan");
  assert((await desk.textContent("h1")) === "Xırdalan", "axtarış: məhəllə səhifəsinə link işləyir");
  await wide.close();
}

async function screenshots(browser) {
  fs.mkdirSync(OUT, { recursive: true });
  const shots = [
    { name: "desktop-light", theme: "light", opts: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 } },
    { name: "desktop-dark", theme: "dark", opts: { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 } },
    { name: "mobile-light", theme: "light", opts: { ...devices["iPhone 13"] } },
    { name: "mobile-dark", theme: "dark", opts: { ...devices["iPhone 13"] } },
  ];
  for (const s of shots) {
    const ctx = await browser.newContext({ ...s.opts, colorScheme: s.theme });
    await ctx.addInitScript(ONBOARDED);
    const page = await ctx.newPage();
    const desktop = s.name.startsWith("desktop");
    await page.goto(`${BASE}/?lat=40.40930&lon=49.86750`);
    await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
    if (desktop) {
      await page.click('[data-testid="toggle-weights"]');
      await page.waitForSelector('[data-testid="weights-panel"]');
    }
    await settle(page);
    const file = path.join(OUT, `${s.name}.png`);
    await page.screenshot({ path: file });
    assert(fs.statSync(file).size > 0, `screenshot: docs/08-frontend/${s.name}.png`);
    await ctx.close();
  }
}

async function sumqayit(browser, errors) {
  const pages = JSON.parse(fs.readFileSync(path.join(__dirname, "../server-data/mehelle.json"), "utf8")).items;
  const center = pages.find((u) => u.slug === "sumqayit").center;
  const jobs = ["light", "dark"].flatMap((theme) => [[375, 812], [1024, 768], [1440, 900]].map(([width, height]) => ({ theme, width, height })));
  const run = async ({ theme, width, height }) => {
    const at = `sumqayıt (${width}, ${theme})`;
    const ctx = await browser.newContext({ viewport: { width, height }, colorScheme: theme, reducedMotion: "reduce", hasTouch: width < 768, isMobile: width < 768 });
    await ctx.addInitScript(ONBOARDED);
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(e.message));
    const wide = () => page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
    await page.goto(BASE);
    await mapIdle(page);
    const boxes = await page.locator('[data-testid^="sample-"]').evaluateAll((n) => n.map((x) => x.getBoundingClientRect()).map((r) => [r.left, r.right, r.height]));
    assert(boxes.length === 4 && boxes.every(([l, r, h]) => l >= 0 && r <= width && h >= 44) && !(await wide()), `${at}: 4 nümunə düyməsi ekrana sığır`);
    await page.click('[data-testid="sample-Sumqayıt"]');
    await page.waitForSelector('[data-testid="score-card"][aria-busy="false"]', { timeout: 30000 });
    assert((await page.textContent("#score-title")).trim() === "Sumqayıt", `${at}: nümunə düyməsi Sumqayıtı açır`);
    await page.goto(`${BASE}/?lat=${center[0]}&lon=${center[1]}`);
    await page.waitForSelector('[data-testid="place-subtitle"]', { state: "attached", timeout: 30000 });
    const sub = await subText(page);
    assert(sub.endsWith("Sumqayıt") && !/Bakı|Abşeron/.test(sub), `${at}: bal kartında region Sumqayıtdır (${sub})`);
    const card = await page.textContent('[data-testid="score-card"]');
    assert(card.includes(NO_METRO) && !card.includes("metrosuna") && (await page.locator('[data-testid="metro-line"]').count()) === 0, `${at}: metro sətri yoxdur, səbəbi yazılıb`);
    const note = await page.textContent('[data-testid="industry-note"]');
    assert(note.includes("Hava keyfiyyəti ölçülmür") && note.includes("bala daxil deyil"), `${at}: sənaye və hava məlumatı neytraldır`);
    await page.goto(`${BASE}/?cmp=40.379862,49.848636;${center.join()}`);
    await page.waitForSelector('[data-testid="compare-no-metro"]', { state: "attached", timeout: 30000 });
    assert((await page.textContent('[data-testid="compare-no-metro"]')).trim() === `B: ${NO_METRO}.`, `${at}: Bakı ilə müqayisədə metro qeydi yalnız Sumqayıtdadır`);
    await page.goto(`${BASE}/mehelle/sumqayit`);
    const intro = await page.textContent('[data-testid="mehelle-intro"]');
    assert(intro.startsWith("Sumqayıtda orta") && intro.includes("Bakı ortası") && !(await wide()), `${at}: şəhər səhifəsi Bakı ortası ilə müqayisə edir`);
    await ctx.close();
  };
  await Promise.all([0, 1].map(async () => {
    while (jobs.length) await run(jobs.shift());
  }));

  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  for (const u of pages.filter((x) => x.raion === "sumqayit" && x.kind === "place")) {
    await page.goto(`${BASE}/mehelle/${u.slug}`);
    const text = await page.textContent("main");
    assert(text.includes("Sumqayıt ortası") && text.includes(NO_METRO) && text.includes("Hava keyfiyyəti ölçülmür"), `sumqayıt: ${u.label} səhifəsi Sumqayıt ortası ilə müqayisə edir`);
  }
  for (const slug of ["sumqayit", pages.find((x) => x.raion === "sumqayit" && x.kind === "place").slug]) {
    await page.goto(`${BASE}/mehelle/${slug}`);
    const og = await page.request.get(new URL(new URL(await page.getAttribute('meta[property="og:image"]', "content")).pathname, BASE).href);
    assert(og.ok() && og.headers()["content-type"] === "image/png", `sumqayıt: ${slug} OG şəkli açılır`);
  }
  const hz = pages.find((u) => u.slug === "haci-zeynalabdin");
  await page.goto(`${BASE}/?lat=${hz.center[0]}&lon=${hz.center[1]}`);
  await page.waitForSelector('[data-testid="bus-gap"]', { timeout: 30000 });
  const text = await page.textContent('[data-testid="score-card"]');
  assert(text.includes("Avtobus datası natamam ola bilər"), "sumqayıt: Hacı Zeynalabdində avtobus datası qeydi var");
  assert(/Ən yaxın qatar stansiyası: .+düz xətlə.+bala daxil deyil/.test(await page.textContent('[data-testid="train-note"]')), "sumqayıt: qatar stansiyası yalnız məlumatdır");
  if (hz.heat_gap) assert(text.includes("Səth temperaturu: data yoxdur") && text.includes("müqayisə tam bərabər deyil"), "sumqayıt: istilik olmayanda müqayisə qeydi var");
  else assert(/°C \(təxmini\)/.test(text) && !text.includes("müqayisə tam bərabər deyil") && (await page.locator('[data-testid="heat-estimate"]:visible').count()) > 0, "sumqayıt: doldurulan istilik «təxmini» yazılır");
  assert((await page.textContent('[data-testid="place-subtitle"]')).includes("Sumqayıt"), "sumqayıt: Hacı Zeynalabdin Sumqayıtdadır");
  await page.goto(`${BASE}/?lat=${center[0]}&lon=${center[1]}`);
  await page.waitForSelector('[data-testid="train-note"]', { timeout: 30000 });
  assert((await page.locator('[data-testid="bus-gap"]').count()) === 0, "sumqayıt: avtobus qeydi başqa yerdə yoxdur");
  await page.goto(`${BASE}/?lat=40.379862&lon=49.848636`);
  await page.waitForSelector('[data-testid="score-card"][aria-busy="false"]', { timeout: 30000 });
  assert((await page.locator('[data-testid="train-note"], [data-testid="industry-note"]').count()) === 0, "sumqayıt: Bakı kartında qatar və sənaye qeydi yoxdur");
  await page.goto(`${BASE}/mehelle/haci-zeynalabdin`);
  assert((await page.textContent("main")).includes("Avtobus datası natamam ola bilər") && (await page.locator('[data-testid="mehelle-train"]').count()) === 1, "sumqayıt: səhifədə avtobus və qatar qeydi var");
  for (const q of ["sumqayit", "Сумгаит", "sumgait"]) {
    const { results } = await (await page.request.get(`${BASE}/api/search?q=${encodeURIComponent(q)}`)).json();
    assert(results[0].label === "Sumqayıt" && results[0].region === "Sumqayıt", `sumqayıt: «${q}» yazılışı şəhəri tapır`);
  }
  for (const slug of ["haci-zeynalabdin", "xirdalan"]) {
    await page.goto(`${BASE}/mehelle/${slug}`);
    const both = `${await page.textContent('[data-testid="mehelle-strong"]')} ${await page.textContent('[data-testid="mehelle-weak"]')}`;
    assert(!/İstilik:/.test(both), `təxmini istilik: ${slug} səhifəsində güclü və zəif tərəflərə düşmür`);
  }
  await page.goto(`${BASE}/?lat=${hz.center[0]}&lon=${hz.center[1]}`);
  await page.waitForSelector('[data-testid="score-card"][aria-busy="false"]', { timeout: 30000 });
  assert(!/istilik (güclü|zəif)/i.test(await page.textContent('[data-testid="score-card"]')), "təxmini istilik: bal kartının xülasəsinə düşmür");
  assert(/sərhəd OpenStreetMap/.test(await page.textContent('[data-testid="score-card"]')), "mənbə: Sumqayıt kartında sərhəd OpenStreetMap");
  await page.click('[data-testid="save-toggle"]');
  await page.click('[data-testid="save-form"] button[type="submit"]');
  await page.click('[data-testid="toggle-saved"]');
  assert(/^İstilik \d+ \(təxmini\)$/.test((await page.textContent('[data-testid="saved-heat"]')).trim()), "təxmini istilik: saxlanılanlarda yazılır");
  await page.goto(`${BASE}/?cmp=40.379862,49.848636;${hz.center.join()}`);
  await page.waitForSelector('[data-testid="compare-row-heat"]', { timeout: 30000 });
  const cells = await page.locator('[data-testid="compare-row-heat"] td').allTextContents();
  assert(!cells[0].includes("təxmini") && cells[1].includes("təxmini"), "təxmini istilik: müqayisədə yalnız öz sütununda yazılır");
  assert(/sərhəd geoBoundaries gbOpen AZE ADM2, Sumqayıt üçün OpenStreetMap/.test(await page.textContent('[data-testid="compare-card"]')), "mənbə: qarışıq müqayisədə hər iki sərhəd yazılır");
  await page.goto(`${BASE}/?lat=40.5897&lon=49.6686`);
  await page.waitForSelector('[data-testid="place-subtitle"]', { timeout: 30000 });
  assert((await page.textContent("#score-title")).trim() === "16-cı Məhəllə" && (await subText(page)) === "Sumqayıt", "yer adı: başlıq və alt sətir eyni məhəllədir");
  const png = await page.request.get(`${BASE}/api/card?lat=${center[0]}&lon=${center[1]}`);
  assert(png.ok() && png.headers()["content-type"] === "image/png", "sumqayıt: bal kartının PNG-si açılır");
  await page.goto(`${BASE}/?lat=41.2&lon=48.0`);
  await page.waitForSelector('[data-testid="score-card"]');
  assert((await page.textContent('[data-testid="score-card"]')).includes("yalnız Bakı, Abşeron və Sumqayıt üçün"), "sumqayıt: əhatədən kənar mesajı üç ərazini sayır");
  await ctx.close();
}

async function sumqayitFinder(browser, errors) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  await ctx.addInitScript(ONBOARDED);
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  const settled = async () => {
    await page.waitForTimeout(200);
    await page.waitForSelector('[data-testid="finder"][data-ready="1"]', { timeout: 30000 });
  };
  const count = async () => Number((await page.textContent('[data-testid="finder-count"]')).match(/\(([\d\s\u00a0]+) hexagon/)?.[1].replace(/\D/g, "") ?? -1);
  await page.goto(`${BASE}/?uygun=raion:sumqayit`);
  await settled();
  assert(await page.isDisabled('[data-testid="finder-metro-15"]'), "sumqayıt süzgəci: metro düymələri sönülüdür");
  assert((await page.textContent('[data-testid="finder-no-metro"]')).includes("Sumqayıtda metro yoxdur"), "sumqayıt süzgəci: səbəb yazılıb");
  for (const id of ["student", "carfree"]) {
    await page.click(`[data-testid="finder-profile-${id}"]`);
    await settled();
    assert((await count()) > 0, `sumqayıt süzgəci: «${id}» profili metrosuz işləyir (${await count()} hexagon)`);
    assert(!(await page.textContent('[data-testid="finder-why"] >> nth=0')).includes("metroya"), `sumqayıt süzgəci: «${id}» nəticəsində metro səbəbi yoxdur`);
  }
  await page.click('[data-testid="finder-raion-nesimi"]');
  await settled();
  assert(!(await page.isDisabled('[data-testid="finder-metro-15"]')) && (await page.isVisible('[data-testid="finder-metro-note"]')), "sumqayıt süzgəci: Bakı rayonu əlavə olunanda metro şərti qayıdır");
  await ctx.close();
}

async function heatEstimate(browser, errors) {
  const page = await browser.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.addInitScript(ONBOARDED);
  const { info } = await (await page.request.get(`${BASE}/data/manifest.json`)).json();
  await page.goto(`${BASE}/?lat=40.452445&lon=49.743550`);
  const row = page.locator('[data-testid="comp-heat"]:visible').first();
  await row.waitFor({ timeout: 30000 });
  const badge = row.locator('[data-testid="heat-estimate"]');
  if (info.config.methods?.includes("heat_fill")) {
    assert(/°C \(təxmini\)/.test(await row.innerText()), "istilik: Xırdalanda dəyər «təxmini» yazılır");
    await badge.click();
    await page.waitForFunction(() => [...document.querySelectorAll("[popover]")].some((e) => e.matches(":popover-open") && e.textContent.includes("istilik siqnalından")));
    assert(true, "istilik: «təxmini» nişanı izahı açır");
  } else assert((await badge.count()) === 0, "istilik: doldurulmayan datada «təxmini» nişanı yoxdur");
  await page.close();
}

async function nonresidential(browser, errors) {
  const page = await browser.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  await page.addInitScript(ONBOARDED);
  const { info } = await (await page.request.get(`${BASE}/data/manifest.json`)).json();
  const on = info.config.methods?.includes("nonres_hide");
  await page.goto(`${BASE}/?lat=40.41811&lon=49.79691`);
  if (on) {
    const state = page.locator('[data-testid="state-nonresidential"]:visible').first();
    await state.waitFor({ timeout: 30000 });
    assert((await state.innerText()).includes("Bura yaşayış ərazisi deyil"), "qeyri-yaşayış: avtovağzalda bal əvəzinə izah yazılır");
    const near = await page.locator('[data-testid="nonres-nearby"]:visible').first().innerText();
    assert(/metro/i.test(near) && /Avtobus/.test(near) && /market/.test(near) && /məktəb/.test(near), "qeyri-yaşayış: nəqliyyat və yaxın obyektlər görünür");
    assert((await page.locator('[data-testid^="comp-"]:visible, [data-testid="snap-note"]:visible, [data-testid="score-summary"]:visible').count()) === 0, "qeyri-yaşayış: komponent balı və qonşunun balı göstərilmir");
    if (process.env.E2E_SHOT) await page.screenshot({ path: process.env.E2E_SHOT });
  } else {
    await page.locator('[data-testid="comp-transport"]:visible').first().waitFor({ timeout: 30000 });
    assert(true, "qeyri-yaşayış: gizlətmə sönülüdür, avtovağzalda bal görünür");
  }
  await page.goto(`${BASE}/haqqinda`);
  assert((await page.locator('[data-testid="nonres-method"]').count()) === (on ? 1 : 0), "qeyri-yaşayış: metodologiya izahı datanın vəziyyətinə uyğundur");
  await page.close();
}

async function areaSearch(browser, errors) {
  for (const viewport of [{ width: 1280, height: 800 }, { width: 390, height: 844 }]) {
    const at = viewport.width < 500 ? "mobil" : "kompüter";
    const ctx = await browser.newContext({ viewport });
    await ctx.addInitScript(ONBOARDED);
    const page = await ctx.newPage();
    page.on("pageerror", (e) => errors.push(e.message));
    const { info } = await (await page.request.get(`${BASE}/data/manifest.json`)).json();
    const hidden = info.config.methods?.includes("nonres_hide");
    const open = async (q, kind, label = q) => {
      await page.goto(BASE);
      await page.click("#search-input");
      await page.keyboard.type(q);
      const hit = page.locator(`[data-testid="search-result"][data-kind="${kind}"]`).filter({ hasText: kind !== "poi" ? new RegExp(`^\\s*${label}`) : label }).first();
      await hit.waitFor({ timeout: 30000 });
      await hit.click();
      await page.waitForSelector('[data-testid="score-card"]', { timeout: 30000 });
      await page.waitForSelector('[data-testid="place-subtitle"]', { timeout: 30000 });
    };
    for (const [q, slug] of [["Xırdalan", "xirdalan"], ["4-cü mikrorayon", "4-cu-mikrorayon"], ["Qala", "qala"], ["Yasamal rayonu", "yasamal-rayonu"]]) {
      await open(q, q.endsWith(" rayonu") ? "rayon" : "place");
      const text = (await page.locator('[data-testid="area-score"]').innerText()).replace(/\s+/g, " ");
      assert(new RegExp(`^${q}( \\([^)]+\\))? üzrə orta bal: \\d+,\\d\\. Bu nöqtənin balı: \\d+,\\d\\.`).test(text), `axtarış (${at}): ${text.slice(0, 80)}`);
      assert((await page.getAttribute('[data-testid="mehelle-page-link"]', "href")) === `/mehelle/${slug}`, `axtarış (${at}): ${q} məhəllə səhifəsinə link verir`);
    }
    await open("Xırdalan", "place");
    if (hidden) assert((await page.locator('[data-testid="area-moved"]').count()) === 1, `axtarış (${at}): Xırdalan ən yaxın bal alan yerə keçir və bunu yazır`);
    const before = await page.locator('[data-testid="area-score"]').innerText();
    await page.reload();
    await page.waitForSelector('[data-testid="area-score"]', { timeout: 30000 });
    assert((await page.locator('[data-testid="area-score"]').innerText()) === before, `axtarış (${at}): yenidən yükləyəndə orta bal qalır`);
    if (process.env.E2E_SHOT_AREA) await page.screenshot({ path: `${process.env.E2E_SHOT_AREA}-${viewport.width}.png` });
    for (const [q, label] of [["Avtovağzal", "Şəhərlərarası Avtovağzalı"], ["Bakı Mühəndislik Universiteti"]]) {
      await open(q, "poi", label);
      assert((await page.locator('[data-testid="area-score"]').count()) === 0, `axtarış (${at}): ${q} üçün ərazi ortası göstərilmir`);
      if (hidden) assert((await page.locator('[data-testid="state-nonresidential"]').innerText()).includes("Bura yaşayış ərazisi deyil"), `axtarış (${at}): ${q} yerində qalır, bal verilmir`);
    }
    await ctx.close();
  }
}

(async () => {
  const browser = await chromium.launch();
  const errors = [];
  await withoutBackend(browser);
  try {
    const flows = [...(BUS_NOTE ? [busNote] : []), ...(CITY ? [sumqayit, sumqayitFinder] : []), search, finder, heatEstimate, nonresidential, areaSearch, layers, mehelle, cardAndShare, placeNames, subtitleWrap, toggleAndTheme, compare, mobileSheet, basemap, zoomTiers, narrowSearch, mobileTitle, noWebgl, errorPage, firstVisit, mapLabels, aboutPage, serviceWorker, serviceWorkerRejected, weightsShareDownload, ...(API_MODE ? [] : [staticData])];
    const only = process.env.E2E_ONLY?.split(",");
    for (const flow of flows) if (!only || only.includes(flow.name)) await flow(browser, errors);
    if (!API_MODE) assert(backendCalls.length === 0, `backend: Render-ə heç bir sorğu getmir${backendCalls.length ? `: ${backendCalls[0]}` : " (onrender.com bloklanıb)"}`);
    if (SHOTS) await screenshots(browser);
    assert(errors.length === 0, `səhifədə JS xətası yoxdur${errors.length ? `: ${errors.join(" | ")}` : ""}`);
    console.log(`\n${passed} yoxlama keçdi`);
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.message || e);
  process.exit(1);
});

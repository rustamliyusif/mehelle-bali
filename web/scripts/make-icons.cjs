const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const root = path.join(__dirname, "..");
const svg = fs.readFileSync(path.join(root, "src/app/icon.svg"), "utf8");
const BG = svg.match(/fill="(#[0-9a-f]{6})"/i)[1];
const maskable = svg.replace('rx="14"', 'rx="0"').replace("<path", '<g transform="translate(32 32) scale(0.72) translate(-32 -32)"><path').replace("</svg>", "</g></svg>");

async function render(page, markup, size) {
  await page.setViewportSize({ width: size, height: size });
  await page.setContent(`<html><body style="margin:0;background:transparent">${markup.replace("<svg ", `<svg width="${size}" height="${size}" `)}</body></html>`);
  return page.screenshot({ omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
}

function ico(pngs) {
  const header = Buffer.alloc(6);
  header.writeUInt16LE(0, 0);
  header.writeUInt16LE(1, 2);
  header.writeUInt16LE(pngs.length, 4);
  const dir = Buffer.alloc(16 * pngs.length);
  let offset = 6 + dir.length;
  pngs.forEach(([size, buf], i) => {
    const o = i * 16;
    dir.writeUInt8(size >= 256 ? 0 : size, o);
    dir.writeUInt8(size >= 256 ? 0 : size, o + 1);
    dir.writeUInt8(0, o + 2);
    dir.writeUInt8(0, o + 3);
    dir.writeUInt16LE(1, o + 4);
    dir.writeUInt16LE(32, o + 6);
    dir.writeUInt32LE(buf.length, o + 8);
    dir.writeUInt32LE(offset, o + 12);
    offset += buf.length;
  });
  return Buffer.concat([header, dir, ...pngs.map(([, b]) => b)]);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const out = (p, b) => fs.writeFileSync(path.join(root, p), b);
  out("public/icons/icon-192.png", await render(page, svg, 192));
  out("public/icons/icon-512.png", await render(page, svg, 512));
  out("public/icons/maskable-512.png", await render(page, maskable.replace("<svg ", `<svg style="background:${BG}" `), 512));
  out("src/app/apple-icon.png", await render(page, maskable.replace("<svg ", `<svg style="background:${BG}" `), 180));
  const icoParts = [];
  for (const s of [16, 32, 48]) icoParts.push([s, await render(page, svg, s)]);
  out("src/app/favicon.ico", ico(icoParts));
  await browser.close();
  console.log("ikonlar yaradıldı");
})();

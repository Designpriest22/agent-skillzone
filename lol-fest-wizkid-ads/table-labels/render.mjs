// node render.mjs <cards-spec> <outdir> [pdfname]
// PNG per card (A6 trim, 300 dpi) + one print PDF of the same cards with 3 mm bleed.
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const [spec, out, pdf] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const url = 'file://' + path.resolve(path.dirname(new URL(import.meta.url).pathname), 'labels.html') + '?cards=' + encodeURIComponent(spec);
const b = await chromium.launch(); const pg = await b.newPage({ deviceScaleFactor: 300 / 96, viewport: { width: 1400, height: 1000 } });
await pg.goto(url); await pg.evaluate(() => window.ready);
const mm = 96 / 25.4, cards = await pg.$$('.card'), names = spec.split(',');
for (let i = 0; i < cards.length; i++) { const bb = await cards[i].boundingBox();
  await pg.screenshot({ fullPage: true, path: `${out}/${names[i].replace(/:/g, '_')}.png`, clip: { x: bb.x + 3 * mm, y: bb.y + 3 * mm, width: 105 * mm, height: 148 * mm } }); }
if (pdf) { await pg.emulateMedia({ media: 'print' }); await pg.pdf({ path: `${out}/${pdf}`, width: '111mm', height: '154mm', printBackground: true, preferCSSPageSize: true }); }
await b.close(); console.log('rendered', cards.length);

// node render.mjs <scale> <out.png> [out.pdf]   PNG = 690*scale x 4000*scale; PDF = vector, 345 x 2000 mm (same proportions)
import { createRequire } from 'module'; import path from 'path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [scale, png, pdf] = process.argv.slice(2);
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 690, height: 4000 }, deviceScaleFactor: +scale });
await pg.goto('file://' + path.resolve(path.dirname(new URL(import.meta.url).pathname), 'banner.html')); await pg.evaluate(() => window.ready);
await pg.screenshot({ path: png, clip: { x: 0, y: 0, width: 690, height: 4000 } });
if (pdf) { await pg.emulateMedia({ media: 'print' }); await pg.pdf({ path: pdf, width: '345mm', height: '2000mm', printBackground: true, preferCSSPageSize: true }); }
await b.close(); console.log('ok');

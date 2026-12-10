// Render each ZANKUVERSE concept to a high-res PNG.
// node render.mjs            -> all c01..c05
// node render.mjs c03        -> just one
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const out = path.join(dir, 'out'); fs.mkdirSync(out, { recursive: true });

const W = 1080, H = 1350, DSF = 3;              // -> 3240 x 4050 px
const which = process.argv.slice(2);
const files = (which.length ? which : ['c01','c02','c03','c04','c05'])
  .map(n => n.endsWith('.html') ? n : n + '.html');

const b = await chromium.launch({ args: ['--force-color-profile=srgb','--font-render-hinting=none'] });
for (const f of files) {
  const name = path.basename(f, '.html');
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: DSF });
  const errs = [];
  p.on('pageerror', e => errs.push(e.message));
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.join(dir, f), { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
  const el = await p.locator('#poster');
  await el.screenshot({ path: path.join(out, name + '.png'), type: 'png' });
  const box = await el.boundingBox();
  console.log(`${name}.png  rendered  ${Math.round(box.width*DSF)}x${Math.round(box.height*DSF)}` + (errs.length ? '  ⚠ ' + errs.slice(0,3).join(' | ') : ''));
  await p.close();
}
await b.close();
console.log('done');

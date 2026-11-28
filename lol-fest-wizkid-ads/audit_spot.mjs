// node audit_spot.mjs -> checks every Spotlight flyer and the Thank-You reel frames: only approved copy, correct logos present
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs';
import { serve } from './serve.mjs'; import { SPN } from './render20.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const srv = await serve(dir); const browser = await chromium.launch(); const res = []; let fail = 0;
const LOGO = { 'coca-cola': '03-coca-cola-whiteborder' };
async function run(url, after) {
  const page = await browser.newPage(); await page.addInitScript(() => { window.__log = { texts: [], imgs: [] }; });
  await page.goto(`${srv.url}/${url}`); await page.evaluate(() => window.ready); if (after) await page.evaluate(after);
  const r = await page.evaluate(() => ({ texts: [...new Set(window.__log.texts)], imgs: [...new Set(window.__log.imgs)], approved: APPROVED })); await page.close(); return r;
}
for (const s of Object.keys(SPN)) for (const f of ['feed', 'story', 'square']) {
  const r = await run(`spotlight.html?s=${s}&f=${f}`);
  const bad = r.texts.filter(x => !r.approved.includes(x)); const want = LOGO[s] || SPN[s].toLowerCase().replace(/^(\d\d)-.*/, '$1');
  const hasLogo = r.imgs.some(i => i.startsWith(want)); const hasWiz = r.imgs.some(i => i.includes('wizkid')), hasLol = r.imgs.includes('lol-logo');
  const ok = !bad.length && hasLogo && hasWiz && hasLol && (s !== 'coca-cola' || r.texts.includes('POWERED BY')); if (!ok) fail++;
  res.push({ item: `spotlight ${s} ${f}`, ok, bad, hasLogo, hasWiz, hasLol });
}
for (const f of ['reel', 'feed', 'square']) {
  const r = await run(`thanks.html?f=${f}`, () => { window.__log = { texts: [], imgs: [] }; for (const fr of [10, 60, 200, 340, 374]) window.grab(fr); });
  const split = r.texts.includes('OUR') && r.texts.includes('SPONSORS') && r.approved.includes('OUR SPONSORS');   // the title is set on two lines
  const bad = r.texts.filter(x => !r.approved.includes(x) && !(split && ['OUR', 'SPONSORS'].includes(x))); const logos = r.imgs.filter(i => /^\d\d-/.test(i)).length;
  const ok = !bad.length && r.imgs.includes('lol-logo') && logos === 16; if (!ok) fail++;
  res.push({ item: `thanks ${f}`, ok, bad, logos, texts: r.texts });
}
await browser.close(); srv.close();
fs.writeFileSync(path.join(dir, 'out', 'SPOTLIGHT-REEL-AUDIT.json'), JSON.stringify(res, null, 1));
console.log(`${res.length - fail}/${res.length} pass`); res.filter(r => !r.ok).forEach(r => console.log('FAIL', JSON.stringify(r)));

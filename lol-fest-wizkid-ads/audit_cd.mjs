// node audit_cd.mjs [c] -> countdown copy/logo audit: every day, feed + story (countdown section), approved copy only
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs'; import { serve } from './serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname), C = process.argv[2] || '1';
const srv = await serve(dir); const browser = await chromium.launch(); const res = []; let fail = 0;
for (let d = 13; d >= 1; d--) for (const f of ['feed', 'story']) {
  const p = await browser.newPage(); await p.addInitScript(() => { window.__log = { texts: [], imgs: [] }; });
  await p.goto(`${srv.url}/countdown.html?c=${C}&d=${d}&f=${f}`); await p.evaluate(() => window.ready);
  const r = await p.evaluate(() => ({ texts: [...new Set(window.__log.texts)], imgs: [...new Set(window.__log.imgs)], approved: APPROVED })); await p.close();
  const label = d === 1 ? 'DAY TO GO' : 'DAYS TO GO';
  const bad = r.texts.filter(x => !r.approved.includes(x) && !/^\d$/.test(x) && !label.includes(x));   // flap tiles set one character at a time
  const ok = !bad.length && r.imgs.includes('lol-logo') && r.imgs.some(i => i.includes('wizkid')) && r.texts.includes('WIZKID.TIX.AFRICA') && r.texts.includes('EAGLE SQUARE, ABUJA');
  if (!ok) fail++; res.push({ day: d, f, ok, bad });
}
await browser.close(); srv.close();
fs.writeFileSync(path.join(dir, 'out', `COUNTDOWN-C${C}-AUDIT.json`), JSON.stringify(res, null, 1));
console.log(`${res.length - fail}/${res.length} pass`); res.filter(r => !r.ok).forEach(r => console.log('FAIL', JSON.stringify(r)));

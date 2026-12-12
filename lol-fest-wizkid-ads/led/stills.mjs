// Storyboard / keyframe renderer.  node led/stills.mjs <concept> <outdir> <t1,t2,...> [talentSlug] [scale]
// Writes <outdir>/<concept>_<t>.jpg (full pixel map, all seven screens) for each time.
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs';
import { serve } from '../serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const [cid, outdir, times, slug, scale] = process.argv.slice(2);
fs.mkdirSync(outdir, { recursive: true });
const srv = await serve(root); const browser = await chromium.launch(); const page = await browser.newPage();
const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => m.type() === 'error' && !/404/.test(m.text()) && errs.push(m.text()));
await page.goto(`${srv.url}/led/led.html?render=1&c=${cid}&s=${scale || 0.25}${slug ? '&t=' + slug : ''}`);
await page.evaluate(() => window.ready);
const tag = slug ? `${cid}_${slug}` : cid;
for (const t of times.split(',').map(Number)) {
  const b = await page.evaluate(t => window.still(t), t);
  fs.writeFileSync(path.join(outdir, `${tag}_${String(t.toFixed(2)).padStart(5, '0')}.jpg`), Buffer.from(b, 'base64'));
}
if (errs.length) { console.error('ERRORS', tag, errs); process.exitCode = 1; }
await browser.close(); srv.close();

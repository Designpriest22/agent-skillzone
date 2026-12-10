// node render.mjs [slug ...] -> out/LOLFEST_TALENT_<NAME>_1600x2000.png (+ .jpg)
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname), out = path.join(dir, 'out');
fs.mkdirSync(out, { recursive: true });
const TALENT = JSON.parse(fs.readFileSync(path.join(dir, 'talent.json'), 'utf8'));
const only = process.argv.slice(2);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1600, height: 2000 } });
p.on('pageerror', e => console.error('[page error]', e.message));
for (const [slug, name] of Object.entries(TALENT)) {
  if (only.length && !only.includes(slug)) continue;
  await p.goto('file://' + path.join(dir, 'flyer.html') + '?' + new URLSearchParams({ name, img: slug }));
  await p.evaluate(() => window.ready);
  const base = `LOLFEST_TALENT_${name.replace(/[^A-Z0-9]+/gi, '-').toUpperCase()}_1600x2000`;
  await p.locator('#f').screenshot({ path: path.join(out, base + '.png') });
  await p.locator('#f').screenshot({ path: path.join(out, base + '.jpg'), type: 'jpeg', quality: 93 });
  console.log(base);
}
await b.close();

// node render.mjs [--story] [slug ...] -> out/LOLFEST_TALENT_<NAME>_1600x2000.png (+ .jpg)
//   --story -> out/story/LOLFEST_TALENT_<NAME>_STORY_1080x1920.png (+ .jpg)
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname), out = path.join(dir, 'out');
fs.mkdirSync(out, { recursive: true });
const TALENT = JSON.parse(fs.readFileSync(path.join(dir, 'talent.json'), 'utf8'));
const story = process.argv.includes('--story'), only = process.argv.slice(2).filter(a => a !== '--story');
const W = 1600, H = story ? 2844 : 2000, SC = story ? 1080 / 1600 : 1;   // story: laid out at 1600 wide, captured at 1080x1920
const dest = story ? path.join(out, 'story') : out; fs.mkdirSync(dest, { recursive: true });
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: SC });
p.on('pageerror', e => console.error('[page error]', e.message));
for (const [slug, name] of Object.entries(TALENT)) {
  if (only.length && !only.includes(slug)) continue;
  await p.goto('file://' + path.join(dir, 'flyer.html') + '?' + new URLSearchParams({ name, img: slug, ...(story ? { fmt: 'story' } : {}) }));
  await p.evaluate(() => window.ready);
  const base = `LOLFEST_TALENT_${name.replace(/[^A-Z0-9]+/gi, '-').toUpperCase()}${story ? '_STORY_1080x1920' : '_1600x2000'}`;
  await p.locator('#f').screenshot({ path: path.join(dest, base + '.png') });
  await p.locator('#f').screenshot({ path: path.join(dest, base + '.jpg'), type: 'jpeg', quality: 93 });
  console.log(base);
}
await b.close();

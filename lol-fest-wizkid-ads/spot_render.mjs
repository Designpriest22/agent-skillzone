// node spot_render.mjs [filter]            -> Spotlight flyers: 16 sponsors x 3 formats, PNG + JPG, plus @2x masters
// SHEET=out.jpg [COLS=8] node spot_render.mjs [filter]  -> contact sheet only (review)
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs'; import { execFileSync } from 'node:child_process';
import { serve } from './serve.mjs';
import { SPN } from './render20.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const OUT = path.join(dir, 'out', '_work', 'spotlight');
const FM = { feed: '1080x1350_4x5_Feed', story: '1080x1920_9x16_Story', square: '1080x1080_1x1_Square' };
const jobs = [];
for (const [s, n] of Object.entries(SPN)) for (const [f, tag] of Object.entries(FM)) jobs.push({ id: `${s}-${f}`, s, f, n, base: `LOLFEST_x_${n.slice(3)}_Flyer_Spotlight_${tag}` });
const todo = jobs.filter(j => !process.argv[2] || j.id.includes(process.argv[2]));
const srv = await serve(dir); const browser = await chromium.launch(); const sheet = process.env.SHEET; const tmp = fs.mkdtempSync('/tmp/spw'); const shots = [];
const queue = [...todo];
await Promise.all([0, 1, 2, 3].map(async () => { while (queue.length) { const j = queue.shift();
  for (const dpr of sheet ? [1] : [1, 2]) {
    const page = await browser.newPage(); page.on('pageerror', e => console.error(`[${j.id}]`, e.message));
    await page.goto(`${srv.url}/spotlight.html?s=${j.s}&f=${j.f}&dpr=${dpr}`); await page.evaluate(() => window.ready);
    const b = Buffer.from(await page.evaluate(() => window.png()), 'base64'); await page.close();
    if (sheet) { const f = path.join(tmp, `${String(todo.indexOf(j)).padStart(3, '0')}.png`); fs.writeFileSync(f, b); shots.push(f); continue; }
    const d = path.join(OUT, j.n); fs.mkdirSync(d, { recursive: true });
    if (dpr === 1) { const p = path.join(d, j.base + '.png'); fs.writeFileSync(p, b); execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', p, '-q:v', '2', path.join(d, j.base + '.jpg')]); }
    else { const md = path.join(d, '_Print-Master @2x'); fs.mkdirSync(md, { recursive: true }); fs.writeFileSync(path.join(md, j.base + '_MASTER@2x.png'), b); }
  }
  console.log('done', j.id); } }));
await browser.close(); srv.close();
if (sheet) { const cols = Number(process.env.COLS || 8), tw = Number(process.env.TW || 270), th = Number(process.env.TH || 338);
  for (const f of shots) execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', f, '-vf', `scale=${tw}:${th}:force_original_aspect_ratio=decrease,pad=${tw}:${th}:(ow-iw)/2:(oh-ih)/2:gray`, f.replace('.png', '.jpg')]);
  execFileSync('ffmpeg', ['-y', '-v', 'error', '-pattern_type', 'glob', '-i', `${tmp}/*.jpg`, '-vf', `tile=${cols}x${Math.ceil(shots.length / cols)}:padding=6:color=gray`, '-frames:v', '1', sheet]); console.log('sheet', sheet); }

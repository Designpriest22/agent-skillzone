// node cd_render.mjs stills <c|all> [days]   -> countdown feed + story stills (PNG + JPG, @2x masters)
// node cd_render.mjs stories <c|all> [days]  -> animated 10s stories (H.264 + AAC, 10s song edit)
// SHEET=out.jpg node cd_render.mjs sheet "<c,d,f;...>"  -> review contact sheet
import { createRequire } from 'node:module'; import path from 'node:path'; import fs from 'node:fs'; import { execFileSync, spawn } from 'node:child_process';
import { serve } from './serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const OUT = path.join(dir, 'out', '_work', 'countdown');
const CN = { 1: 'C1-Split-Flap', 2: 'C2-Jumbotron', 3: 'C3-Ball-Drop', 4: 'C4-Monument-Clock' };
const MUS = path.join(dir, 'out/DELIVERY/LOLFEST_WIZKID_CAMPAIGN/07-PROJECT-FILES-ASSETS/music/Final-Baba-Nla_edit_10s.wav');
const [mode, cs = 'all', ds = '13-1'] = process.argv.slice(2);
const concepts = cs === 'all' ? [1, 2, 3, 4] : cs.split(',').map(Number);
const [da, db] = ds.split('-').map(Number); const days = []; for (let d = da; d >= (db || da); d--) days.push(d);
const srv = await serve(dir); const browser = await chromium.launch();
const tag = d => `Day-${String(d).padStart(2, '0')}`;
async function open(q) { const p = await browser.newPage(); p.on('pageerror', e => console.error(q, e.message)); await p.goto(`${srv.url}/countdown.html?${q}`); await p.evaluate(() => window.ready); return p; }
if (mode === 'sheet') {
  const tmp = fs.mkdtempSync('/tmp/cds'); const files = [];
  for (const it of cs.split(';')) { const [c, d, f, t] = it.split(','); const p = await open(`c=${c}&d=${d}&f=${f}${t ? `&t=${t}` : ''}`);
    const b = Buffer.from(await p.evaluate(() => window.png()), 'base64'); await p.close(); const fn = `${tmp}/${String(files.length).padStart(3, '0')}.png`; fs.writeFileSync(fn, b);
    execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', fn, '-vf', `scale=-1:${process.env.TH || 640},pad=iw+10:ih:5:0:gray`, fn.replace('.png', '.jpg')]); files.push(fn.replace('.png', '.jpg')); }
  execFileSync('ffmpeg', ['-y', '-v', 'error', ...files.flatMap(f => ['-i', f]), '-filter_complex', `${files.map((_, i) => `[${i}]`).join('')}hstack=inputs=${files.length}`, '-frames:v', '1', process.env.SHEET]);
  console.log('sheet', process.env.SHEET);
}
if (mode === 'stills') for (const c of concepts) for (const d of days) for (const f of ['feed', 'story']) for (const dpr of [1, 2]) {
  const p = await open(`c=${c}&d=${d}&f=${f}&dpr=${dpr}`); const b = Buffer.from(await p.evaluate(() => window.png()), 'base64'); await p.close();
  const base = `LOLFEST_WIZKID_Countdown_${CN[c]}_${tag(d)}_${f === 'feed' ? '1080x1350_4x5_Feed' : '1080x1920_9x16_Story-Still'}`;
  const dd = path.join(OUT, CN[c], 'Feed + Story Stills'); fs.mkdirSync(dd, { recursive: true });
  if (dpr === 1) { const fn = path.join(dd, base + '.png'); fs.writeFileSync(fn, b); execFileSync('ffmpeg', ['-y', '-v', 'error', '-i', fn, '-q:v', '2', fn.replace('.png', '.jpg')]); }
  else { const md = path.join(OUT, CN[c], '_Print-Masters @2x'); fs.mkdirSync(md, { recursive: true }); fs.writeFileSync(path.join(md, base + '_MASTER@2x.png'), b); }
  console.log('still', c, d, f, dpr);
}
if (mode === 'stories') for (const c of concepts) for (const d of days) {
  const p = await open(`c=${c}&d=${d}&f=story`); const { FPS, DUR } = await p.evaluate(() => window.meta);
  const dd = path.join(OUT, CN[c], 'Animated Stories'); fs.mkdirSync(dd, { recursive: true });
  const out = path.join(process.env.OUTDIR || dd, `LOLFEST_WIZKID_Countdown_${CN[c]}_${tag(d)}_10s_1080x1920_9x16_Story.mp4`);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-i', MUS, '-map', '0:v', '-map', '1:a',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-r', String(FPS), '-g', '50',
    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', String(DUR), '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let fr = 0; fr < FPS * DUR; fr++) { const b = Buffer.from(await p.evaluate(f => window.grab(f), fr), 'base64'); if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await p.close(); console.log('story', c, d, out);
}
await browser.close(); srv.close();

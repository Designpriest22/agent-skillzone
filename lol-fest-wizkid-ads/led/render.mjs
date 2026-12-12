// LED renderer: one pass per concept. The page draws the full pixel map (all seven screens side by side);
// ffmpeg splits it into one native-resolution H.264 file per screen plus a stage-wide preview.
//   node led/render.mjs <concept> <outDir> <baseName> [talentSlug] [--scale 0.5] [--dur N]
import { createRequire } from 'node:module'; import { spawn } from 'node:child_process'; import path from 'node:path'; import fs from 'node:fs';
import { serve } from '../serve.mjs';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const argv = process.argv.slice(2); const opt = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv.splice(i, 2)[1] : d; };
const scale = +opt('--scale', 0.5), durOverride = opt('--dur', null);
const [cid, outDir, base, slug] = argv;
fs.mkdirSync(outDir, { recursive: true });
const srv = await serve(root); const browser = await chromium.launch(); const page = await browser.newPage();
const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => m.type() === 'error' && !/404/.test(m.text()) && errs.push(m.text()));
await page.goto(`${srv.url}/led/led.html?render=1&c=${cid}&s=${scale}${slug ? '&t=' + slug : ''}`);
await page.evaluate(() => window.ready);
const meta = await page.evaluate(() => window.meta);
const FPS = meta.FPS, DUR = durOverride ? +durOverride : meta.DUR, N = Math.round(FPS * DUR), K = meta.K;
const outs = []; let fc = `[0:v]split=${meta.SCREENS.length + 1}${meta.SCREENS.map((_, i) => `[s${i}]`).join('')}[sp];`;
meta.SCREENS.forEach((S, i) => {
  fc += `[s${i}]crop=${Math.round(S.w * K)}:${Math.round(S.h * K)}:${Math.round(S.ax * K)}:${Math.round(S.ay * K)},scale=${S.w}:${S.h}:flags=lanczos,setsar=1[o${i}];`;
  outs.push([`[o${i}]`, path.join(outDir, `${base}__${S.id}_${S.w}x${S.h}.mp4`)]);
});
fc += `[sp]scale=2496:512:flags=lanczos,setsar=1[op]`; outs.push(['[op]', path.join(outDir, `${base}__STAGE_PREVIEW_2496x512.mp4`)]);
const args = ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-filter_complex', fc];
for (const [lbl, file] of outs) args.push('-map', lbl, '-c:v', 'libx264', '-preset', 'fast', '-crf', '16', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', String(FPS),
  '-g', String(FPS), '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-an', file);
const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
const t0 = Date.now();
for (let f = 0; f < N; f++) {
  const b = Buffer.from(await page.evaluate(f => window.grab(f), f), 'base64');
  if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r));
  if (f % 50 === 0) process.stderr.write(`\r${base}: ${f}/${N} ${((Date.now() - t0) / 1000 / Math.max(f, 1)).toFixed(2)} s/f`);
}
ff.stdin.end(); await new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));
await browser.close(); srv.close();
if (errs.length) { console.error('\nPAGE ERRORS', base, errs.slice(0, 5)); process.exitCode = 1; }
console.error(`\n${base} done in ${((Date.now() - t0) / 1000).toFixed(0)} s`);

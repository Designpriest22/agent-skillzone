// node event-prints/render_screens.mjs <outdir> [ids...] [--still]   MID screen loops: 2560x1792, 25 fps, 15 s, H.264 + a PNG still
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs'; import { spawn } from 'child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const args = process.argv.slice(2), still = args.includes('--still'), [out, ...ids0] = args.filter(a => a !== '--still');
fs.mkdirSync(out, { recursive: true });
const here = path.dirname(new URL(import.meta.url).pathname), base = 'file://' + path.join(here, 'screens.html');
const FPS = 25, DUR = 15, N = FPS * DUR, STILL_T = 3.0;
const b = await chromium.launch();
const p0 = await b.newPage(); await p0.goto(base); await p0.evaluate(() => window.ready); const all = await p0.evaluate(() => window.SCREENS); await p0.close();
const ids = ids0.length ? ids0 : Object.keys(all);
for (const id of ids) {
  const name = all[id], t0 = Date.now(), pg = await b.newPage({ viewport: { width: 2560, height: 1792 } });
  await pg.goto(`${base}?d=${id}`); await pg.evaluate(() => window.ready);
  await pg.evaluate((t) => window.frame(t), STILL_T); await pg.screenshot({ path: `${out}/${name}__MID_2560x1792_STILL.png` });
  if (!still) {
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '16', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
      '-g', '25', '-movflags', '+faststart', `${out}/${name}__MID_2560x1792.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
    const done = new Promise((r, j) => ff.on('close', c => c ? j(new Error('ffmpeg ' + c)) : r()));
    for (let f = 0; f < N; f++) {
      await pg.evaluate((t) => window.frame(t), f / FPS);
      const buf = await pg.screenshot({ type: 'jpeg', quality: 94 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    }
    ff.stdin.end(); await done;
  }
  await pg.close(); console.log(id, name, ((Date.now() - t0) / 1000).toFixed(0) + 's');
}
await b.close();

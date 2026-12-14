// node render_sponsor_logos_169.mjs <out.mp4> [--still t]
import { createRequire } from 'module'; const { chromium } = createRequire(import.meta.url)('playwright'); import { spawn } from 'child_process'; import path from 'path';
const out = process.argv[2], stillAt = process.argv[3] === '--still' ? +process.argv[4] : null, FPS = 25, N = 5 * FPS;
const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1920, height: 1080 } });
await pg.goto('file://' + path.resolve('sponsor_logos_169.html')); await pg.evaluate(() => window.ready);
const cv = await pg.$('canvas');
if (stillAt !== null) { await pg.evaluate(t => frame(t), stillAt); await cv.screenshot({ path: out }); await b.close(); process.exit(0); }
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', FPS, '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-profile:v', 'high', '-crf', '14', '-pix_fmt', 'yuv420p',
  '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', '-r', FPS, out], { stdio: ['pipe', 'inherit', 'inherit'] });
for (let i = 0; i < N; i++) { await pg.evaluate(t => frame(t), i / FPS); ff.stdin.write(await cv.screenshot({ type: 'jpeg', quality: 95 })); }
ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close();

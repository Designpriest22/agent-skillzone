// node print.mjs  -> out/print/: production artwork for every print placement, every colourway
//   <colourway>/<garment>/LOLFEST26_<GARMENT>_<COLOURWAY>_<PLACEMENT>_<W>x<H>mm.png  (300 dpi, transparent, actual size)
//   ...same name .pdf (vector type and shapes, actual size), plus the hem tag, manifest.json and the spec sheet PDF.
// Sizes are for size L, from the mockup grid at MM_PER_UNIT; grade per the spec sheet for other sizes.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import fs from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname), out = path.join(dir, 'out', 'print'), tmp = path.join(out, '.measure');
fs.mkdirSync(tmp, { recursive: true });
const MM_PER_UNIT = 1.05, DPI = 300, MEASURE = 3;   // measure pass: 3 px per garment unit
const HPS = { tee: 148, tank: 148, jersey: 140, polo: 140 };   // high point shoulder on the mockup grid
const PIECES = { tee: ['crest', 'nape', 'number'], tank: ['crest', 'nape', 'number'], jersey: ['crest', 'nape', 'number'], polo: ['crest', 'chest', 'nape'] };
const NAME = { crest: 'FRONT-CREST', chest: 'FRONT-CHEST-TEXT', nape: 'BACK-NAPE', number: 'BACK-DEC13', tag: 'HEM-TAG' };
const jobs = [];
for (const g of Object.keys(PIECES)) for (const c of ['onyx', 'chalk', 'ember']) for (const p of PIECES[g]) jobs.push({ g, c, p });
jobs.push({ g: 'tee', c: 'onyx', p: 'tag' });

const b = await chromium.launch(); const page = await b.newPage();
page.on('pageerror', e => console.error('[page error]', e.message));
const url = o => 'file://' + path.join(dir, 'print.html') + '?' + new URLSearchParams(o);
const manifest = [];
for (const j of jobs) {
  // 1. measure the ink on the full garment grid
  await page.setViewportSize({ width: 1000 * MEASURE, height: 1200 * MEASURE });
  await page.goto(url({ g: j.g, c: j.c, p: j.p, w: 1000 * MEASURE + 'px' })); await page.evaluate(() => window.ready);
  const mf = path.join(tmp, 'm.png'); await page.locator('#a svg').screenshot({ path: mf, omitBackground: true });
  const [x0, y0, x1, y1] = JSON.parse(execFileSync('python3', ['-I', '-c',
    'import sys,json;from PIL import Image;print(json.dumps(Image.open(sys.argv[1]).getchannel("A").point(lambda v:255 if v>3 else 0).getbbox()))', mf]).toString());
  const pad = 1, vb = [x0 / MEASURE - pad, y0 / MEASURE - pad, (x1 - x0) / MEASURE + 2 * pad, (y1 - y0) / MEASURE + 2 * pad].map(v => +v.toFixed(2));
  const wmm = vb[2] * MM_PER_UNIT, hmm = vb[3] * MM_PER_UNIT;
  const isTag = j.p === 'tag', sub = isTag ? out : path.join(out, j.c, j.g); fs.mkdirSync(sub, { recursive: true });
  const base = isTag ? `LOLFEST26_${NAME.tag}_${Math.round(wmm)}x${Math.round(hmm)}mm`
    : `LOLFEST26_${j.g.toUpperCase()}_${j.c.toUpperCase()}_${NAME[j.p]}_${Math.round(wmm)}x${Math.round(hmm)}mm`;
  // 2. PNG at 300 dpi, actual size
  const wpx = Math.round(wmm / 25.4 * DPI), hpx = Math.round(wpx * vb[3] / vb[2]);
  await page.setViewportSize({ width: wpx, height: hpx });
  await page.goto(url({ g: j.g, c: j.c, p: j.p, vb: vb.join(','), w: wpx + 'px' })); await page.evaluate(() => window.ready);
  const png = path.join(sub, base + '.png'); await page.locator('#a svg').screenshot({ path: png, omitBackground: true });
  // 3. PDF, actual size, vector
  await page.goto(url({ g: j.g, c: j.c, p: j.p, vb: vb.join(','), w: wmm.toFixed(2) + 'mm' })); await page.evaluate(() => window.ready);
  await page.pdf({ path: path.join(sub, base + '.pdf'), width: wmm.toFixed(2) + 'mm', height: (hmm - 0.05).toFixed(2) + 'mm', printBackground: false, pageRanges: '1' });
  manifest.push({ ...j, file: path.relative(out, png).replace(/\.png$/, ''), wmm: +wmm.toFixed(1), hmm: +hmm.toFixed(1), wpx, hpx,
    belowHPSmm: +((vb[1] - HPS[j.g]) * MM_PER_UNIT).toFixed(0), centreOffsetMm: +(((vb[0] + vb[2] / 2) - 500) * MM_PER_UNIT).toFixed(0) });
  console.log(base);
}
await b.close();
fs.rmSync(tmp, { recursive: true, force: true });
// stamp 300 dpi into the PNGs
execFileSync('python3', ['-I', '-c', `import sys,glob
from PIL import Image
for f in glob.glob(sys.argv[1]+'/**/*.png', recursive=True):
    im=Image.open(f); im.load(); im.save(f, dpi=(${DPI},${DPI}), optimize=True)`, out]);
fs.writeFileSync(path.join(out, 'manifest.json'), JSON.stringify({ mmPerUnit: MM_PER_UNIT, dpi: DPI, size: 'L', pieces: manifest }, null, 1));

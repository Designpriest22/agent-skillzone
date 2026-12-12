// node event-prints/render.mjs preview <outdir> [ids...]      small PNG previews (12 px per inch)
// node event-prints/render.mjs print   <outdir> [ids...]      full-size print JPG (PPI px per inch, tiled) + vector PDF at 1:10 scale
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs'; import { execFileSync } from 'child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const [mode, out, ...only] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true });
const PPI = +(process.env.PPI || 50), TILE = 4000, XQ = process.env.Q ? '&' + process.env.Q : '', SUF = process.env.SUFFIX || '';
const here = path.dirname(new URL(import.meta.url).pathname), base = 'file://' + path.join(here, 'prints.html');
const b = await chromium.launch();
const pg0 = await b.newPage(); await pg0.goto(base); await pg0.evaluate(() => window.ready);
const designs = await pg0.evaluate(() => window.DESIGNS); await pg0.close();
const ids = only.length ? only : Object.keys(designs);
for (const id of ids) {
  const d = { ...designs[id] }, t0 = Date.now(); d.name += SUF;
  if (mode === 'preview') {
    const k = 12, W = Math.round(d.W * k), H = Math.round(d.H * k), pg = await b.newPage({ viewport: { width: W, height: H } });
    await pg.goto(`${base}?d=${id}&px=${W},${H}${XQ}`); await pg.evaluate(() => window.ready);
    await pg.screenshot({ path: `${out}/${d.name}.png` }); await pg.close();
  } else {
    const U = d.ppu || PPI, LBL = d.ppiLabel || PPI, W = Math.round(d.W * U), H = Math.round(d.H * U), tdir = `${out}/_tiles_${id}`; fs.mkdirSync(tdir, { recursive: true });
    const tiles = [];
    for (let y = 0; y < H; y += TILE) for (let x = 0; x < W; x += TILE) {
      const tw = Math.min(TILE, W - x), th = Math.min(TILE, H - y), pg = await b.newPage({ viewport: { width: tw, height: th } });
      await pg.goto(`${base}?d=${id}&vb=${x / U},${y / U},${tw / U},${th / U}&px=${tw},${th}${XQ}`); await pg.evaluate(() => window.ready);
      const f = `${tdir}/${x}_${y}.png`; await pg.screenshot({ path: f }); await pg.close(); tiles.push([f, x, y]);
    }
    fs.writeFileSync(`${tdir}/tiles.json`, JSON.stringify({ W, H, PPI: LBL, tiles }));
    execFileSync('python3', [path.join(here, 'stitch.py'), `${tdir}/tiles.json`, `${out}/${d.name}_PRINT_${LBL}ppi.jpg`], { stdio: 'inherit' });
    fs.rmSync(tdir, { recursive: true });
    const pg = await b.newPage({ viewport: { width: Math.round(d.W * 8), height: Math.round(d.H * 8) } });
    await pg.goto(`${base}?d=${id}&px=${Math.round(d.W * 8)},${Math.round(d.H * 8)}&print=1${XQ}`); await pg.evaluate(() => window.ready); await pg.emulateMedia({ media: 'print' });
    await pg.pdf({ path: `${out}/${d.name}_VECTOR_${d.actual ? 'ACTUAL_SIZE' : '1to10_scale'}.pdf`, width: `${d.W / 10}in`, height: `${d.H / 10}in`, printBackground: true, pageRanges: '1' });
    await pg.close();
  }
  console.log(id, d.name, ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
await b.close();

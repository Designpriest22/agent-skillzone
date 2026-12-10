// node spec.mjs -> out/print/LOLFEST26_PRINT-SPEC.pdf (+ .png): sizes, placements, colours and methods for every print file
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname), out = path.join(dir, 'out', 'print');
const M = JSON.parse(fs.readFileSync(path.join(out, 'manifest.json'), 'utf8'));
const src = fs.readFileSync(path.join(dir, 'merch.js'), 'utf8');
const CW = new Function('window', src + '; return window.MERCH.CW')({});
const GL = { tee: 'Oversized T-Shirt', tank: 'Boxy Sleeveless Tee', jersey: 'Sleeveless Jersey', polo: 'Collared Polo Jersey' };
const METHOD = { crest: g => g === 'tee' ? 'Screen print / DTF' : 'Woven or embroidered patch', chest: () => 'Embroidery or screen print', nape: () => 'Screen print / DTF',
  number: g => g === 'jersey' ? 'Tackle twill (layered) or heat transfer' : 'Screen print / DTF', tag: () => 'Woven label, sewn into hem' };
const LABEL = { crest: 'Front crest', chest: 'Front chest text (wearer’s right)', nape: 'Back nape', number: 'Back DEC 13', tag: 'Hem tag' };
const colours = (p, c) => { const cw = CW[c], n = cw.num, gold = cw.accent === '#E8561B' ? '#E7B064' : cw.accent;
  return { crest: ['#13100E', gold, 'logo: full colour'], chest: [cw.dark ? cw.accent : cw.trim], nape: [cw.text],
    number: [n.fill, n.line, n.shadow, n.stitch, ...(n.stripes ? [n.stripes] : [])], tag: ['#13100E', '#E7B064', '#F2EFE8', '#BDB6AA'] }[p]; };
// light thumbnails (the PDF would otherwise embed every 300 dpi file)
const TH = path.join(out, '.thumbs'); fs.mkdirSync(TH, { recursive: true });
execFileSync('python3', ['-I', '-c', `import sys,json,os
from PIL import Image
for p in json.load(open(sys.argv[1]+'/manifest.json'))['pieces']:
    im=Image.open(sys.argv[1]+'/'+p['file']+'.png'); im.thumbnail((360,160)); im.save(sys.argv[2]+'/'+os.path.basename(p['file'])+'.png')`, out, TH]);
const thumb = p => '.thumbs/' + path.basename(p.file) + '.png';
const sw = h => h.startsWith('#') ? `<span class="sw" style="background:${h}"></span>${h}` : h;
let rows = '';
for (const g of Object.keys(GL)) for (const c of ['onyx', 'chalk', 'ember']) {
  const ps = M.pieces.filter(p => p.g === g && p.c === c && p.p !== 'tag');
  ps.forEach((p, i) => { rows += `<tr class="${i === 0 ? 'first' : ''}">${i === 0 ? `<td rowspan="${ps.length}"><b>${GL[g]}</b><br><span class="sw big" style="background:${CW[c].body}"></span>${CW[c].name} <small>${CW[c].body}</small></td>` : ''}
    <td><img src="${thumb(p)}" style="background:${CW[c].body}"></td><td>${LABEL[p.p]}</td><td><b>${p.wmm / 10 | 0}.${Math.round(p.wmm) % 10} × ${p.hmm / 10 | 0}.${Math.round(p.hmm) % 10} cm</b></td>
    <td>${p.belowHPSmm} mm below HPS${Math.abs(p.centreOffsetMm) > 8 ? `, ${Math.abs(p.centreOffsetMm)} mm ${p.centreOffsetMm > 0 ? 'to wearer’s left' : 'to wearer’s right'} of centre` : ', centred'}</td>
    <td>${METHOD[p.p](g)}</td><td class="cl">${[...new Set(colours(p.p, c))].map(sw).join('<br>')}</td><td class="fn">${path.basename(p.file)}.png / .pdf</td></tr>`; });
}
const tag = M.pieces.find(p => p.p === 'tag');
rows += `<tr class="first"><td><b>All garments</b></td><td><img src="${thumb(tag)}" style="background:#E2DED7"></td><td>${LABEL.tag}</td><td><b>${(tag.wmm / 10).toFixed(1)} × ${(tag.hmm / 10).toFixed(1)} cm</b></td><td>Front hem, wearer’s right side, 20 mm above hem edge</td><td>${METHOD.tag()}</td><td class="cl">${colours('tag', 'onyx').map(sw).join('<br>')}</td><td class="fn">${path.basename(tag.file)}.png / .pdf</td></tr>`;
const html = `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face { font-family: BSD; src: url(${dir}/assets/fonts/big-shoulders-display-latin-800-normal.woff2); }
@page { size: 420mm 297mm; margin: 12mm; }
body { font: 11px/1.35 -apple-system, Helvetica, Arial, sans-serif; color: #141414; margin: 0; }
h1 { font: 800 34px BSD; letter-spacing: 3px; margin: 0 0 4px; } .lede { margin: 0 0 10px; color: #444; max-width: 1200px; }
table { border-collapse: collapse; width: 100%; } th { text-align: left; font-size: 10px; letter-spacing: 1px; text-transform: uppercase; color: #777; border-bottom: 2px solid #141414; padding: 6px; }
td { padding: 5px 6px; vertical-align: middle; border-bottom: 1px solid #e3e0da; } tr.first td { border-top: 2px solid #141414; }
td img { height: 54px; width: 120px; object-fit: contain; display: block; padding: 4px; box-sizing: border-box; border-radius: 3px; }
.sw { display: inline-block; width: 11px; height: 11px; border: 1px solid #0003; vertical-align: -2px; margin-right: 5px; } .sw.big { width: 14px; height: 14px; }
.cl { font: 10px ui-monospace, Menlo, monospace; } .fn { font: 9.5px ui-monospace, Menlo, monospace; color: #555; } small { color: #777; }
tr { break-inside: avoid; }
</style></head><body><base href="file://${out}/">
<h1>LOL FEST 2026 · MERCH PRINT SPEC</h1>
<p class="lede">Artwork is at actual size for <b>size L</b>: PNG files are 300 dpi with transparent backgrounds, and PDF files are vector at the same size. Grade the prints by size: S 90%, M 95%, L and XL 100%, 2XL and up 105%.
Positions are measured from the high point shoulder (HPS), down to the top edge of the artwork. The outline gap on the numbers and DEC is knocked out, so the garment colour shows through and needs no matched ink. Hex values are on-screen references, so match them to the printer’s Pantone or thread chart and approve a strike-off.
The back DEC 13 artwork is 41–43 cm wide at size L, which is wider than a standard 16×20 in screen platen. Use an oversize platen or print the 13 at 95%.
The logo is upscaled from the official 3× web file, so drop in the festival’s master vector logo before production.</p>
<table><tr><th>Garment / colourway</th><th>Artwork</th><th>Placement</th><th>Size (W × H)</th><th>Position</th><th>Method</th><th>Colours</th><th>File</th></tr>${rows}</table></body></html>`;
fs.writeFileSync(path.join(out, 'spec.html'), html);
const b = await chromium.launch(); const page = await b.newPage({ viewport: { width: 1540, height: 1000 } });
await page.goto('file://' + path.join(out, 'spec.html')); await page.evaluate(() => document.fonts.ready);
await page.pdf({ path: path.join(out, 'LOLFEST26_PRINT-SPEC.pdf'), preferCSSPageSize: true, printBackground: true });
await page.screenshot({ path: path.join(out, 'LOLFEST26_PRINT-SPEC.png'), fullPage: true });
await b.close(); fs.rmSync(path.join(out, 'spec.html')); fs.rmSync(TH, { recursive: true, force: true });

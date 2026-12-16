const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const file = 'file://' + process.argv[2];
  const dir  = process.argv[3];
  fs.mkdirSync(dir, { recursive: true });
  const names = ['production','standard','vip','tables-gold','tables-platinum'];

  // physical trim size per tag (keeps 1400:180 aspect)
  const WMM = 250;
  const HMM = +(WMM * 180 / 1400).toFixed(2);   // 32.14 mm

  const browser = await chromium.launch({ args:['--no-sandbox'] });
  const page = await browser.newPage({ deviceScaleFactor: 4 });   // ~570 DPI at 250mm
  await page.goto(file);
  await page.waitForTimeout(600);

  const svgs = await page.$$eval('svg.tag', els => els.map(e => e.outerHTML));
  const tagEls = await page.$$('svg.tag');

  const pngAbs = [];
  for (let i = 0; i < svgs.length; i++) {
    // 1) vector SVG source
    let svg = svgs[i];
    if (!/xmlns=/.test(svg)) svg = svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ');
    fs.writeFileSync(path.join(dir, `TCM-tag-${names[i]}.svg`), '<?xml version="1.0" encoding="UTF-8"?>\n' + svg);

    // 2) flattened high-DPI PNG
    const p = path.join(dir, `TCM-tag-${names[i]}@print.png`);
    await tagEls[i].screenshot({ path: p });
    pngAbs.push(p);
  }

  const dataURI = p => 'data:image/png;base64,' + fs.readFileSync(p).toString('base64');

  // 3) per-tag print PDF (PNG embedded at physical size — fully flattened, universally printable)
  for (let i = 0; i < pngAbs.length; i++) {
    const pp = await browser.newPage();
    await pp.setContent(
      `<!doctype html><html><head><meta charset="utf-8"><style>
        @page{ size:${WMM}mm ${HMM}mm; margin:0; }
        html,body{ margin:0; padding:0; }
        img{ display:block; width:${WMM}mm; height:${HMM}mm; }
      </style></head><body><img src="${dataURI(pngAbs[i])}"></body></html>`,
      { waitUntil:'load' });
    await pp.pdf({ path: path.join(dir, `TCM-tag-${names[i]}.pdf`), width:`${WMM}mm`, height:`${HMM}mm`, printBackground:true });
    await pp.close();
  }

  // 4) combined PDF — all five tags on one sheet
  const gap = 6;
  const totalH = +((HMM + gap) * pngAbs.length + gap).toFixed(2);
  const rows = pngAbs.map(p => `<div class="row"><img src="${dataURI(p)}"></div>`).join('');
  const pc = await browser.newPage();
  await pc.setContent(
    `<!doctype html><html><head><meta charset="utf-8"><style>
      @page{ size:${WMM+12}mm ${totalH}mm; margin:0; }
      html,body{ margin:0; padding:0; background:#ffffff; }
      .row{ width:${WMM}mm; height:${HMM}mm; margin:${gap}mm auto 0; }
      img{ display:block; width:${WMM}mm; height:${HMM}mm; }
    </style></head><body>${rows}</body></html>`,
    { waitUntil:'load' });
  await pc.pdf({ path: path.join(dir, `TCM-tags-ALL.pdf`), width:`${WMM+12}mm`, height:`${totalH}mm`, printBackground:true });
  await pc.close();

  await browser.close();
  console.log(`print pack done — tag trim ${WMM} x ${HMM} mm, ~570 DPI`);
})();

// Full print run: for each design, tier and card type, one PDF (A6 + 3 mm bleed, one card per page, in order).
//   node export.mjs <outdir> [design ...]
import { createRequire } from 'module'; import path from 'path'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const out = process.argv[2], designs = (process.argv.slice(3).length ? process.argv.slice(3) : ['1', '2', '3']).map(Number);
const TIERS = [['platinum', 'Platinum', 30], ['black', 'Black', 45], ['gold', 'Gold', 45]], DN = { 1: 'Spotlight', 2: 'Pass', 3: 'Stack' };
const page = 'file://' + path.resolve(path.dirname(new URL(import.meta.url).pathname), 'labels.html');
const b = await chromium.launch(); const pg = await b.newPage();
for (const d of designs) for (const [tier, Tier, n] of TIERS) for (const seats of [false, true]) {
  const spec = []; for (let t = 1; t <= n; t++) if (seats) for (let s = 1; s <= 8; s++) spec.push(`${d}:${tier}:${t}:${s}`); else spec.push(`${d}:${tier}:${t}`);
  const dir = `${out}/Design${d}_${DN[d]}`; fs.mkdirSync(dir, { recursive: true });
  const file = `${dir}/LOLFEST_${DN[d]}_${Tier}_${seats ? `SEAT_cards_T1-${n}_S1-8_${n * 8}pcs` : `TABLE_cards_T1-${n}_${n}pcs`}_A6_3mm-bleed.pdf`;
  await pg.goto(page + '?cards=' + spec.join(',')); await pg.evaluate(() => window.ready);
  const got = await pg.$$eval('.card', c => c.length); if (got !== spec.length) throw new Error(`${file}: ${got} cards, expected ${spec.length}`);
  await pg.emulateMedia({ media: 'print' });
  await pg.pdf({ path: file, width: '111mm', height: '154mm', printBackground: true, preferCSSPageSize: true });
  console.log(path.basename(file), spec.length);
}
await b.close();

const { chromium } = require('playwright');
(async () => {
  const file = process.argv[2];
  const out  = process.argv[3];
  const browser = await chromium.launch({ args:['--no-sandbox'] });
  const page = await browser.newPage({ deviceScaleFactor: 2 });
  await page.goto('file://' + file);
  await page.waitForTimeout(400);
  const sheet = await page.$('#sheet');
  await sheet.screenshot({ path: out });
  await browser.close();
  console.log('wrote', out);
})();

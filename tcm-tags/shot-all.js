const { chromium } = require('playwright');
(async () => {
  const file = 'file://' + process.argv[2];
  const dir  = process.argv[3];
  const names = ['production','standard','vip','tables-gold','tables-platinum'];
  const browser = await chromium.launch({ args:['--no-sandbox'] });
  const page = await browser.newPage({ deviceScaleFactor: 3 });
  await page.goto(file);
  await page.waitForTimeout(400);
  // full sheet
  await (await page.$('#sheet')).screenshot({ path: dir + '/TCM-tags-ALL.png' });
  // each tag
  const tags = await page.$$('.tag');
  for (let i=0;i<tags.length;i++){
    await tags[i].screenshot({ path: dir + '/TCM-tag-' + names[i] + '.png' });
  }
  await browser.close();
  console.log('done');
})();

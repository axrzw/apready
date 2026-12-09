const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1280,height:720}, deviceScaleFactor: 1});
  await p.goto('file://' + process.argv[2]);
  for (const id of ['s1','s2','s3','s4','s5']) { const el = await p.$('#'+id); await el.screenshot({path: process.argv[3] + '/' + id + '.png'}); }
  await b.close();
})();

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {chromium} = require(process.env.CODEX_NODE_MODULES + '/playwright');

(async () => {
  fs.mkdirSync('.qa', {recursive:true});
  const browser = await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true});
  const page = await browser.newPage({viewport:{width:1280,height:1000}});
  const errors=[];
  page.on('pageerror', e=>errors.push(String(e)));
  const origin='http://127.0.0.1:8765/';
  for (const [file,pdf] of [['resume.html','denis-resume.pdf'],['resume-simple.html','denis-resume-simple.pdf']]) {
    await page.goto(origin+file);
    await page.evaluate(()=>document.fonts.ready);
    assert.equal(await page.locator('.project').count(),4);
    assert.match(await page.locator('.subtitle').innerText(),/Бизнес-аналитик/);
    await page.screenshot({path:'.qa/'+file+'.png',fullPage:true});
    await page.pdf({path:pdf,format:'A4',printBackground:true,preferCSSPageSize:true});
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Mobile horizontal overflow: '+file);
    await page.screenshot({path:'.qa/mobile-'+file+'.png',fullPage:true});
    await page.setViewportSize({width:1280,height:1000});
  }
  await page.goto(origin+'print.html?view=resume');
  assert.match(await page.locator('main.sheet').innerText(),/Сверка банковских показателей/);
  await page.goto(origin+'dashboards/bank-churn.html');
  assert.equal((await page.locator('#k-n').innerText()).replace(/\D/g,''),'10000');
  assert.equal((await page.locator('#k-x').innerText()).replace(/\D/g,''),'2037');
  await page.locator('#f-active').selectOption('0');
  assert(Number((await page.locator('#k-n').innerText()).replace(/\D/g,''))<10000);
  await page.locator('#reset').click();
  assert.equal((await page.locator('#k-n').innerText()).replace(/\D/g,''),'10000');
  for(const file of ['bank-churn.sql','bank-churn-aggregates.csv']) {
    const r=await page.request.get(origin+'dashboards/data/'+file); assert(r.ok());
  }
  await page.screenshot({path:'.qa/churn.png',fullPage:true});
  await page.setViewportSize({width:390,height:844});
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Dashboard mobile overflow');
  await page.goto(origin);
  await page.waitForSelector('#project-grid .project');
  assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync('.qa/browser-result.json',JSON.stringify({result:'passed',checks:['4 projects in both resumes','mobile overflow','print resume content','dashboard filters/reset','CSV/SQL downloads','home catalog','no JS errors']},null,2));
  await browser.close();
  console.log('Browser checks passed; generated both PDF versions and screenshots.');
})().catch(e=>{console.error(e);process.exit(1)});

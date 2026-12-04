const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const pw=require('playwright');
(async()=>{
 const [png,origin,eng='chromium']=process.argv.slice(2);await fs.mkdir(png);
 const browser=await pw[eng].launch(eng==='chromium'?{executablePath:process.env.YROAD_CHROMIUM||'/usr/bin/chromium',args:['--enable-unsafe-swiftshader','--no-sandbox']}:{executablePath:process.env.WPE_EXEC});
 try{for(const width of [1365,390]){
  const page=await browser.newPage({viewport:{width,height:980}}),errors=[],requests=new Set(),externals=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>{const u=r.request().url();if(!u.startsWith(origin)){externals.push(u);return r.abort();}requests.add(u);return r.continue();});
  await page.goto(origin);const ready=()=>page.waitForFunction(()=>document.querySelector('#status')?.dataset?.state==='ready');
  await ready();assert.equal(await page.evaluate(()=>window.y73.terrain),'D3');
  assert.equal(await page.locator('canvas').count(),1);assert.match(await page.locator('#metrics').innerText(),/14段＋B1 9段/);
  assert.equal(await page.evaluate(()=>window.y73.routeCamera.mode),'route');
  const d=await page.evaluate(()=>window.y73.routeCamera.eye);assert.ok(d.every(Number.isFinite));
  await page.selectOption('#pose','both');await ready();
  if(width===1365)for(const view of ['route','top','front','east','side','landing']){await page.selectOption('#view',view);await page.locator('#viewport').screenshot({path:png+'/'+view+'.png'});}
  else await page.locator('#viewport').screenshot({path:png+'/mobile.png'});
  await page.locator('#route-comparison').screenshot({path:png+'/section-'+width+'.png'});
  const oldSection=await page.locator('#route-cross').innerText();await page.locator('#cross-progress').evaluate(e=>{e.value=90;e.dispatchEvent(new Event('input'));});assert.notEqual(await page.locator('#route-cross').innerText(),oldSection);
  await page.selectOption('#view','route');
  for(const k of ['D1','D2','C1','C2','B1','A','C','R5','D3']){
    await page.selectOption('#terrain',k);await ready();assert.equal(await page.evaluate(()=>window.y73.terrain),k);
    if(width===1365&&k==='R5') await page.locator('#viewport').screenshot({path:png+'/before.png'});
  }
  for(const k of ['D2','D4200']){
    await page.selectOption('#model',k);await ready();
    for(const p of ['closed','right','left','both','intermediate']){
      await page.selectOption('#pose',p);await ready(); assert.equal(await page.evaluate(()=>window.y73.pose),p);
    }
  }
  await page.selectOption('#pose','both');await ready();
  const eyes=[];
  for(const position of [0,25,50,75,100]){
    await page.locator('#walk-progress').evaluate((e,p)=>{e.value=p;e.dispatchEvent(new Event('input'));},position);
    const data=await page.evaluate(()=>window.y73.routeCamera);assert.equal(data.mode,'walk');eyes.push(data.eye);
  }
  assert.ok(eyes[0][0]<-35&&eyes[4][0]>3);
  assert.equal(errors.length,0,errors.join('\n'));assert.equal(externals.length,0);
  console.log(eng,width,'PASS',requests.size,'local; no external');
  await page.close();
 }}finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});

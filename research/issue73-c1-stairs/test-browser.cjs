const assert=require('node:assert/strict');
const fs=require('node:fs/promises');
const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
(async()=>{
 const out=process.argv[2],url=process.argv[3]||'http://127.0.0.1:8768/'; await fs.mkdir(out,{recursive:true});
 const kind=process.env.ENGINE||'chromium';const browser=await (kind==='webkit'?webkit:chromium).launch(process.env.BROWSER_EXECUTABLE?{executablePath:process.env.BROWSER_EXECUTABLE,args:kind==='chromium'?['--no-sandbox','--enable-unsafe-swiftshader']:[]}:{});
 try{for(const width of [1365,390]){
  const page=await browser.newPage({viewport:{width,height:940}});let errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.request().url().startsWith(url)?r.continue():r.abort());
  await page.goto(url);const ready=()=>page.waitForFunction(()=>document.querySelector('#status')?.dataset?.state==='ready');
  await ready();assert.deepEqual(await page.evaluate(()=>window.y73.treadRenderBias),{B1:9,B2:10,B3:9,B4:10});assert.equal(await page.locator('canvas').count(),1);assert.match(await page.locator('#metrics').innerText(),/9段/);
  for(const s of ['B2','B3','B4','A','C','C1','C2','B1']){await page.selectOption('#terrain',s);await ready();assert.equal(await page.evaluate(()=>window.y73.terrain),s);}
  for(const m of ['D2','D4200']){await page.selectOption('#model',m);await ready();assert.equal(await page.evaluate(()=>window.y73.model),m);assert.match(await page.locator('#metrics').innerText(),/31 配置/);}
  for(const p of ['both','left','right','closed']){await page.selectOption('#pose',p);await ready();assert.equal(await page.evaluate(()=>window.y73.pose),p);}
  if(width===1365){
   await page.selectOption('#pose','both');await ready();
   for(const v of ['front','eye','east','side','top']){await page.selectOption('#view',v);await page.screenshot({path:out+'/'+v+'.png'});}
   await page.locator('#c-fnd-comparison').screenshot({path:out+'/sections.png'});
  }else{
   await page.selectOption('#pose','both');await ready();await page.selectOption('#view','front');
   await page.locator('#viewport').screenshot({path:out+'/mobile-front.png'});
  }
  assert.deepEqual(errors,[]);
  console.log(kind,width,'PASS');
  await page.close();
 }} finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1);});

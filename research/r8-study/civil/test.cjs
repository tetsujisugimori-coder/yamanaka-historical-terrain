'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const url=require('node:url');
const fs=require('node:fs/promises');
const {chromium,webkit}=require('playwright');
global.window={};require('./data.js');
const d=global.window.R8_CIVIL;
assert.equal(d.legacyRows.length,56);
assert.equal(d.terrain.length,7);
assert(d.terrain.every(q=>q.cases.length===6));
assert(d.terrain.every(q=>q.cases.every(c=>c.state==='UNKNOWN'||(c.levelCutM3>=0&&c.levelFillM3>=0&&c.supports.length===6))));
assert.equal(d.corridors.length,6);
assert(Math.abs(d.corridors[0].steepestPct-53.6781192664)<1e-8);
assert(d.corridors.every(r=>r.upslopeEdges===0&&r.steepestRangeM[1]-r.steepestRangeM[0]<.3));
assert(d.deck.A.gradePct>5&&d.deck.A.gradePct<6);
assert(Object.values(d.deck).every(q=>q.minUnderDeckM<0));
const v=require('./viewer-comparisons.json');
assert.equal(v.comparisons.length,new Set(v.comparisons.map(r=>r.id)).size);
assert.equal(v.comparisons.length,16);
for(const r of v.comparisons){
 for(const b of r.boxes){assert(b.center.every(Number.isFinite));assert(b.size.every(q=>Number.isFinite(q)&&q>0));}
 for(const b of r.beams){assert([...b.a,...b.b,b.width,b.depth].every(Number.isFinite));assert(b.width>0&&b.depth>0);}
}
(async()=>{
 const wpe=process.env.WPE;
 const browser=await (wpe?webkit:chromium).launch({headless:true,executablePath:wpe||process.env.CHROMIUM||'/usr/bin/chromium',...(wpe?{}:{args:['--no-sandbox']})});
 const base=process.env.CIVIL_TEST_URL||url.pathToFileURL(path.resolve(__dirname,'index.html')).href;
 const screenshots=process.env.CIVIL_SHOTS;
 let pass=0;
 try {
  for(const width of [1280,390]) {
   const page=await browser.newPage({viewport:{width,height:900}});
   const problems=[];page.on('pageerror',e=>problems.push(e.message));
   const jump=async id=>{await page.goto(base+'#'+id);await page.locator('#figure svg').waitFor()};
   await jump('y7-b1');
   assert.match(await page.locator('#figure svg').getAttribute('aria-label'),/木架構＋局所基礎/);pass++;
   const file=page.waitForEvent('download');
   await page.locator('#svg').click();const dl=await file;
   assert.equal(dl.suggestedFilename(),'Yamanaka-R8-civil-y7-b1.svg');
   const savedSvg=await fs.readFile(await dl.path(),'utf8');
   assert(await page.evaluate(v=>{const tree=new DOMParser().parseFromString(v,'image/svg+xml');return tree.documentElement.localName==='svg'&&tree.documentElement.namespaceURI==='http://www.w3.org/2000/svg'&&!tree.querySelector('parsererror')},savedSvg));pass++;
   if(screenshots&&width===1280)await page.screenshot({path:screenshots+'/R8-B1-PC.png'});
   await page.selectOption('#stair-case','frame');await page.selectOption('#stair-view','profile');
   assert.match(await page.locator('#figure svg').getAttribute('aria-label'),/木架構 · 縦断/);pass++;
   await page.selectOption('#stair-view','cross');
   assert.match(await page.locator('#figure svg').textContent(),/幅 1.50/);pass++;
   await jump('y7-bridge');await page.selectOption('#bridge-case','C');
   assert.match(await page.locator('#metrics').textContent(),/-1.009/);pass++;
   await page.selectOption('#bridge-line','none');assert.equal(await page.locator('#figure polyline[stroke="#4769a1"]').count(),0);pass++;
   if(screenshots&&width===1280){await page.selectOption('#bridge-line','both');await page.screenshot({path:screenshots+'/R8-Bridge-PC.png'});}
   await jump('y7-drain');await page.selectOption('#drain-route','5');
   assert.match(await page.locator('#metrics').textContent(),/54.99/);pass++;
   if(screenshots&&width===1280)await page.screenshot({path:screenshots+'/R8-Drain-PC.png'});
   await jump('y7-ninomaru');assert.match(await page.locator('#figure svg').getAttribute('aria-label'),/二ノ丸/);
   assert.equal(await page.locator('#viewer').getAttribute('href'),'../viewer/index.html?facility=y7-ninomaru');pass++;
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));pass++;
   if(screenshots&&width===390)await page.screenshot({path:screenshots+'/R8-Civil-Mobile.png'});
   await page.goto(base+'#y7-south');assert.match(await page.locator('#basis').textContent(),/UNKNOWN/);
   assert.equal(await page.locator('#figure svg').count(),0);pass++;
   assert.deepEqual(problems,[]);pass++;
   await page.close();
  }
 } finally {await browser.close()}
 console.log('Civil: '+pass+'/'+pass+' '+(wpe?'WPE WebKit':'Chromium')+' PC/mobile checks, plus data checks.');
})().catch(e=>{console.error(e);process.exitCode=1});

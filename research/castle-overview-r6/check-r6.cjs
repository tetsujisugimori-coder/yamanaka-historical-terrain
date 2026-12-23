const fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
const engine=process.env.ENGINE||'chromium',wpe=engine==='wpe';
const dst=process.env.OUT||'evidence';fs.mkdirSync(dst,{recursive:true});
const home=process.env.ROOT||'http://127.0.0.1:8796', opts=wpe?{executablePath:process.env.WEBKIT}:{executablePath:process.env.CHROMIUM,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']};
const rows=[];
async function settle(p){await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));}
async function snap(p,file){await settle(p);await p.screenshot({path:dst+'/'+engine+'-'+file+'.jpg',type:'jpeg',quality:92,timeout:35000});}
const marker=(p,id)=>p.locator('[data-view='+id+']');
async function go(p,id){await marker(p,id).click();await p.waitForFunction(v=>window.archive?.view===v,id);}
async function assess(p){const perf=await p.evaluate(()=>window.r4Measure(17));return {...perf,fpsFromFrameGap:perf.frameGapMedian>0?1000/perf.frameGapMedian:null,jsHeapBytes:await p.evaluate(()=>performance.memory?.usedJSHeapSize??null)};}
const wait=(p,f,x)=>p.waitForFunction(f,x,{timeout:55000});
(async()=>{
 const b=await (wpe?webkit:chromium).launch(opts);
 try{for(const width of [1280,390]) {
  const p=await b.newPage({viewport:{width,height:880},hasTouch:width===390});p.setDefaultTimeout(35000);
  const errs=[];p.on('pageerror',x=>errs.push(x.message));
  await p.route('**/*',r=>r.request().url().startsWith(home+'/')?r.continue():r.abort());
  const marks={};
  const row={width,version:b.version(),status:'FAIL',marks};rows.push(row);
  try{
   // Same-origin fixtures, same browser profile policy and frame sample size.
   await p.goto(home+'/r5/viewer/',{waitUntil:'domcontentloaded'});
   await wait(p,()=>window.archive?.extras==='loaded');
   marks.r5Ready=await p.evaluate(()=>performance.now());
   marks.r5Overview=await assess(p);await go(p,'all');marks.r5West=await assess(p);
   await p.goto(home+'/web/viewer/',{waitUntil:'domcontentloaded'});
   await wait(p,()=>window.r6FirstFrame&&window.archive.extras);
   await wait(p,()=>document.querySelector('[data-view=bridge-study]'));
   assert.equal(await p.evaluate(()=>window.archive.view),'whole');
   assert.equal(await p.evaluate(()=>window.r6Research.selected),'');
   marks.r6FirstFrame=await p.evaluate(()=>window.r6FirstFrame);
   marks.r6Overview=await assess(p);
   const initial=await p.evaluate(()=>performance.getEntriesByType('resource').filter(x=>x.name.includes('.glb')).map(x=>({name:x.name.split('/').at(-1),bytes:x.decodedBodySize})));
   assert(!initial.some(x=>['gate.glb','tower.glb','phase3i.glb'].includes(x.name)));
   marks.initialGLB=initial;
   await snap(p,width+'-overview');
   const dynamic=await p.locator('#r6-places button[data-view]').evaluateAll(els=>els.map(el=>el.dataset.view));
   assert(dynamic.length>=6);
   for(const id of dynamic.filter(id=>!id.endsWith('-study'))){const t=Date.now();await go(p,id);await wait(p,()=>window.r6Research?.visible?.includes('area')&&!window.r6Research.error);marks['area-'+id]=Date.now()-t;}
   const daizaki=dynamic.find(x=>x.includes('daizaki'));if(daizaki){await go(p,daizaki);await wait(p,()=>window.r6Research.visible.includes('area'));await snap(p,width+'-daizaki');}
   await go(p,'whole');await p.locator('#r6-routes').click();assert.equal(await p.locator('#r6-routes').getAttribute('aria-pressed'),'true');await p.locator('#r6-routes').click();
   await go(p,'bridge-study');const camera=await p.evaluate(()=>window.archive.cameraState());
   for(const v of ['A','B','C','']){await p.selectOption('#r6-option',v);await wait(p,x=>window.r6Research?.selected===x&&!window.r6Research?.error,v);assert.deepEqual(await p.evaluate(()=>window.archive.cameraState()),camera);
    if(v==='A')await snap(p,width+'-bridge');}
   await go(p,'grade-study');await p.selectOption('#r6-option','bc-combined');await wait(p,()=>window.r6Research.selected==='bc-combined'&&window.r6Research.visible.includes('study'));if(width===1280)await snap(p,width+'-earthwork');
   await go(p,'stair-study');await p.selectOption('#r6-option','bd-cut_plus_end_support');await wait(p,()=>window.r6Research.selected==='bd-cut_plus_end_support');if(width===1280)await snap(p,width+'-stairs');
   await p.route('**/bd-contact_bed.glb',r=>r.abort());
   await p.selectOption('#r6-option','bd-contact_bed');await wait(p,()=>window.r6Research.error);
   assert.equal(await p.inputValue('#r6-option'),'');assert(!await p.evaluate(()=>window.r6Research.visible.includes('study')));
   await p.unroute('**/bd-contact_bed.glb');
   await p.selectOption('#r6-option','bd-contact_bed');await wait(p,()=>!window.r6Research.error&&window.r6Research.selected==='bd-contact_bed');
   const t=Date.now();await go(p,'all');await wait(p,()=>window.archive.counts?.gate===59);await settle(p);marks.westColdMs=Date.now()-t;
   marks.r6West=await assess(p);
   await go(p,'stairs');await p.locator('#cover-mode').click();await wait(p,()=>window.archive.comparison==='local-cut');
   await p.locator('#terrain-mode').click();await wait(p,()=>window.archive.layer==='A');
   await p.locator('#terrain-mode').click();await wait(p,()=>window.archive.layer==='C');
   await go(p,'seam');await wait(p,()=>window.r4Perf().triangles>0);await p.locator('#seam-mode').click();assert.equal(await p.evaluate(()=>window.archive.seamMode),'trial');
   await go(p,'whole');await p.locator('#notes-toggle').click();await p.locator('#region').selectOption('sources');assert(await p.locator('#references a').count()>=3);await p.keyboard.press('Escape');
   assert.equal(await p.locator('#notes-panel').isVisible(),false);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true);
   assert.deepEqual(errs,[]);row.status='PASS';
  }catch(e){row.error=e.stack;console.error(width,e.message);await p.screenshot({path:dst+'/'+engine+'-'+width+'-FAIL.png'}).catch(()=>{});}
  finally{fs.writeFileSync(dst+'/'+engine+'-R6.json',JSON.stringify(rows,null,2));await p.close();}
 }}
 finally{await b.close();}
 if(rows.some(x=>x.status!=='PASS'))process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});

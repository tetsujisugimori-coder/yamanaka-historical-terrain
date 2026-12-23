import assert from 'node:assert/strict';
import {writeFile,mkdir} from 'node:fs/promises';
import {join} from 'node:path';
import {chromium,webkit} from 'playwright';
const [url,out]=process.argv.slice(2);
assert.equal(new URL(url).hostname,'127.0.0.1');
await mkdir(out,{recursive:false});
const poses=[
 ['D4200','C1','closed','front'],['D4200','C1','both','front'],
 ['D4200','C2','both','front'],['D4200','C','both','front'],
 ['D4200','A','both','front'],['D4200','C1','left','top'],
 ['D4200','C1','right','side'],['D2','C1','intermediate','east'],
 ['D2','C2','asymmetric','detail'],['D4200','C1','both','eye'],
 ['C','C','closed','front'],['fence','none','closed','front'],
 ['lock','none','locked','front'],['bay','none','closed','front']
];
const results={};
for(const [name,engine] of Object.entries({chromium,webkit})){
 const r={checks:[],external:[],errors:[]};
 results[name]=r;
 let browser;
 try{
  browser=await engine.launch(name==='chromium'?{executablePath:process.env.CFND_CHROMIUM??undefined,
   args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}:
   {executablePath:process.env.CFND_WEBKIT??undefined,
   env:{...process.env,LIBGL_ALWAYS_SOFTWARE:'1',WEBKIT_DISABLE_DMABUF_RENDERER:'1'}});
  r.version=browser.version();
  const page=await browser.newPage({viewport:{width:1280,height:1000}});
  page.on('request',request=>{if(!request.url().startsWith(new URL(url).origin+'/'))r.external.push(request.url());});
  page.on('pageerror',err=>r.errors.push(err.message));
  const ready=async q=>page.waitForFunction(expected=>window.y73?.status==='ready'&&Object.entries(expected).every(([k,v])=>window.y73[k]===v),q,{timeout:20000});
  await page.goto(url);await ready({model:'D4200',terrain:'C1'});
  for(const [model,terrain,pose,view] of poses){
   await page.selectOption('#model',model);await ready({model});
   if(terrain!=='none')await page.selectOption('#terrain',terrain);
   if(await page.locator('#pose').isEnabled())await page.selectOption('#pose',pose);
   await ready({model,terrain,pose});
   await page.selectOption('#view',view);await ready({view});
   const d=await page.evaluate(()=>({...window.y73,...window.y73Probe()}));
   const gate=['D2','D4200'].includes(model);
   assert.ok(d.visibleMeshes>0); assert.ok(d.draws>0);
   if(gate){assert.equal(d.meshes,31);assert.equal(d.connections,14);}
   const metrics=await page.locator('#metrics').innerText();
   if(gate&&/^C[12]$/.test(terrain))assert.match(metrics,/基礎下面の設計標高/);
   if(terrain==='C'&&model==='D4200'&&pose==='both')assert.match(metrics,/-120\.8 mm[\s\S]*-80\.9 mm/);
   if(model==='C')assert.ok(await page.locator('#pose').isDisabled());
   r.checks.push({model,terrain,pose,view,draws:d.draws,meshes:d.visibleMeshes,metrics});
   if(name==='chromium'&&gate)await page.screenshot({path:join(out,`${model}-${terrain}-${pose}-${view}.png`)});
  }
  await page.selectOption('#model','D4200');await ready({model:'D4200'});
  await page.selectOption('#terrain','C1');await ready({terrain:'C1'});
  await page.selectOption('#section','section_support');
  assert.equal(await page.locator('#section-graph').getAttribute('data-profile'),'section_support');
  assert.equal(await page.locator('#section-graph svg').count(),1);r.checks.push('断面南北');
  await page.selectOption('#part','base');await page.waitForFunction(()=>window.y73Probe().visibleMeshes===2);
  r.checks.push('基礎のみ表示');
  await page.setViewportSize({width:390,height:844});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  r.checks.push('390px 横はみ出しなし');
  assert.deepEqual(r.external,[]);assert.deepEqual(r.errors,[]);
  const broken=await browser.newPage();
  await broken.route('**/proposal/C1.glb',async route=>{
   const response=await route.fetch();const body=await response.body();body[body.length-1]^=1;
   await route.fulfill({response,body});
  });
  await broken.goto(url);
  await broken.waitForFunction(()=>window.y73?.status==='error');
  assert.match(await broken.locator('#status').innerText(),/固定データ不一致.*C1\.glb/);
  r.checks.push('C1単一バイト改変拒否');r.status='PASS';
 }catch(e){r.status='FAIL';r.error=e.stack;}
 finally{if(browser)await browser.close();}
}
console.log(JSON.stringify(results,null,2));
await writeFile(join(out,'browser-result.json'),JSON.stringify(results,null,2)+'\n',{flag:'wx'});
if(Object.values(results).some(r=>r.status!=='PASS'))process.exitCode=1;

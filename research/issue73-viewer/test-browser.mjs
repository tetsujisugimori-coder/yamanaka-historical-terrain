import assert from 'node:assert/strict';
import {mkdir,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const [url,outArg,playwrightRoot,...wanted]=process.argv.slice(2);
if(!url||!outArg||!playwrightRoot||new URL(url).hostname!=='127.0.0.1')throw Error('usage: node test-browser.mjs http://127.0.0.1:PORT NEW_EVIDENCE_DIR YAMANAKA_CHECKOUT [chromium] [webkit]');
const out=resolve(outArg);await mkdir(out,{recursive:true});
const PW=await import(pathToFileURL(resolve(playwrightRoot,'node_modules/playwright/index.mjs')));
const records={engines:{}};
const record=s=>records.engines[s];
const origin=new URL(url).origin;
const variants=[
 {model:'C',pose:'closed',terrain:'C',view:'front',meshes:21},
 {model:'D2',pose:'closed',terrain:'C',view:'front',meshes:31},
 {model:'D4200',pose:'closed',terrain:'C',view:'front',meshes:31},
 {model:'D2',pose:'both',terrain:'C',view:'front',meshes:31},
 {model:'D4200',pose:'both',terrain:'C',view:'front',meshes:31},
 {model:'D4200',pose:'both',terrain:'A',view:'front',meshes:31},
 {model:'D4200',pose:'left',terrain:'C',view:'side',meshes:31},
 {model:'D4200',pose:'right',terrain:'C',view:'top',meshes:31},
 {model:'D4200',pose:'intermediate',terrain:'C',view:'eye',meshes:31},
 {model:'D2',pose:'asymmetric',terrain:'A',view:'detail',meshes:31},
 {model:'fence',pose:'closed',terrain:'none',view:'front',meshes:21},
 {model:'lock',pose:'locked',terrain:'none',view:'front',meshes:37},
 {model:'lock',pose:'open',terrain:'none',view:'front',meshes:37},
 {model:'bay',pose:'closed',terrain:'none',view:'front',meshes:17},
];
async function shown(page,expected={}){
 await page.waitForFunction(expected=>{
  const s=window.y73;if(s?.status==='error')throw Error(document.querySelector('#status').innerText);
  return s?.status==='ready'&&Object.entries(expected).every(([k,v])=>s[k]===v);
 },expected,{timeout:30000});
 return page.evaluate(()=>({...window.y73}));
}
for(const name of wanted.length?wanted:['chromium','webkit']){
 const log={status:'started',version:null,checks:[],external:[],errors:[]};records.engines[name]=log;
 let browser;
 try {
  browser=await PW[name].launch({...(name==='chromium'?{executablePath:process.env.Y73_CHROME||undefined,args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{executablePath:process.env.Y73_WEBKIT||undefined,env:{...process.env,LIBGL_ALWAYS_SOFTWARE:'1',WEBKIT_DISABLE_DMABUF_RENDERER:'1'}})});
  log.version=browser.version();
  const page=await browser.newPage({viewport:{width:1280,height:910}});
  page.on('request',r=>{if(new URL(r.url()).origin!==origin)log.external.push(r.url());});
  page.on('pageerror',error=>log.errors.push(error.message));
  await page.goto(url);
  await shown(page,{model:'D4200'});
  for(const row of variants){
   const {model,pose,terrain,view,...expected}=row;
   await page.selectOption('#model',model);
   await shown(page,{model});
   if(terrain!=='none')await page.selectOption('#terrain',terrain);
   await shown(page,{model,terrain});
   if(await page.locator('#pose').isEnabled())await page.selectOption('#pose',pose);
   await shown(page,{model,pose,terrain});
   await page.selectOption('#view',view);
   const result=await shown(page,{model,pose,terrain,view,...expected});
   assert.equal(await page.locator('canvas').count(),1);
   if(model==='C')assert.equal(await page.locator('#pose').isDisabled(),true);
   if(['D2','D4200'].includes(model))assert.equal(result.connections,14);
   if(model==='D4200'&&pose==='both'&&terrain==='C'){
    assert.match(await page.locator('#metrics').innerText(),/-120\.8 mm[\s\S]*-80\.9 mm/);
    assert.ok(result.marks>14&&result.measured>=14);
   }
   log.checks.push(result);
   if(name==='chromium')await page.screenshot({path:join(out,`${model}-${pose}-${terrain}-${view}.png`),fullPage:true});
  }
  await page.selectOption('#model','D4200');await shown(page,{model:'D4200'});
  await page.selectOption('#fences','abutment');const fence=await shown(page,{meshes:45,trialFence:'abutment'});log.checks.push(fence);
  assert.match(await page.locator('#metrics').innerText(),/境界接触2組/);
  if(name==='chromium')await page.screenshot({path:join(out,'D4200-abutment-fences.png'),fullPage:true});
  await page.selectOption('#fences','separated');log.checks.push(await shown(page,{meshes:45,trialFence:'separated'}));
  if(name==='chromium')await page.screenshot({path:join(out,'D4200-separated-fences.png'),fullPage:true});
  await page.uncheck('#marks');assert.equal(await page.locator('#marks').isChecked(),false);
  await page.selectOption('#part','boards');
  assert.equal(await page.locator('#part').inputValue(),'boards');
  await page.waitForFunction(()=>window.y73Probe().visibleMeshes===26);
  await page.setViewportSize({width:390,height:844});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  log.checks.push({narrowWidth:390,overflow:false,part:'boards'});
  if(name==='chromium')await page.screenshot({path:join(out,'mobile-boards.png'),fullPage:true});
  assert.deepEqual(log.external,[]);assert.deepEqual(log.errors,[]);
  const broken=await browser.newPage();
  await broken.route('**/terrain/castle.glb',async route=>{
    const response=await route.fetch();const body=await response.body();body[body.length-1]^=1;
    await route.fulfill({response,body});
  });
  await broken.goto(url);
  await broken.waitForFunction(()=>window.y73?.status==='error',null,{timeout:20000});
  assert.match(await broken.locator('#status').innerText(),/固定データ不一致.*castle\.glb/);
  log.checks.push({failureControl:'terrain single-byte mutation',status:'REJECTED'});
  log.status='PASS';
 }catch(e){log.status='FAIL';log.exception=e.stack;}
 finally{if(browser)await browser.close();}
}
console.log(JSON.stringify(records,null,2));await writeFile(join(out,'browser-results.json'),JSON.stringify(records,null,2)+'\n',{flag:'wx'});
if(Object.values(records.engines).some(x=>x.status!=='PASS'))process.exitCode=1;

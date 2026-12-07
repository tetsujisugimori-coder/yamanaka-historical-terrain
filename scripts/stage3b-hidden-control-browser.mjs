/** Explicit fault-only served-JS copy. Never writes production source/build or represents a user action. */
import {chromium,webkit,expect} from '@playwright/test';
import {readFile,writeFile,mkdir,stat} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import {inspectDetailVisibility} from './stage3b-detail-visibility.mjs';
import {digest,preserveEntity} from './stage3b-delivery-evidence.mjs';
import {planHiddenControl,verifyHiddenDelivery,verifyHiddenScene} from './stage3b-hidden-control-contract.mjs';
import {inventoryEvidence} from './stage3b-evidence-inventory.mjs';
const base=process.env.TEST_URL??'http://127.0.0.1:4394',out=process.env.EVIDENCE_DIR;if(!out)throw Error('New EVIDENCE_DIR required');await mkdir(out,{recursive:true});try{await stat(path.join(out,'results.json'));throw Error('Do not overwrite evidence');}catch(e){if(e.code!=='ENOENT')throw e;}
const rows=[],identity={head:execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim(),tree:execFileSync('git',['rev-parse','HEAD^{tree}'],{encoding:'utf8'}).trim(),run:process.env.GITHUB_RUN_ID??null,attempt:process.env.GITHUB_RUN_ATTEMPT??null};
const target='ic-lookout', entryUrl=new URL(base.endsWith('/')?base:base+'/').href;
const readBuilt=file=>readFile(path.join('dist',file));
const builtHtml=await readBuilt('index.html'), manifestBytes=await readBuilt('.vite/manifest.json');
const plan=await planHiddenControl({manifest:JSON.parse(manifestBytes),html:builtHtml.toString('utf8'),base:entryUrl,readBuilt,target});
await writeFile(path.join(out,'vite-manifest.json'),manifestBytes,{flag:'wx'});
await writeFile(path.join(out,'entry-built.html'),builtHtml,{flag:'wx'});
const sourceHashes={};for(const filename of ['scripts/stage3b-hidden-control-browser.mjs','scripts/stage3b-hidden-control-contract.mjs','scripts/stage3b-detail-visibility.mjs','scripts/stage3b-delivery-evidence.mjs']){const bytes=await readFile(filename);sourceHashes[filename]=digest(bytes);const dest=path.join(out,'source',filename);await mkdir(path.dirname(dest),{recursive:true});await writeFile(dest,bytes,{flag:'wx'});}
const ready=async p=>p.waitForFunction(()=>window.__terrainDiagnostics?.().state.ready,null,{timeout:60000});
const diag=p=>p.evaluate(()=>window.__terrainDiagnostics());
async function stable(p){let last;await expect.poll(async()=>{const d=await diag(p),s=JSON.stringify([d.camera,d.target,d.cameraFov]);const yes=s===last;last=s;return yes;},{timeout:10000}).toBe(true);}
for(const [engineName,engine]of Object.entries({chromium,webkit}).filter(([n])=>!process.env.BROWSER_FILTER||n===process.env.BROWSER_FILTER)){
 let browser;try{browser=await engine.launch({headless:true,...(engineName==='chromium'?{args:['--use-gl=angle','--use-angle=swiftshader']}:{} )});}catch(e){rows.push({engineName,status:'NOT_TESTED',error:String(e)});continue;}
 for(const fault of [false,true]){const key=`${engineName}-${fault?'hidden-negative':'normal'}`,row={key,engineName,browserVersion:browser.version(),fault,classification:'RUNNING',errors:[],delivery:[]};rows.push(row);const context=await browser.newContext({viewport:{width:390,height:900},reducedMotion:'reduce'});await context.tracing.start({snapshots:true,screenshots:false,sources:true});const p=await context.newPage();p.on('pageerror',e=>row.errors.push(String(e)));const pending=[];
 if(fault)await p.route(url=>url.href===plan.mutation.url,async route=>{
  try {
   const response=await route.fetch({maxRedirects:0}), body=await response.body();
   if(response.status()!==200||response.url()!==plan.mutation.url||!body.equals(plan.entries.get(plan.mutation.url).bytes))throw Error('Fault origin body differs from the built renderer');
   if(row.mutation)throw Error('Duplicate renderer request');
   row.mutation=plan.mutation;
   await route.fulfill({response,body:plan.changed});
  }catch(e){row.injectionError=String(e);await route.abort();}
 });
 p.on('response',response=>{const url=response.url();if(response.request().resourceType()!=='script'&&!/\.js(?:[?#]|$)/.test(url))return;pending.push((async()=>{try{row.delivery.push(await preserveEntity({body:await response.body(),url,status:response.status(),headers:await response.allHeaders(),base:entryUrl,out})??{url,status:response.status()});}catch(e){row.captureError=String(e);}})());});
 try{const htmlResponse=await p.goto(entryUrl);expect(htmlResponse.status()).toBe(200);expect(htmlResponse.url()).toBe(entryUrl);const htmlBody=await htmlResponse.body();expect(htmlBody.equals(builtHtml),'served entry HTML equals fixed build').toBe(true);const entryHtmlFile=`${key}-entry-served.html`;await writeFile(path.join(out,entryHtmlFile),htmlBody,{flag:'wx'});row.entryHtml={file:entryHtmlFile,url:entryUrl,bytes:htmlBody.length,sha256:digest(htmlBody),matchesBuild:true};await ready(p);await p.locator('#landscape-enter').click();await ready(p);await p.locator('[data-landscape-mode="a"]').click();await ready(p);await p.locator('#castle-overview-open').click();await expect.poll(async()=>(await diag(p)).castleOverview.active).toBe(true);await p.locator('[data-overview-item="ic-lookout"]').click();await p.getByRole('button',{name:'既存の詳細3Dへ',exact:true}).click();await ready(p);await expect.poll(async()=>(await diag(p)).state.selected).toBe(target);await stable(p);row.actual=await diag(p);row.title=await p.locator('#detail h2').innerText();expect(row.title.length).toBeGreaterThan(0);row.inspection=inspectDetailVisibility(row.actual,target);expect(row.actual.reconstruction.comparison).toBe('restored');expect(row.actual.state.view).toBe('reconstruction');expect(row.actual.castleOverview.active).toBe(false);expect(row.errors).toEqual([]);
  for(const suffix of ['image','control']){const filename=`${key}-${suffix}.png`,b=await p.locator('#viewport').screenshot({path:path.join(out,filename),animations:'disabled'});row[suffix]={filename,size:b.length,sha256:digest(b)};}expect(row.image.sha256).toBe(row.control.sha256);
  if(fault){expect(row.injectionError).toBeUndefined();expect(row.mutation?.count).toBe(1);expect(row.inspection.valid).toBe(false);expect(row.inspection.errors.some(e=>e.includes('mesh hidden'))).toBe(true);const normal=rows.find(r=>r.key===`${engineName}-normal`);expect(normal.classification).toBe('GREEN');verifyHiddenScene(normal.actual,row.actual,target);for(const k of ['camera','target','cameraFov'])expect(row.actual[k],`same ${k}`).toEqual(normal.actual[k]);expect(row.image.sha256,'target visibility changes stable rendering').not.toBe(normal.image.sha256);row.classification='SEMANTIC_RED_DETECTED';}else{expect(row.inspection.errors).toEqual([]);row.classification='GREEN';}
 }catch(e){row.classification=e.code==='NOT_COMPARABLE'?'NOT_COMPARABLE':'FAIL';row.error=String(e);row.stack=e.stack;}finally{await Promise.all(pending);try{if(row.captureError)throw Error(row.captureError);const normal=rows.find(r=>r.key===`${engineName}-normal`);row.sameBaseJavaScript=await verifyHiddenDelivery({plan,observations:row.delivery,normal:normal?.delivery,readEvidence:file=>readFile(path.join(out,file)),fault});}catch(e){row.classification='FAIL';row.error??=String(e);}try{await context.tracing.stop({path:path.join(out,`${key}.trace.zip`)});}catch(e){row.traceError=String(e);row.semanticClassificationBeforeTrace=row.classification;row.classification='FAIL';row.error??=row.traceError;}finally{await context.close();}await writeFile(path.join(out,'results.json'),JSON.stringify({identity,sourceHashes,target,rows},null,2));}}
 await browser.close();
}
await writeFile(path.join(out,'results.json'),JSON.stringify({identity,sourceHashes,target,rows},null,2));await writeFile(path.join(out,'manifest.json'),JSON.stringify(await inventoryEvidence(out),null,2));console.log(JSON.stringify(rows.map(({key,classification,error})=>({key,classification,error})),null,2));if(!rows.length||rows.some(r=>!['GREEN','SEMANTIC_RED_DETECTED'].includes(r.classification)))process.exitCode=1;

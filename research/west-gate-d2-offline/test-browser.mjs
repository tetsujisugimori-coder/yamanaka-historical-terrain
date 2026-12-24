import {chromium,webkit,expect} from '@playwright/test';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {mkdir,writeFile} from 'node:fs/promises';
const startedAt=new Date().toISOString();
const base=new URL(process.env.TEST_URL??'http://127.0.0.1:4178');
if(base.hostname!=='127.0.0.1')throw Error('loopback only');
const url=new URL('/research/west-gate-d2-offline/',base);
const dir=process.env.D2_BROWSER_EVIDENCE??new URL('./.local-evidence/browser/',import.meta.url).pathname;
await mkdir(dir,{recursive:true});
const sha=b=>createHash('sha256').update(b).digest('hex');
const ref=(r)=>execFileSync('git',['rev-parse',r],{encoding:'utf8'}).trim();
const results={startedAt,head:ref('HEAD'),tree:ref('HEAD^{tree}'),rows:[]};
const save=()=>writeFile(dir+'/results.json',JSON.stringify(results,null,2)+'\n');
for(const engine of process.env.D2_ENGINE?[process.env.D2_ENGINE]:['chromium','webkit']){
  let browser;
  try{browser=await ({chromium,webkit})[engine].launch();}
  catch(e){results.rows.push({engine,status:'NOT_TESTED',error:e.message});await save();continue;}
  for(const width of [390,1280]){
    const context=await browser.newContext({viewport:{width,height:960},reducedMotion:width===390?'reduce':'no-preference'});
    const row={engine,browser:browser.version(),width,status:'PENDING',images:[],errors:[],escaped:[]};
    const page=await context.newPage();results.rows.push(row);
    page.on('pageerror',error=>row.errors.push(error.message));
    await context.route('**/*',r=>{
      if(new URL(r.request().url()).origin===base.origin)return r.continue();
      row.escaped.push(r.request().url());return r.abort();
    });
    const picture=async(name)=>{
      const file=engine+'-'+width+'-'+name+'.png';
      const data=await page.screenshot({path:dir+'/'+file,fullPage:true});
      row.images.push({file,sha256:sha(data),sizeBytes:data.length});
    };
    const select=async(id,value)=>{await page.locator('#'+id).selectOption(value);};
    const counts=()=>page.evaluate(()=>gateCompare.draws.at(-1).counts);
    try{
      await page.goto(url.href);
      await page.waitForFunction(()=>['ready','error'].includes(window.gateCompare?.status));
      await expect(page.locator('#status')).toContainText('検証用投影');
      expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
      expect(await counts()).toMatchObject({ground:expect.any(Number),c:expect.any(Number),d2:expect.any(Number)});
      for(const count of Object.values(await counts()))expect(count).toBeGreaterThan(0);
      await picture('overlay-front');
      await page.locator('#model').focus();await page.keyboard.press('ArrowDown');
      await expect(page.locator('#model')).toHaveValue('c');
      await expect(page.locator('#pose')).toBeDisabled();
      expect((await counts()).d2).toBe(0);
      await select('model','d2');
      expect((await counts()).c).toBe(0);
      const seenPose=new Set();
      for(const p of ['closed','left','right','both']){
        await select('pose',p);await select('view','top');
        seenPose.add(await page.locator('canvas').evaluate(c=>c.toDataURL()));
        if(p==='both')await picture('d2-top-open');
      }
      expect(seenPose.size).toBe(4);
      await select('model','both');
      for(const mode of ['back','side','footL','footR','station','front']){
        await select('view',mode);
        expect((await counts()).d2).toBeGreaterThan(0);
      }
      await select('view','footL');await page.locator('#terrain').uncheck();
      expect((await counts()).ground).toBe(0);await picture('foot-north-surface-off');
      await page.locator('#terrain').check();
      expect((await counts()).ground).toBeGreaterThan(0);
      await select('view','station');await picture('observation-point');
      row.telemetry=await page.evaluate(()=>({load:gateCompare.load,draws:gateCompare.draws}));
      expect(row.errors).toEqual([]);expect(row.escaped).toEqual([]);
      // Browser negative control: corruption must stop rather than render wrong coordinates.
      await context.route('**/west-gate-foot.glb',async r=>{
        const res=await r.fetch(),bytes=await res.body();bytes[60]^=1;
        await r.fulfill({response:res,body:bytes});
      });
      await page.reload();
      await expect(page.locator('#status')).toContainText('固定版と不一致');
      expect(await page.evaluate(()=>({status:gateCompare.status,n:gateCompare.draws.length}))).toEqual({status:'error',n:0});
      await context.unroute('**/west-gate-foot.glb');
      await context.route('**/assembly.json',async r=>{
        const res=await r.fetch(),bytes=await res.body();bytes[60]^=1;
        await r.fulfill({response:res,body:bytes});
      });
      await page.reload();
      await expect(page.locator('#status')).toContainText('固定版と不一致');
      expect(await page.evaluate(()=>({status:gateCompare.status,n:gateCompare.draws.length}))).toEqual({status:'error',n:0});
      row.status='PASS';
    }catch(e){row.status='FAIL';row.exception=e.stack;await picture('error').catch(()=>{});}
    finally{await context.close();await save();}
  }
  await browser.close();
}
console.log(JSON.stringify({rows:results.rows.map(({engine,width,status,exception,error})=>({engine,width,status,exception,error}))}));
if(results.rows.some(r=>r.status!=='PASS'))process.exitCode=1;

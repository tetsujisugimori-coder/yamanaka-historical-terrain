const pw=require('/opt/codex/cua_node/lib/node_modules/playwright');
const {strict:a}=require('node:assert');
const fs=require('node:fs');
const [engine='chromium',width='1280',mode='final']=process.argv.slice(2);
const old= '/workspace/scratch/e622c1e9421e/.gate-right.zUcVPq/';
const conf={chromium:{executablePath:old+'browsers/chromium_headless_shell-1194/chrome-linux/headless_shell',args:['--no-sandbox','--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--disable-dev-shm-usage']},webkit:{executablePath:process.env.WPE_EXEC||'/tmp/yama-defense/web/run-wpe.sh',env:{...process.env,WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS:'1',LIBGL_ALWAYS_SOFTWARE:'1',LD_LIBRARY_PATH:old+'wk-libs'}}};
const errors=[], off=[], good=[];
const root='http://127.0.0.1:8774/';
const check=(name,b)=>{a.ok(b,name);good.push(name)};
const wait=async(p,expr)=>p.waitForFunction(expr,undefined,{timeout:20000});
const select=async(p,id,val,expr)=>{await p.selectOption('#'+id,val);if(expr)await wait(p,expr)};
const frame=async(p,name,only)=> {
 const out=(process.env.FRAMES||'evidence')+'/'+engine+'-'+width+'-'+name+'.png';
 const loc=only?p.locator(only):p.locator('#viewport');await loc.screenshot({path:out,timeout:20000});
};
(async()=>{
const browser=await pw[engine].launch({...conf[engine],headless:true,timeout:20000}); 
try{
 const p=await browser.newPage({viewport:{width:Number(width),height:width==='390'?900:980}});
 p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});p.on('request',q=>{if(!q.url().startsWith(root))off.push(q.url())});
 await p.goto(root,{waitUntil:'load',timeout:20000});
 await wait(p,()=>window.y73?.status==='ready'||window.y73?.status==='error');
 const read=()=>p.evaluate(()=>window.y73);
 let d=await read();if(d.status!=='ready') throw Error(await p.locator('#status').textContent());
 check('D3 hash-verified base loaded and drawn',d.terrain==='D3'&&d.draws>0&&d.defense.active);
 check('desktop/mobile bounds',await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 check('representative cross section',await p.locator('#defense-cross svg').count()===1);
 await select(p,'pose','both',()=>window.y73.status==='ready'&&window.y73.pose==='both');
 await select(p,'view','landing',()=>window.y73.view==='landing');
 if(mode==='final'){
   const variant=(await read()).defense.option;
   check('selected fixed model has visible meshes',(await read()).defense.meshes>0);
   if(engine==='chromium'&&width==='1280')await frame(p,'adopted-gate');
   await p.uncheck('#defense-fence-visible');
   await wait(p,()=>window.y73.status==='ready'&&window.y73.defense.meshes===0);
   check('fence visibility toggle',(await read()).defense.meshes===0);
   await p.check('#defense-fence-visible');
   await wait(p,()=>window.y73.status==='ready'&&window.y73.defense.meshes>0);
   await select(p,'defense-option','BASE',()=>window.y73.status==='ready'&&window.y73.defense.option==='BASE');
   check('legacy D3 overlay off',(await read()).defense.meshes===0);
   if(engine==='chromium'&&width==='1280')await frame(p,'baseline-gate');
   for(const key of await p.locator('#defense-option option').evaluateAll(o=>o.map(x=>x.value).filter(k=>k!=='BASE'))){
     await select(p,'defense-option',key,`()=>window.y73.status==='ready'&&window.y73.defense.option==='${key}'`);
     const w=await read();check('comparison '+key,w.defense.meshes>0);
     if(engine==='chromium'&&width==='1280'&&key.startsWith('C'))await frame(p,'option-'+key);
   }
   await select(p,'defense-option','D4',()=>window.y73.status==='ready'&&window.y73.defense.option==='D4');
   check('D4 true split: 7 gate / 14 fence',(await read()).defense.meshes===21&&(await read()).defense.doors===7);
   await p.uncheck('#defense-door-visible');
   await wait(p,()=>window.y73.status==='ready'&&window.y73.defense.doors===0);
   check('D4 hide door only leaves 14 fence',(await read()).defense.meshes===14);
   await p.check('#defense-door-visible');
   await wait(p,()=>window.y73.status==='ready'&&window.y73.defense.doors===7);
   await p.uncheck('#defense-fence-visible');
   await wait(p,()=>window.y73.status==='ready'&&window.y73.defense.meshes===7);
   check('D4 hide fence only leaves 7 gate',(await read()).defense.doors===7);
   await p.check('#defense-fence-visible');
   await wait(p,()=>window.y73.status==='ready'&&window.y73.defense.meshes===21);
   await select(p,'defense-option',variant,`()=>window.y73.status==='ready'&&window.y73.defense.option==='${variant}'`);
   if(engine==='chromium'&&width==='1280'){
     for(const id of ['route','front','walk','east','fence-near','fence-slope']){
       await select(p,'view',id,`()=>window.y73.view==='${id}'`);
       if(id==='walk'){await p.locator('#walk-progress').fill('90');await wait(p,()=>window.y73.routeCamera.mode==='walk');} await frame(p,id);
     }
     await frame(p,'section','#defense-section');
   }
 }
 await select(p,'model','D2',()=>window.y73.status==='ready'&&window.y73.model==='D2');
 check('4,600mm gate mode remains compatible',(await read()).defense.active);
 await select(p,'pose','both',()=>window.y73.status==='ready'&&window.y73.pose==='both');
 await select(p,'terrain','R5',()=>window.y73.status==='ready'&&window.y73.terrain==='R5');
 check('R5 and other legacy comparison options retained',!(await read()).defense.active);
 await select(p,'view','landing',()=>window.y73.view==='landing');
 await select(p,'model','fence',()=>window.y73.status==='ready'&&window.y73.model==='fence');
 check('supplied fence and simple gate source display remains selectable',!(await read()).defense.active&&(await read()).view==='front');
 check('no page errors / external network',!errors.length&&!off.length);
 console.log(JSON.stringify({status:'PASS',engine,width,version:browser.version(),mode,good,errors,off}));
} finally {await browser.close()}
})().catch(e=>{console.error(e);console.log(JSON.stringify({status:'FAIL',engine,width,mode,good,errors,off}));process.exitCode=1});

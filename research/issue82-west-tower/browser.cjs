const {chromium,webkit}=require('playwright');const assert=require('node:assert/strict');const fs=require('node:fs');
const target=process.env.SCENE_URL??'http://127.0.0.1:8776/tower/';
const out=process.env.NISHI_LOG??'/tmp/nishi/browser';
fs.mkdirSync(out,{recursive:true});
(async()=>{for(const [name,engine] of [['chromium',chromium],['webkit',webkit]]){
 let b;
 try{b=await engine.launch(name==='chromium'?{args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']}:{executablePath:process.env.WPE_PATH});}
 catch(e){console.log(name,'BLOCKED',e.message);continue}
 try{for(const width of [1280,390]){
 const p=await b.newPage({viewport:{width,height:900},deviceScaleFactor:1}); const errors=[], external=[];
 p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(!r.url().startsWith(target.split('/tower/')[0])&&!r.url().startsWith('blob:'))external.push(r.url())});
 try{await p.goto(target);await p.waitForFunction(()=>window.nishiState?.state==='ready'||['error','no-webgl'].includes(window.nishiState?.state),undefined,{timeout:45000});
 const initial=await p.evaluate(()=>window.nishiState); assert.equal(initial.state,'ready',await p.locator('#status').innerText());assert.equal(initial.parts,39);assert.equal(initial.gate,31);
 for(const k of ['F1','F2','F3','F4']){await p.selectOption('#foundation',k);assert.equal(await p.evaluate(()=>nishiState.mode),k);}
 await p.selectOption('#ground','A');assert.equal(await p.evaluate(()=>nishiState.ground),'A');await p.selectOption('#ground','C');
 for(const id of ['timber','roof','route','range']){await p.locator('#'+id).uncheck();await p.locator('#'+id).check();}
 for(const c of ['overview','tower','base','walk','entry']){await p.locator('[data-camera="'+c+'"]').click();assert.equal(await p.evaluate(()=>nishiState.camera),c);if(width===1280)await p.locator('#canvas').screenshot({path:out+'/'+name+'-'+c+'.png'});}
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(external,[]);assert.deepEqual(errors,[]);
 console.log(name,b.version(),width,'PASS',JSON.stringify(initial));}
 catch(e){console.log(name,width,'FAIL',String(e),errors);await p.screenshot({path:out+'/'+name+'-'+width+'-failure.png'}).catch(()=>{});process.exitCode=1}
 await p.close();}
 }finally{await b.close()}
}})().catch(e=>{console.error(e);process.exit(1)});

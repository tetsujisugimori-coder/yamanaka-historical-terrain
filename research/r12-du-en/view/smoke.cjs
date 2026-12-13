'use strict';
const {chromium,webkit}=require(process.env.PLAYWRIGHT_MODULE);
const {equal,ok}=require('node:assert/strict');
const root=process.env.R12_URL||'http://127.0.0.1:8762'; const shot=process.env.R12_SHOTS;
const fs=require('node:fs'); let checks=0; const x=(a,b)=>{equal(a,b);checks++};const good=a=>{ok(a);checks++};
(async()=>{
 for(const [engine,w] of [[chromium,320],[chromium,390],[chromium,1280],[webkit,390]]){
  const opts=engine===chromium?{executablePath:process.env.CHROMIUM,args:['--no-sandbox','--enable-unsafe-swiftshader']}:{executablePath:process.env.WEBKIT};
  const b=await engine.launch({headless:true,...opts});try{
   const p=await b.newPage({viewport:{width:w,height:850}});let errors=[];p.on('pageerror',e=>errors.push(e.message));
   await p.goto(root);x(await p.locator('[data-candidate]').count(),4);good(await p.locator('#model polygon').count());x(await p.evaluate(()=>document.documentElement.scrollWidth),w);
   for(const id of ['BR-A','BR-B','BR-C','BR-D']){
     await p.locator('[data-candidate='+id+']').click();good((await p.locator('#selected').innerText()).includes(id));x(await p.locator('[data-candidate='+id+']').getAttribute('aria-pressed'),'true');
     for(const bank of ['WEST-COMMON','EAST-COMMON']){await p.locator('#bank').selectOption(bank);good((await p.locator('#section-note').innerText()).includes(bank));x(await p.locator('#section-plot polyline').count(),id==='BR-C'&&bank==='WEST-COMMON'?1:2);}
   }
   const points=async()=>await p.locator('#model polygon').first().getAttribute('points');const init=await points();
   await p.locator('#left').click();good(await points()!==init);await p.locator('#reset').click();x(await points(),init);
   await p.locator('#supports').click();x(await p.locator('#supports').getAttribute('aria-pressed'),'true');good(await p.locator('polygon[fill="#c94024"]').count()>0);
   if(shot&&engine===chromium&&w!==320)await p.screenshot({path:shot+'/review-'+w+'.png',fullPage:true});
   x(errors.join(';'),''); console.log('standalone',engine.name(),w,b.version(),checks);
   if(engine===chromium&&w!==320){
    await p.goto(root+'/previous/viewer/r12.html');await p.waitForFunction(()=>window.archive?.overview&&window.r12World&&!document.querySelector('#r12-bridge').disabled,null,{timeout:45000});
    good(await p.locator('#stage canvas').count());await p.locator('#r12-layer').click();await p.waitForFunction(()=>window.r12World.rendered.includes('R12-landscape.glb')); x(await p.locator('#r12-layer').getAttribute('aria-pressed'),'true');
    await p.locator('#r12-bridge').selectOption('BR-B');await p.waitForFunction(()=>window.r12World.rendered.includes('BR-B.glb'));const cam=await p.evaluate(()=>JSON.stringify(window.r12World.cameraState())); 
    await p.locator('#r12-bridge').selectOption('BR-D');await p.waitForFunction(()=>window.r12World.rendered.includes('BR-D.glb'));x(await p.evaluate(()=>JSON.stringify(window.r12World.cameraState())),cam);
    await p.locator('#r12-bank-layer').click();await p.waitForFunction(()=>window.r12World.rendered.includes('BR-D-BANK-LAYER.glb'));x(await p.evaluate(()=>JSON.stringify(window.r12World.cameraState())),cam);
    await p.locator('#r12-bank-layer').click();await p.waitForFunction(()=>!window.r12World.rendered.includes('BR-D-BANK-LAYER.glb')&&window.r12World.rendered.includes('BR-D.glb'));
    await p.locator('#r12-seat').click();x(await p.locator('#r12-seat').getAttribute('aria-pressed'),'true');if(shot)await p.screenshot({path:shot+'/webgl-'+w+'.png',fullPage:true}); 
    await p.locator('#r12-clear').click();await p.waitForFunction(()=>window.r12World.rendered.length===0&&window.archive.view==='whole');
    x(await p.locator('#r12-layer').getAttribute('aria-pressed'),'false');
    for(const area of ['r6-kitanomaru','r6-sannomaru','r6-daizaki']){await p.locator('#r12-area').selectOption(area);await p.waitForFunction(a=>window.archive.view===a,area,{timeout:9000});good(true);}
    x(await p.evaluate(()=>document.documentElement.scrollWidth),w);x(errors.join(';'),'');
    console.log('webgl',w,b.version(),checks);
   }
  }finally{await b.close()}
 }
 console.log('PASS',checks);
})().catch(e=>{console.error(e);process.exitCode=1});

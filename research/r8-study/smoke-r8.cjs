/* Reproducible matched camera runs. Use extracted review ZIPs, served from one origin. */
const assert=require('node:assert/strict'), fs=require('node:fs'), path=require('node:path');
const pw=require(process.env.PW_MODULE||'playwright');
const [origin,output,...versions]=process.argv.slice(2);
fs.mkdirSync(output,{recursive:true});
const widths=[{width:1280,height:900},{width:390,height:844}];
const engines=[['chromium',pw.chromium,{executablePath:process.env.CHROMIUM,args:['--no-sandbox','--enable-unsafe-swiftshader','--use-angle=swiftshader']}],['webkit',pw.webkit,{executablePath:process.env.WPE}]];
const views=['whole','r6-honmaru','r6-ninomaru','west','whole'];
async function ready(page){
  await page.waitForFunction(()=>window.archive?.overview && window.r6FirstFrame, null,{timeout:35000});
}
async function measure(page){
  return page.evaluate(async()=>{
    const p=await window.r4Measure(8);
    const c=window.archive.cameraState;return {...p,camera:typeof c==='function'?c():c??null,archiveView:window.archive.view,jsHeapBytes:performance.memory?.usedJSHeapSize??null};
  });
}
async function clickView(page,v){
  const button=page.locator('button[data-view="'+v+'"]').first();await button.click({timeout:6000});
  await page.waitForFunction(v=>window.archive.view===v,v,{timeout:12000});
  await page.waitForFunction(v=>v==='whole'||v==='west'||window.r6Research?.view===v,v,{timeout:12000});
}
(async()=>{
 let failures=0;
 for(const [name,engine,opt] of engines){
  if(process.env.ENGINE&&process.env.ENGINE!==name)continue;
  const browser=await engine.launch(opt);
  try{
   for(const size of widths)for(const version of versions){
    const id=version+'-'+name+'-'+size.width, errors=[], rows=[];
    const page=await browser.newPage({viewport:size,deviceScaleFactor:1});
    page.on('pageerror',e=>errors.push(e.message));
    try{
      await page.goto(origin+'/'+version+'/viewer/',{waitUntil:'domcontentloaded',timeout:25000});
      await ready(page);
      const initial=await page.evaluate(()=>window.r6FirstFrame);
      const renderer=await page.evaluate(()=>{const g=document.querySelector('canvas').getContext('webgl2'),e=g?.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):null;});
      for(const [i,v] of views.entries()){
        const start=Date.now();if(i) await clickView(page,v);
        const gateMs=Date.now()-start;
        const m=await measure(page);
        assert(m.calls>0&&m.triangles>0,`empty frame ${id}/${v}`);
        rows.push({v,clickAndViewStateMs:gateMs,...m});
      }
      if(version==='r8'){
        assert.equal(await page.locator('#r8-display').getAttribute('aria-pressed'),'false');
        await page.screenshot({path:path.join(output,id+'-現況全景.png')});
        await page.locator('#r8-display').click(); await measure(page);
        await page.locator('#stage').screenshot({path:path.join(output,id+'-参考全景.png')});
        for(const [v,id2] of [['r6-honmaru','y7-honmaru'],['r6-ninomaru','y7-ninomaru'],['west','y7-west'],['r6-daizaki','y7-daizaki']]){
          await clickView(page,v);await measure(page);
          assert.equal(await page.locator('#r8-facility').inputValue(),id2);
          assert((await page.locator('#r8-architecture').getAttribute('href')).endsWith('#'+id2));
          if(size.width===1280||id2==='y7-ninomaru')await page.locator('#stage').screenshot({path:path.join(output,id+'-'+id2+'.png')});
        }
        await page.locator('#r8-display').click();
        assert.equal(await page.locator('#r8-display').getAttribute('aria-pressed'),'false');
        for(let i=0;i<3;i++){await clickView(page,'r6-honmaru');await clickView(page,'r6-ninomaru');await clickView(page,'whole');}
        rows.push({v:'three-navigation-cycles',...await measure(page)});
      }
      assert.deepEqual(errors,[]);
      fs.writeFileSync(path.join(output,id+'.json'),JSON.stringify({id,browser:browser.version(),size,renderer,initialMs:initial,rows,errors,status:'PASS'},null,2)+'\n');
      console.log('PASS',id);
    }catch(e){ failures++;fs.writeFileSync(path.join(output,id+'.json'),JSON.stringify({id,rows,errors,status:'FAIL',error:String(e)},null,2));console.error('FAIL',id,String(e));}
    finally{await page.close();}
   }
  }finally{await browser.close();}
 }
 process.exitCode=Number(!!failures)
})();

const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const {chromium,webkit}=require(process.env.PW_MODULE||'playwright');
const dir=path.resolve(process.argv[2]), out=path.join(dir,'browser-evidence');fs.mkdirSync(out,{recursive:true});
const file=path.join(dir,'Yamanaka-West-Tower-3D.html'),url=pathToFileURL(file).href;
const bad=path.join(out,'fault-inline.html');fs.writeFileSync(bad,fs.readFileSync(file,'utf8').replace(/(model\/gltf-binary;base64,)[^"]+/, '$1bG9s'));
const results=[];
(async()=>{
 for(const [name,engine,ep] of [['chromium',chromium,process.env.CHROMIUM_PATH],['webkit',webkit,process.env.WEBKIT_PATH]]){
  let b;
  try{
   b=await engine.launch({headless:true,executablePath:ep||undefined,...(name==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']}: {})});
   for(const width of [1280,390]){
    const c=await b.newContext({viewport:{width,height:850},offline:true});const p=await c.newPage();const requests=[];p.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
    await p.goto(url);await p.waitForFunction(()=>['ready','error'].includes(window.towerContact?.status));assert.equal(await p.evaluate(()=>towerContact.status),'ready');
    assert.equal(await p.evaluate(()=>towerContact.parts),104);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1),false);
    await p.locator('#viewport').screenshot({path:path.join(out,name+'-'+width+'-stairs.png')});
    for(const v of ['gate','approach','foundation','overview']){await p.locator(`[data-view="${v}"]`).click();assert.equal(await p.evaluate(()=>towerContact.view),v)}
    await p.locator('#viewport').screenshot({path:path.join(out,name+'-'+width+'-overview.png')});
    assert.deepEqual(requests,[]);results.push({name,version:b.version(),width,status:'PASS',parts:104,viewSwitch:4,requests});
    await p.goto(pathToFileURL(bad).href);await p.waitForFunction(()=>window.towerContact?.status==='error');assert.ok(await p.locator('#fallback').isVisible());assert.equal(await p.locator('canvas').count(),0);
    results.push({name,width,status:'PASS',fault:'invalid GLB header -> actual fallback image'});await c.close();
   }
  }catch(e){results.push({name,status:'FAIL_OR_UNAVAILABLE',error:String(e)});}finally{await b?.close()}
 }
 fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(results,null,2)+'\n');console.log(JSON.stringify(results,null,2));if(results.some(r=>r.status!=='PASS'))process.exitCode=1;
})()

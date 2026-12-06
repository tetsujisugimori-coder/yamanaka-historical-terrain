const {chromium,webkit}=require('playwright');
const {strict:assert}=require('node:assert');
const fs=require('node:fs');
const path=require('node:path');
const http=require('node:http');
const basedir=path.resolve('dist');
const out=process.env.WEST_BROWSER_EVIDENCE||'west-browser-evidence';
const summary=[];
fs.mkdirSync(out,{recursive:true});
const prefix='/yamanaka-historical-terrain/';
const mime={html:'text/html',js:'text/javascript',css:'text/css',glb:'model/gltf-binary',json:'application/json',png:'image/png',jpg:'image/jpeg'};
const server=http.createServer((req,res)=>{
 const u=new URL(req.url,'http://local');if(!u.pathname.startsWith(prefix)){res.writeHead(404).end();return;}
 const tail=u.pathname.slice(prefix.length)||'index.html', local=path.resolve(basedir,tail);
 if(!local.startsWith(basedir+path.sep)||!fs.existsSync(local)||!fs.statSync(local).isFile()){res.writeHead(404).end();return;}
 res.setHeader('Content-Type',mime[tail.split('.').pop()]||'application/octet-stream');
 fs.createReadStream(local).pipe(res);
});
const wait=(p,kind,status='ready')=>p.waitForFunction(({kind,status})=>window.westExhibit?.kind===kind&&window.westExhibit?.status===status,{kind,status},{timeout:25000});
(async()=>{await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const url='http://127.0.0.1:'+server.address().port+prefix;
for(const [name,type,executablePath] of [['chromium',chromium,process.env.CHROME],['webkit',webkit,process.env.WEBKIT]]){
 let browser;
 try{
 const opt=executablePath?{executablePath}:{};
 if(name==='chromium')opt.args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-sandbox'];
 browser=await type.launch(opt);
 for(const width of [1280,390]){
  const context=await browser.newContext({viewport:{width,height:900}});
  try{
   const p=await context.newPage();const errors=[];p.on('pageerror',e=>errors.push(String(e)));
   await p.goto(url);assert.ok(await p.locator('#landscape-enter').isVisible());
   await p.locator('#west-reference-entry').click();await wait(p,'gate');assert.equal(await p.evaluate(()=>westExhibit.meshes),59);
   for(const v of ['entry','detail','overview']){
    await p.locator(`[data-view=${v}]`).click();assert.equal(await p.evaluate(()=>westExhibit.view),v);
    if(v!=='overview'||width===1280)await p.locator('#viewport').screenshot({path:path.join(out,name+'-'+width+'-gate-'+v+'.png'),timeout:30000,animations:'disabled'});
   }
   await p.locator('[data-scene=tower]').click();await wait(p,'tower');assert.equal(await p.evaluate(()=>westExhibit.meshes),70);
   await p.locator('#viewport').screenshot({path:path.join(out,name+'-'+width+'-tower.png'),timeout:30000});
   await p.locator('[data-view=detail]').click();assert.equal(await p.evaluate(()=>westExhibit.view),'detail');
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));assert.deepEqual(errors,[]);
   summary.push({name,version:browser.version(),width,result:'PASS',checks:'main navigation, gate 59, tower 70, views, width, no page errors'});
  }catch(e){summary.push({name,width,result:'FAIL',error:String(e)});}finally{await context.close();}
 }
 for(const [fault,target] of [['missing','tower'],['same-byte corruption','gate']]){
  const p=await browser.newPage();
  try{
   await p.route('**/'+target+'.glb',async route=>{
    if(fault==='missing'){await route.fulfill({status:404,body:'fault'});return;}
    const a=fs.readFileSync(path.join(basedir,'exhibits','west',target+'.glb'));a[a.length-1]^=1;await route.fulfill({status:200,body:a});
   });
   await p.goto(url+'exhibits/west/index.html?scene='+target);await wait(p,target,'fallback');
   assert.ok(await p.locator('#fallback').isVisible());assert.ok(await p.locator('#fallback').evaluate(x=>x.naturalWidth>0));
   summary.push({name,fault,result:'PASS'});
  }catch(e){summary.push({name,fault,result:'FAIL',error:String(e)});}finally{await p.close();}
 }
 }catch(e){summary.push({name,result:'NOT_TESTED',error:String(e)});}finally{await browser?.close();}
}
})().catch(e=>{summary.push({result:'FAIL',error:String(e)});}).finally(()=>{
 fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(summary,null,2)+'\n');console.log(summary);server.close();
 if(summary.length!==8||summary.some(x=>x.result!=='PASS'))process.exitCode=1;
});

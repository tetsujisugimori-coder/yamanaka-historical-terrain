const assert=require('node:assert/strict'),http=require('node:http'),fs=require('node:fs'),P=require('node:path');
const {chromium,webkit}=require(process.env.PW_MODULE);
const root=P.resolve(process.argv[2]),out=P.resolve(process.argv[3]),only=process.argv.slice(4);fs.mkdirSync(out,{recursive:true});
const mime={html:'text/html',mjs:'text/javascript',js:'text/javascript',css:'text/css',svg:'image/svg+xml',json:'application/json',glb:'model/gltf-binary'};
const server=http.createServer((r,s)=>{try{let u=decodeURIComponent(new URL(r.url,'http://local').pathname);if(u.endsWith('/'))u+='index.html';const f=P.resolve(root,'.'+u);if(!f.startsWith(root+P.sep))throw Error();s.setHeader('Content-Type',mime[f.split('.').at(-1)]||'application/octet-stream');fs.createReadStream(f).on('error',()=>{s.statusCode=404;s.end()}).pipe(s)}catch{s.statusCode=404;s.end()}});
const results=[];
(async()=>{await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port;
 for(const [name,t,ep] of [['chromium',chromium,process.env.CHROMIUM_PATH],['webkit',webkit,process.env.WEBKIT_PATH]]){
 if(only.length&&!only.includes(name))continue;
 let b;
 try{
  b=await t.launch({headless:true,executablePath:ep||undefined,...(name==='chromium'?{args:['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}: {})});
  for(const width of [1280,390]){
   const c=await b.newContext({viewport:{width,height:860}}),p=await c.newPage(),checks=[];
   const wait=async mode=>{await p.waitForFunction(({mode})=>window.y73?.status==='error'||(y73?.status==='ready'&&(mode===null||y73.finalDrain===mode)),{mode},{timeout:40000});
    assert.equal(await p.evaluate(()=>y73.status),'ready',await p.locator('#status').textContent());};
   const image=async label=>{await p.locator('#viewport').scrollIntoViewIfNeeded();await p.locator('#viewport').screenshot({path:P.join(out,name+'-'+width+'-'+label+'.png'),timeout:25000});};
   try{
    await p.goto(base);await wait('liningB');
    assert.equal(await p.evaluate(()=>y73.terrain),'D3');
    assert.deepEqual(await p.evaluate(()=>[y73.outfall.liningB,y73.outfall.liningMeshCount,y73.outfall.sillC,y73.defense.option]),[true,10,false,'C3']);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    checks.push('default fixed terrain, ten meshes and legacy C3');
    await p.locator('#outfall-focus').click();await p.waitForFunction(()=>y73.outfallView?.eye?.length===3);
    const view=await p.evaluate(()=>JSON.stringify(y73.outfallView));
    await image('B-full-route');
    await p.locator('#outfall-lines').uncheck();await wait('liningB');await image('B-same-view');
    for(const [m,expect,shot] of [['bareA',[false,false],'A-same-view'],['raisedC',[false,true],'C-same-view']]){
     await p.locator('#drain-option').selectOption(m);await wait(m);
     assert.deepEqual(await p.evaluate(()=>[y73.outfall.liningB,y73.outfall.sillC]),expect);
     assert.equal(await p.evaluate(()=>JSON.stringify(y73.outfallView)),view);
     await image(shot);
    }
    checks.push('fixed-view A/B/C isolated overlays');
    await p.locator('#terrain').selectOption('R5');await wait(null);
    assert.ok(await p.locator('#drain-option').isDisabled());
    checks.push('legacy terrain switching remains available');
    results.push({name,width,version:b.version(),status:'PASS',checks});
   }catch(e){results.push({name,width,version:b.version(),status:'FAIL',checks,error:String(e)});}
   finally{await c.close()}
  }
  const p=await b.newPage();
  try{
   await p.route('**/B-partial-stone-lining.glb',route=>route.fulfill({status:200,body:'deliberately corrupt stone-layer control'}));
   await p.goto(base);await p.waitForFunction(()=>y73?.status==='error',null,{timeout:30000});
   assert.match(await p.locator('#status').textContent(),/固定データ不一致/);
   results.push({name,fault:'changed B GLB',status:'PASS'});
  }catch(e){results.push({name,fault:'changed B GLB',status:'FAIL',error:String(e)});}finally{await p.close();}
 }catch(e){results.push({name,status:'NOT_TESTED',error:String(e)});}finally{await b?.close();}
 }
})().finally(()=>{server.close();fs.writeFileSync(P.join(out,'browser-results.json'),JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));if(results.some(r=>r.status!=='PASS')) process.exitCode=1});

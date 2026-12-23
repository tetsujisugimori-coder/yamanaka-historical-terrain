const assert=require('node:assert/strict'),http=require('node:http'),fs=require('node:fs'),P=require('node:path');
const {chromium,webkit}=require(process.env.PW_MODULE);
const root=P.resolve(process.argv[2]),out=P.resolve(process.argv[3]),only=process.argv.slice(4);fs.mkdirSync(out,{recursive:true});
const mime={html:'text/html',mjs:'text/javascript',js:'text/javascript',css:'text/css',svg:'image/svg+xml',json:'application/json',glb:'model/gltf-binary'};
const server=http.createServer((r,s)=>{try{let u=decodeURIComponent(new URL(r.url,'http://local').pathname);if(u.endsWith('/'))u+='index.html';const f=P.resolve(root,'.'+u);if(!f.startsWith(root+P.sep))throw Error();s.setHeader('Content-Type',mime[f.split('.').at(-1)]||'application/octet-stream');fs.createReadStream(f).on('error',()=>{s.statusCode=404;s.end()}).pipe(s)}catch{s.statusCode=404;s.end()}});
const results=[];
(async()=>{await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port;
 for (const [name,t,ep] of [['chromium',chromium,process.env.CHROMIUM_PATH],['webkit',webkit,process.env.WEBKIT_PATH]]){
 if(only.length&&!only.includes(name))continue;
 let b;
 try{
 b=await t.launch({headless:true,executablePath:ep||undefined,...(name==='chromium'?{args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']}: {})});
 for(const width of [1280,390]){
 const c=await b.newContext({viewport:{width,height:900}}),p=await c.newPage(),tests=[],err=[];
 p.on('pageerror',e=>err.push(String(e)));
 const ready=async ()=>{await p.waitForFunction(()=>['ready','error'].includes(window.y73?.status),{},{timeout:40000});const s=await p.evaluate(()=>window.y73.status);assert.equal(s,'ready',await p.locator('#status').textContent())};
 const make=async (label)=>{await p.locator('#viewport').scrollIntoViewIfNeeded();await p.locator('#viewport').screenshot({path:P.join(out,name+'-'+width+'-'+label+'.png'),timeout:12000});};
 try{await p.goto(base);await ready();let state=await p.evaluate(()=>({status:y73.status,mode:y73.finalDrain,terrain:y73.terrain,model:y73.model,fence:y73.defense,canvas:!!document.querySelector('canvas'),overflow:document.documentElement.scrollWidth>innerWidth+1}));
 assert.equal(state.terrain,'D3');assert.equal(state.mode,'outfall');assert.equal(state.fence.option,'C3');assert.ok(state.canvas);assert.equal(state.overflow,false);tests.push('D3+C3 original-compatible, earth delta');
 for(const m of ['base','stone','earth','outfall']){await p.locator('#drain-option').selectOption(m);await ready();assert.equal(await p.evaluate(()=>y73.finalDrain),m);}tests.push('four drainage comparisons');
 await p.locator('#pose').selectOption('asymmetric');await ready();assert.equal(await p.evaluate(()=>y73.pose),'asymmetric');tests.push('legacy gate pose actual viewer');
 await p.locator('#terrain').selectOption('R5');await ready();assert.ok(await p.locator('#drain-option').isDisabled());await p.locator('#terrain').selectOption('D3');await ready();tests.push('candidate disabled outside D3');
 await p.locator('#pose').selectOption('both');await ready();await make('route');
 for(const [v,label] of (width===1280?[['front','approach'],['landing','landing'],['eye','passage'],['east','return'],['side','side'],['top','overview'],['detail','base']]:[['landing','landing']])){await p.locator('#view').selectOption(v);await make(label);}
 await p.locator('#outfall-focus').click();await ready();
 assert.ok(await p.evaluate(()=>y73.outfallView?.min[0]<y73.outfallView?.max[0]-5));
 assert.equal(await p.evaluate(()=>y73.outfall.hasStones&&y73.outfall.hasLines),true);
 await make('outfall-complete');
 const view=await p.evaluate(()=>y73.outfallView);
 await p.locator('#outfall-stones').uncheck();await p.locator('#outfall-lines').uncheck();await ready();
 assert.equal(await p.evaluate(()=>y73.outfall.hasStones||y73.outfall.hasLines),false);
 assert.deepEqual(await p.evaluate(()=>y73.outfallView),view);
 await make('outfall-same-view-bare');
 tests.push('complete outfall framing, treatments and fixed-view controls');assert.deepEqual(err,[]);tests.push('view switching and actual capture');
 results.push({name,width,version:b.version(),status:'PASS',tests,state});
 }catch(e){results.push({name,width,status:'FAIL',tests,error:String(e),errors:err});}
 await c.close();
 }
 for(const [fault,status,pattern] of [['corrupt',200,/固定データ不一致/],['missing',404,/HTTP 404/]]){
 const p=await b.newPage();
 try{
 await p.route('**/outfall/outfall-stones.glb',route=>route.fulfill({status,body:'intentionally incorrect payload'}));
 await p.goto(base);await p.waitForFunction(()=>window.y73?.status==='error',{}, {timeout:30000});
 assert.match(await p.locator('#status').textContent(),pattern);
 results.push({name,status:'PASS',fault});
 }catch(e){results.push({name,status:'FAIL',fault,error:String(e)});}finally{await p.close()}
 }
 }catch(e){results.push({name,status:'NOT_TESTED',error:String(e)});}finally{await b?.close()}
 }
})().finally(()=>{server.close();fs.writeFileSync(P.join(out,'browser-results.json'),JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));if(results.some(r=>r.status!=='PASS'))process.exitCode=1});

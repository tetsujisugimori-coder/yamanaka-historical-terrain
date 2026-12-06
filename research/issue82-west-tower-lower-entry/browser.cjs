const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const pw=require(process.env.PW_MODULE);
const dir=path.resolve(process.argv[2]), out=path.join(dir,'browser');fs.mkdirSync(out,{recursive:true});
const file=path.join(dir,'Yamanaka-West-Tower-Lower-Entrance.html'),url=pathToFileURL(file).href;
const html=fs.readFileSync(file,'utf8'), bad=path.join(out,'fault-corruption.html'),miss=path.join(out,'fault-missing.html');
fs.writeFileSync(bad,html.replace(/(model\/gltf-binary;base64,)[^"]+/, '$1bG9s'));fs.writeFileSync(miss,html.replace(/"B":"data:model\/gltf-binary;base64,[^"]+"/, '"B":"file:///not-a-real-asset.glb"'));
const results=[];
(async()=>{for(const [name,bpath] of [['chromium',process.env.CHROME],['webkit',process.env.WEBKIT]]){
 let b;
 try{
 b=await pw[name].launch({headless:true,executablePath:bpath,args:name==='chromium'?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
 for(const width of [1280,390]){const p=await b.newPage({viewport:{width,height:900}});const http=[];
 await p.route(/^https?:/,r=>{http.push(r.request().url());return r.abort()});
 await p.goto(url);await p.waitForFunction(()=>['ready','error'].includes(yamaLower?.status));
 assert.equal(await p.evaluate(()=>yamaLower.status),'ready');assert.equal(await p.evaluate(()=>yamaLower.visible),70);assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);
 await p.locator('#viewport').screenshot({path:path.join(out,name+'-'+width+'-B.png')});
 await p.locator('[data-mode=A]').click();assert.equal(await p.evaluate(()=>yamaLower.visible),104);
 await p.locator('#viewport').screenshot({path:path.join(out,name+'-'+width+'-A.png')});
 await p.locator('[data-mode=B]').click();await p.locator('#internal').check();assert.equal(await p.evaluate(()=>yamaLower.annotation),true);
 for(const k of ['close','seam','above','entry']){await p.locator('[data-view='+k+']').click();assert.equal(await p.evaluate(()=>yamaLower.view),k)}
 assert.equal(http.length,0);results.push([name,b.version(),width,'PASS','A/B file://, 104/70 meshes, view switches, lower symbolic annotation, no HTTP/S']);
 for(const [kind,target] of [['corrupt',bad],['missing',miss]]){await p.goto(pathToFileURL(target).href);await p.waitForFunction(()=>yamaLower?.status==='error');assert.equal(await p.locator('canvas').count(),0);assert.ok(await p.locator('#fallback').isVisible());assert.ok(await p.locator('#fallback img').first().evaluate(x=>x.naturalWidth>0));results.push([name,width,'PASS',kind])}
 await p.close();}
 }catch(e){results.push([name,'FAIL',String(e)]);}finally{await b?.close();}
 }fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(results,null,2)+'\n');console.log(JSON.stringify(results));if(results.some(a=>a.includes('FAIL')))process.exitCode=1;})()

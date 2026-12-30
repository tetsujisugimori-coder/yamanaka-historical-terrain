const fs=require('node:fs'),path=require('node:path'),url=require('node:url'),assert=require('node:assert/strict');
const browserLib=require(process.env.PW_MODULE);
const dir=process.argv[2];
const f=path.join(dir,'西ノ丸-観察比較.html');
const source=fs.readFileSync(f,'utf8');
const bad=path.join(dir,'fault-c-corrupt.html');
assert.match(source,/<script type="application\/octet-stream" id="assetC">[A-Za-z0-9+/=]+<\/script>/);
fs.writeFileSync(bad,source.replace(/(<script type="application\/octet-stream" id="assetC">)[A-Za-z0-9+/=]+(<\/script>)/,'$1bmk=$2'));
(async()=>{
 for(const name of ['chromium','webkit']){
  const endpoint=name==='chromium'?process.env.CHROME:process.env.WEBKIT;
  if(!endpoint)continue;
  const browser=await browserLib[name].launch({executablePath:endpoint,args:name==='chromium'?['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']:[]});
  try{
   for(const width of [1280,390]){
    const page=await browser.newPage({viewport:{width,height:800}});
    const requested=[],errors=[];
    page.on('pageerror',e=>errors.push(String(e)));
    page.on('request',r=>{const u=new URL(r.url());if(['http:','https:'].includes(u.protocol))requested.push(r.url());});
    async function wait(start,expected){await page.waitForFunction(()=>['ready','fallback'].includes(document.querySelector('#status').dataset.phase),{},{timeout:30000});assert.equal(await page.locator('#status').getAttribute('data-phase'),expected,start);}
    await page.goto(url.pathToFileURL(f).href,{waitUntil:'load'});
    await wait('normal C','ready');
    assert.equal(await page.locator('#view canvas').count(),1);
    await page.selectOption('#stations','earth_bridge_west');
    await page.screenshot({path:path.join(dir,`browser-${name}-${width}-bridge.png`)});
    await page.selectOption('#terrain','A');await wait('normal A','ready');
    await page.selectOption('#terrain','C');await wait('return C','ready');
    await page.goto(url.pathToFileURL(bad).href,{waitUntil:'load'});await wait('corrupt C','fallback');
    assert.equal(await page.locator('#fallback').isVisible(),true);
    await page.selectOption('#terrain','A');await wait('recovery A','ready');
    assert.deepEqual(requested,[]);assert.deepEqual(errors,[]);
    await page.close();
    console.log(`${name} ${width}: C→A→C, corrupted C rejected with fallback and A recovery; 0 external requests`);
   }
  }finally{await browser.close()}
 }
})().catch(error=>{console.error(error);process.exitCode=1;});

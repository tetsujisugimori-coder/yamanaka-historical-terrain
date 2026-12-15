const {chromium,webkit}=require('../../yama-work/repo/node_modules/playwright');
const path=require('path');
(async()=>{for(const [engine,exe] of [[chromium,'chromium'],[webkit,'webkit-2336/pw_run.sh']]){
 const b=await engine.launch({executablePath:path.resolve('../../yama-work/run-browser',exe)});
 for(const width of [320,390,1280])for(const enabled of [true,false])for(const transport of ['file','http']){
  const page=await b.newPage({javaScriptEnabled:enabled,viewport:{width,height:860}}), errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(transport==='file'?'file://'+path.resolve('../root/R14-HTML-Control.html'):'http://127.0.0.1:48752/root/R14-HTML-Control.html');
  await page.locator('summary').click();
  if(!(await page.locator('details > p').isVisible())) throw Error('disclosure');
  if((await page.locator('#script').textContent()).includes('完了')!==enabled) throw Error('startup');
  if((await page.locator('#probe').isEnabled())!==enabled) throw Error('enable');
  if(enabled){await page.locator('#probe').click(); await page.locator('#probe').press('Enter'); if((await page.locator('#count').textContent())!=='入力処理：2回')throw Error('counter')}
  else if((await page.locator('#count').textContent())!=='入力処理：0回')throw Error('counter disabled');
  if(!(await page.evaluate(()=>document.documentElement.scrollWidth===innerWidth)) || errors.length) throw Error(JSON.stringify(errors));
  console.log(JSON.stringify({engine:engine.name(),version:b.version(),width,enabled,transport,result:'PASS'})); await page.close();
 }
 await b.close();
}})().catch(e=>{console.error(e);process.exit(1)});

const {chromium,webkit} = require(process.env.PW_MODULE);
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
(async()=>{
  const root=process.argv[2], log=[];
  for(const [name,api,exe] of [['Chromium',chromium,process.env.CHROME],['WPE WebKit',webkit,process.env.WEBKIT]]){
    const b=await api.launch({executablePath:exe,headless:true});
    try{for(const width of [1280,390]){
      const context=await b.newContext({viewport:{width,height:900},offline:name==='Chromium'});await context.route('http{,s}://**',r=>r.abort());const page=await context.newPage();
      const network=[], errors=[];
      page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});page.on('pageerror',e=>errors.push(e.message));
      await page.goto(pathToFileURL(path.join(root,'Nishinomaru-Routes.html')).href);
      for(const a of 'ABCDEF'){
        const btn=page.locator('button[data-plan="'+a+'"]');await btn.focus();await page.keyboard.press('Enter');
        await page.waitForFunction(x=>document.documentElement.dataset.selected===x&&document.querySelector('img').naturalWidth>0,a);
        assert.equal(await btn.getAttribute('aria-pressed'),'true'); assert.equal(await page.locator('svg polyline').count(),3);
      }
      assert.deepEqual(network,[]);assert.deepEqual(errors,[]);
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
      await page.screenshot({path:path.join(root,'screen-'+name.replace(' ','-')+'-'+width+'.png'),fullPage:true});
      log.push({name,width,alternatives:6,network:network.length,chromiumOffline:name==='Chromium'});await context.close();
    }}finally{await b.close();}
  }
  fs.writeFileSync(path.join(root,'browser-results.json'),JSON.stringify(log,null,2)+'\n');console.log(JSON.stringify(log));
})().catch(e=>{console.error(e);process.exitCode=1;});


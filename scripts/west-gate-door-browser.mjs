import {chromium,webkit,expect} from '@playwright/test';
import {mkdir,writeFile,readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {deepStrictEqual,throws} from 'node:assert';

const root=process.env.TEST_URL??'http://127.0.0.1:4317';
const out=process.env.WEST_GATE_EVIDENCE??'evidence/west-gate-left-door/ci';
await mkdir(out,{recursive:true});
const head=execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
const tree=execFileSync('git',['rev-parse','HEAD^{tree}'],{encoding:'utf8'}).trim();
const d0AssetPath='src/assets/west-gate-left-leaf-d0.glb';
const paths=['src/main.js','src/west-gate-door-inspection.js','src/phase3c.js','src/landscape.js','src/west-gate-landscape.js','scripts/phase3b-build-blender.py','scripts/west-gate-door-browser.mjs','tests/west-gate-door-components.test.mjs','docs/west-gate-left-door-components.md','docs/west-gate-door-comparison.md','public/data/phase3b.glb',d0AssetPath,'src/west-gate-d0-contract.js','src/west-gate-d0-trial.js','tests/west-gate-d0-trial.test.mjs','docs/west-gate-d0-trial.md'];
const corruptD0=await readFile(d0AssetPath);
corruptD0[40]^=1;
const hashes=Object.fromEntries(await Promise.all(paths.map(async path=>[path,createHash('sha256').update(await readFile(path)).digest('hex')])));
const report={scope:'Actual Playwright Chromium/WebKit page interaction. No iPhone Safari or physical touch/VoiceOver claim.',head,tree,hashes,startedAt:new Date().toISOString(),rows:[]};
const save=()=>writeFile(out+'/results.json',JSON.stringify({...report,updatedAt:new Date().toISOString()},null,2));
await save();
const snap=p=>p.evaluate(()=>window.__terrainDiagnostics());
const ready=p=>p.waitForFunction(()=>window.__terrainDiagnostics?.().state.ready===true);
function samePose(actual,expected,label){
 expect(actual.camera,label+' camera position').toEqual(expected.camera);
 expect(actual.target,label+' look target').toEqual(expected.target);
 expect(actual.cameraFov,label+' FOV').toBe(expected.cameraFov);
}
for(const engine of process.env.WEST_GATE_ENGINE?[process.env.WEST_GATE_ENGINE]:['chromium','webkit']){
 let browser;
 try{browser=await(engine==='webkit'?webkit:chromium).launch();}
 catch(error){report.rows.push({engine,status:'NOT_TESTED',reason:'browser startup: '+error.message});await save();continue;}
 for(const width of process.env.WEST_GATE_WIDTH?[Number(process.env.WEST_GATE_WIDTH)]:[375,390,765,1280]){
  for(const motion of ['no-preference','reduce']){
   const key=engine+'-'+width+'-'+motion;
   const row={key,engine,browserVersion:browser.version(),width,motion,status:'PENDING',checks:[],startedAt:new Date().toISOString()};
   const context=await browser.newContext({viewport:{width,height:960},reducedMotion:motion});
   const page=await context.newPage(),errors=[];
   page.on('pageerror',error=>errors.push(error.message));
   page.setDefaultTimeout(60000);
   try{
    await page.goto(root);await ready(page);
    await page.locator('#landscape-enter').click();await ready(page);
    await page.locator('[data-exploration-station="ic-station-westgate"]').click();
    await page.waitForFunction(()=>window.__terrainDiagnostics().state.station==='ic-station-westgate'&&window.__terrainDiagnostics().state.ready);
    const panel=page.locator('#west-gate-door-inspection'),focus=page.locator('#west-gate-door-focus'),back=page.locator('#west-gate-door-back');
    await expect(panel).toBeVisible();await expect(focus).toBeEnabled();await expect(back).toBeDisabled();
    const initial=await snap(page);
    expect(initial.phase3c.pose.clearance).toBeCloseTo(1.7,5);
    expect(initial.phase3b.visible).toBe(true);
    row.checks.push('real C model, supported fixed eye +1.7m, initial focus enabled');
    await focus.click();await expect(back).toBeEnabled();await expect(focus).toBeDisabled();
    const near=await snap(page);
    expect(near.camera).toEqual(initial.camera);
    expect(near.cameraFov).toBe(40);
    expect(near.target).not.toEqual(initial.target);
    expect(near.phase3c.pose.clearance).toBeCloseTo(1.7,5);
    row.checks.push('delivered focus click changes direction/FOV without moving eye');
    if([390,1280].includes(width)&&motion==='no-preference'){
     const image=out+'/'+key+'-near.png';
     await page.locator('#viewport').screenshot({path:image});
     row.nearImageSha256=createHash('sha256').update(await readFile(image)).digest('hex');
    }
    let mostRecent=near;
    for(const [part,fov] of [['board',24],['upperRail',22],['lowerRail',22],['postSide',24]]){
     const button=page.locator('#west-gate-detail-'+part);
     await expect(button).toBeEnabled();await button.click();
     await expect(button).toHaveAttribute('aria-pressed','true');
     const detail=await snap(page);
     expect(detail.camera).toEqual(initial.camera);
     expect(detail.cameraFov).toBe(fov);
     expect(detail.target).not.toEqual(mostRecent.target);
     expect(detail.phase3c.pose.clearance).toBeCloseTo(1.7,5);
     mostRecent=detail;
    }
    row.checks.push('four visible C component buttons change only direction and FOV with correct pressed state');
    await expect(back).toBeEnabled();
    await page.locator('#viewport').focus();await page.keyboard.press('ArrowRight');
    const moved=await snap(page);
    expect(moved.camera).toEqual(initial.camera);
    expect(moved.target).not.toEqual(mostRecent.target);
    await back.click();const restored=await snap(page);
    samePose(restored,initial,'after keyboard look around and back click');
    await expect(back).toBeDisabled();await expect(focus).toBeEnabled();
    row.checks.push('trusted keyboard look followed by exact position/target/FOV restoration');
    await focus.click();await back.click();samePose(await snap(page),initial,'second cycle');
    row.checks.push('second focus/back cycle restores exact initial pose');
    await page.locator('#west-gate-detail-board').click();await expect(back).toBeEnabled();
    await back.click();samePose(await snap(page),initial,'direct component entry followed by restore');
    row.checks.push('direct detail entry without preliminary whole-leaf focus restores initial pose');
    const toggle=page.locator('#west-gate-d0-toggle'),trialStatus=page.locator('#west-gate-d0-status');
    await expect(toggle).toBeVisible();await expect(toggle).toHaveAttribute('aria-pressed','false');
    const assetPattern=/\/west-gate-left-leaf-d0(?:-[^/?]+)?\.glb(?:\?.*)?$/;
    await page.route(assetPattern,route=>route.fulfill({status:200,body:corruptD0}));
    await toggle.click();await expect(trialStatus).toContainText('D0のSHA-256が固定版と一致しません');
    expect((await snap(page)).westGateD0.visible).toBe(false);
    await page.unroute(assetPattern);
    await focus.click();
    const trialBefore=await snap(page);
    await toggle.click();await expect(trialStatus).toContainText('D0試験表示中');
    const trialAfter=await snap(page);
    samePose(trialAfter,trialBefore,'D0 overlay');
    expect(trialAfter.westGateD0.partIds).toEqual(['B01','B02','B03','B04','B05','B06','R01','R02']);
    expect(trialAfter.westGateD0.visible).toBe(true);
    expect(trialAfter.modelMeshes).toEqual(trialBefore.modelMeshes);
    if([390,1280].includes(width)&&motion==='no-preference'){
     const image=out+'/'+key+'-d0.png';await page.locator('#viewport').screenshot({path:image});
     row.d0ImageSha256=createHash('sha256').update(await readFile(image)).digest('hex');
    }
    await toggle.click();expect((await snap(page)).westGateD0.visible).toBe(false);
    await back.click();samePose(await snap(page),initial,'D0 close and restore');
    row.checks.push('verified D0 asset, same-size digest mismatch refusal, eight actual parts, unchanged C geometry and camera');
    await toggle.click();await expect(trialStatus).toContainText('D0試験表示中');
    await page.locator('#west-gate-side-right').click();
    await expect(toggle).toBeHidden();await expect(toggle).toBeDisabled();
    expect((await snap(page)).westGateD0.visible).toBe(false);
    row.checks.push('right selection cancels the left D0 overlay');
    const right=await snap(page);
    expect(right.camera).toEqual(initial.camera);
    expect(right.target[2]).toBeGreaterThan(35);
    expect(right.westGateDoor.highlightNodes).toHaveLength(8);
    expect(right.westGateDoor.highlightNodes.every(name=>/^wb-gate\.gate\.door\.(0|rail\.0)\./.test(name))).toBe(true);
    if([390,1280].includes(width)&&motion==='no-preference'){
     const image=out+'/'+key+'-right.png';
     await page.locator('#viewport').screenshot({path:image});
     row.rightImageSha256=createHash('sha256').update(await readFile(image)).digest('hex');
    }
    for(const [part,nodes] of [['board',6],['upperRail',1],['lowerRail',1],['postSide',1]]){
     const button=page.locator('#west-gate-detail-'+part);await button.click();
     await expect(button).toHaveAttribute('aria-pressed','true');
     const current=await snap(page);
     expect(current.camera).toEqual(initial.camera);expect(current.westGateDoor.highlightNodes).toHaveLength(nodes);
     if(part==='postSide'){
      expect(current.westGateDoor.highlightNodes).toEqual(['wb-gate.gate.post.0']);
      expect(current.target[2]).toBeCloseTo(37.1,3);
     }
    }
    row.checks.push('right leaf and four component selections frame delivered right nodes without moving camera');
    const comparison=page.locator('#west-gate-door-comparison');
    await page.locator('#west-gate-door-compare').click();
    await expect(comparison).toBeVisible();
    await expect(comparison).toContainText('-190.456 / -33.850');
    await expect(comparison).toContainText('-190.744 / -36.150');
    await expect(comparison).toContainText('548.660 m');
    await expect(comparison.locator('dd')).toHaveCount(2);
    for(const side of await comparison.locator('dd').all()){
     await expect(side).toContainText(/扉全体の模型外形 E × N × 高さ 0\.\d{3} × 1\.\d{3} × 2\.850 m/);
     await expect(side).toContainText(/模型の柱下端−表示地表 -?\d+\.\d{3} m/);
    }
    await expect(comparison).toContainText('史実の左右対称性、蝶番、接合、開閉方向はUNKNOWN');
    if([390,1280].includes(width)&&motion==='no-preference'){
     const image=out+'/'+key+'-comparison.png';
     await comparison.screenshot({path:image});
     row.comparisonImageSha256=createHash('sha256').update(await readFile(image)).digest('hex');
    }
    await page.locator('#west-gate-side-left').click();
    expect((await snap(page)).target).toEqual(near.target);
    await back.click();samePose(await snap(page),initial,'right → left → original pose');
    expect((await snap(page)).westGateDoor.highlightNodes).toEqual([]);
    row.checks.push('comparison values, left/right switching, highlight cleanup and original pose');
    await toggle.click();await expect(trialStatus).toContainText('D0試験表示中');
    await page.locator('[data-landscape-mode="c"]').click();await ready(page);
    await expect(toggle).toBeHidden();await expect(toggle).toBeDisabled();expect((await snap(page)).westGateD0.visible).toBe(false);
    await page.locator('[data-landscape-mode="cd"]').click();await ready(page);
    await expect(toggle).toHaveAttribute('aria-pressed','false');
    await page.locator('#west-gate-side-right').click();
    await page.locator('[data-landscape-mode="a"]').click();await ready(page);
    await expect(panel).toBeHidden();await expect(back).toBeDisabled();
    await expect(toggle).toBeHidden();await expect(toggle).toBeDisabled();
    expect((await snap(page)).westGateDoor.highlightNodes).toEqual([]);
    row.checks.push('C-only cancels active D0; A/current mode invalidates saved C camera and hides controls');
    await page.locator('[data-landscape-mode="cd"]').click();await ready(page);
    await expect(back).toBeDisabled();
    if(motion==='no-preference'&&[390,1280].includes(width)){
     // Full travel matrix at fixed mobile and desktop widths in both engines.
     // All four widths and both motion modes retain the established 14 checks.
     // Frozen UI denominator: all nine [data-station] destinations, plus the
     // seven separate inner exploration stops other than our West Gate origin.
     const fixed=['bailey','bank','moat','passage','wb-bailey','wb-gate','wb-moat','wb-earth','wb-wood'];
     const westGate='ic-station-westgate';
     const inner=['ic-station-nishinomaru','ic-lookout','ic-bridge','ic-koguchi','ic-koguchi-inside','ic-station-western','ic-station-westmoat'];
     expect(await page.locator('[data-station]').evaluateAll(buttons=>buttons.map(b=>b.dataset.station).sort())).toEqual([...fixed].sort());
     expect(await page.locator('[data-exploration-station]').evaluateAll(buttons=>buttons.map(b=>b.dataset.explorationStation).sort())).toEqual([...inner,westGate].sort());
     const readTrial=()=>toggle.evaluate(button=>{
      const {westGateD0}=window.__terrainDiagnostics();
      return {hidden:button.closest('#west-gate-d0-trial').hidden,disabled:button.disabled,
       pressed:button.getAttribute('aria-pressed'),visible:westGateD0.visible,
       phase:westGateD0.phase,parts:westGateD0.partIds,placement:westGateD0.placement};
     });
     const expectOff=(actual,hidden,label)=>deepStrictEqual(actual,{
      hidden,disabled:hidden,pressed:'false',visible:false,phase:'idle',parts:[],placement:null
     },label);
     const go=async(id,kind)=>{
      await page.locator('[data-'+kind+'="'+id+'"]').click();
      await page.waitForFunction(id=>{
       const {state}=window.__terrainDiagnostics();
       return state.station===id&&state.ready;
      },id);
     };
     const verifiedAtGate=async()=>{
      await expect(toggle).toBeVisible();await expect(toggle).toBeEnabled();
      expectOff(await readTrial(),false,'west gate return resets and enables D0');
     };
     const openD0=async()=>{
      await toggle.click();await expect(trialStatus).toContainText('D0試験表示中');
      const shown=await readTrial();
      expect(shown.visible).toBe(true);expect(shown.parts).toHaveLength(8);expect(shown.pressed).toBe('true');
     };
     row.stationChecks=[];
     await go(westGate,'exploration-station');await verifiedAtGate();
     for(const [kind,locations] of [['station',fixed],['exploration-station',inner]]){
      for(const id of locations){
       await openD0();
       await go(id,kind);
       expectOff(await readTrial(),true,'D0 disabled and hidden at '+id+' after leaving with D0 active');
       await go(westGate,'exploration-station');await verifiedAtGate();
       row.stationChecks.push({kind,id,departure:'D0_ON',offsite:'hidden+disabled+no overlay',return:'enabled+D0_OFF'});
      }
     }
     await openD0();await toggle.click();await verifiedAtGate();
     for(const id of fixed){
      await go(id,'station');
      expectOff(await readTrial(),true,'D0 remains off during successive fixed switches: '+id);
      row.stationChecks.push({kind:'station',id,departure:'D0_OFF',offsite:'hidden+disabled+no overlay'});
     }
     // Falsify precisely the old symptom without inventing a geometry failure:
     // the actual offsite overlay stays gone but its control becomes operable.
     const originalControls=await toggle.evaluate(button=>{
      const trial=button.closest('#west-gate-d0-trial'),panel=button.closest('#west-gate-door-inspection');
      const saved={trialHidden:trial.hidden,panelHidden:panel.hidden,disabled:button.disabled};
      trial.hidden=false;panel.hidden=false;button.disabled=false;
      return saved;
     });
     try{
      await expect(toggle).toBeVisible();await expect(toggle).toBeEnabled();
      const stale=await readTrial();
      expect(stale.visible).toBe(false);expect(stale.hidden).toBe(false);expect(stale.disabled).toBe(false);
      throws(()=>expectOff(stale,true,'synthetic stale offsite control'),{code:'ERR_ASSERTION'});
     }finally{
      await toggle.evaluate((button,saved)=>{
       button.closest('#west-gate-d0-trial').hidden=saved.trialHidden;
       button.closest('#west-gate-door-inspection').hidden=saved.panelHidden;
       button.disabled=saved.disabled;
      },originalControls);
     }
     expectOff(await readTrial(),true,'negative control restored');
     await go(westGate,'exploration-station');await verifiedAtGate();await openD0();await toggle.click();await verifiedAtGate();
     row.checks.push('D0 ON: all 9 fixed and 7 other inner stations hide and disable toggle; each return resets it and real re-open works');
     row.checks.push('D0 OFF: all nine successive fixed stations keep toggle hidden/disabled; synthetic stale control rejected');
     row.stateChecks=[];
     await page.locator('#west-gate-side-right').click();
     expect((await snap(page)).westGateDoor.side).toBe('right');
     expectOff(await readTrial(),true,'right selection excludes the left D0 trial');
     await go('bank','station');
     expectOff(await readTrial(),true,'right inspection → bank has no stale D0 action');
     await go(westGate,'exploration-station');await verifiedAtGate();
     expect((await snap(page)).westGateDoor.side).toBe('left');
     row.stateChecks.push({action:'right observation then fixed travel',destination:'bank',return:'left observation, D0 re-enabled and OFF'});
     for(const [mode,comparison,drama,id] of [['c','restored',false,'moat'],['a','current',true,'passage']]){
      // Each starts from a newly enabled overlay at the real West Gate.
      await openD0();
      await page.locator('[data-landscape-mode="'+mode+'"]').click();await ready(page);
      expectOff(await readTrial(),true,'D0 unavailable in landscape mode '+mode);
      await go(id,'station');
      expectOff(await readTrial(),true,'no stale D0 control at '+id+' in landscape '+mode);
      await go(westGate,'exploration-station');
      const arrival=await snap(page);
      expect(arrival.reconstruction.comparison).toBe(comparison);expect(arrival.state.drama).toBe(drama);
      expectOff(await readTrial(),true,'West Gate return preserves landscape eligibility in '+mode);
      await page.locator('[data-landscape-mode="cd"]').click();await ready(page);await verifiedAtGate();
      row.stateChecks.push({action:'landscape mode '+mode,destination:id,return:'ineligible until C+D restored'});
     }
     row.checks.push('right/left observation and A/C/C+D landscape modes preserve D0 eligibility across travel and returns');
    }

    await page.locator('[data-exploration-station="ic-station-westmoat"]').click();
    await page.waitForFunction(()=>window.__terrainDiagnostics().state.station==='ic-station-westmoat');
    await expect(panel).toBeHidden();
    row.checks.push('new station invalidates stale back control');
    await page.locator('[data-exploration-station="ic-station-westgate"]').click();
    await expect(panel).toBeVisible();
    await page.locator('#west-gate-side-right').click();
    expect((await snap(page)).westGateDoor.highlightNodes).toHaveLength(8);
    // Target the real context-loss handler without claiming a GPU/driver failure.
    await page.locator('#viewport canvas').dispatchEvent('webglcontextlost',{cancelable:true});
    await expect(panel).toBeHidden();
    await expect(back).toBeDisabled();
    expect((await snap(page)).westGateDoor.highlightNodes).toEqual([]);
    await expect(page.locator('#app-status')).toContainText('3Dの描画接続が失われました');
    row.checks.push('synthetic context lost event on real canvas invalidates panel and disposes outline');
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true);
    expect(errors).toEqual([]);
    row.checks.push('no viewport overflow or uncaught page error');
    row.status='PASS';
   }catch(error){
    row.status='FAIL';row.reason=String(error.stack??error);
    row.diagnostics=await snap(page).catch(()=>null);
    row.pageErrors=errors;
    await page.screenshot({path:out+'/'+key+'-failure.png',fullPage:true}).catch(()=>{});
   }finally{
    row.completedAt=new Date().toISOString();report.rows.push(row);await save();console.log(key,row.status,row.reason?.slice(0,240)??'');await context.close();
   }
  }
 }
 await browser.close();
}
report.finishedAt=new Date().toISOString();
const expanded=r=>r.motion==='no-preference'&&[390,1280].includes(r.width);
report.complete=report.rows.length===16&&report.rows.filter(expanded).length===4&&report.rows.every(r=>
 r.status==='PASS'&&(expanded(r)?r.checks.length===17&&r.stationChecks.length===25&&r.stateChecks.length===3:r.checks.length===14));
await save();
if(!report.complete)process.exitCode=1;

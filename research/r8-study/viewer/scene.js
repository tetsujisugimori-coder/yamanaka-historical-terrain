import {setupR8} from './r8-scenery.js';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {r6Layers} from './r6-layers.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const stage=document.querySelector('#stage'),note=document.querySelector('#message');
const scene=new T.Scene();scene.background=new T.Color('#cbdcdf');
let renderer;try{renderer=new T.WebGLRenderer({antialias:true});}catch(e){note.textContent='3D表示を開始できません。このブラウザーのWebGLを確認し、もう一度お試しください。';document.querySelector('#retry').hidden=false;window.failed=String(e);throw e;}renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));stage.prepend(renderer.domElement);
const camera=new T.PerspectiveCamera(53,1,.25,1700);
const controls=new OrbitControls(camera,renderer.domElement);
let activeView='whole',switchView=()=>{};
const statusLayer=document.querySelector('#layer-label');
const retry=document.querySelector('#retry');
retry.addEventListener('click',()=>location.reload());
const renderStats=[];
let queued=false;
function draw(){if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;renderer.render(scene,camera);if(window.archive?.overview&&activeView==='whole'&&!window.r6FirstFrame)window.r6FirstFrame=performance.now();});}}
controls.addEventListener('change',draw);
window.r4Measure=async(frames=20)=>{renderStats.length=0;let last;
 for(let i=0;i<frames;i++){await new Promise(resolve=>requestAnimationFrame(ts=>{if(last!=null)renderStats.push(ts-last);last=ts;renderer.render(scene,camera);resolve();}));}
 return window.r4Perf();
};
const options=document.querySelector('nav');
const cameraState=()=>({camera:camera.position.toArray(),target:controls.target.toArray()});
window.r4Perf=()=>{const frames=renderStats.slice(-120).sort((a,b)=>a-b);return {calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,geometries:renderer.info.memory.geometries,textures:renderer.info.memory.textures,frameGapMedian:frames[Math.floor(frames.length/2)]??null,sample:frames.length};};
scene.add(new T.HemisphereLight('#fff9e5','#5b6151',2.12));
const light=new T.DirectionalLight('#fff8db',2.25);light.position.set(-150,700,100);scene.add(light);
const views={
 whole:[[-209,818,329],[-68,547,34]],
 all:[[-233,691,167],[-111,550,23]],gate:[[-200.7,552.16,40.8],[-191.5,549.61,36.2]],tower:[[-124.2,557.06,7.7],[-131,555.11,-3.9]],stairs:[[-195.7,550.5,38],[-194.2,548.0,35]],west:[[-96,623,65],[-16,573,2]],moat:[[-113,606,27],[-52,573,4]],
};
function go(id){
 const [a,b]=views[id];activeView=id;resize();camera.position.fromArray(a);controls.target.fromArray(b);controls.update();renderStats.length=0;
 document.querySelectorAll('[data-view]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.view===id)));
 document.querySelector('#current-view').textContent=document.querySelector('[data-view='+id+']').textContent;
 switchView(id);draw();document.dispatchEvent(new CustomEvent('yama-view',{detail:{view:id}}));
 if(window.archive)window.archive.view=id;
}
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>go(b.dataset.view);
go('whole');
function resize(){
 renderer.setSize(stage.clientWidth,stage.clientHeight,false);
 camera.aspect=stage.clientWidth/stage.clientHeight;
 camera.fov=activeView==='whole'&&camera.aspect<1?64:53;
 camera.updateProjectionMatrix();
}
addEventListener('resize',()=>{resize();draw();});resize();draw();
const L=new GLTFLoader();
const count=o=>{let n=0;o.traverse(x=>{if(x.isMesh)n++});return n};
const colors={ 'nm-context':'#788756','nm-transition':'#7f8d61','nm-rampart':'#a88b63','nm-passage':'#ab8f66','nm-moat':'#927753','nm-bailey':'#82955f'};
const material=(color,v=false)=>new T.MeshStandardMaterial({color,vertexColors:v,roughness:1,side:T.DoubleSide});
function terrain(node){let P=node.geometry.attributes.position;return P.count===337545||P.count===85905;}
function selectGround(g){const a=[];g.traverse(o=>{if(o.isMesh&&terrain(o))a.push(o)});if(a.length!==1)throw Error('ground identity mismatch: '+a.length);return a[0];}
function bounds(m){m.updateWorldMatrix(true,false);m.geometry.computeBoundingBox();return m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld);}
function rect(b){return [b.min.x,b.max.x,b.min.z,b.max.z];}
function hp(poly,axis,v,sign){
 const out=[];if(!poly.length)return out;
 let a=poly[poly.length-1],d=(a[axis]-v)*sign;
 for(const b of poly){const e=(b[axis]-v)*sign;
  if((d>=0)!==(e>=0)){const t=d/(d-e);out.push(a.map((q,i)=>q+t*(b[i]-q)));}
  if(e>=0)out.push(b);a=b;d=e;
 }
 return out;
}
function diff(p,r){
 let inside=p,out=[];
 for(const [axis,v,s] of [[0,r[0],1],[0,r[1],-1],[2,r[2],1],[2,r[3],-1]]){
  if(inside.length<3)break;
  const rem=hp(inside,axis,v,-s);if(rem.length>=3)out.push(rem);
  inside=hp(inside,axis,v,s);
 }
 return out;
}
function clipped(mesh,holes){
 mesh.updateWorldMatrix(true,false);
 const geo=mesh.geometry,p=geo.attributes.position,c=geo.attributes.color,idx=geo.index;
 const V=i=>{let q=new T.Vector3().fromBufferAttribute(p,i).applyMatrix4(mesh.matrixWorld);return [q.x,q.y,q.z,...(c?[c.getX(i),c.getY(i),c.getZ(i)]:[])];}
 let pos=[],colors=[],src=0,kept=0,changed=0;
 for(let k=0;k<(idx?.count??p.count);k+=3){
  const face=[V(idx?idx.getX(k):k),V(idx?idx.getX(k+1):k+1),V(idx?idx.getX(k+2):k+2)];src++;
  let polys=[face];
  for(const h of holes){polys=polys.flatMap(poly=>{if(poly.every(v=>v[0]<h[0])||poly.every(v=>v[0]>h[1])||poly.every(v=>v[2]<h[2])||poly.every(v=>v[2]>h[3]))return [poly];return diff(poly,h);});}
  if(polys.length!==1||polys[0]!==face)changed++;
  for(const a of polys)for(let i=1;i<a.length-1;i++){
   const tri=[a[0],a[i],a[i+1]];const [x,y,z]=tri;
   if(Math.abs((y[0]-x[0])*(z[2]-x[2])-(y[2]-x[2])*(z[0]-x[0]))<1e-11)continue;
   for(const q of tri){pos.push(...q.slice(0,3));if(c)colors.push(...q.slice(3));}kept++;
  }
 }
 const result=new T.BufferGeometry();result.setAttribute('position',new T.Float32BufferAttribute(pos,3));if(c)result.setAttribute('color',new T.Float32BufferAttribute(colors,3));result.computeVertexNormals();
 return {geometry:result,src,kept,changed};
}
function inspectSeam(major,minor,other){
 const ray=new T.Raycaster();let n=0,missing=0,max=0,deltas=[];
 for(let i=0;i<=16;i++)for(const [x,z] of [[major[0],major[2]+i*(major[3]-major[2])/16],[major[1],major[2]+i*(major[3]-major[2])/16],[major[0]+i*(major[1]-major[0])/16,major[2]],[major[0]+i*(major[1]-major[0])/16,major[3]]]){
  // Offset 1 cm inwards/outwards to avoid roundoff; these are seam exposure proxies, not continuous grading.
  const cx=(major[0]+major[1])/2,cz=(major[2]+major[3])/2,dx=Math.sign(cx-x)*.01,dz=Math.sign(cz-z)*.01;
  const query=(m,u,v)=>{ray.set(new T.Vector3(u,800,v),new T.Vector3(0,-1,0));return ray.intersectObjects(m).at(0)?.point.y;};
  const a=query(minor,x+dx,z+dz),b=query(other,x-dx,z-dz);
  if(a==null||b==null){missing++;continue}
  const d=Math.abs(a-b);max=Math.max(max,d);deltas.push(d);n++;
 }
 deltas.sort((a,b)=>a-b);
 return {sampleCount:n,missing,max,p50:deltas[Math.floor(n/2)],p95:deltas[Math.floor(n*.95)]};
}
async function run(){
 const configPromise=fetch('./layers.json').then(r=>{if(!r.ok)throw Error('layers');return r.json();}).catch(()=>({unavailable:true}));
 const cGroup=new T.Group();scene.add(cGroup);cGroup.visible=false;
 let G,westPromise,westReady=false;
 const isWest=id=>['all','gate','tower','stairs','west','moat'].includes(id);
 function ensureWest(){
   if(westReady)return Promise.resolve();
   if(westPromise)return westPromise;
   westPromise=(async()=>{
 const [base,gate,tower]=await Promise.all(['phase3i','gate','tower'].map(f=>L.loadAsync('./assets/'+f+'.glb').then(g=>g.scene)));
 if(count(gate)!==59||count(tower)!==70||count(base)!==6)throw Error('unexpected fixed mesh count');
 gate.position.set(-191,548.66,35);tower.position.set(0,548.66,0);
 for(const o of [base,gate,tower])o.updateMatrixWorld(true);
 G=selectGround(gate); const W=selectGround(tower),gr=rect(bounds(G)),wr=rect(bounds(W));
 const originalBase=base.children.filter(x=>x.isMesh),transforms={gate:gate.position.toArray(),tower:tower.position.toArray()};
 if(originalBase.length!==6)throw Error('C base layout mismatch');
 for(const m of originalBase)m.material=material(colors[m.name]??'#788756');
 const towerClipping=clipped(W,[gr]),outTower=new T.Mesh(towerClipping.geometry,material('#aeb07b',!!towerClipping.geometry.attributes.color));
 const seam={gate:inspectSeam(gr,[G],[W,...originalBase]),tower:inspectSeam(wr,[W],originalBase)};
 W.parent.remove(W);cGroup.add(outTower,tower,gate);
 const clippedBase=[];
 for(const m of originalBase){const o=clipped(m,[gr,wr]);clippedBase.push({name:m.name,src:o.src,kept:o.kept,changed:o.changed});cGroup.add(new T.Mesh(o.geometry,m.material));}

 const stairs=gate.getObjectByName('城外取付け・外側階段'),b1=gate.getObjectByName('B1・門前水平踊り場');
 if(!stairs||!b1)throw Error('stair names unavailable');
 Object.assign(window.archive,{counts:{gate:count(gate),tower:count(tower)+1,base:count(base)},named:{stairs:stairs.geometry.attributes.position.count,b1:b1.geometry.attributes.position.count},transforms,gr,wr,seam,towerClipping:{src:towerClipping.src,kept:towerClipping.kept,changed:towerClipping.changed},clippedBase});
 westReady=true;
   })().finally(()=>{westPromise=null});
   return westPromise;
 }
 let trialGround, currentA, pendingA, honmaruMesh, ninoMesh, overviewMesh, seamBefore, seamAfter, pendingSeam, seamOn=false, showA=false;
 const seamButton=document.querySelector('#seam-mode');
 setupR8({T,scene,loadGLB:sceneFile,draw,camera,controls,go,views,getView:()=>activeView});
 const extra=r6Layers({T,scene,go,draw,views,loadGLB:sceneFile,setBaseSuppressed:hidden=>{
   if(overviewMesh&&(activeView==='whole'||extra.isOverview(activeView)))overviewMesh.visible=!hidden;
 }});
 async function ensureA(){
   if(currentA)return currentA;
   if(!pendingA)pendingA=(async()=>{const originalA=(await L.loadAsync('./assets/current-A.glb')).scene;
      if(count(originalA)!==1||!originalA.getObjectByName('A_castle_current'))throw Error('現況Aの照合に失敗');
      originalA.traverse(o=>{if(o.isMesh)o.material=material('#abb592');});
      originalA.visible=false;scene.add(originalA);currentA=originalA;return originalA;
   })().finally(()=>{pendingA=null;});
   return pendingA;
 }
 const noteWest='参考C。未受入の矩形境界が残ります。';
 const layerState=()=>{const onSeam=activeView==='seam',onHonmaru=activeView==='honmaru',onNino=['ninomaru','nino-low'].includes(activeView),onWhole=activeView==='whole'||extra.isOverview(activeView);
   cGroup.visible=westReady&&isWest(activeView)&&!showA&&!onSeam&&!onHonmaru&&!onNino&&!onWhole;
   if(currentA)currentA.visible=showA&&!onSeam&&!onNino&&!onWhole;
   if(honmaruMesh)honmaruMesh.visible=onHonmaru&&!showA;
   if(ninoMesh)ninoMesh.visible=onNino;
   if(overviewMesh)overviewMesh.visible=onWhole;extra.setView(activeView,!!overviewMesh,showA);
   if(seamBefore)seamBefore.visible=onSeam&&!seamOn;
   if(seamAfter)seamAfter.visible=onSeam&&seamOn;
   aSwitch.hidden=onSeam||onWhole||onNino;
   comparison.hidden=!westReady||showA||onSeam||onHonmaru||onNino||onWhole;
   seamButton.hidden=!onSeam;draw();
   statusLayer.textContent=onSeam?(seamOn?'局所接合・試験後':'局所接合・試験前'):onWhole?'現況A・表示範囲':onNino?'二ノ丸周辺・現況1m':showA?'現況A・固定':onHonmaru?'本丸・現況1m抜粋':'参考C・検証版';
 };
 switchView=id=>{
   layerState();
   if(isWest(id)&&!showA&&!westReady){
     note.textContent='西側の詳細模型を読み込んでいます。全景にはいつでも戻れます。';
     ensureWest().then(()=>{if(isWest(activeView)){layerState();note.textContent=noteWest;}}).catch(()=>{
       if(isWest(activeView)){go('whole'); note.textContent='西側の詳細模型を読めません。城域全景に戻りました。再選択すると再試行します。';}
     });
     return;
   }
   if(extra.isOverview(id)){note.textContent=extra.description(id);return;}

   note.textContent=id==='seam'?'比較用の局所試験です。広域接合を承認したものではありません。':id==='whole'?'現況地形を同じ座標で表示。地名は位置の目安、境界や旧道は未確定です。':['ninomaru','nino-low'].includes(id)?'R5で二ノ丸方面と呼んだ旧表示窓です。実際の二ノ丸は追加した観察地点を参照。':showA?'現況地形のみ。建物・造成は非表示。':id==='honmaru'?'R5で本丸方面と呼んだ旧表示窓です。実際の本丸は追加した観察地点を参照。':noteWest;
 };
 const comparison=document.querySelector('#cover-mode');
 comparison.addEventListener('click', async () => {
   comparison.disabled=true;
   try {
     const enabled=comparison.getAttribute('aria-pressed')!=='true';
     if(enabled&&!trialGround){
       const trial=(await L.loadAsync('./assets/gate-B1-cut-test.glb')).scene;
       if(count(trial)!==59)throw Error('切土試験GLBの内容が不一致');
       trialGround=selectGround(trial);
       G.parent.add(trialGround);
       trialGround.visible=false;
     }
     G.visible=!enabled;
     if(trialGround)trialGround.visible=enabled;
     comparison.setAttribute('aria-pressed',String(enabled));
     comparison.textContent=enabled?'B1切土中 → 元に戻す':'B1切土を比較';
     note.textContent=enabled?'B1の局所切土（試験・未採用）。外周の段差、支持・排水は未解決。':'元のR2地表。外周の矩形接合は不採用。歩行経路の証明ではありません。';
     window.archive.comparison=enabled?'local-cut':'original';
   }catch(e){
     G.visible=true;
     if(trialGround)trialGround.visible=false;
     comparison.setAttribute('aria-pressed','false');
     comparison.textContent='B1切土を比較';
     note.textContent='切土試験モデルの読込に失敗。元の地表を表示しています。';
     window.archive.comparison='original';
   }finally{comparison.disabled=false;draw();}
 });
 comparison.disabled=false;
 const aSwitch=document.querySelector('#terrain-mode');

 aSwitch.addEventListener('click',async()=>{
   aSwitch.disabled=true;
   try {
     const show=aSwitch.getAttribute('aria-pressed')!=='true';
     if(show)await ensureA();
     showA=show;if(!show&&isWest(activeView))await ensureWest();layerState();
     aSwitch.setAttribute('aria-pressed',String(show));aSwitch.textContent=show?'現況Aを表示中 → 参考C':'現況Aを表示';
     window.archive.layer=show?'A':'C';
     note.textContent=show?'現況Aの固定地形。参考模型・切土は表示していません。':activeView==='honmaru'?'本丸の現況1m抜粋に戻りました。歴史推定地表は未確定です。':'参考Cに戻りました。B1切土と広域の接合は未受入。';
   } catch(e){note.textContent='現況Aを読み込めません。参考Cを表示しています。';}
   finally{aSwitch.disabled=false;}
 });aSwitch.disabled=false;
 window.archive={view:activeView,layer:'C',comparison:'original',cameraState};
 note.textContent='城域の現況地形を読み込み中。';draw();
 const cfg=await configPromise;
 if(cfg.unavailable){note.textContent='追加層の目録を読めません。既存西側の参考Cを表示します。';window.archive.extras='unavailable';await ensureWest();go('all');return;}
 const failures=[];
 await extra.load();
 document.dispatchEvent(new Event('yama-catalog-ready'));
 function cameraConfig(q){if(!Array.isArray(q)||q.length!==2||q.some(v=>!Array.isArray(v)||v.length!==3||v.some(a=>!Number.isFinite(a))))throw Error('invalid camera');return q;}
 async function sceneFile(f){if(typeof f!=='string'||!/^[-a-zA-Z0-9_.]+[.]glb$/.test(f))throw Error('invalid filename');const g=(await L.loadAsync('./assets/'+f)).scene;if(count(g)<1)throw Error('empty GLB');g.visible=false;return g;}
 await Promise.all([
   (async()=>{if(!cfg.honmaru)return;try{
     const h=cfg.honmaru,cam=cameraConfig(h.camera),overview=cameraConfig(h.overview);
     honmaruMesh=await sceneFile(h.file);scene.add(honmaruMesh);
     views.honmaru=cam;layerState();
     for(const id of ['honmaru'])document.querySelector('[data-view='+id+']').disabled=false;
     window.archive.honmaru={count:count(honmaruMesh),file:h.file,source:h.source??null};
   }catch{failures.push('本丸');}})(),
   (async()=>{try{
     const h=cfg.overview;
     let cam=cameraConfig(h.camera),file=h.file;
     try{overviewMesh=await sceneFile(file);}
     catch(err){if(!h.fallback)throw err; file=h.fallback;cam=cameraConfig(h.fallbackCamera);overviewMesh=await sceneFile(file);failures.push('R6広域地形（R5範囲で表示）');}
     views.whole=cam;scene.add(overviewMesh);if(activeView==='whole')go('whole');layerState();
     document.querySelector('[data-view=whole]').disabled=false;
     window.archive.overview={file,count:count(overviewMesh)}; if(activeView==='whole')switchView('whole');
   }catch{failures.push('城域全景');}})(),
   (async()=>{try{
     const h=cfg.ninomaru,cam=cameraConfig(h.camera),low=cameraConfig(h.low);
     ninoMesh=await sceneFile(h.file);views.ninomaru=cam;views['nino-low']=low;
     scene.add(ninoMesh);layerState();
     for(const id of ['ninomaru','nino-low'])document.querySelector('[data-view='+id+']').disabled=false;
     window.archive.ninomaru={file:h.file,count:count(ninoMesh)};
   }catch{failures.push('二ノ丸');}})(),
   (async()=>{if(!cfg.seam)return;try{
     const h=cfg.seam,cam=cameraConfig(h.camera);
     views.seam=cam;
     document.querySelector('[data-view=seam]').addEventListener('click',async()=>{
       if(seamBefore||pendingSeam)return;
       pendingSeam=Promise.all([sceneFile(h.before),sceneFile(h.after)]);
       try{[seamBefore,seamAfter]=await pendingSeam;scene.add(seamBefore,seamAfter);if(activeView==='seam')layerState();}
       catch{if(activeView==='seam'){go('whole');note.textContent='接合比較を読めません。城域全景を表示しています。';}}
       finally{pendingSeam=null;}
     });
     document.querySelector('[data-view=seam]').disabled=false;
     seamButton.disabled=false;
     seamButton.onclick=()=>{seamOn=!seamOn;seamButton.setAttribute('aria-pressed',String(seamOn));seamButton.textContent=seamOn?'接合試験前に戻す':'接合試験後を表示';layerState();window.archive.seamMode=seamOn?'trial':'before';};
     window.archive.seamMode='before';
   }catch{failures.push('接合比較');}})()
 ]);
 if(!overviewMesh&&activeView==='whole')go('all');
 if(failures.length)note.textContent=failures.join('・')+'の追加層を読めません。読み込める既存模型を表示します。';
 document.querySelector('#version').textContent='R8.1 隔離試作 / 2026-12-10';
 window.archive.extras=failures.length?'partial':'loaded';
}
run().catch(e=>{console.error(e);note.textContent='読み込み失敗：'+e.message;window.failed=String(e);retry.hidden=false;});

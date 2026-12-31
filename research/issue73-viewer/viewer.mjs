import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {createGlbAssembler} from './castle/assembly/stage4a/glb-scene.mjs';

const el=id=>document.getElementById(id);
const [model,terrain,pose,view,part,marks,fences]=['model','terrain','pose','view','part','marks','fences'].map(el);
const diagnostics={status:'loading',displayOnly:true};
window.y73=diagnostics;
const viewport=el('viewport'), v=(x,y,z)=>new THREE.Vector3(x,y,z);
const scene=new THREE.Scene();
scene.background=new THREE.Color('#a5b7a9');
const camera=new THREE.PerspectiveCamera(44,1,.015,120);
const loader=new GLTFLoader();
const lights=new THREE.HemisphereLight('#fff7df','#534035',2.45);
const sun=new THREE.DirectionalLight('#fff1cd',2);
sun.position.set(-6,12,-7);scene.add(lights,sun);
const shapes=new THREE.Group(), surfaces=new THREE.Group(), guide=new THREE.Group();
scene.add(surfaces,shapes,guide);
const colors={A:'#728267',C:'#b19462'};
const names={C:'既存推定C',D2:'D2 · 4,600 mm',D4200:'D4200 · 4,200 mm',fence:'木柵・簡易木戸',lock:'木戸固定機構',bay:'一間架構'};
const poses={closed:'閉鎖',left:'左開 90°',right:'右開 90°',both:'両開 90°',intermediate:'両開 45°（離散姿勢）',asymmetric:'左30° / 右60°（離散姿勢）',unlocked:'閉鎖・解除',partial:'挿入 70 mm',locked:'固定 140 mm',open:'解除・開放 90°'};
const isGate=k=>k==='D2'||k==='D4200', isPeripheral=k=>['fence','lock','bay'].includes(k);
const groups={post:'門柱',boards:'扉板',rails:'横桟',hinge:'軸・軸受',lintel:'上部横架材',foot:'柱脚台',base:'仮基礎'};
const scopeText={
 C:'既存の推定景観です。供給部品ではなく、元の固定GLBをそのまま表示します。この門の姿勢・高さ・所在地は史実未確定です。',
 D2:'第3便の部品。4,600 mm柱芯のまま、推定Cと同じ門中心を基準に、平行移動・座標軸回転のみで置きます。',
 D4200:'第7便公開供給版。柱芯だけでなく内端の板・横桟・梁が異なります。4,200 mmは推定Cに合わせた比較寸法です。',
 fence:'第4便の木柵と簡易木戸。左右の柵はこの木戸の接続先であり、西木戸口の門柱との接続を示しません。',
 lock:'第5便の閂・案内・受け・戸当たりは簡易木戸用。切替は公認の固定姿勢で、西木戸口への直結・設置は未確定です。',
 bay:'第6便の17部材。西櫓等に使える参考構成ですが、西櫓の位置・寸法・形式は未確定です。'
};
function setStatus(kind,msg){diagnostics.status=kind;el('status').dataset.state=kind;el('status').textContent=msg;}
const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
async function bytes(path,info){
 const r=await fetch('./'+path); if(!r.ok)throw Error(path+' HTTP '+r.status);
 const b=await r.arrayBuffer();
 if(info&&(b.byteLength!==info.sizeBytes||await hash(b)!==info.sha256))throw Error('固定データ不一致: '+path);
 return b;
}
const decode=b=>JSON.parse(new TextDecoder().decode(b));
let cfg,renderer,orbit,cGate,ground,analysis=null,epoch=0;
const factories={}, cache=new Map();

function extract(node,accept){
 const group=new THREE.Group();
 node.updateMatrixWorld(true);
 node.traverse(m=>{if(!m.isMesh||!accept(m))return;
  const o=m.clone(false);o.matrixAutoUpdate=false;o.matrix.copy(m.matrixWorld);group.add(o);});
 return group;
}
const mName=m=>m.userData.name??m.name;
function inside(bounds,e,n){return e>bounds[0]&&e<bounds[2]&&n>bounds[1]&&n<bounds[3];}
const scopeRadius=13;
function terrainMesh(collection,kind){
 const out=[], tmp=v(0,0,0);
 for(const [node,accept,skip] of collection){
  node.updateMatrixWorld(true);
  node.traverse(m=>{
   if(!m.isMesh||!accept(m))return;
   const attr=m.geometry.getAttribute('position'),ind=m.geometry.index;
   const verts=Array.from({length:attr.count},(_,i)=>tmp.fromBufferAttribute(attr,i).applyMatrix4(m.matrixWorld).clone());
   const at=i=>verts[ind?ind.getX(i):i];
   for(let i=0;i+2<(ind?.count??verts.length);i+=3){
    const tri=[at(i),at(i+1),at(i+2)];
    const e=(tri[0].x+tri[1].x+tri[2].x)/3,n=-(tri[0].z+tri[1].z+tri[2].z)/3;
    if(skip(m,e,n))continue;
    if(['x','z'].some((k)=>tri.every(p=>p[k]>cfg.origin[k==='x'?0:2]+scopeRadius)||tri.every(p=>p[k]<cfg.origin[k==='x'?0:2]-scopeRadius)))continue;
    for(const p of tri)out.push(p.x-cfg.origin[0],p.y-cfg.origin[1],p.z-cfg.origin[2]);
   }
  });
 }
 if(!out.length)throw Error('地表メッシュ欠損 '+kind);
 const geometry=new THREE.BufferGeometry();
 geometry.setAttribute('position',new THREE.Float32BufferAttribute(out,3));geometry.computeVertexNormals();
 const mat=new THREE.MeshStandardMaterial({color:colors[kind],side:THREE.DoubleSide,roughness:.98});
 return new THREE.Mesh(geometry,mat);
}
const moving=(id)=>/^[LR]-(?:B0[1-6]|R0[12]|pin-[01])$/.test(id);
function adjustMid(context,k,angles) {
 const pivot=k==='D4200'?1.8:2;
 for(const [id,g] of context.instances)if(moving(id)){
  const s=id.startsWith('L')?1:-1, q=s*Math.PI*angles[s===1?0:1]/180;
  const pivotScene=v(-s*pivot,0,-.2);
  g.position.sub(pivotScene).applyAxisAngle(v(0,1,0),q).add(pivotScene);
  g.rotation.y+=q;
 }
 context.group.updateMatrixWorld(true);
 // Only fixed connection anchors (including coincident vertical pivot points)
 // are drawn from the reviewed closed solution. No safety conclusion is made.
}
async function assembly(k,p){
 const key=k+'/'+p;
 if(!cache.has(key)){
  const pack=cfg.packs[k];
  const angles={intermediate:[45,45],asymmetric:[30,60]}[p];
  const req=pack.poses[angles?'closed':p];
  if(!req)throw Error('未対応の姿勢: '+key);
  if(!factories[k])factories[k]=createGlbAssembler({THREE,GLTFLoader,catalog:pack.catalog,root:new URL('./castle/',location.href)});
  const context=await factories[k].prepare(req);
  if(angles)adjustMid(context,k,angles);
  if(isGate(k)){
   context.group.rotation.y=-Math.PI/2;
   context.group.position.set(-.2,0,0);
  }
  for(const g of context.instances.values())g.userData.originalVisible=true;
  cache.set(key,context);
 }
 return cache.get(key);
}
function metric(label,val){const a=document.createElement('dt'),b=document.createElement('dd');a.textContent=label;b.textContent=val;el('metrics').append(a,b);}
function partKind(n) {
 if(/-post$|\.post\.|\.cap\./.test(n))return 'post';
 if(/-B0|\.door\.[01]\.[0-5]$/.test(n))return 'boards';
 if(/-R0|\.door\.rail/.test(n))return 'rails';
 if(/-(?:pin|bearing)-/.test(n))return 'hinge';
 if(/lintel|crossbeam/.test(n))return 'lintel';
 if(/-foot$/.test(n))return 'foot';
 if(/-base$/.test(n))return 'base';
 return '';
}
function updateOptions(k,resetPose) {
 const choices=k==='C'?['closed']:k==='lock'?['unlocked','partial','locked','open']:isGate(k)?['closed','left','right','both','intermediate','asymmetric']:['closed'];
 const prev=resetPose?'':pose.value;
 pose.replaceChildren(...choices.map(p=>new Option(k==='C'?'既存の固定姿勢（扉の向きは±約11.5°）':poses[p],p)));
 pose.value=choices.includes(prev)?prev:choices[0];pose.disabled=choices.length<2;
 terrain.disabled=isPeripheral(k);fences.disabled=k!=='D4200';
}
function cameraView(mode,k){
 const p={front:[-10,4.2,4.5],side:[1.9,3.6,-10],top:[.1,12,0],eye:[-5.3,1.65,1.7],detail:[-3.5,.7,-3.05]};
 const t={front:[0,1.2,0],side:[0,1,0],top:[0,.6,0],eye:[0,1.3,0],detail:[0,0,-2.05]};
 const support=terrain.value==='A'&&!isPeripheral(k)?-3.4:0;
 camera.position.fromArray(p[mode]);orbit.target.fromArray(t[mode]);
 if(mode==='eye'){camera.position.y+=support;orbit.target.y+=support;}
 if(isPeripheral(k)&&mode==='front')camera.position.set(8,4,10);
 if(isPeripheral(k)&&mode==='detail')orbit.target.set(0,0,0);
 camera.up.set(0,1,0);camera.lookAt(orbit.target);orbit.update();
}
let liveC,livePack;
const world=(p)=>v(...p).sub(v(...cfg.origin));
const markerSphere=new THREE.SphereGeometry(.047,9,6);
const portMaterial=new THREE.MeshBasicMaterial({color:'#ffcd70',depthTest:false});
const collisionMaterial=new THREE.MeshBasicMaterial({color:'#ff5c62',depthTest:false});
function marker(at,kind){
 const m=new THREE.Mesh(markerSphere,kind==='port'?portMaterial:collisionMaterial);
 m.position.copy(at);m.renderOrder=3;guide.add(m);
}
function togglePart(){
 const val=part.value;
 if(liveC){for(const o of liveC.children)o.visible=val==='all'||partKind(mName(o))===val;}
 if(livePack){for(const [id,g] of livePack.instances)g.visible=val==='all'||(isPeripheral(model.value)?id:partKind(id))===val;}
 draw();
}
function analysisRows(k,p,s){
 const rows=analysis?.models?.[k]?.poses?.[p]?.surface?.[s];
 return rows&&Object.entries(rows).filter(([,v])=>Number.isFinite(v?.under_min_m))||[];
}
function clearances(k,p,s){
 const rows=analysisRows(k,p,s);
 if(!rows.length)return;
 const leaf=analysis?.leaf_metrics?.[k]?.[p]?.[s];
 if(leaf)for(const [id,r] of Object.entries(leaf)){
   if(!Number.isFinite(r?.gap_mm))continue;
   metric((id==='L'?'左':'右')+'扉板の最小離隔（標本）',r.gap_mm.toFixed(1)+' mm');
 }
 for(const [id,r] of rows.filter(([id])=>/-base$/.test(id)))metric(id+' 仮基礎下面（標本）',(r.under_min_m*1000).toFixed(1)+' 〜 '+(r.under_max_m*1000).toFixed(1)+' mm');
 for(const [,r] of rows.filter(([,r])=>r.under_min_m<0))if(Array.isArray(r.worst_point_web)&&r.worst_point_web.every(Number.isFinite))marker(world(r.worst_point_web),'collision');
}
function draw(){if(renderer){renderer.render(scene,camera);diagnostics.draws=(diagnostics.draws??0)+1;}}
window.y73Probe=()=>{
 if(!renderer)return null;
 const gl=renderer.getContext(), x=Math.floor(gl.drawingBufferWidth/2),y=Math.floor(gl.drawingBufferHeight/2), pixel=new Uint8Array(4);
 gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
 return {center:[...pixel],visibleMeshes:shapes.children.flatMap(o=>{const result=[];o.traverseVisible(n=>{if(n.isMesh)result.push(n.name);});return result;}).length};
};
function size(){const w=viewport.clientWidth,h=viewport.clientHeight;camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);draw();}
async function show(reframe) {
 const now=++epoch,k=model.value,s=terrain.value,p=pose.value;
 const oldPart=part.value;
 setStatus('loading','比較模型を切り替えています…');
 try {
  const pack=k==='C'?null:await assembly(k,p);
  const fencePose=k==='D4200'?fences.value:'none';
  const trial=fencePose==='none'?null:await assembly('fence',fencePose);
  if(trial){trial.group.rotation.y=-Math.PI/2;trial.group.position.set(-.2,0,0);}
  if(now!==epoch)return;
  shapes.clear();surfaces.clear();guide.clear();
  liveC=k==='C'?cGate:null;livePack=pack;
  if(!isPeripheral(k)&&s!=='none')surfaces.add(ground[s]);
  if(liveC)shapes.add(liveC); else shapes.add(pack.group);
  if(trial)shapes.add(trial.group);
  shapes.updateMatrixWorld(true);
  if(pack)for(const {point} of pack.connectionRows){
    marker(v(...point).applyMatrix4(pack.group.matrixWorld),'port');
  }
  el('title').textContent=names[k];el('summary').textContent=scopeText[k];el('metrics').replaceChildren();
  if(!isPeripheral(k)){metric('比較基準高','548.660 m（既存推定C・門中心）');metric('柱芯',k==='D2'?'4,600 mm':'4,200 mm');metric('地表',s==='none'?'非表示':s==='A'?'現況Aの配信用三角形面':'推定Cの配信用三角形面');}
  if(pack&&isGate(k))metric('配置部材と接続点',pack.instances.size+' 配置 / '+pack.connectionRows.length+' 接続');
  if(!isPeripheral(k)&&s!=='none'){
   if(!analysisRows(k,p,s).length)metric('地表離隔','この組合せの計測点は未収録');
   else clearances(k,p,s);
  }
  if(trial)metric('木柵比較',fencePose==='abutment'?'左右各1区画、柱から水平50 mm。固定構造との体積交差0、基礎と柵に境界接触2組。動く扉との干渉は未検証。接続なし。':'左右各1区画、柱から水平300 mm。固定構造との接触なし。動く扉との干渉は未検証。接続なし。地面に合わせる加工なし。');
  if(isPeripheral(k))metric('配置','地形から分離した部品確認');
  const options=isPeripheral(k)?[...pack.instances.keys()].map(id=>new Option(id,id)):
   Object.entries(groups).filter(([id])=>k!=='C'||!['hinge','foot','base'].includes(id)).map(([id,n])=>new Option(n,id));
  part.replaceChildren(new Option('組立全体','all'),...options);part.value=options.some(x=>x.value===oldPart)?oldPart:'all';
  guide.visible=marks.checked;
  if(reframe)cameraView(view.value,k);
  togglePart();
  let count=0;shapes.traverse(o=>{if(o.isMesh)count++;});
  Object.assign(diagnostics,{model:k,terrain:isPeripheral(k)?'none':s,pose:p,meshes:count,connections:pack?.connectionRows.length??null,marks:guide.children.length,view:view.value,trialFence:fencePose,measured:analysisRows(k,p,s).length});
  setStatus('ready',names[k]+' / '+(k==='C'?'固定GLB':poses[p])+' / 検証表示（掲載点のみ）');
 }catch(error){if(now===epoch)setStatus('error',error.message);console.error(error);}
}
async function initialize(){
 try{
  cfg=decode(await bytes('config.json'));
  const [a,b,i,j,w,inner,m]=await Promise.all([
    ...['castle.glb','phase3b.glb','phase3i.glb','phase3i-inner.glb','phase3b.json','phase3c.json'].map(f=>bytes('terrain/'+f,cfg.assets['terrain/'+f])),
    cfg.hasAnalysis?bytes('analysis.json',cfg.assets['analysis.json']):null
  ]);
  if(m)analysis=decode(m);
  const [base,west,line,insideLine]=await Promise.all([a,b,i,j].map(b=>loader.parseAsync(b,'')));
  const wb=decode(w).bounds, ib=decode(inner).bounds;
  const terrainNode=o=>o.userData.surface===true;
  cGate=extract(west.scene,x=>mName(x).startsWith('wb-gate.gate.'));
  if(cGate.children.length!==21)throw Error('推定C門のノード数不一致: '+cGate.children.length);
  cGate.position.set(...cfg.origin.map(x=>-x));
  ground={
   A:terrainMesh([[base.scene,()=>true,()=>false]],'A'),
   C:terrainMesh([[line.scene,()=>true,(mesh,e,n)=>mName(mesh)==='nm-context'&&inside(wb,e,n)||mName(mesh)==='nm-transition'&&inside(ib,e,n)],
      [west.scene,terrainNode,(_mesh,e,n)=>inside(ib,e,n)],[insideLine.scene,terrainNode,()=>false]],'C')
  };
  renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));
  renderer.outputColorSpace=THREE.SRGBColorSpace;
  viewport.append(renderer.domElement);
  orbit=new OrbitControls(camera,renderer.domElement);orbit.maxDistance=40;orbit.minDistance=.6;orbit.addEventListener('change',draw);
  new ResizeObserver(size).observe(viewport);size();
  el('fixed').textContent='山中城 '+cfg.yamanaka.commit+' ｜ 城郭パーツ '+cfg.castle.commit;
  updateOptions(model.value,true);
  model.addEventListener('change',()=>{updateOptions(model.value,true);part.value='all';void show(true);});
  terrain.addEventListener('change',()=>void show(true));pose.addEventListener('change',()=>void show(false));
  view.addEventListener('change',()=>{diagnostics.view=view.value;cameraView(view.value,model.value);draw();});
  part.addEventListener('change',togglePart);
  fences.addEventListener('change',()=>void show(false));
  marks.addEventListener('change',()=>{guide.visible=marks.checked;draw();});
  await show(true);
 }catch(error){setStatus('error',error.message);console.error(error);}
}
void initialize();

import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {E,N,H,castle,castleTree,yamanaka,manifestLock,frontStation,instancePoint} from './geometry.mjs';
const el=id=>document.getElementById(id);
const canvas=el('diagram'),ctx=canvas.getContext('2d');
const start=performance.now(), loadBytes={};
const v=a=>new THREE.Vector3(...a);
const origin=v([E,H,-N]);
const model=el('model'),view=el('view'),pose=el('pose'),surface=el('terrain');
const state={status:'loading',draws:[]};
window.gateCompare=state;
const loader=new GLTFLoader();
async function get(url,digest,size) {
  const response=await fetch(url);
  if(!response.ok) throw Error('取得できません: '+url+' / '+response.status);
  const bytes=await response.arrayBuffer();
  loadBytes[url]=bytes.byteLength;
  if(digest){
    const sum=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
    if(sum!==digest||size!==bytes.byteLength) throw Error('固定版と不一致: '+url);
  }
  return bytes;
}
const glb=async(url,info)=>loader.parseAsync(await get(url,info.sha256,info.sizeBytes),new URL('.',new URL(url,location.href)).href);
function extract(scene,take,map=(p)=>p,crop=false,visible=()=>true){
  scene.updateMatrixWorld(true);
  const out=[], vec=new THREE.Vector3();
  scene.traverse(mesh=>{
    if(!mesh.isMesh||!take(mesh))return;
    const attr=mesh.geometry.getAttribute('position'), index=mesh.geometry.index;
    const pos=Array.from({length:attr.count},(_,i)=>{
      vec.fromBufferAttribute(attr,i).applyMatrix4(mesh.matrixWorld);
      return v(map(vec.toArray())).sub(origin);
    });
    const at=i=>pos[index?index.getX(i):i];
    for(let i=0;i+2<(index?.count??pos.length);i+=3){
      const a=at(i),b=at(i+1),c=at(i+2);
      if(!visible(mesh,a,b,c))continue;
      if(crop&&['x','z'].some(k=>Math.min(a[k],b[k],c[k])>5||Math.max(a[k],b[k],c[k])< -5))continue;
      const n=b.clone().sub(a).cross(c.clone().sub(a)).normalize();
      out.push([a,b,c,Math.abs(n.dot(v([-.48,.78,.4])))]);
    }
  });
  return out;
}
const name=m=>m.userData.name??m.name;
const gate=m=>name(m).startsWith('wb-gate.gate.');
const surfaceMesh=m=>m.userData.surface===true;
const inside=(bounds,a,b,c)=>{
  const e=E+(a.x+b.x+c.x)/3,n=N-(a.z+b.z+c.z)/3;
  return e>bounds[0]&&e<bounds[2]&&n>bounds[1]&&n<bounds[3];
};
const colors={c:[246,180,99],d2:[91,199,224],ground:[86,109,96]};
function cameraFor(aspect,mode){
  let camera;
  const target=v([0,1.48,0]);
  const at={front:[-10,2.4,0],back:[10,2.4,0],side:[0,2.4,-10],top:[0,13,0],footL:[-3,.7,-3.6],footR:[-3,.7,3.6]};
  if(mode==='station'){
    camera=new THREE.PerspectiveCamera(frontStation.fov,aspect,.2,35);
    camera.position.copy(v(frontStation.eye).sub(origin));
    target.copy(v(frontStation.target).sub(origin));
  }else{
    let size=mode.startsWith('foot') ? Math.max(1.3,1.05*aspect) : mode==='top' ? Math.max(6.9,6.1*aspect) : Math.max(6.9,4.55*aspect);
    if(mode.startsWith('foot'))target.set(0,-.08,mode==='footL'?-2.3:2.3);
    if(mode==='top')target.set(0,0,0);
    camera=new THREE.OrthographicCamera(-size/2,size/2,size/2/aspect,-size/2/aspect,.05,40);
    if(mode==='top') camera.up.set(0,0,-1);
    camera.position.copy(v(at[mode]));
  }
  camera.lookAt(target);
  camera.updateMatrixWorld(true);
  return camera;
}
function draw(){
  if(state.status!=='ready')return;
  const t=performance.now(),width=canvas.clientWidth,height=canvas.clientHeight,dpr=Math.min(devicePixelRatio,2);
  canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
  ctx.setTransform(dpr,0,0,dpr,0,0);
  const gradient=ctx.createLinearGradient(0,0,0,height);
  gradient.addColorStop(0,'#152b37');gradient.addColorStop(1,'#0d1920');
  ctx.fillStyle=gradient;ctx.fillRect(0,0,width,height);
  const camera=cameraFor(width/height,view.value);
  const list=[];
  const append=(faces,kind)=>{
    for(const [a,b,c,shade] of faces){
      const points=[a,b,c].map(p=>p.clone().project(camera));
      if(points.some(p=>p.z< -1)||['x','y'].some(k=>points.every(p=>p[k]<-1)||points.every(p=>p[k]>1)))continue;
      list.push({points,kind,shade,depth:(points[0].z+points[1].z+points[2].z)/3});
    }
  };
  if(surface.checked)append(state.models.ground,'ground');
  if(model.value!=='d2')append(state.models.c,'c');
  if(model.value!=='c')append(state.models.d2[pose.value],'d2');
  list.sort((a,b)=>b.depth-a.depth);
  const counts={ground:0,c:0,d2:0};
  for(const {points,kind,shade} of list){
    counts[kind]++;
    const factor=.44+.52*shade, rgb=colors[kind].map(c=>Math.round(c*factor));
    ctx.beginPath();
    points.forEach(({x,y},i)=>ctx[i?'lineTo':'moveTo']((x+1)*width/2,(1-y)*height/2));
    ctx.closePath();
    const overlay=model.value==='both'&&kind!=='ground';
    ctx.fillStyle='rgba('+rgb.join(',')+','+(overlay?.46:1)+')';
    ctx.fill();
    ctx.lineWidth=.4;
    ctx.strokeStyle='rgba('+rgb.join(',')+','+(overlay?.78:1)+')';
    ctx.stroke();
  }
  if(model.value!=='d2'){ctx.fillStyle='#f8bf79';ctx.fillRect(13,14,10,10);ctx.font='12px system-ui';ctx.fillText('C / 4.2 m',29,23);}
  if(model.value!=='c'){ctx.fillStyle='#74d9f1';ctx.fillRect(13,31,10,10);ctx.font='12px system-ui';ctx.fillText('D2 / 4.6 m',29,40);}
  const ms=performance.now()-t;
  state.draws.push({model:model.value,view:view.value,pose:pose.value,surface:surface.checked,counts,ms});
  if(state.draws.length>200)state.draws.shift();
  const text=[model,view,pose].map(e=>e.selectedOptions[0].textContent);
  el('status').textContent=text.slice(0,model.value==='c'?2:3).join(' / ')+' · 検証用投影';
  canvas.setAttribute('aria-label',el('status').textContent);
}
async function main(){
  if(!ctx)throw Error('Canvas 2D を利用できません');
  const manifest=JSON.parse(new TextDecoder().decode(await get('./.local-assets/assembly.json',manifestLock.sha256,manifestLock.sizeBytes)));
  if(manifest.schema!==1||manifest.castle!==castle||manifest.castleTree!==castleTree||manifest.yamanaka!==yamanaka)throw Error('固定版の台帳ではありません');
  const all=await Promise.all([
    ...manifest.terrain.filter(a=>a.file.endsWith('.glb')).map(a=>glb('/data/'+a.file,a)),
    ...manifest.assets.map(a=>glb('./.local-assets/'+a.file,a)),
  ]);
  const [c,base,inner]=all.slice(0,3);
  const [westData,innerData]=await Promise.all(['phase3b.json','phase3c.json'].map(async file=>{
    const entry=manifest.terrain.find(a=>a.file===file);
    return JSON.parse(new TextDecoder().decode(await get('/data/'+file,entry.sha256,entry.sizeBytes)));
  }));
  const defs=new Map(manifest.assets.map((a,i)=>[a.id+':'+a.revision,all[i+3].scene]));
  const shapes={c:extract(c.scene,gate),ground:[...extract(base.scene,()=>true,p=>p,true,(m,a,b,c)=>!(name(m)==='nm-context'&&inside(westData.bounds,a,b,c))&&!(name(m)==='nm-transition'&&inside(innerData.bounds,a,b,c))),...extract(c.scene,surfaceMesh,p=>p,true,(_m,a,b,c)=>!inside(innerData.bounds,a,b,c)),...extract(inner.scene,surfaceMesh,p=>p,true)],d2:{}};
  if(!shapes.c.length||!shapes.ground.length)throw Error('対象メッシュがありません');
  for(const key of ['closed','left','right','both']){
    const {instances,connections}=manifest.variants[key];
    if(instances.length!==31||connections.length!==14)throw Error('組立数・接続数の不一致');
    shapes.d2[key]=instances.flatMap(instance=>{
      const scene=defs.get(instance.definition_id+':'+instance.revision);
      if(!scene)throw Error('部品版がありません: '+instance.id);
      return extract(scene,()=>true,p=>instancePoint(p,instance));
    });
  }
  el('versions').textContent='山中城 C: '+yamanaka+' / 供給 D2: '+castle+' / 供給 tree: '+castleTree;
  state.status='ready';state.models=shapes;state.load={ms:performance.now()-start,totalBytes:Object.values(loadBytes).reduce((a,b)=>a+b,0),loadBytes};
  for(const control of [model,view,surface,pose])control.addEventListener('change',()=>{pose.disabled=model.value==='c';draw();});
  new ResizeObserver(draw).observe(canvas);
  draw();
}
main().catch(error=>{
  state.status='error';
  el('status').textContent='描画を停止しました。準備手順と固定資料を確認してください。'+error.message;
});

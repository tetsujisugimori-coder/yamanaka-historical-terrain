import * as T from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {OrbitControls} from 'three/addons/controls/OrbitControls.js';import {createGlbAssembler} from '../castle/assembly/stage4a/glb-scene.mjs';
const $=s=>document.getElementById(s), vec=(...x)=>new T.Vector3(...x), L=new GLTFLoader();
const P=(e,n,h)=>vec(e,h-548.66,-n);
const viewport=$('canvas'), info=$('status');
const diag=window.nishiState={state:'loading',ground:'C',mode:'F4',camera:'overview'};
const S=new T.Scene();S.background=new T.Color('#a8bbad');S.fog=new T.FogExp2('#a8bbad',.003);
const C=new T.PerspectiveCamera(43,1,.035,420);
let R;
try { R=new T.WebGLRenderer({antialias:!matchMedia('(pointer:coarse)').matches}); }
catch(e){ info.textContent='この環境ではWebGLを起動できません。併配の比較画像・断面図をご覧ください。';diag.state='no-webgl';throw e; }
R.setPixelRatio(Math.min(devicePixelRatio,1.5));viewport.append(R.domElement);
const O=new OrbitControls(C,R.domElement);O.enableDamping=true;O.maxDistance=235;O.minDistance=.6;O.maxPolarAngle=Math.PI*.52;
S.add(new T.HemisphereLight('#fff1d2','#5b4b39',2.3));const sun=new T.DirectionalLight('#ffe8bd',2.1);sun.position.set(-130,110,30);S.add(sun);
let data,M,asset,gates,tower,skin,range,route,groundLayer,patch,posts,opening;
const group=()=>{const g=new T.Group;S.add(g);return g;};
const src=async path=>{const r=await fetch(path);if(!r.ok)throw new Error('HTTP '+r.status+' '+path);return r};
const buf=async (path,expected)=>{const b=await (await src(path)).arrayBuffer();if(expected){const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');if(h!==expected)throw new Error('SHA-256不一致 '+path)}return b};
const glb=async (p,h)=>(await L.parseAsync(await buf(p,h),'')).scene;
const material=(color,other={})=>new T.MeshStandardMaterial({color,roughness:.86,side:T.DoubleSide,...other});
function dims(x,y,z,w,h,d,m,g){const q=new T.Mesh(new T.BoxGeometry(w,h,d),m);q.position.set(x,y,z);g.add(q);return q}
function trace(coords,color,dash=.8,gap=.45) {const m=new T.LineDashedMaterial({color,dashSize:dash,gapSize:gap,depthTest:true});const q=new T.Line(new T.BufferGeometry().setFromPoints(coords),m);q.computeLineDistances();return q;}
function grid(g,z,predicate,color,paint=null){
 const [xs,ys]=[g.x,g.y],w=xs.length,h=ys.length;
 const xyz=[], cols=[], tris=[];
 const lo=Math.min(...z[0]);
 for(let j=0;j<h;j++){for(let i=0;i<w;i++){
  const k=j*w+i, q=P(xs[i],ys[j],z[j][i]);xyz.push(...q);
  const b=new T.Color(color);const f=paint?.[j]?.[i]??0;if(f)b.lerp(new T.Color(f>0?'#d69a58':'#8bb2c5'),.62);
  else b.multiplyScalar(.88+.11*Math.sin(xs[i]*.12+ys[j]*.05)+.08*Math.cos(z[j][i]*.52)); cols.push(b.r,b.g,b.b);
  if(i&&j&&(!predicate||predicate(xs[i],ys[j])))tris.push(k-w-1,k-w,k,k-w-1,k,k-1);
 }}
 const b=new T.BufferGeometry();b.setAttribute('position',new T.Float32BufferAttribute(xyz,3));b.setAttribute('color',new T.Float32BufferAttribute(cols,3));b.setIndex(tris);b.computeVertexNormals();
 return new T.Mesh(b,material('#ffffff',{vertexColors:true}));
}
function poseCamera(k){
 const x=data.center[0],y=data.center[1],z=data.adoptElevation; const t=P(x,y,z+2.5);
 let a,b;
 if(k==='overview'){a=P(-210,-82,625); b=P(-161,-22,552);}
 if(k==='tower'){a=P(x-9.8,y-9.5,z+7.2);b=P(x,y-.8,z+3.25);}
 if(k==='base'){a=P(x-3.7,y-3.7,z+1.1);b=P(x,y,z+.8);}
 if(k==='walk'){const p=data.path[0];a=P(p[0],p[1],p[2]+1.55);b=P(x,y,z+2);}
 if(k==='entry'){a=P(x,y-5.4,z+4.2);b=P(x,y,z+3.6);}
 C.position.copy(a);O.target.copy(b);O.update();diag.camera=k;
}
function envelope(g){
 const plaster=material('#b9ae90',{transparent:true,opacity:.28,depthWrite:false});
 for(const q of [[1.05,0,.025,2.1],[-1.05,0,.025,2.1],[0,-1.05,2.1,.025],[-.825,1.05,.45,.025],[.825,1.05,.45,.025]])dims(q[0],4.53,q[1],q[2],2.4,q[3],plaster,g);
}
const modes=['F1','F2','F3','F4'];
const names={F1:'F1・切土主体',F2:'F2・盛土主体',F3:'F3・切盛併用',F4:'F4・柱脚側で調整（暫定）'};
function profile(m){
 const {x,z0,z1}=m.profile;const a=Math.min(...z0,...z1)-.15,b=Math.max(...z0,...z1)+.15;
 const proj=(v)=>v.map((h,i)=>[38+654*i/(x.length-1),146-116*(h-a)/(b-a)].join(',')).join(' ');
 $('profile').innerHTML='<svg role="img" aria-label="東西造成断面、灰は基準地表、朱色は比較面" viewBox="0 0 730 174"><path d="M38 19V146H692" stroke="#7a8d7e" fill="none"/><text x="55" y="22" fill="#e6dabc" font-size="13">南 → 北　基準地表 / 比較地表（m）</text><polyline points="'+proj(z0)+'" fill="none" stroke="#a5b9b2" stroke-width="4"/><polyline points="'+proj(z1)+'" fill="none" stroke="#f9ad78" stroke-width="2" stroke-dasharray="6,3"/><text x="43" y="166" fill="#e6dabc" font-size="12">'+a.toFixed(2)+'～'+b.toFixed(2)+' m</text></svg>';
}
function sync(){
 const k=$('foundation').value,base=$('ground').value, m=data.modes[k], useC=base==='C';
 diag.ground=base;diag.mode=k;
 groundLayer.C.visible=useC&&k==='F4';groundLayer.Cgrade.visible=useC&&k!=='F4';groundLayer.A.visible=!useC;
 for(const name of modes)patch[name].visible=name===k&&useC&&name!=='F4';
 const elevation=m.elevation;
 for(const g of [tower,skin,opening])g.position.copy(P(...data.center,elevation));
 opening.visible=k==='F4'&&useC;tower.visible=$('timber').checked;skin.visible=$('roof').checked;route.visible=$('route').checked;range.visible=$('range').checked;
 posts.clear();
 if(k==='F4'&&useC){for(const [e,n,base,wd] of m.feet){
  if(elevation-base>.003){const mid=P(e,n,(base+elevation)/2);dims(mid.x,mid.y,mid.z,wd,elevation-base,wd,material('#807365'),posts);}
 }}
 $('stats').replaceChildren(...Object.entries({'支持基準':elevation.toFixed(3)+' m（設計値）','柱芯・床高':'2.10 × 2.10 m ／ 3.30 m','切土／盛土':m.cut.toFixed(2)+' ／ '+m.fill.toFixed(2)+' m³','最大切／盛':m.maxCut.toFixed(2)+' ／ '+m.maxFill.toFixed(2)+' m','門からの連絡':'破線は比較線。連続通行は保証なし'}).flatMap(([k,v])=>{const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=k;dd.textContent=v;return[dt,dd]}));
 $('table').replaceChildren(...modes.map(k=>{const q=data.modes[k],tr=document.createElement('tr');for(const v of [names[k],q.cut.toFixed(2),q.fill.toFixed(2),q.area.toFixed(2)]){const td=document.createElement('td');td.textContent=v;tr.append(td)}return tr}));
 profile(m);info.textContent=(useC?'隔離試作｜':'現況に重ねた対照・支持判定対象外｜')+'指で回す・ピンチで拡大';
}
async function start(){
 try{
 const hash=await (await src('./assets.json')).json();data=await (await src('./scene-data.json')).json();
 const [conf,fd,terrain,fence,structure,envelopeRoof]=await Promise.all([
 (await src('../config.json')).json(),(await src('../proposal/c-fnd.json')).json(),glb('../approach/D3.glb',hash.D3),glb('../defense/C3.glb',hash.C3),glb('./roof-one.glb',hash.tower),glb('./roof-shape-proxy.glb',hash.roof)]);
 gates=group();gates.position.copy(P(-191,-35,548.66));
 const p=conf.packs.D4200;const b=createGlbAssembler({THREE:T,GLTFLoader,catalog:p.catalog,root:new URL('../castle/',location.href)});
 const result=await b.prepare(p.poses.both);const gate=result.group;gate.rotation.y=-Math.PI/2;gate.position.set(-.2,fd.gates.D4200.C1.shift_m,0);gates.add(gate,fence);
 terrain.traverse(x=>{if(x.isMesh){x.geometry.computeVertexNormals();x.material.polygonOffset=true;x.material.polygonOffsetFactor=-1;x.material.polygonOffsetUnits=-2;}});
 gates.add(terrain);
 const bb=new T.Box3().setFromObject(terrain); diag.gateTerrain=bb.min.toArray().concat(bb.max.toArray());
 const exclude=(x,y)=>!(x>bb.min.x-191+.45&&x<bb.max.x-191 && y>-bb.max.z-35+.45&&y<-bb.min.z-35);
 groundLayer={C:grid(data.regional,data.regional.C,exclude,'#8d9469'),Cgrade:grid(data.regional,data.regional.C,(x,y)=>exclude(x,y)&&!(x>data.center[0]-2&&x<=data.center[0]+2&&y>data.center[1]-2&&y<=data.center[1]+2),'#8d9469'),A:grid(data.regional,data.regional.A,exclude,'#849374')};S.add(...Object.values(groundLayer));
 patch={}; for(const k of modes.slice(0,3)){const q=data.modes[k];patch[k]=grid(data.local,q.z,null,'#8d9469',q.delta);patch[k].material.polygonOffset=true;patch[k].material.polygonOffsetFactor=-2;patch[k].material.polygonOffsetUnits=-3;S.add(patch[k]);}
 patch.F4=new T.Group;
 tower=structure;S.add(tower);skin=group();envelope(skin);envelopeRoof.traverse(o=>{if(o.isMesh)o.material=material('#504751',{transparent:true,opacity:.66,depthWrite:false})});skin.add(envelopeRoof);posts=group();opening=group();
 range=group();const [e,n]=data.center,h=data.adoptElevation+.08;
 range.add(trace([[-1.5,-1.3],[1.5,-1.3],[1.5,1.3],[-1.5,1.3],[-1.5,-1.3]].map(([a,b])=>P(e+a,n+b,h)),'#ffd97e',.28,.18));
 route=group();route.add(trace(data.path.map(([e,n,h])=>P(e,n,h+.26)),'#f9d899'));
 const st=data.stairs;
 const wood=material('#997447');
 for(let i=0;i<st.risers;i++){
  const y=st.start[1]+(i+.5)*st.tread_lengths_m, z=st.start[2]+(i+1)*st.riser_m;
  const p=P(st.start[0],y,z-.030).sub(P(...data.center,data.adoptElevation));
  dims(p.x,p.y,p.z,st.width_m,.060,st.tread_lengths_m,wood,opening);
 }
 const a=P(e,n-1.2,h),b2=P(e,n-1.2,h+3.3);route.add(trace([a,b2],'#ffc26e',.16,.08));
 $('foundation').replaceChildren(...modes.map(k=>new Option(names[k],k)));$('foundation').value='F4';
 for(const key of ['foundation','ground','timber','roof','route','range'])$(key).addEventListener('change',sync);
 document.querySelectorAll('[data-camera]').forEach(x=>x.onclick=()=>poseCamera(x.dataset.camera));
 new ResizeObserver(()=>{const w=viewport.clientWidth,h=viewport.clientHeight;if(w*h){R.setSize(w,h);C.aspect=w/h;C.updateProjectionMatrix();}}).observe(viewport);
 poseCamera('overview');sync();diag.state='ready';diag.parts=0;tower.traverse(x=>{if(x.isMesh)diag.parts++});diag.gate=result.instances.size;
 R.setAnimationLoop(()=>{O.update();R.render(S,C);});
 }catch(e){diag.state='error';info.textContent='固定資産を読み込めません：'+e.message;console.error(e);}
}
start();

import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const q=x=>document.querySelector(x), st=globalThis.yamaLower={status:'starting',mode:'B',view:'entry',visible:0};
const root=q('#viewport'), status=q('#status'), files=globalThis.lowerAssets;
const coords={entry:[[-124.2,8.4,7.7],[-131,6.45,-3.9]],close:[[-128.6,6.25,-3.85],[-131,5.85,-5.98]],seam:[[-135,9,5],[-131,4.5,-1]],above:[[-123,18,-.3],[-131,5.8,-4.8]]};
const graphic=q('#internal'), models={}, checks={A:104,B:70};
const seenFail=e=>{st.status='error';status.textContent='3Dを読み込めません。下の同一視点画像を表示しました。';q('#fallback').hidden=false;root.querySelector('canvas')?.remove();console.warn(e)};
try{
 const scene=new T.Scene();scene.background=new T.Color(0xc1ccd1);
 const cam=new T.PerspectiveCamera(40,1,.08,500);
 const render=new T.WebGLRenderer({antialias:true});render.setPixelRatio(Math.min(devicePixelRatio,1.6));root.prepend(render.domElement);
 const ctl=new OrbitControls(cam,render.domElement);ctl.enableDamping=true;
 scene.add(new T.HemisphereLight(0xeaf2ff,0xaa9274,1.6));const sun=new T.DirectionalLight(0xfff2df,1.9);sun.position.set(-141,20,8);scene.add(sun);
 const line=(vertices,color)=>new T.Line(new T.BufferGeometry().setFromPoints(vertices.map(x=>new T.Vector3(...x))),new T.LineDashedMaterial({color,dashSize:.10,gapSize:.065,depthTest:false}));
 const msg=line([[-131,4.5484,-5.86],[-131,4.5484,-6.65],[-131,7.0484,-6.65]],0x0070d6);msg.computeLineDistances();msg.renderOrder=4;msg.visible=false;scene.add(msg);
 function view(k){const [p,t]=coords[k];cam.position.fromArray(p);ctl.target.fromArray(t);ctl.update();st.view=k}
 function mode(k){for(const z of ['A','B'])models[z].visible=z===k;st.mode=k;st.visible=checks[k];status.textContent=k==='A'?'A：外階段を保存した比較版｜103部材＋固定地表':'B：下階入口の手前まで｜69部材＋固定地表。入口建具・内部梯子は未配置。';graphic.disabled=k!=='B';msg.visible=k==='B'&&graphic.checked}
 document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view));view('entry');
 document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{if(st.status==='ready')mode(b.dataset.mode)});
 graphic.onchange=()=>{msg.visible=st.mode==='B'&&graphic.checked;st.annotation=msg.visible};
 new ResizeObserver(()=>{cam.aspect=root.clientWidth/root.clientHeight;cam.updateProjectionMatrix();render.setSize(root.clientWidth,root.clientHeight,false)}).observe(root);
 render.setAnimationLoop(()=>{if(st.status==='error'){render.setAnimationLoop(null);return}ctl.update();render.render(scene,cam)});
 const load=async(k)=>{const r=await fetch(files[k]);if(!r.ok)throw Error('asset missing '+k);const a=await r.arrayBuffer(),d=new DataView(a);if(a.byteLength<20||d.getUint32(0,true)!==0x46546c67||d.getUint32(4,true)!==2||d.getUint32(8,true)!==a.byteLength)throw Error('invalid GLB '+k);
 const m=await new GLTFLoader().parseAsync(a,'');let n=0;m.scene.traverse(o=>{if(o.isMesh)n++});if(n!==checks[k])throw Error('missing geometry '+k);models[k]=m.scene;scene.add(m.scene)};
 Promise.all(['A','B'].map(load)).then(()=>{mode('B');st.status='ready'}).catch(seenFail)
}catch(e){seenFail(e)}

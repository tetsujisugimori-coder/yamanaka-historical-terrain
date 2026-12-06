import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const $=s=>document.querySelector(s), v=$('#viewport'), count={status:'starting',view:'stairs',parts:0};
globalThis.towerContact=count;
const src=globalThis.towerAssets||{model:'./tower-route-contact.glb',image:'./stair-side-after.png',before:'./stair-side-before.png'};
const views={stairs:[[-119,10,-.5],[-131,7,-3]],gate:[[-189,2.5,36],[-156,2.4,33]],approach:[[-131.7,5.8,8.2],[-131,7,-5.8]],overview:[[-209,48,90],[-153,3,14]],foundation:[[-127.3,6,-.6],[-131,5.1,-3.25]]};
const state=$('#status');
const fail=e=>{count.status='error';state.textContent='3Dを読み込めません。固定画像を表示します。';$('#fallback').hidden=false;v.querySelector('canvas')?.remove();console.warn(e)};
try{
 const scene=new T.Scene();scene.background=new T.Color(0xc1ccd1);
 const camera=new T.PerspectiveCamera(39,1,.12,500);
 const renderer=new T.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));v.prepend(renderer.domElement);
 const ctl=new OrbitControls(camera,renderer.domElement);ctl.minDistance=.7;ctl.maxDistance=170;ctl.enableDamping=true;
 scene.add(new T.HemisphereLight(0xeaf2ff,0xaa9274,1.76));const sun=new T.DirectionalLight(0xfff2df,1.8);sun.position.set(-141,20,8);scene.add(sun);
 const load=async()=>{
  const r=await fetch(src.model);if(!r.ok)throw Error('asset HTTP '+r.status);
  const b=await r.arrayBuffer(),d=new DataView(b);if(b.byteLength<20||d.getUint32(0,true)!==0x46546c67||d.getUint32(4,true)!==2||d.getUint32(8,true)!==b.byteLength)throw Error('GLB header');
  const result=await new GLTFLoader().parseAsync(b,'');let meshes=0;result.scene.traverse(o=>{if(o.isMesh&&o.geometry?.getAttribute('position'))meshes++});
  if(meshes!==104)throw Error('unexpected parts '+meshes);
  scene.add(result.scene); count.parts=meshes;count.status='ready';state.textContent='原寸 103 部材＋地表。ドラッグで回転、スクロールで拡大。';
 };
 const view=k=>{const [x,y]=views[k];camera.position.fromArray(x);ctl.target.fromArray(y);ctl.update();count.view=k};
 document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>view(b.dataset.view)));view('stairs');
 const size=()=>{camera.aspect=v.clientWidth/v.clientHeight;camera.updateProjectionMatrix();renderer.setSize(v.clientWidth,v.clientHeight,false)};
 new ResizeObserver(size).observe(v);size();
 renderer.setAnimationLoop(()=>{if(count.status==='error'){renderer.setAnimationLoop(null);return;}ctl.update();renderer.render(scene,camera);});
 load().catch(fail);
}catch(e){fail(e)}

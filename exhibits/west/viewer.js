import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import gatePic from './gate.png?url';
import towerPic from './tower.jpg?url';
import contract from './assets.json';

const q = id => document.getElementById(id);
const state = globalThis.westExhibit = {kind:'gate', view:'entry', status:'loading'};
const presentation = {
  gate:{url:'gate.glb', image:gatePic, name:'西木戸口', pr:91, note:'C1切土・B1階段・D3進入路、木柵と北回り側溝を保持。10個の石を置いたB案です。新しい軸受は未供給。実際の放流先・侵食・流量は未確認。'},
  tower:{url:'tower.glb', image:towerPic, name:'西櫓', pr:90, note:'正式供給の屋根を含む参考建築と、地表に沿う下階入口への進入路です。外壁、内部梯子、床開口は未配置。'}
};
const scene=new T.Scene(), camera=new T.PerspectiveCamera(44,1,.025,400);
const target=q('viewport'), fallback=q('fallback'), status=q('status');
let renderer, orbit, model, epoch=0;
const cache=new Map();
function buttons(key,value){for(const b of document.querySelectorAll('[data-'+key+']'))b.setAttribute('aria-pressed',String(b.dataset[key]===value));}
function view(key){
  state.view=key;buttons('view',key);
  if(!orbit||!model)return;
  const [eye,aim]=contract[state.kind].views[key];
  camera.position.fromArray(eye);orbit.target.fromArray(aim);
  if(camera.aspect<.9)camera.position.sub(orbit.target).multiplyScalar(Math.min(1.65,.9/camera.aspect)).add(orbit.target);
  orbit.update();
}
async function fixedModel(kind, signal) {
  const entry=contract[kind], result=await fetch(presentation[kind].url,{signal});
  if(!result.ok)throw new Error('asset unavailable');
  const bin=await result.arrayBuffer();
  if(bin.byteLength!==entry.bytes)throw new Error('asset size mismatch');
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bin)),x=>x.toString(16).padStart(2,'0')).join('');
  if(digest!==entry.sha256)throw new Error('asset checksum mismatch');
  const d=new DataView(bin);if(d.getUint32(0,true)!==0x46546c67||d.getUint32(4,true)!==2||d.getUint32(8,true)!==bin.byteLength)throw new Error('invalid GLB');
  const gltf=await new GLTFLoader().parseAsync(bin,'');
  let count=0;gltf.scene.traverse(x=>{
    if(!x.isMesh)return;
    count++;
    if(kind==='gate'&&['城外取付け・外側階段','B1・門前水平踊り場','排水案・概念側溝','取付き通路・派生比較'].includes(x.name)){
      // Match the source viewer's draw bias on adjoining surfaces, without moving geometry.
      x.material=x.material.clone();
      Object.assign(x.material,{polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2});
    }
  });
  if(count!==entry.meshes)throw new Error('mesh count mismatch');
  return {obj:gltf.scene,count,digest};
}
let controller;
async function select(kind){
  const seq=++epoch;
  controller?.abort();controller=new AbortController();
  state.status='loading';state.kind=kind;state.sha256=null;state.meshes=0;state.view='entry';
  if(model){scene.remove(model);model=null;}
  const x=presentation[kind];
  buttons('scene',kind);buttons('view','entry');
  q('name').textContent=x.name;q('note').textContent=x.note;
  q('source').href='https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/pull/'+x.pr;
  fallback.src=x.image;fallback.hidden=true;status.textContent='固定模型を読み込んでいます…';
  if(renderer)renderer.domElement.hidden=false;
  try{
    if(!renderer)throw new Error('WebGL unavailable');
    const proof=cache.get(kind)??await fixedModel(kind,controller.signal);
    if(seq!==epoch)return;
    cache.set(kind,proof);model=proof.obj;scene.add(model);view('entry');
    state.sha256=proof.digest;state.meshes=proof.count;state.status='ready';status.textContent='3D表示中 · 固定資産照合済み';
  }catch{
    if(seq!==epoch)return;
    state.status='fallback';if(renderer)renderer.domElement.hidden=true;
    fallback.hidden=false;status.textContent='3Dを表示できません。同じ参考模型の固定視点画像を表示しています。';
  }
}
try {
  renderer=new T.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
  target.prepend(renderer.domElement);
  scene.background=new T.Color(0xaabeb0);
  const sun=new T.DirectionalLight(0xfff0db,2.0);sun.position.set(-8,16,9);
  scene.add(new T.HemisphereLight(0xf2f4ff,0x6b5846,1.8),sun);
  orbit=new OrbitControls(camera,renderer.domElement);orbit.enableDamping=true;
  new ResizeObserver(()=>{camera.aspect=target.clientWidth/target.clientHeight;camera.updateProjectionMatrix();renderer.setSize(target.clientWidth,target.clientHeight,false);}).observe(target);
  renderer.setAnimationLoop(()=>{if(model&&state.status==='ready'){orbit.update();renderer.render(scene,camera);}});
} catch { renderer=undefined; }
for(const b of document.querySelectorAll('[data-view]'))b.onclick=()=>view(b.dataset.view);
for(const b of document.querySelectorAll('[data-scene]'))b.onclick=()=>void select(b.dataset.scene);
q('version').textContent='参考展示 西部第1版 · '+(__WEST_BUILD_SHA__?'配信用ビルド '+__WEST_BUILD_SHA__:'ローカル検証ビルド');
void select(new URLSearchParams(location.search).get('scene')==='tower'?'tower':'gate');

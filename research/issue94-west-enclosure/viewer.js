import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
const select = id => document.getElementById(id);
const data = JSON.parse(select('metrics').textContent);
const status = select('status');
const fallback=select('fallback');
const view=select('view');
const stations=select('stations');
let renderer,scene,camera,controls,model,seq=0;
const cache=new Map();
const modelIds={A:'assetA',C:'assetC'};
function setPhase(phase, message) {
  status.dataset.phase=phase;
  status.textContent=message;
}
function placeStation(id) {
  if(!camera || !controls || !model) return;
  if(id==='overview'){
    camera.position.set(-162,680,190);
    controls.target.set(-90,559,8);
  }else{
    const [e,n,za,zc]=data.station_E_N_A_C[id];
    const z=model.userData.mode==='A'?za:zc;
    if(!Number.isFinite(z)) return;
    camera.position.set(e,z+1.7,-n);
    controls.target.set(e+5,z+1.8,-n-1.5);
  }
  controls.update();
}
function prepare() {
  if(renderer)return;
  try {
    scene=new T.Scene();
    scene.background=new T.Color(0xc1d3e2);
    camera=new T.PerspectiveCamera(52,1,.08,650);
    renderer=new T.WebGLRenderer({antialias:true});
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.5));
    view.replaceChildren(renderer.domElement);
    new ResizeObserver(()=>{
      const w=view.clientWidth,h=view.clientHeight;
      if(w>0&&h>0){renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
    }).observe(view);
    controls=new OrbitControls(camera,renderer.domElement);
    controls.minDistance=.6;
    controls.maxDistance=380;
    const light=new T.DirectionalLight(0xfff0d7,2.2);light.position.set(-110,600,135);scene.add(light);
    scene.add(new T.HemisphereLight(0xd3eaff,0x74785b,2));
    renderer.setAnimationLoop(()=>renderer.render(scene,camera));
  }catch(error){renderer=undefined;throw error}
}
async function payload(id) {
  const raw=atob(select(id).textContent.trim());
  const bytes=Uint8Array.from(raw,ch=>ch.charCodeAt(0));
  const arr=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  if(new DataView(arr).getUint32(0,true)!==0x46546c67)throw Error('not GLB');
  return arr;
}
async function choose(mode) {
  const run=++seq;
  setPhase('loading','読み込み中');
  try{
    prepare();
    if(!cache.has(mode)){
      const ar=await payload(modelIds[mode]);
      const glb=await new GLTFLoader().parseAsync(ar,'');
      if(!glb.scene.children.length)throw Error('empty model');
      glb.scene.userData.mode=mode;
      cache.set(mode,glb.scene);
    }
    if(seq!==run)return;
    if(model)scene.remove(model);
    model=cache.get(mode);scene.add(model);
    fallback.hidden=true;view.hidden=false;
    placeStation(stations.value);
    setPhase('ready',mode==='A'?'A｜現況地形':'C｜推定地形＋比較用の既存建築・D観察点');
  }catch(error){
    if(seq!==run)return;
    view.hidden=true;fallback.hidden=false;
    fallback.src=select('img'+mode).textContent.trim();
    setPhase('fallback','3Dが利用できないため、同じ候補の実モデル画像を表示しています。');
  }
}
const titles={west_gate_candidate:'西木戸口の基準点',tower_lower_threshold_candidate:'西櫓下階入口の候補',earth_bridge_west:'土橋の西側',earth_bridge_east:'土橋の東寄り',lookout_entry_interior:'見張台虎口の内側',nishinomaru_bailey:'西ノ丸の曲輪'};
for(const id of Object.keys(data.station_E_N_A_C))stations.add(new Option(titles[id]||id,id));
stations.addEventListener('change',()=>placeStation(stations.value));
select('terrain').addEventListener('change',e=>choose(e.target.value));
choose('C');

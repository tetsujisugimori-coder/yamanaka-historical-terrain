'use strict';
const startR12Original = window.startR12;
window.startR12 = api => {
  startR12Original(api);
  const {T,scene,draw,camera,controls,go,loadGLB,views,getView} = api;
  const q=id=>document.getElementById(id), toggle=q('r14-show'), place=q('r14-places'), low=q('r14-low'), msg=q('r14-state');
  const prefix='../../../Landscape-R15/';
  const group = new T.Group(), marks = new T.Group(); scene.add(group); group.add(marks);
  const fit=q('r14-fit');
  const s=window.r15Land={ready:false, overlay:true, nodeNames:[], current:()=>getView(), error:null};
  let locs={};
  function refresh(){group.visible=s.overlay;marks.visible=getView()==='whole';draw();}
  function near(id,lower){
    const p=locs[id];if(!p)return;
    go(p.view);
    const v=()=>{controls.target.set(p.x,p.y+0.5,p.z);camera.position.set(p.x+11,p.y+(lower?2.6:15),p.z+16);controls.update();draw();};
    v();
  }
  async function mesh(){
    const r=await fetch(prefix+'R15-landscape.glb');
    if(!r.ok)throw Error(r.status);
    const b=await r.arrayBuffer(), d=new DataView(b);
    if(d.getUint32(0,true)!==0x46546c67 || d.getUint32(8,true)!==b.byteLength)throw Error('GLB header');
    const n=d.getUint32(12,true), j=JSON.parse(new TextDecoder().decode(new Uint8Array(b,20,n)));
    const model=new T.Group(), base=28+n;
    j.nodes.forEach(node=>{
      const primitive=j.meshes[node.mesh].primitives[0], a=j.accessors[primitive.attributes.POSITION], v=j.bufferViews[a.bufferView], p=j.materials[primitive.material].pbrMetallicRoughness.baseColorFactor;
      const geo=new T.BufferGeometry();
      geo.setAttribute('position',new T.BufferAttribute(new Float32Array(b,base+v.byteOffset,a.count*3),3));
      const m=new T.Mesh(geo,new T.MeshBasicMaterial({color:new T.Color(...p.slice(0,3)),side:T.DoubleSide}));m.name=node.name;model.add(m);
    });
    return model;
  }
  Promise.all([fetch(prefix+'landscape-register.json').then(x=>{if(!x.ok)throw Error(x.status);return x.json()}),mesh()]).then(([ledger,model])=>{
    ledger.placements.forEach(p=>{
      const [x,y,z]=p.anchorsLocal[Math.floor(p.anchorsLocal.length/2)];
      locs[p.id]={x,y,z,view:p.view};
      place.add(new Option(p.label,p.id));
      const m=new T.Mesh(new T.SphereGeometry(2.5,10,8),new T.MeshBasicMaterial({color:0xffbf60,depthTest:false}));m.position.set(x,y+4,z);m.renderOrder=35;marks.add(m);
    });
    group.add(model);
    s.nodeNames=ledger.placements.map(p=>p.id);s.ready=true;
    msg.textContent='初期化済み：固定地形上でR15参考形状5件を表示しました。地形照合は未確定。';
    refresh();
  }).catch(e=>{s.error=String(e);msg.textContent='R15追加層を読めません。現況には影響しません。START-R15.cmdから開き直してください。';});
  toggle.onclick=()=>{s.overlay=!s.overlay;toggle.setAttribute('aria-pressed',s.overlay);toggle.textContent=s.overlay?'R15参考景観を隠す':'R15参考景観を表示';refresh();};
  fit.onclick=()=>{place.value='';low.disabled=true;q('r9-fit').click();refresh();};
  place.onchange=()=>{low.disabled=!place.value;if(place.value)near(place.value,false);};
  low.onclick=()=>near(place.value,true);
  document.addEventListener('yama-view',refresh);
};

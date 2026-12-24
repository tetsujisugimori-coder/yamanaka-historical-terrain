export function setupR7({T,scene,loadGLB,draw,camera,controls,go,views,getView}) {
 const status=document.querySelector('#r7-status'),select=document.querySelector('#r7-facility'),toggle=document.querySelector('#r7-display'),overlay=new T.Group(),choice=document.querySelector('#r7-study-choice');
 scene.add(overlay);let data,epoch=0,enabled=false,loaded=false;
 const mats=new Map();const unit=new T.BoxGeometry(1,1,1);
 const mat=color=>{if(!mats.has(color))mats.set(color,new T.MeshStandardMaterial({color,roughness:.92,side:T.DoubleSide}));return mats.get(color)};
 function box(g,x,y,z,w,h,d,color){const o=new T.Mesh(unit,mat(color));o.scale.set(w,h,d);o.position.set(x,y,z);g.add(o);return o}
 function beam(g,a,b,w,d,c){const v=new T.Vector3(...b).sub(new T.Vector3(...a));const o=box(g,...a,w,v.length(),d,c);o.position.addScaledVector(v,.5);o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return o;}
 function arch(g,x,y,z,w,d,kind){
  const c='#7f5136',dark='#654430',board=kind==='hall'?'#d1b685':'#b38756',roof=kind==='hall'?'#604738':'#4c443c';
  const floor=y+.47, e=kind==='hall'?3.05:2.43, pitch=kind==='lookout'?1.5:1.17;
  const g2=new T.Group();g.add(g2);g2.position.set(x,0,z);
  function b(x,h,z,w,v,d,c){return box(g2,x,h,z,w,v,d,c)}
  for(const u of [-1,0,1])for(const v of [-1,1]){b(u*w*.46,y+.14,v*d*.43,.52,.28,.52,'#878477');b(u*w*.46,floor+e/2,v*d*.43,.27,e+.4,.25,c);}
  b(0,floor,0,w,.23,d,board);for(const v of [-1,1])b(0,floor+e,v*d*.43,w+.5,.23,.23,c);
  b(0,floor+e*.42,d*.45,w*.99,e*.83,.16,board);
  for(const u of [-1,1])b(u*w*.48,floor+e*.42,0,.16,e*.83,d*.9,board);
  for(const p of [-1,1])b(p*w*.305,floor+e*.42,-d*.45,w*.39,e*.83,.16,board);
  for(let i=0;i<14;i++){
   const u=(i/13-.5)*(w+.72),dy=floor+e;for(const v of [-1,1])beam(g2,[u,dy+pitch,0],[u,dy-.12,v*(d/2+.65)],.10,.10,dark);
  }
  for(const sign of [-1,1]){
   const span=d/2+.7,y0=floor+e;const verts=[-w/2-.61,y0+pitch,0,w/2+.61,y0+pitch,0,w/2+.61,y0-.22,sign*span,-w/2-.61,y0-.22,sign*span];
   const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(verts,3));geo.setIndex([0,1,2,0,2,3]);geo.computeVertexNormals();const o=new T.Mesh(geo,mat(roof));o.userData.unique=true;g2.add(o);
  }
 }
 const wood='#90603c',stone='#7d7867';
 function shape(row){const g=new T.Group();g.name=row.id;let [x,y,z]=row.positionLocal;const [w,,d]=row.dimensions;
  if(['hall','store','lookout'].includes(row.type)){arch(g,x,y,z,w,d,row.type);}
  else if(row.type==='route'){box(g,x,y+.02,z,w,.05,d,'#aa946f');for(const dx of [-w/2,w/2])box(g,x+dx,y+.31,z,.64,.55,d+.25,wood);}
  else {for(let i=0;i<12;i++){const dx=(i/11-.5)*w;if(row.type==='wall'&&i>4&&i<7)continue;box(g,x+dx,y+1,z,.20,2.0,.20,wood);}
   for(const h of [.65,1.18])if(row.type==='fence')box(g,x,y+h,z,w,.16,.16,wood);else for(const side of [-1,1])box(g,x+side*w*.32,y+h,z,w*.365,.15,.17,wood);
   if(row.type==='wall')box(g,x,y+2.27,z,4.55,.28,.49,'#573e30');}
  return g;
 }
 function comparison(kind){
  const g=new T.Group();const [x,y,z]=kind==='bridge2'?[179.7,580.1,-35.93]:[-194.2,548,35];
  if(kind==='bridge2'){
   // Visualization of a variable deck slope, not a fit to original foundation points.
   for(let i=0;i<10;i++)box(g,x+(i-4.5)*.76,y+(i-4.5)*.055,z,.74,.15,1.72,wood);
   for(const q of [-.5,.5])beam(g,[x-3.91,y-.49,z+q],[x+3.91,y+.06,z+q],.21,.22,wood);
   for(const q of [-1,1])box(g,x+q*3.4,y-.65+q*.22,z,.72,.51,2.1,stone);
  }else if(kind==='stair-wood'||kind==='stair-hybrid'){
   for(let i=0;i<9;i++)box(g,x+(i-4)*.38889,y+i*.17395,z,.393,.17,1.50,wood);
   for(const q of [-.49,.49]){beam(g,[x-1.94,y-.13,z+q],[x+1.94,y+1.42,z+q],.19,.21,wood);
    for(const a of [-1.55,0,1.55]){const top=y+.62+a*.4;box(g,x+a,top-.28,z+q,.21,.56,.21,wood);if(kind==='stair-hybrid')box(g,x+a,top-.665,z+q,.39,.21,.39,stone);}}
  } else if(kind.startsWith('drain-')){
    const stepped=kind==='drain-step'; for(let i=0;i<7;i++){const xx=x-1.2+i*.45, yy=y+.6-i*.22;box(g,xx,yy,z+1.4,.44,stepped?.14:.055,.42,i>3||kind==='drain-lined'?stone:'#957653');}
    if(stepped)box(g,x+2.0,y-.95,z+1.4,.73,.14,.75,'#716b61');
  }return g;
 }
 function batchOverview(){
 overlay.updateMatrixWorld(true);
 const bins=new Map(),boxes=[];
 overlay.traverse(o=>{if(o.geometry===unit){if(!bins.has(o.material))bins.set(o.material,[]);bins.get(o.material).push(o.matrixWorld.clone());boxes.push(o)}});
 for(const o of boxes)o.removeFromParent();
 for(const [material,entries] of bins){
  const layer=new T.InstancedMesh(unit,material,entries.length);
  entries.forEach((m,i)=>layer.setMatrixAt(i,m));layer.computeBoundingSphere();
  layer.userData.r7instance=true;overlay.add(layer);
 }
}
async function paint(){
  const token=++epoch;for(const c of [...overlay.children]){overlay.remove(c);c.traverse(o=>{if(o.userData.unique)o.geometry.dispose();if(o.userData.r7instance)o.dispose()})}
  if(!data)return;
  const view=getView();const compare=choice.value;
  if(compare){const g=comparison(compare);overlay.add(g);status.textContent='比較仮説・未採用。原図・実測・設計検証ではありません。';}
  if(enabled&&!compare){
    const rows=data.facilities.filter(r=>r.type&&(view==='whole'||view===r.view||view===r.view+'-low'));
    for(const r of rows)overlay.add(shape(r));
    // A marked, light and explicitly hypothetical west feature; default terrain is untouched.
    if(view==='whole'||view==='west'){
      const r=data.facilities.find(r=>r.id==='y7-west');const [x,y,z]=r.sourceAnchorLocal;
      overlay.add(shape({...r,positionLocal:[x,y+.1,z],type:'fence',dimensions:[12,1,2]}));
    }
    if(view==='whole')batchOverview();
    status.textContent='参考景観・未採用。位置・姿勢・接地は未確認。架台の浮きが残ります。';
    if(view!=='whole') for(const p of data.props.filter(p=>rows.some(r=>r.id===p.facility))){
      loadGLB(p.file).then(m=>{if(token!==epoch)return;m.visible=true;m.position.fromArray(p.position);m.userData.r7prop=true;overlay.add(m);draw()}).catch(()=>{if(token===epoch)status.textContent+=' 一部小物は読み込めません。'});
    }
  }
  if(!compare&&!enabled)status.textContent='現在はR6の地形・比較を表示。参考景観は切替で表示します。';
  window.r7State={view,reference:enabled&&!compare,comparison:compare,groups:overlay.children.length,positions:data.facilities.length};draw();
 }
 const goFacility=()=>{if(!data)return;const r=data.facilities.find(x=>x.id===select.value);const detail=document.querySelector('#r7-detail');
   if(!r)return;detail.textContent=r.name+'｜'+r.provenance+'｜'+r.reason;
   const link=document.querySelector('#r7-sheet');link.href='records/index.html#'+r.id;
   if(r.view&&views[r.view]){choice.value='';go(r.view);}
   if(r.type&&r.positionLocal&&views[r.view]){const [x,y,z]=r.positionLocal;camera.position.set(x+15,y+11,z+17);controls.target.set(x,y+1.7,z);controls.update();draw();}
 };
 toggle.onclick=()=>{enabled=!enabled;choice.value='';toggle.setAttribute('aria-pressed',String(enabled));paint();};
 select.onchange=goFacility;choice.onchange=()=>{const v=choice.value;if(v){const id=v==='bridge2'?'bridge-study':'stair-study';if(views[id])go(id);const previous=document.querySelector('#r6-option');if(previous&&previous.value){previous.value='';previous.dispatchEvent(new Event('change'));}choice.value=v;}paint();};
 document.querySelector('#r6-option').addEventListener('change',()=>{if(choice.value){choice.value='';paint();}});
 document.addEventListener('yama-view',()=>{if(loaded){choice.value='';paint();}});
 fetch('facilities-r7.json').then(r=>{if(!r.ok)throw Error('ledger');return r.json()}).then(d=>{
  if(d.crs!=='EPSG:6676'||d.unit!=='m'||d.facilities.some((r,i)=>!/^y7-[a-z0-9-]+$/.test(r.id)||d.facilities.findIndex(q=>q.id===r.id)!==i))throw Error('ledger');
  data=d;for(const r of d.facilities)select.add(new Option(r.name,r.id));toggle.disabled=select.disabled=choice.disabled=false;loaded=true;paint();
 }).catch(()=>{status.textContent='R7施設台帳を読めません。R6の表示は継続します。';});
}

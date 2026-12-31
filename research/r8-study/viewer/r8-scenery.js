import {architecture, labels, parts, bounds, publicSpace, phase, placementEvidence} from './architecture.mjs';
import {facilityForView, checkedLedger} from './facility.mjs';
import {legacyComparison} from './legacy-comparison.mjs';

export function setupR8({T,scene,loadGLB,draw,camera,controls,go,views,getView}){
 const by=s=>document.querySelector(s);
 const status=by('#r8-status'), select=by('#r8-facility'), choice=by('#r8-study-choice'), toggle=by('#r8-display'), old=by('#r6-option');
 const overlay=new T.Group();overlay.name='R8 overlays (not accepted)';scene.add(overlay);
 let data,token=0,selected='',requested='',enabled=false,civil=null,pendingURL=new URLSearchParams(location.search).get('facility')||location.hash.slice(1);
 const cache=new Map(),materials=new Map(), unit=new T.BoxGeometry(1,1,1);
 const mat=c=>{if(!materials.has(c))materials.set(c,new T.MeshStandardMaterial({color:c,roughness:.92,side:T.DoubleSide}));return materials.get(c)};
 function box(g,x,y,z,w,h,d,color){
  const o=new T.Mesh(unit,mat(color));
  o.scale.set(w,h,d);o.position.set(x,y,z);g.add(o);return o;
 }
 function beam(g,a,b,w,d,c){
  const v=new T.Vector3(...b).sub(new T.Vector3(...a));if(v.lengthSq()<1e-10)return null;
  const o=box(g,...a,w,v.length(),d,c);o.position.addScaledVector(v,.5);o.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),v.normalize());return o;
 }
 function civilBeam(g,item){
  const a=new T.Vector3(...item.a),dir=new T.Vector3(...item.b).sub(a);
  if(dir.lengthSq()<1e-10)return;
  const along=dir.clone().normalize();
  const right=new T.Vector3(along.z,0,-along.x);
  if(right.lengthSq()<1e-10)right.set(1,0,0);else right.normalize();
  const cross=right.clone().cross(along).normalize();
  const o=box(g,...a,item.width,dir.length(),item.depth,item.color??'#78604b');
  o.position.addScaledVector(dir,.5);
  o.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(right,along,cross));
 }
 function partGroup(g,id,anchor,rows){
  const group=new T.Group();group.name=id;group.position.fromArray(anchor);g.add(group);
  for(const p of rows)if(p.kind==='box'){
   const a=p.min.map((v,i)=>(v+p.max[i])/2),d=p.min.map((v,i)=>p.max[i]-v);
   box(group,...a,...d,p.color).name=p.id;
  } else {
   const geo=new T.BufferGeometry();
   geo.setAttribute('position',new T.Float32BufferAttribute(p.vertices.flat(),3));geo.setIndex([0,1,2,0,2,3]);geo.computeVertexNormals();
   const mesh=new T.Mesh(geo,mat(p.color));mesh.name=p.id;mesh.userData.unique=true;group.add(mesh);
  }
  return group;
 }
 function batchBoxes(){
  overlay.updateMatrixWorld(true);
  const bins=new Map(),boxes=[];
  overlay.traverse(o=>{if(o.geometry===unit&&!o.isInstancedMesh){
   if(!bins.has(o.material))bins.set(o.material,[]);
   bins.get(o.material).push(o.matrixWorld.clone());boxes.push(o);
  }});
  for(const o of boxes)o.removeFromParent();
  for(const [material,entries] of bins){
   const layer=new T.InstancedMesh(unit,material,entries.length);
   entries.forEach((m,i)=>layer.setMatrixAt(i,m));layer.computeBoundingSphere();layer.userData.instance=true;overlay.add(layer);
  }
 }
 function clearOverlay(){
  for(const c of [...overlay.children]){
   overlay.remove(c);c.traverse(o=>{if(o.userData.unique)o.geometry.dispose();if(o.userData.instance)o.dispose()});
  }
 }
 const designs=id=>architecture.filter(b=>b.parent===id);
 const source=id=>data?.facilities.find(r=>r.id===id);
 const compareId=key=>key.startsWith('bridge')?'y7-bridge':key.startsWith('drain')?'y7-drain':'y7-b1';
 const n=v=>Number(v).toFixed(2);
 function synchronize(id){
  const r=source(id);
  selected=r?.id??'';select.value=selected;
  by('#r8-research-title').textContent=r?.name??'城域全景';
  by('#r8-facility-id').textContent=selected||'施設未選択';
  by('#r8-detail').textContent=r?r.provenance+'｜'+r.reason:'観察地点のボタンを選ぶと、関連資料が切り替わります。';
  const suffix=selected?'#'+selected:'';
  by('#r8-sheet').href='records/index.html'+suffix;
  by('#r8-architecture').href=(!selected||designs(selected).length?'../engineering/index.html':'records/index.html')+suffix;
  const civilIDs=['y7-honmaru','y7-ninomaru','y7-kitanomaru','y7-motonishi-yagura','y7-sannomaru','y7-daizaki','y7-b1','y7-drain','y7-bridge','y7-west'];
  by('#r8-civil').href=(!selected||civilIDs.includes(selected)?'../civil/index.html':'records/index.html')+suffix;
  by('#r8-focus').hidden=!designs(selected).length;
  by('#r8-source').textContent=r?(r.source??'歴史的位置・寸法は未確定。'):'現況標高は国土地理院由来。展示仮説は現況とは別レイヤーです。';
  by('#r8-dimensions').textContent=r?designs(r.id).map(b=>{
   const q=bounds(parts(b));return `${labels[b.type]}：床面 ${n(b.width)}×${n(b.depth)} m、床上面 +${n(b.floorTop)} m、軒 +${n(b.eaves)} m、棟／模型全高 ${n(q.height)} m（すべて模型基準面から）`;
  }).join(' ／ '):'';
  if(window.r8State)window.r8State.facility=selected;
 }
 function getProp(file){
  if(!cache.has(file))cache.set(file,loadGLB(file).catch(e=>{cache.delete(file);throw e}));
  return cache.get(file);
 }
 const propsFor=(row,design)=>{
  const ids=['HOBJ-001','HOBJ-003','HOBJ-004'];
  if(!ids.length||!['r8-store','r8-hall'].includes(design.id))return [];
  return ids.map((id,i)=>{
   const p=data.props.find(p=>p.asset===id);
   // Model room coordinates, not a historical find spot. Keep props along the back wall, off the entry aisle.
   return p&&{...p, local:[-.29*design.width+i*1.09,design.floorTop,.25*design.depth]};
  }).filter(Boolean);
 };
 const unitOK = b=>[b.width,b.depth,b.floorTop,b.eaves,b.ridge].every(x=>Number.isFinite(x)&&x>0)&&b.floorTop<b.eaves&&b.eaves<b.ridge;
 if(!architecture.every(unitOK))throw Error('R8建築高の入力不整合');
 function paint(){
  if(!data)return;
  const epoch=++token;clearOverlay();
  const view=getView(),compare=choice.value;
  const propStatus=[];
  const dimensions={},renderBounds={};
  if(compare){
   const custom=civil?.comparisons?.find(r=>r.id===compare);
   if(custom){
    const g=new T.Group();g.name=custom.id;
    for(const item of custom.boxes??[])box(g,...item.center,...item.size,item.color??'#78604b');
    for(const item of custom.beams??[])civilBeam(g,item);
    overlay.add(g);
   } else overlay.add(legacyComparison(T,box,beam,compare));
   status.textContent='施工比較・未採用。現地測量・荷重試験・水理検証ではありません。';
  } else if(enabled) {
   const isWhole=view==='whole', id=facilityForView(view,data.facilities,selected);
   const thisRegion=data.facilities.filter(r=>isWhole||r.id===id);
   for(const r of thisRegion){
    for(const b of designs(r.id)){
     if(!r.positionLocal)continue;
     const a=r.positionLocal.map((v,i)=>v+b.offset[i]), pp=parts(b,!isWhole);
     const group=partGroup(overlay,b.id,a,pp);dimensions[b.id]=bounds(pp);
     group.updateMatrixWorld(true);
     const actual=new T.Box3().setFromObject(group);
     renderBounds[b.id]={modelBase:a,min:actual.min.toArray(),max:actual.max.toArray()};
     // No use of these dimensions as true historical or safe construction dimensions.

     if(b.id==='r8-hall'||b.id==='r8-store'){
      // Short graphic part showing candidate pedestrian access, not a historical or traversable route.
      const pathOrigin=[a[0],a[1]+.02,a[2]-b.depth/2-2.0];
      partGroup(overlay,b.id+'-path',pathOrigin,publicSpace(b.id,'route',3.2).parts).rotation.y=Math.PI/2;
     }
     const inRoom=[];
     if(!isWhole) for(const p of propsFor(r,b)) getProp(p.file).then(template=>{
      if(token!==epoch)return;
      const prop=template.clone(true);prop.visible=true;
      prop.position.fromArray(p.local);prop.updateMatrixWorld(true);
      const before=new T.Box3().setFromObject(prop);
      if(before.isEmpty())throw Error('empty prop '+p.asset);
      prop.position.y+=b.floorTop-before.min.y;
      group.add(prop);group.updateMatrixWorld(true);
      const bb=new T.Box3().setFromObject(prop);
      inRoom.push({id:p.asset,min:bb.min.toArray().map((v,i)=>v-a[i]),max:bb.max.toArray().map((v,i)=>v-a[i])});
      const rows=placementEvidence(b,inRoom).map(q=>({...q,model:b.id,floorWorld:a[1]+b.floorTop,bottomWorld:a[1]+q.min[1]}));
      const others=propStatus.filter(q=>q.model!==b.id);
      propStatus.splice(0,propStatus.length,...others,...rows);
      draw();
     }).catch(()=>{if(token===epoch){status.textContent='参考景観・未採用。一部小物を読み込めません。他の模型を表示しています。';}});
    }
    if(r.id==='y7-west'&&r.sourceAnchorLocal){
     const [x,y,z]=r.sourceAnchorLocal;partGroup(overlay,'r8-west-screen',[x,y+.1,z],publicSpace(r.id,'fence',12).parts);
    }else if(['route','fence','wall'].includes(r.type)&&r.positionLocal){
     partGroup(overlay,r.id,r.positionLocal,publicSpace(r.id,r.type,r.dimensions[0]).parts);
    }
   }
   batchBoxes();
   status.textContent='参考景観・未採用。建物の位置、地盤支持、歴史上の用途は未確定です。';
  } else {
   status.textContent='現況表示から開始します。参考景観と施工比較は明示的に選択してください。';
  }
  const tag=by('#r8-stage-tag');
  tag.hidden=!compare&&!enabled;
  tag.textContent=compare?'施工比較・未採用':'参考景観・展示仮説';
  by('#r8-mode').textContent=compare?'施工比較（未採用）':enabled?'参考景観（未採用）':'参考景観なし';
  window.r8State={phase,view,facility:selected,reference:enabled&&!compare,comparison:compare,groups:overlay.children.length,dimensions,renderBounds,props:propStatus};
  draw();
 }
 function activate(id,close=false){
  const r=source(id);
  synchronize(r?.id??'');choice.value='';
  if(close&&r?.view&&views[r.view]){
   requested=r.id;go(r.view);requested='';
   if(enabled&&designs(r.id).length&&r.positionLocal){
    const [x,y,z]=r.positionLocal;toward([x,y,z]);
   }
  } else if(close&&!r)go('whole');
  paint();
  if(r&&!r.view)status.textContent=r.name+'：未比定のためカメラを移動しません。';
 }
 function toward([x,y,z]){
  camera.position.set(x+24,y+17,z-23);controls.target.set(x,y+1.4,z);controls.update();draw();
 }
 function pickComparison(){
  const key=choice.value;
  if(!key){paint();return;}
  const id=compareId(key);const r=source(id);
  if(old.value){old.value='';old.dispatchEvent(new Event('change'))}
  requested=id;synchronize(id);
  if(r?.view&&views[r.view])go(r.view);
  requested='';
  choice.value=key;paint();
 }
 document.addEventListener('yama-view',e=>{
  if(!data)return;
  if(!requested)choice.value='';
  // Generic navigation resets alternative facilities sharing the same view.
  synchronize(requested||facilityForView(e.detail?.view??getView(),data.facilities,''));
  if(pendingURL){
   const r=source(pendingURL);
   if(r&&(!r.view||views[r.view])){
    pendingURL=null;activate(r.id,true);return;
   }
  }
  paint();
 });
 toggle.onclick=()=>{
  enabled=!enabled;choice.value='';
  if(enabled&&old.value){old.value='';old.dispatchEvent(new Event('change'))}
  toggle.setAttribute('aria-pressed',String(enabled));toggle.textContent=enabled?'参考景観を隠す':'参考景観を表示';
  paint();
 };
 select.onchange=()=>activate(select.value,true);choice.onchange=pickComparison;
 old.addEventListener('change',()=>{if(choice.value){choice.value='';paint();}});
 document.addEventListener('yama-catalog-ready',()=>{
  if(!pendingURL||!data)return;
  const r=source(pendingURL);pendingURL=null;
  if(r)activate(r.id,true);
 });
 by('#r8-focus').onclick=()=>{
  if(!enabled)toggle.click();
  const r=source(selected);
  if(r?.positionLocal&&r.view&&views[r.view]){activate(r.id,true);by('#stage').scrollIntoView({block:'start'});}
 };
 by('#r8-experience').onclick=()=>by('#stage').scrollIntoView({block:'start'});
 by('#r8-history').onclick=()=>{
  by('#region').value='sources';by('#region').dispatchEvent(new Event('change'));
  if(by('#notes-panel').hidden)by('#notes-toggle').click();
  by('#stage').scrollIntoView({block:'start'});
 };
 fetch('facilities-r7.json').then(r=>{if(!r.ok)throw Error('ledger HTTP '+r.status);return r.json()}).then(d=>{
  data=checkedLedger(d);
  for(const r of d.facilities)select.add(new Option(r.name+(r.view?'':'（未比定）'),r.id));
  toggle.disabled=select.disabled=choice.disabled=false;
  synchronize(facilityForView(getView(),d.facilities,''));
  if(pendingURL){const r=source(pendingURL);if(r&&(!r.view||views[r.view])){pendingURL=null;activate(r.id,true);return}}
  paint();
 }).catch(()=>{status.textContent='施設台帳を読めません。現況・既存比較は利用できます。';});
 fetch('../civil/viewer-comparisons.json').then(r=>r.ok?r.json():null).then(d=>{
  if(!Array.isArray(d?.comparisons))return;
  civil=d;
  for(const row of d.comparisons){if(typeof row.id==='string'&&typeof row.label==='string'&&!Array.from(choice.options).some(o=>o.value===row.id))choice.add(new Option(row.label,row.id));}
 }).catch(()=>{ /* Optional neutral R7 fallbacks remain selectable. */ });
}

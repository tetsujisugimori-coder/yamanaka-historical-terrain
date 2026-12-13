'use strict';
window.startR12 = ({T,scene,draw,camera,controls,go,views,getView,loadGLB}) => {
 const q=(s)=>document.getElementById(s), toggle=q('r12-layer'), select=q('r12-bridge'), status=q('r12-world-state');
 const group=new T.Group();group.name='R12 reference overlay (not accepted)';scene.add(group);
 const cache=new Map();let seq=0, landscape=false, showSeat=false, earth=false;
 const marks=new T.Group(), markerGeometry=new T.SphereGeometry(2.15,10,8), markerMaterial=new T.MeshBasicMaterial({color:0xe0ad55,depthTest:false});
 [[196,583.9374,-127],[183.52,550.9105,213.08],[55.7778,550.2466,556.8889]].forEach(([e,h,s])=>{const m=new T.Mesh(markerGeometry,markerMaterial);m.position.set(e,h+4,s);m.renderOrder=30;marks.add(m);});
 marks.name='D explanatory markers, not design geometry';scene.add(marks);marks.visible=false;

 const project=(file)=>{if(!cache.has(file))cache.set(file,loadGLB(file).catch(e=>{cache.delete(file);throw e}));return cache.get(file)};
 const state=window.r12World={landscape:false,bridge:'',rendered:[],cameraState:()=>({camera:camera.position.toArray(),target:controls.target.toArray()})};
 async function update(){
  const key=++seq,wanted=select.value, layer=landscape; status.textContent='R12表示を更新しています…';
  const earthControl=q('r12-bank-layer');earthControl.disabled=wanted!=='BR-D';if(earthControl.disabled)earth=false;earthControl.setAttribute('aria-pressed',String(earth));
  // Clear the old geometry immediately: an asynchronous response can never be mistaken for new.
  group.clear();marks.visible=false;state.rendered=[];draw();
  try{
   const files=[...(layer?['R12-landscape.glb']:[]),...(wanted?[wanted+'.glb']:[]),...(earth?['BR-D-BANK-LAYER.glb']:[])];
   const models=await Promise.all(files.map(project));if(key!==seq)return;
   models.forEach((m,i)=>{m.visible=true;m.name=files[i];group.add(m);});
   for(const m of models)m.traverse(x=>{
    if(!x.isMesh||!(/seat|pad|bearing|support/i.test(x.name)))return;
    if(!x.userData.r12Base){ x.userData.r12Base=x.material; x.userData.r12Highlight=new T.MeshBasicMaterial({color:0xff633e}); }
    x.material=showSeat?x.userData.r12Highlight:x.userData.r12Base;
   });
   marks.visible=layer&&getView()==='whole';state.landscape=layer;state.bridge=wanted;state.rendered=files;
   status.textContent=files.length?'表示中：'+(layer?'推定C景観（未採用） ':'')+(wanted?wanted+'（参考比較） ':'')+(earth?'仮造成／元地形は同じ':''):'R12追加層なし／固定R10相当。';
  }catch(err){if(key===seq){group.clear();state.rendered=[];status.textContent='追加モデルを開けません。現況ベースは変更していません。';}}
  draw();
 }
 function clearBridge(){select.value='';update()}
 toggle.onclick=()=>{landscape=!landscape;toggle.setAttribute('aria-pressed',String(landscape));update()};
 select.onchange=()=>{if(select.value&&getView()!=='r12-bridge-view')go('r12-bridge-view');update()};
 q('r12-focus').onclick=()=>go('r12-bridge-view');
 q('r12-area').onchange=(ev)=>{const v=ev.target.value;if(!v)return;const btn=document.querySelector('[data-view="'+v+'"]');if(!views[v]||!btn||btn.disabled){status.textContent='固定地形の観察点を準備中です。';return}if(!landscape){landscape=true;toggle.setAttribute('aria-pressed','true');update()}go(v);};
 q('r12-clear').onclick=()=>{landscape=false;toggle.setAttribute('aria-pressed','false');clearBridge();go('whole')};
 q('r12-bank-layer').onclick=()=>{if(select.value==='BR-D'){earth=!earth;update()}};
 q('r12-seat').onclick=()=>{showSeat=!showSeat;q('r12-seat').setAttribute('aria-pressed',String(showSeat));update()};
 views['r12-bridge-view']=[[187.4,588.8,-27.6],[174.7,579.9,-33.2]];
 // R10's base remains the same; close view uses the existing detailed honmaru terrain.
 const onview=(event)=>{const key=event.detail?.view;marks.visible=landscape&&state.rendered.includes('R12-landscape.glb')&&key==='whole';
  if(key!=='r12-bridge-view'&&select.value){clearBridge();}
 };
 document.addEventListener('yama-view',onview);
 update();
};

// Isolated R6 research layers. The source terrain and all R5 GLBs remain unchanged.
export function r6Layers({T,scene,go,draw,views,loadGLB,setBaseSuppressed}) {
  const nav=document.querySelector('#r6-places'), focus=document.querySelector('#r6-subview');
  const detail=document.querySelector('#r6-detail'), tools=document.querySelector('#r6-study');
  const status=document.querySelector('#r6-study-status'), routeButton=document.querySelector('#r6-routes');
  const study=document.querySelector('#r6-option'), catalog=new Map(), lookups=new Map();
  const markers=new T.Group(), routes=new T.Group(), candidate=new T.Group();
  scene.add(markers,routes,candidate);
  let active='whole', hasOverview=false, comparisonSeq=0, data;
  const westFiles={
    'grade-study':[['bc-baseline','比較前'],['bc-cut','切土の試験'],['bc-fill','盛土の試験'],['bc-combined','切土＋盛土'],['bc-retaining','局所土留めの仮定']],
    'stair-study':[['bd-as_R5','比較前'],['bd-contact_bed','全下面なじみ'],['bd-cut_plus_end_support','切土＋端部支持'],['bd-support_without_cut','支持のみ・不成立']]
  };
  const isOverview=id=>catalog.has(id);
  const xyz=v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);
  const axis=v=>new T.Vector3(...v);
  const fetchJSON=async url=>{const r=await fetch(url);if(!r.ok)throw Error('dataset');return r.json()};
  for(const group of [markers,routes,candidate])group.visible=false;
  const sprite=(name,where)=>{
    const c=document.createElement('canvas');c.width=340;c.height=84;
    const w=c.getContext('2d');w.fillStyle='#163d32';w.fillRect(0,0,340,84);
    w.fillStyle='#fbf6dc';w.font='bold 48px sans-serif';w.textAlign='center';w.textBaseline='middle';w.fillText(name,170,43,315);
    const m=new T.CanvasTexture(c);m.colorSpace=T.SRGBColorSpace;
    const o=new T.Sprite(new T.SpriteMaterial({map:m,depthTest:false,transparent:true}));
    o.position.set(where[0],where[1]+4,where[2]);o.scale.set(43,10.6,1);markers.add(o);
  };
  function add(id,label,cam,row={},target=nav){
    if(!/^[a-z0-9-]+$/.test(id)||!Array.isArray(cam)||!cam.every(xyz)||cam.length!==2||views[id])return;
    catalog.set(id,{...row,label});views[id]=cam;
    const el=document.createElement('button');el.textContent=label;el.dataset.view=id;el.setAttribute('aria-pressed','false');el.onclick=()=>go(id);target.append(el);
  }
  function line(points,color){
    const g=new T.BufferGeometry().setFromPoints(points.map(axis)); const o=new T.Line(g,new T.LineDashedMaterial({color,dashSize:2.4,gapSize:1.5,depthWrite:false}));o.computeLineDistances();return o;
  }
  function drop(group){
    group.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
  }
  function convert(v){
    const group=new T.Group();
    for(const b of v.boxes??[]){
      if(!xyz(b.center)||!xyz(b.size)||b.size.some(x=>x<=0)||!Number.isFinite(b.yaw)||!Number.isFinite(b.pitch??0))throw Error('box');
      const m=new T.Mesh(new T.BoxGeometry(...b.size),new T.MeshStandardMaterial({color:b.color}));
      m.position.fromArray(b.center);m.rotation.set(0,b.yaw,b.pitch??0,'YXZ');group.add(m);
    }
    for(const s of v.surfaces??[]){
      if(!Array.isArray(s.positions)||!s.positions.every(xyz)||!Array.isArray(s.indices)||s.indices.length%3||!s.indices.every(i=>Number.isInteger(i)&&i>=0&&i<s.positions.length))throw Error('surface');
      const g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute(s.positions.flat(),3));g.setIndex(s.indices);g.computeVertexNormals();
      group.add(new T.Mesh(g,new T.MeshStandardMaterial({color:s.color,side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1})));
    }
    if(!group.children.length)throw Error('empty variant');
    return group;
  }
  function getMesh(file){
    if(!lookups.has(file))lookups.set(file,loadGLB(file).then(g=>{g.visible=true;return g}).catch(e=>{lookups.delete(file);throw e}));
    return lookups.get(file);
  }
  function unloadTransient(){
    for(const obj of [...candidate.children]){
      candidate.remove(obj);if(obj.userData.ephemeral)drop(obj);
    }
  }
  async function render(){
    const seq=++comparisonSeq;unloadTransient();setBaseSuppressed(false);
    const id=active,row=catalog.get(id);let v=study.value, result;
    const promises=[];
    if(row?.file&&hasOverview)promises.push(getMesh(row.file).then(x=>({kind:'area',x})));
    if(westFiles[id]&&v)promises.push(getMesh(v+'.glb').then(x=>({kind:'study',x})));
    if(id==='bridge-study'&&v) {
      const variant=data.bridge?.variants?.find(x=>x.id===v);
      if(variant)promises.push(Promise.resolve().then(()=>{const x=convert(variant);x.userData.ephemeral=true;return {kind:'study',x};}));
    }
    candidate.visible=!!(row&&hasOverview);
    status.textContent=promises.length?'比較模型を準備中…':'';
    draw();
    result=await Promise.allSettled(promises);
    if(seq!==comparisonSeq){for(const r of result)if(r.status==='fulfilled'&&r.value.x.userData.ephemeral)drop(r.value.x);return;}
    const failed=result.some(r=>r.status==='rejected');
    const shown=result.filter(r=>r.status==='fulfilled'&&(!failed||r.value.kind==='area'));
    for(const r of shown)candidate.add(r.value.x);
    setBaseSuppressed(shown.some(r=>r.value.kind==='area'||(r.value.kind==='study'&&westFiles[id])));
    for(const r of result)if(r.status==='fulfilled'&&!shown.includes(r)&&r.value.x.userData.ephemeral)drop(r.value.x);
    if(failed) {
      status.textContent='一部の模型を読み込めません。現況Aを保持しています。項目を選び直すと再試行します。';
      if(v){study.value='';for(const obj of [...candidate.children])if(obj.userData.ephemeral){candidate.remove(obj);drop(obj);}}
    } else if(v) status.textContent=id==='bridge-study'?'仮説比較。原図の支点・橋の寸法は未確定。':'造成の幾何比較。史実・実地盤・排水能力は未確認。';
    window.r6Research={view:id,selected:study.value,visible:shown.map(r=>r.value.kind),error:failed};
    draw();
  }
  function setView(id,overviewAvailable){
    const changed=id!==active;active=id;hasOverview=overviewAvailable;
    const overview=id==='whole'||isOverview(id);markers.visible=id==='whole'&&hasOverview;
    routes.visible=overview&&hasOverview&&routeButton.getAttribute('aria-pressed')==='true'&&!westFiles[id];
    routeButton.hidden=!overview;
    const row=catalog.get(id);
    detail.hidden=!row?.low;
    if(row?.low)detail.onclick=()=>go(row.low);
    tools.hidden=!(id==='bridge-study'||Object.hasOwn(westFiles,id));
    if(changed){
      const list=westFiles[id]??(id==='bridge-study'?data?.bridge?.variants?.map(v=>[v.id,v.label]):null)??[];
      study.replaceChildren(new Option(id==='bridge-study'?'橋なし（仮説の非表示）':'比較を表示しない',''),...list.map(([v,n])=>new Option(n,v)));
    }
    void render();
  }
  study.addEventListener('change',()=>void render());
  routeButton.onclick=()=>{
    const flag=routeButton.getAttribute('aria-pressed')!=='true';
    routeButton.setAttribute('aria-pressed',String(flag));routes.visible=flag&&hasOverview&&(active==='whole'||isOverview(active))&&!westFiles[active];draw();
  };
  async function load(){
    const [f,b,w]=await Promise.allSettled([
      fetchJSON('./features-r6.json'),fetchJSON('./bridge-r6.json'),fetchJSON('./west-comparison.json')
    ]);
    data={areas:f.status==='fulfilled'?f.value:null,bridge:b.status==='fulfilled'?b.value:null,west:w.status==='fulfilled'?w.value:null};
    document.querySelector('#r6-load-note').textContent=[f,b,w].some(x=>x.status==='rejected')?'一部の追加資料を取得できません。既存の地形と観察機能は利用できます。':'';
    for(const a of data.areas?.areas??[]){
      if(!xyz(a.anchor))continue;
      const row={file:a.file,desc:(a.note??'現況地表の概略。観察窓は遺構の境界ではありません。')};
      if(Array.isArray(a.low)){row.low='r6-'+a.id+'-low';add(row.low,a.name+'・低視点',a.low,{...row,low:null},focus);focus.lastElementChild.hidden=true;}
      add('r6-'+a.id,a.name,a.camera,row);sprite(a.short??a.name,a.anchor);
    }
    for(const l of data.areas?.labels??[])if(['nishinomaru','nishi-yagura','old-tokaido'].includes(l.id)&&xyz(l.anchor))sprite(l.name,l.anchor);
    for(const route of data.areas?.routes??[]){
      const pts=route.points??route.proxy?.points;
      if(Array.isArray(pts)&&pts.length>=2&&pts.every(xyz))routes.add(line(pts,'#b0873f'));
    }
    if(xyz(data.bridge?.center)){
      const [x,y,z]=data.bridge.center;
      add('bridge-study','本丸西堀・架橋',data.bridge.camera??[[x-16,y+12,z+15],[x,y,z]],{file:'honmaru-A.glb',desc:'現況地表上の架橋比較。現代の整備橋、推定した土橋、計算上の橋台は同一ではありません。'});
    }
    if(data.west?.BC?.modelCamera)add('grade-study','西櫓側・造成比較',data.west.BC.modelCamera,{desc:'元地表を背景に、小範囲の断面と切土・盛土・土留めを試験。すべて未採用です。'});
    if(data.west?.BD?.camera)add('stair-study','B1・支持と排水',data.west.BD.camera,{desc:'階段下面と地面を比較。排水は別判定。部分石張りB案は参考基準、流入・放流能力は未確定。'});
    draw();
  }
  return {load,setView,isOverview,description:id=>catalog.get(id)?.desc??''};
}

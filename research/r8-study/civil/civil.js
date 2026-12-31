'use strict';
const D=window.R8_CIVIL, Q=s=>document.querySelector(s), ns='http://www.w3.org/2000/svg';
if(!D) Q('#name').textContent='比較データが欠落しています。R7台帳は3D画面から確認できます。';
else {
const terrainIds=new Set(D.terrain.map(r=>r.id));let svg;
const n=(v,d=3)=>v==null?'UNKNOWN':Number(v).toFixed(d);
function add(to,tag,attrs={},str){
 const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
 if(str)el.textContent=str;to.append(el);return el;
}
function chart(title,w=740,h=375){
 Q('#figure').replaceChildren();
 svg=add(Q('#figure'),'svg',{xmlns:ns,viewBox:'0 0 '+w+' '+h,role:'img','aria-label':title});
 add(svg,'title',{},title);add(svg,'rect',{x:0,y:0,width:w,height:h,fill:'#f4f1de'});
 add(svg,'text',{x:24,y:29,fill:'#294c39','font-size':17,'font-family':'sans-serif'},title);return svg;
}
function txt(x,y,t,fill='#294c39',font=14,anchor='start'){
 add(svg,'text',{x,y,fill,'font-size':font,'text-anchor':anchor,'font-family':'sans-serif'},t);
}
function line(p,color='#456b56',width=2,extra={}){
 add(svg,'polyline',{points:p.map(q=>q.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':width,...extra});
}
function poly(p,fill,stroke='#5c4c3b',width=1){
 add(svg,'polygon',{points:p.map(q=>q.join(',')).join(' '),fill,stroke,'stroke-width':width});
}
function options(id,label,choices,selected,paint){
 const l=document.createElement('label');l.textContent=label;
 const s=document.createElement('select');s.id=id;
 for(const x of choices)s.add(new Option(x[1],x[0]));
 s.value=selected;s.addEventListener('change',paint);l.append(s);Q('#fields').append(l);return s;
}
function table(labels,rows,el=Q('#metrics')){
 const wrap=document.createElement('div');wrap.className='table';
 const t=document.createElement('table'), h=t.createTHead().insertRow(); for(const c of labels){const th=document.createElement('th');th.scope='col';th.textContent=c;h.append(th);}
 const b=t.createTBody();for(const row of rows){const tr=b.insertRow();for(const c of row)tr.insertCell().textContent=c??'UNKNOWN';}
 wrap.append(t);el.append(wrap);
}
function note(t){const p=document.createElement('p');p.textContent=t;Q('#metrics').append(p);}
function setup(name,basis){Q('#name').textContent=name;Q('#basis').textContent=basis;Q('#fields').replaceChildren();Q('#metrics').replaceChildren();}
const B1={
 treads:9,rise:.17395,tread:.38889,width:1.50,
 variants:[
  ['natural','自然地形利用','C/D候補。地山。工数低の仮説。ただし荒天時の洗掘・転石・段形状維持。'],
  ['cut','切土整形','B候補。直接地盤支持。切土と側溝の取り合い・切羽の崩れを要確認。'],
  ['stop','木段止め','B/C候補。土踏面→段止め・地山。木の腐朽、留め杭の抜け・更新。'],
  ['bed','全面地盤支持','A/B比較。踏板→連続支持床→地盤。支持の欠損・集中浸水を要確認。'],
  ['frame','木架構','B/C比較。踏板→ささら→横桁→束→設置地盤。横ずれ・滑動・端部固定を要確認。'],
  ['hybrid','木架構＋局所基礎','B/A比較。踏板→ささら→横桁→束→局所石材→地盤。水抜き・横拘束・沈下は未確認。'],
 ]
};
const cwood='#ad7347', cstone='#858783', csoil='#aaa47a';
function stair(){
 setup('B1階段｜6つの支持仮説','R7基準：9段・蹴上約174 mm・踏面約389 mm・幅1.50 m・合計高低差約1.566 m。以下は同一基準の編集可能な展示図です。地山は模式、現況DEMの高精度測量ではありません。');
 let variant,view;
 function paint(){
  const k=variant.value, v=view.value, L=B1.tread*9, H=B1.rise*9;
  const name=B1.variants.find(q=>q[0]===k);
  chart('CIV-R8-B1 · '+name[1]+' · '+view.selectedOptions[0].textContent);
  const slope=x=>-.28+.32*x+.07*Math.sin(2*x);
  const g=Array.from({length:46},(_,i)=>{const x=-.5+i*.1;return [x,slope(x)]});
  const px=x=>78+133*x, py=y=>247-133*y;
  const project=([x,y,z])=>[88+x*121+z*47,255-y*111-z*35];
  const ground=(pts)=>poly([...pts.map(([x,y])=>[px(x),py(y)]),[px(pts.at(-1)[0]),289],[px(pts[0][0]),289]],'#ccc3aa','#927d66');
  const front=v==='profile', axon=v==='axon', cross=v==='cross';
  function cube(x,y,z,a,b,c,col){
   const P=(i,j,k)=>project([x+a*i,y+b*j,z+c*k]);
   poly([P(0,0,0),P(1,0,0),P(1,1,0),P(0,1,0)],col);
   poly([P(0,1,0),P(1,1,0),P(1,1,1),P(0,1,1)],col);
   poly([P(1,0,0),P(1,0,1),P(1,1,1),P(1,1,0)],col);
  }
  const support=['frame','hybrid'].includes(k);
  if(front||axon){
   if(front)ground(g);
   else poly([...g.map(([x,y])=>project([x,y,0])),...g.slice().reverse().map(([x,y])=>project([x,y,1.5]))],'#ded5b7','#96876d');
   if(support){
    for(const x of [.33,1.75,3.12]){
     const foot=slope(x),top=.42*x-.09, base=k==='hybrid'?.13:0;
     if(front){line([[px(x),py(foot+base)],[px(x),py(top)]],cwood,15);if(base)poly([[px(x-.14),py(foot)],[px(x+.14),py(foot)],[px(x+.14),py(foot+base)],[px(x-.14),py(foot+base)]],cstone);}
     else for(const s of [.17,1.14]){cube(x-.07,foot+base,s,.14,Math.max(.04,top-foot-base),.15,cwood);if(base)cube(x-.14,foot,s-.04,.28,base,.23,cstone);}
    }
    if(front)line([[px(0),py(-.09)],[px(L),py(.42*L-.09)]],cwood,12);
    else for(const s of [.22,1.2])line([project([0,-.09,s]),project([L,.42*L-.09,s])],cwood,12);
   }else if(k==='bed'||k==='cut'||k==='stop'){
    for(let i=0;i<9;i++){
     const x=i*B1.tread,y=(i+1)*B1.rise-.06,h=Math.max(.04,y-slope(x));
     if(front)poly([[px(x),py(y)],[px(x+B1.tread),py(y)],[px(x+B1.tread),py(y-h)],[px(x),py(y-h)]],csoil,'#867650',.5);
     else cube(x,y-h,0,B1.tread,h,1.5,csoil);
    }
   }
   for(let i=0;i<9;i++){
    const x=i*B1.tread,y=k==='natural'?slope(x)+.04:(i+1)*B1.rise;
    const col=k==='natural'||k==='cut'?csoil:cwood;
    if(front)line([[px(x),py(y)],[px(x+B1.tread),py(y)]],col,6);
    else cube(x,y-.055,0,B1.tread,.055,1.50,col);
   }
  }else if(cross){
   const Y=y=>272-133*y,X=x=>250+133*x;
   line([[-.4,.4],[0,.37],[.75,.33],[1.5,.30],[1.9,.27]].map(([x,y])=>[X(x),Y(y)]),'#827450',4);
   line([[X(0),Y(.9)],[X(1.5),Y(.9)]],cwood,11);
   for(const x of [.22,1.28])line([[X(x),Y(.86)],[X(x),Y(support?.42:.35)]],support?cwood:csoil,support?15:26);
   if(k==='hybrid')for(const x of [.22,1.28])line([[X(x-.17),Y(.39)],[X(x+.17),Y(.39)]],cstone,10);
   txt(X(.75),Y(1.12),'幅 1.50 m（比較寸法）','#294c39',14,'middle');
  }else{
   for(let i=0;i<9;i++){
    const q=80+i*B1.tread*145;poly([[q,77],[q+B1.tread*145,77],[q+B1.tread*145,294],[q,294]],i%2===0?'#d0a779':'#e0be94');
   }
   txt(85,322,'長さ 3.50 m（9踏面の単純和）');
   if(support)for(const x of [.33,1.75,3.12])for(const y of [109,262])add(svg,'circle',{cx:80+x*145,cy:y,r:7,fill:cstone});
  }
  txt(25,354,'参考模型・座標非連結｜支持力・実荷重・歴史的採用 未確認');
  Q('#metrics').replaceChildren();note(name[2]);note('自然地形・切土・全面支持は地山の連続・侵食を、木造支持は支点の連続と横拘束・交換を検査。床の下面に空間があることだけを不合格とはしません。資材・工数・地盤耐力の現地数量はUNKNOWNです。');
  table(['比較','使途仮説・検査の焦点'],B1.variants.map(q=>q.slice(1)));
 }
 variant=options('stair-case','構法',B1.variants,'hybrid',paint);
 view=options('stair-view','図種',[['axon','立体比較'],['profile','縦断'],['cross','横断'],['plan','平面']],'axon',paint);paint();
}
function axes(title,pairs,lo,hi,end,xUnit='水平距離 m'){
 chart(title);const x=t=>66+631*t/end,y=h=>305-255*(h-lo)/(hi-lo);
 for(let j=0;j<=5;j++){const v=lo+(hi-lo)*j/5;line([[66,y(v)],[697,y(v)]],'#d4d1b8',1);txt(60,y(v)+4,n(v,1),'#516952',11,'end');}
 for(let j=0;j<=5;j++){const v=end*j/5;txt(x(v),327,n(v,1),'#516952',11,'middle');}
 for(const [p,c,w] of pairs)line(p.map(([a,b])=>[x(a),y(b)]),c,w);
 txt(340,349,xUnit);txt(35,56,'m');
 return {x,y};
}
function bridge(){
 setup('本丸西堀｜橋面と取付','史料上の支点・橋長は未確定。切断された土橋と木橋推定を、現代の橋・設計と区別。北堀・北条丸西堀の柱穴は転用しません。');
 let a,b;
 function paint(){
  const c=a.value,d=D.deck[c],listed=D.profiles, yy=[...listed.map(q=>q.ground),...listed.flatMap(q=>[q.A,q.B,q.C].filter(x=>x!==null))],end=listed.at(-1).s;
  const old=listed.filter(q=>q[c]!=null).map(q=>[q.s,q[c]]), g=listed.map(q=>[q.s,q.ground]);
  const near=s=>listed.find(q=>q.s===s).ground;
  const newer=[[d.start,near(d.start)],[d.end,near(d.end)]];
  const pairs=[[g,'#3c6650',3]];
  if(b.value==='old'||b.value==='both')pairs.push([old,'#9d7236',4]);
  if(b.value==='match'||b.value==='both')pairs.push([newer,'#4769a1',4]);
  axes('CIV-R8-BR · '+c+'案｜緑：DEM、茶：R6試行、青：端点合わせ試行',pairs,Math.floor(Math.min(...yy)),Math.ceil(Math.max(...yy)),end);
  Q('#metrics').replaceChildren();
  table(['比較断面サンプルのみ','左','右'],[['旧版の橋面－地表 m',...d.endResidualOldM.map(x=>n(x))],['新・端点での差 m','0（定義上）','0（定義上）']]);
  note('新仮説の橋面勾配 '+n(d.gradePct,1)+'%、橋面上端と地表の最小差 '+n(d.minUnderDeckM)+' m。負値は床厚を差し引くまでもなく断面線上で干渉を示す。端点合わせは通行や支持の証明でない。');
  note('小規模な橋台・台座は二支点と側方排水、桁・床板を交換可能にする案。新案の橋台寸法、地盤支持、取付通路造成量、最低通水断面はUNKNOWN。城郭パーツCADは旧R6地形の据付試験で段差が残り、供給未確定。');
 }
 a=options('bridge-case','比較線',[['A','A 土橋＋短木橋'],['B','B 木橋中心'],['C','C 局所支持']],'A',paint);
 b=options('bridge-line','表示',[['both','同一目盛の重ね比較'],['old','R6試行のみ'],['match','端点合わせのみ'],['none','橋なし']],'both',paint);paint();
}
function drainage(){
 setup('西側排水｜局所勾配と処理方法','候補線はR7収録のDEM探索（0.125 m格子）による計画溝底。現況路の実測、水理計算、洪水時の流末確認とは別です。部分石張りB案を暫定比較基準として維持します。');
 let o,m;
 const methods=[['plain','素掘り','掘削・交換が容易。急勾配の表面洗掘・濁水に注意。'],['part','部分石張りB','曲がり・急勾配・落差に集中的に保護。石張り端部の潜掘が課題。'],['all','全面石張り','底と側面保護、勾配・継目・出口付近の侵食は別評価。'],['wood','木材補強','交換しやすいが腐朽、木端周辺の水みち、浮き上がりは未確認。'],['drop','段差・減勢','落差の位置を分散。受けと出口の侵食・閉塞を要確認。'],['out','流末保護','出口の受け・散水範囲を要確認。流出先は未確定。'],['natural','自然地形利用','造成量を抑える候補。流向、越流、盛土側への侵食を要確認。']];
 function paint(){
  const r=D.corridors[Number(o.value)-1],sel=methods.find(q=>q[0]===m.value);
  const ymin=Math.floor(Math.min(...D.corridors.flatMap(q=>q.points.map(x=>x[1])))), ymax=Math.ceil(Math.max(...D.corridors.flatMap(q=>q.points.map(x=>x[1])))),end=Math.ceil(Math.max(...D.corridors.map(x=>x.lengthM)));
  const {x,y}=axes('CIV-R8-DR · 溝底縦断｜候補 '+r.id+'（赤：最大勾配区間）',[[r.points,'#286c83',3]],ymin,ymax,end);
  const hit=r.points.filter(([s])=>s>=r.steepestRangeM[0]-1e-7&&s<=r.steepestRangeM[1]+1e-7);
  line(hit.map(([s,h])=>[x(s),y(h)]),'#aa4d32',5);
  Q('#metrics').replaceChildren();
  table(['水平延長 m','最大下り %','該当区間 m','逆勾配区間'],[[n(r.lengthM),n(r.steepestPct,2),r.steepestRangeM.map(x=>n(x)).join('–'),r.upslopeEdges]]);
  note('勾配＝100×落差÷区間水平距離。最大値は節点間の局所値で、全区間の平均値ではない。短い細分点は地形源の精度を増やさない。');
  note(sel[1]+'：'+sel[2]+' この対策は図の既存探索線を変更しない。排水能力・流量・流速は降雨、土質、溝断面と流末が揃うまでUNKNOWN。');
  table(['処理法','比較上の留意点'],methods.map(q=>q.slice(1)));
 }
 o=options('drain-route','探査候補',D.corridors.map(r=>[String(r.id),'候補 '+r.id]),'1',paint);
 m=options('drain-method','対策',methods,'part',paint);paint();
}
function foundation(id){
 setup('曲輪配置｜地盤との取り合い','R7現況メッシュ三角面の内挿。R7中心・90°回転・東西南北3 m移動の同じ矩形を比較。境界・設置可能区域・考古学上の支点は未確定。');
 const r=D.terrain.find(q=>q.id===id)||D.terrain[0];
 let select=options('ground-facility','施設',D.terrain.map(q=>[q.id,q.name]),r.id,()=>location.hash=select.value);
 chart('CIV-R8-GR · '+r.name+'｜支点6点の標高（R7比較矩形）');
 const q=r.cases[0];
 if(q.supports){
  const lo=Math.min(...q.supports),hi=Math.max(...q.supports), X=i=>112+220*Math.floor(i/2),Y=(v,i)=>265-(v-lo)*118/Math.max(.15,hi-lo)-(i%2)*65;
  for(let i=0;i<6;i++){const sy=Y(q.supports[i],i);
   line([[X(i),sy],[X(i),84-(i%2)*32]],'#aa784f',8);
   add(svg,'circle',{cx:X(i),cy:sy,r:7,fill:'#516952'});
   txt(X(i)+13,sy+4,n(q.supports[i])+' m','#344634',14);
  }
  txt(29,335,'表示は支点相対高を強調（縮尺不同）。柱・束の耐力・沈下・滑動は未検証。');
 }
 table(['比較','面内高低差 m','原高さ浮き/埋没 m','支点調整幅 m','局所切土 m³','局所盛土 m³','切盛併用 m³'],
   r.cases.map(q=>[q.name,n(q.rangeM),n(q.directMaxGapM)+' / '+n(q.directMaxBurialM),n(q.supportMaxShimM),n(q.cutOnlyAtMinM3),n(q.fillOnlyAtMaxM3),n(q.levelCutM3)+' / '+n(q.levelFillM3)]));
 note('入力 '+r.asset+'｜矩形 '+r.footprint.join('×')+' m。土量は20×20セル中心の地表と、矩形内の比較水平面との差×面積の和。切土のみ＝最小、盛土のみ＝最大、切盛併用＝中間高。法面、排水、支持工幅、矩形外、施工数量は含まない。全面造成は範囲未確定のためUNKNOWN。');
 note('自然地形に直接配置するより、支点高さを個別調整する方法、通行と史料を確認してから向き・場所を変える方法を先に検討。支点の高さ差だけで支持力や接触面積、史料上の適合を判定しない。');
}
function render(){
 const id=location.hash.slice(1).toLowerCase()||'y7-b1';
 Q('#viewer').href='../viewer/index.html?facility='+encodeURIComponent(id);
 if(id==='y7-b1')stair();else if(id==='y7-bridge')bridge();else if(id==='y7-drain')drainage();else if(terrainIds.has(id))foundation(id);else{
  setup('施設の比較資料は未作成','位置・対象施設を確定せず、土量・勾配をUNKNOWNとします。');Q('#figure').replaceChildren();svg=null;
 }
 Q('#svg').hidden=!svg;
}
Q('#svg').onclick=()=>{if(!svg)return;const href=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)],{type:'image/svg+xml;charset=utf-8'})),a=document.createElement('a');a.href=href;a.download='Yamanaka-R8-civil-'+location.hash.slice(1)+'.svg';a.click();setTimeout(()=>URL.revokeObjectURL(href),1000);};
table(['施設ID','項目','値','単位','出所'],D.legacyRows.map(q=>[q.facility_id,q.label,q.value,q.unit,q.source]),Q('#legacy'));
window.addEventListener('hashchange',render);render();
}

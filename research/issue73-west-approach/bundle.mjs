import {cp,mkdir,readFile,readdir,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
const [prior,gen,out]=process.argv.slice(2).map(resolvePath);
function resolvePath(p){return resolve(p);}
if(!out||new Set([prior,gen,out]).size!==3)throw Error('Three distinct directories required');
await mkdir(out);
for(const f of await readdir(prior))if(f!=='contents.SHA256SUMS')await cp(join(prior,f),join(out,f),{recursive:true});
await mkdir(join(out,'approach'));
const j=JSON.parse(await readFile(join(gen,'approach.json'),'utf8'));
for(const f of ['approach.json',...Object.keys(j.options).map(o=>o+'.glb')])await cp(join(gen,f),join(out,'approach',f));
const width=join(out,'index.html'), app=join(out,'viewer.mjs');
function once(s,a,b){if(s.split(a).length!==2)throw Error('Unmatched exact anchor: '+a);return s.replace(a,b);}
let h=await readFile(width,'utf8'),js=await readFile(app,'utf8');
h=once(h,'<title>山中城｜西木戸口 階段と門道</title>','<title>山中城｜西木戸口 城外から城内へ</title>');
h=once(h,'<h1>西木戸口 階段と門道</h1><p>急斜面を何段でつなげるか。西（城外）から門を通り、東（城内）へ登る模型です。</p>','<h1>西木戸口 城外から城内へ</h1><p>門の下で途切れていた階段を、城外側の始点からつなぐ参考模型です。</p>');
h=once(h,'<option value="B1" selected>','<option value="R5" selected>R5：斜面横断＋踊り場</option><option value="R1">R1：直線延長</option><option value="R2">R2：折返し</option><option value="R3">R3：斜面横断</option><option value="R4">R4：切通し寄り</option><option value="B1">');
h=once(h,'<option value="front">正面・西から</option>','<option value="route" selected>全経路・広域斜視</option><option value="front">始点から門へ</option><option value="walk">経路に沿った目線</option>');
h=once(h,'<div id="status"','<label for="walk-progress">経路上の位置（模型上の目線）</label><input id="walk-progress" type="range" min="0" max="100" value="0"><p>通過する目線は両開き姿勢で確認してください。閉扉でも視点操作はできますが、通行できるという意味ではありません。</p><div id="status"');
h=once(h,'<section id="c-fnd-comparison"',`<section id="route-comparison"><h2>城外から城内までの縦断・平面</h2><div id="route-chart"></div><label>横断の位置 <input id="cross-progress" type="range" min="0" max="100" value="33"></label><div id="route-cross"></div><p>東西方向だけでなく、曲がりに沿って測った水平累計距離。青の側溝は排水経路の概念です。造成・盛土支持・排水性能・実物安全性は確定していません。</p></section><section id="c-fnd-comparison"`);
js=once(js,'let cfnd,stairs;','let cfnd,stairs,approach;');
js=once(js,"const support=terrain.value==='A'&&!isPeripheral(k)?-3.4:0;",`
 const r=approach?.options[terrain.value]||approach?.options.R5;
 if(r&&!isPeripheral(k)&&['route','top','front','walk','east','side'].includes(mode)){
   const center=new THREE.Vector3(-4,-1.9,2.4);
   const f=Math.tan(THREE.MathUtils.degToRad(camera.fov*.5))*Math.min(1,camera.aspect);
   if(mode==='top'||mode==='route'){
      let d=Math.max(22,13/Math.max(.14,f));
      orbit.maxDistance=Math.max(65,d*1.5);camera.far=Math.max(120,d*3);
      camera.position.copy(center).add(mode==='top'?v(.001,d,.001):v(-.70*d,.68*d,.47*d));
      orbit.target.copy(center);
   }else if(mode==='front'||mode==='walk'){
      const a=r.route;const s= mode==='front'?0:r.length_m*(+el('walk-progress').value/100);
      let pair=0;while(pair<a.length-2&&a[pair+1][0]<s)pair+=2;
      const u=a[pair],w=a[Math.min(pair+1,a.length-1)],q=(s-u[0])/Math.max(1e-9,w[0]-u[0]);
      const ix=THREE.MathUtils.lerp(u[1],w[1],q),iy=THREE.MathUtils.lerp(u[2],w[2],q),iz=THREE.MathUtils.lerp(u[3],w[3],q)-548.66;
      camera.position.set(ix,iz+1.62,-iy);
      const d=v(w[1]-u[1],0,-(w[2]-u[2])).normalize().multiplyScalar(3);
      orbit.target.copy(camera.position).add(d);orbit.target.y-=.35;
      if(mode==='front')orbit.target.set(0,1.2,0);
   }else{
      camera.position.fromArray(mode==='east'?[4.15,1.6,0]:[-4.25,10,-29]);
      orbit.target.fromArray(mode==='east'?[-5,-.5,0]:[-4.6,-1.5,1.5]);
   }
   camera.up.set(0,1,0);camera.updateProjectionMatrix();camera.lookAt(orbit.target);orbit.update();
   diagnostics.routeCamera={mode,eye:camera.position.toArray(),target:orbit.target.toArray()};
   return;
 }
 const support=terrain.value==='A'&&!isPeripheral(k)?-3.4:0;`);
js=once(js,"const stair=stairs.designs[s];if(pack&&isGate(k))pack.group.position.y=cfnd.gates[k]?.[stair?'C1':s]?.shift_m??0;","const stair=stairs.designs[s],road=approach.options[s];if(pack&&isGate(k))pack.group.position.y=cfnd.gates[k]?.[stair||road?'C1':s]?.shift_m??0;");
js=once(js,"s==='none'?'非表示':stair?","s==='none'?'非表示':road?s+' '+road.title:stair?");
js=once(js,"s!=='none'&&!stair){","s!=='none'&&!stair&&!road){");
js=once(js,'  profileGraph(s);',`  profileGraph(s);
  routeChart(s);routeCross(s);
  if(road&&!isPeripheral(k)){
    metric('開始地点・全長',road.start+' / '+road.length_m.toFixed(2)+' m');
    metric('幅・外側階段',road.width_m.toFixed(2)+' m / '+road.outer_treads+'段＋B1 9段');
    metric('切土・盛土（B1への追加）',road.soil.cut_m3.toFixed(2)+' / '+road.soil.fill_m3.toFixed(2)+' m³');
    metric('対象範囲','選定した始点から門を越えた地点まで。実際の施工、支持・排水は未確定。');
  }`);
js=once(js,'function profileGraph(s){',`function routeCross(s){
 const box=el('route-cross');box.replaceChildren();
 const p=(approach.options[s]||approach.options.R5).cross_sections;
 const c=p[Math.round((p.length-1)*Number(el('cross-progress').value)/100)];
 const ns='http://www.w3.org/2000/svg',g=document.createElementNS(ns,'svg');
 g.setAttribute('viewBox','0 0 740 150');g.setAttribute('role','img');g.setAttribute('aria-label','経路横断');
 const all=c.points.flatMap(q=>q.slice(1)).concat(c.deck_m);
 const lo=Math.min(...all), hi=Math.max(...all);
 const xx=x=>380+x*180,yy=z=>120-87*(z-lo)/Math.max(.2,hi-lo);
 for(const [idx,color] of [[1,'#9ea3a6'],[2,'#98d3a1'],[3,'#ffd38b']]){
   const l=document.createElementNS(ns,'polyline');
   const xy=idx===3?[[-.75,c.deck_m],[.75,c.deck_m]]:c.points.map(q=>[q[0],q[idx]]);
   l.setAttribute('points',xy.map(([x,z])=>xx(x)+','+yy(z)).join(' '));l.setAttribute('stroke',color);
   l.setAttribute('stroke-width','2.5');l.setAttribute('fill','none');g.append(l);
 }
 const title=document.createElementNS(ns,'text');title.setAttribute('x',30);title.setAttribute('y',24);title.setAttribute('fill','#eee');
 title.textContent='横断 '+c.at_m.toFixed(2)+' m / 灰：B1　緑：造成後　橙：通行面（左右 ±0.75 m）';g.append(title);box.append(g);
}
function routeChart(s){
 const wrap=el('route-chart');wrap.replaceChildren();const a=approach.options[s]||approach.options.R5;
 const ns='http://www.w3.org/2000/svg';
 function add(parent,n,props){
   const e=document.createElementNS(ns,n);
   for(const [k,v] of Object.entries(props))e.setAttribute(k,v);parent.append(e);return e;
 }
 const row=a.route, zmin=Math.min(...row.map(q=>q[3])),zmax=Math.max(...row.map(q=>q[3]));
 const svg=add(wrap,'svg',{viewBox:'0 0 760 300',role:'img','aria-label':'全経路の縦断図と平面図'});
 function label(x,y,text){add(svg,'text',{x,y,fill:'#eee','font-size':15}).textContent=text;}
 const xy=row.map(([d,,,z])=>[(50+650*d/a.length_m),(118-77*(z-zmin)/Math.max(1,zmax-zmin))]);
 add(svg,'path',{d:'M50 118H700',fill:'none',stroke:'#819384'});
 add(svg,'polyline',{points:xy.map(q=>q.join(',')).join(' '),stroke:'#ffca7c','stroke-width':2,fill:'none'});
 label(50,24,'縦断：'+zmin.toFixed(2)+' → '+zmax.toFixed(2)+' m （縦方向を拡大）');
 label(50,144,'城外 '+a.start);label(591,144,'城内・'+a.length_m.toFixed(2)+' m');
 const plan=([,x,y])=>[322+27*x,218-8*y];
 add(svg,'polyline',{points:row.map(q=>plan(q).join(',')).join(' '),stroke:'#91e5cb','stroke-width':3,fill:'none'});
 const start=plan(row[0]);add(svg,'circle',{cx:start[0],cy:start[1],r:5,fill:'#ffd18a'});
 add(svg,'circle',{cx:322,cy:218,r:5,fill:'#ffcb76'});
 label(50,179,'平面：左が西、上が北 （南北方向を圧縮）');label(327,237,'門');
 if(a.drain_ENZ.length)add(svg,'polyline',{points:a.drain_ENZ.map(([x,y])=>plan([0,x,y]).join(',')).join(' '),stroke:'#68bdfa','stroke-width':3,fill:'none'});
}
function profileGraph(s){`);
js=once(js,'  renderer=new THREE.WebGLRenderer',`  approach=decode(await bytes('approach/approach.json'));
  if(approach.baseline.B1_sha256!==stairs.designs.B1.asset.sha256)throw Error('進入路入力とB1の不一致');
  for(const [type,model] of Object.entries(approach.options)){
     const parsed=await loader.parseAsync(await bytes('approach/'+type+'.glb',model.model),'');
     parsed.scene.traverse(o=>{if(o.isMesh){o.geometry.computeVertexNormals();o.material.polygonOffset=Boolean(!o.name.includes('造成'));o.material.polygonOffsetFactor=-1;o.material.polygonOffsetUnits=-2;}});
     const routeLine=[];
     for(const [i,r] of model.route.entries())if(i%2===0||i===model.route.length-1)routeLine.push(v(r[1],r[3]-548.66+.035,-r[2]));
     const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints(routeLine),new THREE.LineBasicMaterial({color:'#e8d7a3'}));
     line.name='経路中心線';parsed.scene.add(line);
     ground[type]=parsed.scene;
  }
  el('cross-progress').addEventListener('input',()=>routeCross(terrain.value));
  el('walk-progress').addEventListener('input',()=>{view.value='walk';cameraView('walk',model.value);draw();});
  renderer=new THREE.WebGLRenderer`);
await writeFile(width,h);await writeFile(app,js);
await cp(new URL('README.md',import.meta.url),join(out,'READ-ME-FIRST.md'));

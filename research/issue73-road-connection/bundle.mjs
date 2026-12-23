// The PR #78 offline viewer is an immutable input; a derivative is made in out.
import {mkdir,cp,readdir,readFile,writeFile} from 'node:fs/promises';
import {resolve,join} from 'node:path';
import {createHash} from 'node:crypto';
const [prior,g,out]=process.argv.slice(2).map(x=>resolve(x));
if(!out||new Set([prior,g,out]).size!==3)throw Error('distinct prior, generated, output directories required');
const j=JSON.parse(await readFile(join(g,'road.json')));
const variants=Object.entries(j.options).filter(([,d])=>d.model);
await mkdir(out);
for(const f of await readdir(prior))if(f!=='contents.SHA256SUMS')await cp(join(prior,f),join(out,f),{recursive:true});
const fixedPath=join(out,'approach','approach.json');
const a=JSON.parse(await readFile(fixedPath,'utf8'));
for(const [key,record] of variants){
  if(a.options[key]||!/^[A-Z0-9]+$/.test(key))throw Error('variant collision');
  const b=await readFile(join(g,key+'.glb'));
  if(b.length!==record.model.sizeBytes||createHash('sha256').update(b).digest('hex')!==record.model.sha256)throw Error('model checksum');
  a.options[key]=record;await writeFile(join(out,'approach',key+'.glb'),b);
}
a.road_research={selected:j.selected,road_source:j.road_source,baseline_label:j.baseline_label,road_guide:JSON.parse(await readFile(new URL('road-guide.json',import.meta.url)))};
await writeFile(fixedPath,JSON.stringify(a));
const hPath=join(out,'index.html'),jsPath=join(out,'viewer.mjs');
let h=await readFile(hPath,'utf8'), s=await readFile(jsPath,'utf8');
function once(t,f,b){if(t.split(f).length!==2)throw Error('missing or repeated anchor '+f);return t.replace(f,b);}
h=once(h,'<title>山中城｜西木戸口 城外から城内へ</title>','<title>山中城｜西木戸口 道路の接続候補</title>');
h=once(h,'<h1>西木戸口 城外から城内へ</h1><p>門の下で途切れていた階段を、城外側の始点からつなぐ参考模型です。</p>','<h1>西木戸口 城外道路の接続候補</h1><p>T1の現代道路候補からR5（P3）、西木戸口門、城内側まで。史実上の経路や、現在歩ける道を示すものではありません。</p>');
h=once(h,'<option value="R5" selected>',variants.map(([k,r])=>'<option value="'+k+'"'+(k===j.selected?' selected':'')+'>'+k+'：'+r.title+'</option>').join('')+'<option value="R5">');
h=once(h,'<option value="front">始点から門へ</option>','<option value="front">城外道路から門へ</option><option value="landing">門前踊り場・城外から</option>');
h=once(h,'<h2>城外から城内までの縦断・平面</h2>','<h2>城外から城内までの縦断・平面</h2><p>金は通路、濃灰の破線は現代道路候補のおおよその路心、青は既存模型の側溝と末端の概念線。現代道路T1は地理院地図と空中写真の手読取り位置のみ。航空写真や地図画像は配布物に含まれません。</p>');
s=once(s,"['route','top','front','walk','east','side'].includes(mode)","['route','top','front','walk','east','side','landing'].includes(mode)");
s=once(s,'const center=new THREE.Vector3(-4,-1.9,2.4);',`
   const bounds=r.route.reduce((v,[,x,y,z])=>[Math.min(v[0],x),Math.max(v[1],x),Math.min(v[2],y),Math.max(v[3],y),Math.min(v[4],z),Math.max(v[5],z)],[Infinity,-Infinity,Infinity,-Infinity,Infinity,-Infinity]);
   const center=new THREE.Vector3((bounds[0]+bounds[1])/2,(bounds[4]+bounds[5])/2-548.66,-(bounds[2]+bounds[3])/2);
   const spread=Math.max(6,Math.hypot(bounds[1]-bounds[0],bounds[3]-bounds[2],bounds[5]-bounds[4])/2+3);
`);
s=once(s,'let d=Math.max(22,13/Math.max(.14,f));','let d=Math.max(22,(spread*1.12)/Math.max(.04,f));');
s=once(s,"}else if(mode==='front'||mode==='walk'){","}else if(mode==='landing'){camera.position.set(-5.65,1.88,1.1);orbit.target.set(-2.1,.35,0);}else if(mode==='front'||mode==='walk'){");
s=once(s,"if(mode==='front')orbit.target.set(0,1.2,0);","if(mode==='front'&&!r.extension_length_m)orbit.target.set(0,1.2,0);");
s=once(s,"camera.position.fromArray(mode==='east'?[4.15,1.6,0]:[-4.25,10,-29]);\n      orbit.target.fromArray(mode==='east'?[-5,-.5,0]:[-4.6,-1.5,1.5]);",`
      if(mode==='east'){camera.position.set(5.0,1.6,-.25);orbit.target.set(-9,-.7,1.5);}
      else{camera.position.copy(center).add(v(0,spread*.55,-spread*2.3));orbit.target.copy(center);}
`);
s=once(s,"metric('切土・盛土（B1への追加）',road.soil.cut_m3.toFixed(2)+' / '+road.soil.fill_m3.toFixed(2)+' m³');",`
    metric(road.extension_length_m?'切土・盛土（今回の追加分）':'切土・盛土（B1への追加）',road.soil.cut_m3.toFixed(2)+' / '+road.soil.fill_m3.toFixed(2)+' m³');
    if(road.extension_length_m){
      metric('今回延長・最大坂路勾配',road.extension_length_m.toFixed(2)+' m / '+road.extension_max_ramp_pct.toFixed(1)+'%');
      metric('T1の参考標高（1m DEM）',road.road_start_reference.sampled_1m_DEM_approx_m.toFixed(2)+' m、道の実測高さではありません');
      metric('地表レイヤー',approach.road_research.baseline_label);
      metric('現地・史実・排水','接続先の実際の路面・道路境界・通行可否・排水先は未確認。');
    }
`);
s=once(s,"const plan=([,x,y])=>[322+27*x,218-8*y];",`
 const minX=Math.min(...row.map(q=>q[1])),maxX=Math.max(...row.map(q=>q[1]));
 const minY=Math.min(...row.map(q=>q[2])),maxY=Math.max(...row.map(q=>q[2]));
 const plan=([,x,y])=>[55+640*(x-minX)/Math.max(1,maxX-minX),274-64*(y-minY)/Math.max(1,maxY-minY)];
 const gate=plan([0,0,0]);
`);
s=once(s,"add(svg,'circle',{cx:322,cy:218,r:5,fill:'#ffcb76'});","add(svg,'circle',{cx:gate[0],cy:gate[1],r:5,fill:'#ffcb76'});");
s=once(s,"label(327,237,'門');","label(gate[0]+8,gate[1]+3,'門');");
s=once(s,"const start=plan(row[0]);add(svg,'circle',{cx:start[0],cy:start[1],r:5,fill:'#ffd18a'});",`
 const start=plan(row[0]);add(svg,'circle',{cx:start[0],cy:start[1],r:5,fill:'#ffd18a'});
 if(a.extension_length_m){const k=row.findIndex(p=>Math.abs(p[0]-a.seam_station_m)<1.e-6);const q=plan(row[k]);add(svg,'circle',{cx:q[0],cy:q[1],r:5,fill:'#ffffff'});label(q[0]+8,q[1]+3,'P3');}
`);
s=once(s,"el('cross-progress').addEventListener('input',",`
  for(const [key,gp] of Object.entries(ground)){
   const a=approach.options[key];if(!a?.road_start_reference)continue;
   const start=a.route[0];const m=new THREE.Mesh(new THREE.SphereGeometry(.35,12,8),new THREE.MeshBasicMaterial({color:'#fee197'}));
   m.name='T1（現代道路の参考接続点、実測なし）';m.position.set(start[1],start[3]-548.66+.22,-start[2]);gp.add(m);
   const guidePoints=approach.road_research.road_guide.points_ENH_m.map(([x,y,z])=>v(x,z-548.66+.29,-y));
   const guideMaterial=new THREE.LineDashedMaterial({color:'#334556',dashSize:.65,gapSize:.42,depthTest:false});
   const roadGuide=new THREE.Line(new THREE.BufferGeometry().setFromPoints(guidePoints),guideMaterial);
   roadGuide.name='現代道路のおおよその路心（地図読取り、幅・高さの測量なし）';
   roadGuide.computeLineDistances();gp.add(roadGuide);
  }
  el('cross-progress').addEventListener('input',`);
await writeFile(hPath,h);await writeFile(jsPath,s);
await cp(new URL('README.md',import.meta.url),join(out,'READ-ME-FIRST.md'));

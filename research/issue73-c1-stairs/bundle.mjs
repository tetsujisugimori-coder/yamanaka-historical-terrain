import {cp,mkdir,readdir,readFile,writeFile} from 'node:fs/promises';
import {join,resolve} from 'node:path';
const [prior,gen,dest]=process.argv.slice(2).map(p=>resolve(p));
if(!dest||dest===prior||dest===gen)throw Error('expected new dest');
await mkdir(dest);
for(const f of await readdir(prior))if(f!=='contents.SHA256SUMS')await cp(join(prior,f),join(dest,f),{recursive:true});
await mkdir(join(dest,'stairs'));
const manifest=JSON.parse(await readFile(join(gen,'stairs.json'),'utf8'));
for(const p of ['stairs.json',...Object.keys(manifest.designs).map(k=>k+'.glb')])await cp(join(gen,p),join(dest,'stairs',p));
const sheet=join(dest,'index.html'),viewer=join(dest,'viewer.mjs');
const replace=(s,a,b)=>{if(s.split(a).length!==2)throw Error(a);return s.replace(a,b);};
let html=await readFile(sheet,'utf8');
html=replace(html,'<title>山中城｜西木戸口 局所造成比較</title>','<title>山中城｜西木戸口 階段と門道</title>');
html=replace(html,'<h1>西木戸口 局所造成比較</h1><p>門道と支持面を一体で考える、比較模型 C-FND。</p>','<h1>西木戸口 階段と門道</h1><p>急斜面を何段でつなげるか。西（城外）から門を通り、東（城内）へ登る模型です。</p>');
html=replace(html,'<option value="C1" selected>','<option value="B1" selected>B1：直線階段</option><option value="B2">B2：中間踊り場</option><option value="B3">B3：横へずらす</option><option value="B4">B4：上り口の切土と階段</option><option value="C1">');
html=replace(html,'<div id="section-graph"></div>','<div id="section-graph"></div><div id="stair-section"></div>');
await writeFile(sheet,html);
let js=await readFile(viewer,'utf8');
js=replace(js,'let cfnd;','let cfnd,stairs;');
js=replace(js,'if(pack&&isGate(k))pack.group.position.y=cfnd.gates[k]?.[s]?.shift_m??0;',`const stair=stairs.designs[s];if(pack&&isGate(k))pack.group.position.y=cfnd.gates[k]?.[stair?'C1':s]?.shift_m??0;
`);
js=replace(js,"s==='none'?'非表示':s==='A'?","s==='none'?'非表示':stair?'C1派生の階段比較 '+s:s==='A'?");
js=replace(js,"  profileGraph(s);","  profileGraph(s);\n  if(stair&&!isPeripheral(k)){metric('追加階段',stair.count+'段・蹴上げ '+stair.riser_mm.toFixed(1)+' mm・踏面 '+stair.tread_mm.toFixed(1)+' mm');metric('追加切土／盛土',stair.extra_cut_m3.toFixed(3)+' / 0 m³（模型）');metric('通行・支持','HOLD：外側取付き・踏段下支持・排水出口を確定していません。');}");
js=replace(js,"  }else if(!isPeripheral(k)&&s!=='none'){","  }else if(!isPeripheral(k)&&s!=='none'&&!stair){");
js=replace(js,"function profileGraph(s){",`function profileGraph(s){
 const d=stairs.designs[s], e=el('stair-section');e.replaceChildren();
 if(d&&el('section').value==='profile'){
   const ns='http://www.w3.org/2000/svg', svg=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'polyline');
   svg.setAttribute('viewBox','0 0 500 145');svg.setAttribute('role','img');svg.setAttribute('aria-label','追加階段の縦断面、西から東へ上る');
   p.setAttribute('points',d.profile.map(([x,z])=>((x+8)*100)+','+((548.5-z)*51)).join(' '));
   p.setAttribute('stroke','#eac883');p.setAttribute('stroke-width','2');p.setAttribute('fill','none');svg.append(p);e.append(svg);
   const txt=document.createElement('p');txt.textContent='追加階段の縦断面 / 標高 '+d.high_low_m[1].toFixed(3)+' → '+d.high_low_m[0].toFixed(3)+' m';e.append(txt);
 }`);
js=replace(js,"  renderer=new THREE.WebGLRenderer",`  stairs=decode(await bytes('stairs/stairs.json'));
  if(stairs.source.C1.sha256!==cfnd.assets['C1.glb'].sha256)throw Error('階段入力とC1の不一致');
  diagnostics.treadRenderBias={};
  for(const [kind,d] of Object.entries(stairs.designs)){
    const parsed=await loader.parseAsync(await bytes('stairs/'+kind+'.glb',d.asset),'');
    parsed.scene.traverse(o=>{
      if(!o.isMesh)return;
      o.geometry.computeVertexNormals();
      if(/^tread[ _]?[0-9]+$/.test(o.name)){
        // Soil can meet the tread exactly. View-only depth bias, never a transform.
        o.material=o.material.clone();
        Object.assign(o.material,{polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-4});
        o.userData.renderTreadBias=true;
      }
    });
    diagnostics.treadRenderBias[kind]=parsed.scene.children.filter(o=>o.userData.renderTreadBias).length;
    if(diagnostics.treadRenderBias[kind]!==d.count)
      throw Error('踏面表示の識別が寸法表と異なります');
    ground[kind]=parsed.scene;
  }
  renderer=new THREE.WebGLRenderer`);
await writeFile(viewer,js);

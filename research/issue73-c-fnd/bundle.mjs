/** Build only a new offline folder. PR74 sources and existing bundles stay unchanged. */
import { readFile, writeFile, cp, mkdir, readdir } from 'node:fs/promises';
import { join, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const [prior,out,gen]=process.argv.slice(2).map(resolvePath);
function resolvePath(s){return resolve(s);}
if(!prior||!out||!gen||out===prior||out===gen)throw Error('node bundle.mjs PRIOR_OFFLINE NEW_OFFLINE GENERATED');
const here=dirname(fileURLToPath(import.meta.url));
await mkdir(out,{recursive:false});
for(const p of await readdir(prior))await cp(join(prior,p),join(out,p),{recursive:true,errorOnExist:true,force:false});
await mkdir(join(out,'proposal'));
const put=(p,b)=>writeFile(join(out,p),b);
const get=p=>readFile(join(out,p),'utf8');
function at(s,a,b){if(s.split(a).length!==2)throw Error('Source selector drift: '+a);return s.replace(a,b);}
for(const p of ['C1.glb','C2.glb','c-fnd.json'])await cp(join(gen,p),join(out,'proposal',p),{errorOnExist:true,force:false});
const html=at(at(at(at(at(await get('index.html'),
   '<title>山中城｜西木戸口 すり合わせ工房</title>','<title>山中城｜西木戸口 局所造成比較</title>'),
   '<h1>西木戸口 すり合わせ工房</h1><p>門の形と地表の高さを、同じ視点で比べます。</p>',
   '<h1>西木戸口 局所造成比較</h1><p>門道と支持面を一体で考える、比較模型 C-FND。</p>'),
   '<option value="C">推定C地形</option>',
   '<option value="C1" selected>暫定採用 C1：切土優先</option><option value="C2">C2：切盛土併用</option><option value="C">既存推定C（造成前）</option>'),
   '<option value="detail">接地拡大</option>',
   '<option value="detail">接地拡大</option><option value="east">人間目線・東から</option>'),
   '<footer>',
   `<section id="c-fnd-comparison" aria-labelledby="profiles-heading"><h2 id="profiles-heading">造成前後の断面（標高 m）</h2>
<label>断面 <select id="section"><option value="profile">門道中心：東西</option><option value="section_support">支持面の位置：南北</option></select></label>
<div id="section-graph"></div><p>現況A（点線）は年代・精度が異なる現況の表示用地形です。造成は既存推定Cを比較原面とし、現況との差を盛土とはみなしません。</p></section>
<section id="alternatives"><h2>他案の比較（概念図・寸法なし）</h2><div class="cfnd-alts">
<article><h3>A：掘立柱</h3><svg viewBox="0 0 110 58" aria-label="斜面の地中へ左右の柱を伸ばす"><path d="M0 40 L110 20" stroke="#b39565" fill="none"/><path d="M21 6 V54 M79 6 V44" stroke="#ddd2ae" stroke-width="5"/></svg><p>地中支持。柱長・根入れが未確定で、扉下や門道を別途検討。</p></article>
<article><h3>B：小規模礎石</h3><svg viewBox="0 0 110 58" aria-label="斜面上の小さな礎石に長さの異なる柱を置く"><path d="M0 40 L110 20" stroke="#b39565" fill="none"/><path d="M21 6 V30 M79 6 V19" stroke="#ddd2ae" stroke-width="5"/><path d="M14 33 H28 M72 22 H86" stroke="#8eab9b" stroke-width="7"/></svg><p>柱長で高さを調整。上部を水平にしても通路・扉の斜面干渉は残りうる。</p></article>
<article><h3>D：左右異高の石支持</h3><svg viewBox="0 0 110 58" aria-label="石台の高さを左右で変えて柱を水平に置く"><path d="M0 40 L110 20" stroke="#b39565" fill="none"/><path d="M21 6 V17 M79 6 V17" stroke="#ddd2ae" stroke-width="5"/><path d="M21 17 V36 M79 17 V25" stroke="#8eab9b" stroke-width="12"/></svg><p>支持の高さを別々に調整。大きな高低差を石支持だけで吸収しない。</p></article></div></section><footer>`);
await put('index.html',html);
let js=await get('viewer.mjs');
js=at(js,"const colors={A:'#728267',C:'#b19462'};", "const colors={A:'#728267',C:'#b19462',C1:'#91a36d',C2:'#a28a6d'};\nconst isTrial=s=>s==='C1'||s==='C2';\nlet cfnd;\n");
js=at(js,"const p={front:[-10,4.2,4.5],side:[1.9,3.6,-10],top:[.1,12,0],eye:[-5.3,1.65,1.7],detail:[-3.5,.7,-3.05]};","const p={front:[-10,4.2,4.5],side:[1.9,3.6,-10],top:[.1,12,0],eye:[-5.3,1.65,1.7],detail:[-3.5,.7,-3.05],east:[5.3,1.65,-.9]};");
js=at(js,"top:[0,.6,0],eye:[0,1.3,0],detail:[0,0,-2.05]","top:[0,.6,0],eye:[0,1.3,0],detail:[0,0,-2.05],east:[0,1.3,0]");
js=at(js,"if(mode==='eye'){","if(mode==='eye'||mode==='east'){");
js=at(js,"if(liveC)shapes.add(liveC); else shapes.add(pack.group);","if(pack&&isGate(k))pack.group.position.y=cfnd.gates[k]?.[s]?.shift_m??0;\n  if(liveC)shapes.add(liveC); else shapes.add(pack.group);");
js=at(js,"if(!isPeripheral(k)&&s!=='none'){\n   if(!analysisRows(k,p,s).length)metric('地表離隔','この組合せの計測点は未収録');\n   else clearances(k,p,s);\n  }",`if(!isPeripheral(k)&&isTrial(s)){
   const q=cfnd.candidates[s],m=cfnd.gates[k]?.[s];
   metric('比較地表',s==='C1'?'C-FND切土優先（暫定案）':'C-FND切盛土（対照）');
   metric('切土／盛土（試算）',q.cut_m3.toFixed(2)+' / '+q.fill_m3.toFixed(2)+' m³');
   metric('門道の取付け','HOLD：外側に急勾配が残る（区間最大 '+(100*q.passage_center_max_grade).toFixed(0)+'%）');
   if(m){
     metric('基礎下面の設計標高',(548.66+q.seat_rel).toFixed(3)+' m（一体の高さ移動）');
     for(const [label,r] of Object.entries(m.finite_poses[p]??{})){
       if(r.status==='MEASURED'){
         metric((label==='L'?'左':'右')+'扉板の離隔（選択姿勢）',r.min_mm.toFixed(1)+' mm');
         if(r.min_mm<0)marker(v(...r.worst_web_m),'collision');
       }else metric(label+'扉板の離隔','未測');
     }
     for(const label of ['L-base','R-base']){
       const b=m.supports[label];
       if(b.status==='MEASURED')metric(label+'下面と座面',(b.min_mm).toFixed(1)+'〜'+(b.max_mm).toFixed(1)+' mm');
     }
     metric('動作の範囲','選択姿勢と5°刻みのみ（連続経路未証明）');
   }else metric('地表離隔','既存静的Cの門を移設した計測ではありません');
  }else if(!isPeripheral(k)&&s!=='none'){
   if(!analysisRows(k,p,s).length)metric('地表離隔','この組合せの計測点は未収録');
   else clearances(k,p,s);
  }
  profileGraph(s);`);
js=at(js,"s==='A'?'現況Aの配信用三角形面':'推定Cの配信用三角形面'","s==='A'?'現況Aの配信用三角形面':isTrial(s)?'比較模型 '+s:'推定Cの配信用三角形面'");
js=at(js,"async function initialize(){",`function profileGraph(s){
 const k=s==='C2'?'C2':'C1',type=el('section').value;
 const rows=cfnd.candidates[k][type];
 const format=(points,i)=>{let d='',started=false;for(const [x,z] of points){
   if(z[i]===null){started=false;continue;}
   d+=(started?'L':'M')+((x+8)*31+40).toFixed(2)+' '+((550.10-z[i])*23+10).toFixed(2)+' ';started=true;
 }return d;};
 const box=el('section-graph');box.dataset.profile=type;
 box.innerHTML=\`<svg viewBox="0 0 570 168" role="img" aria-label="造成前後と現況の比較断面。横軸は中心からの距離、縦軸は標高。"><path d="M40 145V8 M40 145H537" stroke="#b2c1ba" fill="none"/>\`+
  [545,546,547,548,549,550].map(n=>\`<text x="6" y="\${(550.10-n)*23+14}" fill="#d9e3dd">\${n}</text><path d="M41 \${(550.10-n)*23+10}H535" stroke="#42534a"/>\`).join('')+
  rows.slice(0,1).map(()=>\`<path d="\${format(rows,0)}" stroke="#d7af70" stroke-width="2.5" fill="none"/><path d="\${format(rows,1)}" stroke="#9dd295" stroke-width="2.5" fill="none"/><path d="\${format(rows,2)}" stroke="#caddf7" stroke-width="2" stroke-dasharray="5 4" fill="none"/>\`).join('')+
  '<text x="40" y="161" fill="#d9e3dd">−8 m</text><text x="276" y="161" fill="#d9e3dd">中心</text><text x="510" y="161" fill="#d9e3dd">+8 m</text></svg>';
 const legend=document.createElement('p');legend.className='cfnd-legend';legend.textContent='黄：既存推定C　緑：'+k+'　青点線：現況A';box.append(legend);
}
async function initialize(){`);
js=at(js,"cfg=decode(await bytes('config.json'));","cfg=decode(await bytes('config.json'));\n  cfnd=decode(await bytes('proposal/c-fnd.json'));\n  for(const group of ['castle','d2','yamanaka'])if(cfnd.source[group].commit!==cfg[group].commit||cfnd.source[group].tree!==cfg[group].tree)throw Error('比較入力の版が異なります');");
js=at(js,"renderer=new THREE.WebGLRenderer",`for(const kind of ['C1','C2']){
   const parsed=await loader.parseAsync(await bytes('proposal/'+kind+'.glb',cfnd.assets[kind+'.glb']),'');
   const mesh=parsed.scene.children.find(o=>o.isMesh);if(!mesh)throw Error('造成面のメッシュが空です');
   mesh.geometry.computeVertexNormals();mesh.material=new THREE.MeshStandardMaterial({color:colors[kind],side:THREE.DoubleSide,roughness:.98});ground[kind]=mesh;
  }
  el('section').addEventListener('change',()=>profileGraph(terrain.value));
  renderer=new THREE.WebGLRenderer`);
await put('viewer.mjs',js);
await put('style.css',(await get('style.css'))+`
#c-fnd-comparison,#alternatives {padding:1rem;margin-top:1rem;background:#25342d;border:1px solid #526a5b;border-radius:.6rem} #section-graph svg{display:block;width:100%;max-width:820px} #section-graph text {font-size:12px} .cfnd-alts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.75rem}.cfnd-alts article{background:#1b2b24;padding:.65rem;border-radius:.5rem} .cfnd-alts h3{margin:.1rem 0 .5rem;font-size:1rem}.cfnd-alts svg{width:100%;max-width:120px}`);
await cp(join(here,'README.md'),join(out,'C-FND-README.md'),{errorOnExist:true,force:false});

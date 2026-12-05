from pathlib import Path
import hashlib,shutil,sys,json,math
off,assets,out=map(Path,sys.argv[1:])
assert not out.exists()
shutil.copytree(off,out)
g=out/'gate-final';g.mkdir()
for n in ('D3-drain-comparison.glb','drain-earth.glb','drain-stone.glb','drain-report.json'):shutil.copyfile(assets/n,g/n)
d=json.loads((g/'drain-report.json').read_text())
J=d['sections'];old=d['prior_trace'][-3:]
def distance(q):
 v=[0.]
 for a,b in zip(q,q[1:]):v.append(v[-1]+math.dist(a[:2],b[:2]))
 return v
x=distance(J['q']);o=d['origin_E_N_H_m'][2]
def plot(x,y,c,dashed=''):
 p=' '.join(f'{54+a*128:.2f},{43+(543-(o+b))*79:.2f}' for a,b in zip(x,y))
 return f'<polyline points="{p}" fill="none" stroke="{c}" stroke-width="3" {dashed}/>'
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 620 285"><rect width="620" height="285" fill="#f7f3e8"/>','<text x="16" y="23" font-size="16">側溝末端の比較縦断（同じ出発点・異なる経路）</text>']
for y in [541,542,543]:
 yy=43+(543-y)*79;svg.append(f'<path d="M54 {yy}h515" stroke="#d5c9b1"/><text x="5" y="{yy+4}" font-size="11">{y}m</text>')
for i in range(5):svg.append(f'<text x="{54+i*128}" y="226" font-size="11">{i} m</text>')
svg.extend([plot(distance(old),[r[2] for r in old],'#ad4d3b','stroke-dasharray="6 3"'),plot(x,J['base_Zlocal'],'#8c8780','stroke-dasharray="3 3"'),plot(x,J['cut_Zlocal'],'#216657'),'<text x="16" y="249" fill="#ad4d3b" font-size="12">茶破線：旧D3の急落線</text><text x="212" y="249" fill="#8c8780" font-size="12">灰：新経路の造成前</text><text x="402" y="249" fill="#216657" font-size="12">緑：造成後の地表</text><text x="16" y="269" font-size="11">実際の放流先・侵食・構造安全は未確認。</text></svg>'])
(g/'drain-profile.svg').write_text(''.join(svg))
def edit(f,a,b):
 t=f.read_text();assert t.count(a)==1,a;f.write_text(t.replace(a,b))
v=out/'viewer.mjs';h=out/'index.html'
edit(v,"let cfnd,stairs,approach,exhibit;","let cfnd,stairs,approach,exhibit,altDrain;\nconst drain=el('drain-option');")
edit(v,"if(!isPeripheral(k)&&s!=='none')surfaces.add(ground[s]);",'''const isDrain=s==='D3'&&isGate(k);
  drain.disabled=!isDrain;
  const mode=isDrain?drain.value:'base';
  if(!isPeripheral(k)&&s!=='none'){
   if(mode==='base')surfaces.add(ground[s]);
   else{
    for(const [key,o] of Object.entries(altDrain.skins))o.visible=key===mode;
    surfaces.add(altDrain.model);
   }
  }
  diagnostics.finalDrain=mode;
  el('drain-note').textContent=mode==='base'?'旧D3の末端比較線。':'歩行面と門は従来どおり。斜面の小規模な掘り下げを比較。流量・侵食・実放流先は未確認。';''')
edit(v,"  el('cross-progress').addEventListener",'''  const dr=decode(await bytes('gate-final/drain-report.json'));
  const modelDrain=(await loader.parseAsync(await bytes('gate-final/D3-drain-comparison.glb',dr.assets.terrain),'')).scene;
  const skins={};
  for(const k of ['earth','stone']){
    skins[k]=(await loader.parseAsync(await bytes('gate-final/drain-'+k+'.glb',dr.assets[k]),'')).scene;
    modelDrain.add(skins[k]);
  }
  modelDrain.traverse(o=>{if(o.isMesh){o.geometry.computeVertexNormals();o.material.polygonOffset=!o.name.includes('造成');o.material.polygonOffsetFactor=-1;o.material.polygonOffsetUnits=-2;}});
  for(const o of ground.D3.children)if(o.isLine||o.name.includes('T1'))modelDrain.add(o.clone());
  altDrain={model:modelDrain,skins};
  drain.addEventListener('change',()=>void show(false));
  el('drain-focus').addEventListener('click',()=>{camera.position.set(-15,-2.8,9.7);orbit.target.set(-10.95,-6.6,3.75);orbit.update();draw()});
  el('cross-progress').addEventListener''')
edit(h,'<section id="defense-section">','''<section class="heritage-control" aria-label="排水末端の比較">
<h2>西木戸口の排水末端（模型比較）</h2><label>末端比較 <select id="drain-option">
<option value="base">固定D3・旧急落線</option><option selected value="earth">北回りの局所切土</option><option value="stone">同じ切土・石張りの色比較</option></select></label><button id="drain-focus">排水末端を拡大</button><p id="drain-note">読み込み中</p>
<details><summary>新旧縦断を比較する</summary><img width="600" style="max-width:100%" src="./gate-final/drain-profile.svg" alt="側溝末端の新旧縦断"></details></section><section id="defense-section">''')
edit(h,'青は既存模型の側溝と末端の概念線。','青は固定D3の側溝と旧末端の概念線。調整案は別枠の新旧縦断で比較。')
(out/'READ-ME-FINAL.txt').write_text('Windows PowerShell, in this directory: py -3 -m http.server --bind 127.0.0.1 8776\nVisit http://127.0.0.1:8776/ (not file://). Stop with Ctrl+C.\nD3 with C3 fence by default. No field adoption or drainage engineering.\n')
(out/'FINAL-SHA256SUMS').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(out)}\n' for f in sorted(out.rglob('*')) if f.is_file() and f.name!='FINAL-SHA256SUMS'))

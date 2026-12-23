from pathlib import Path
import hashlib, json, shutil, sys
source, work = map(Path,sys.argv[1:3])
out = work / "site"
out.mkdir(parents=True,exist_ok=True)
for p in source.iterdir():
    if p.is_dir(): shutil.copytree(p, out / p.name,dirs_exist_ok=True)
    else: shutil.copy2(p,out / p.name)
def edit(fn, old, new):
    p=out/fn
    txt=p.read_text()
    if txt.count(old)!=1: raise ValueError((fn,old,txt.count(old)))
    p.write_text(txt.replace(old,new))
edit('index.html','<title>山中城｜西木戸口 道路の接続候補</title>','<title>山中城｜西木戸口 木柵と一体景観</title>')
edit('index.html','<h1>西木戸口 城外道路の接続候補</h1><p>T1の現代道路候補からR5（P3）、西木戸口門、城内側まで。史実上の経路や、現在歩ける道を示すものではありません。</p>','<h1>西木戸口 木柵と一体景観</h1><p>固定D3の道路候補・坂路・階段・門と、供給部品を使った木柵・簡易木戸の展示比較。柵線・木戸位置は復元事実ではありません。</p>')
edit('index.html','<div class="scope">','''<section class="heritage-control" aria-labelledby="exhibit-heading">
<h2 id="exhibit-heading">荷取り・通路を変えない比較配置</h2>
<div class="heritage-fields">
<label>展示比較<select id="defense-option" aria-describedby="defense-caption"></select></label>
<label class="check"><input id="defense-fence-visible" type="checkbox" checked>木柵を表示</label>
<label class="check"><input id="defense-door-visible" type="checkbox" checked>簡易木戸を表示</label>
</div>
<p id="defense-caption" role="status">配置名と固定データを読み込み中…</p>
</section>
<div class="scope">'''.replace('荷取り・通路を変えない比較配置','地形・通路を変えない比較配置'))
edit('index.html','<option value="detail">接地拡大</option>','<option value="detail">接地拡大</option><option value="fence-near">門と木柵の接続側</option><option value="fence-slope">木柵と斜面の接続側</option>')
edit('index.html','<section id="route-comparison">','''<section id="defense-section"><h2>代表断面・門前の通路横断</h2>
<p>固定D3の横断標本（杭・木柵の実形状は3Dで確認）。標本は門の近くに切り替えます。地盤の支持力・古い埋設深さを示しません。</p>
<div id="defense-cross"></div><figure class="fence-section"><img src="./defense/fence-section-1.svg" alt="採用C3の木柵に沿う代表断面"><figcaption>採用C3の供給部材の正投影境界と固定D3地表。柵支持の実物安全性は未確定。</figcaption></figure></section>
<section id="route-comparison">''')
edit('style.css','#c-fnd-comparison,#alternatives {','#c-fnd-comparison,#alternatives,#defense-section {')
p=out/'style.css'
with p.open('a') as f:f.write("""
.heritage-control{margin:0 0 13px;padding:12px;background:#20332a;border:1px solid #61795f;border-radius:9px}.heritage-fields{display:grid;grid-template-columns:minmax(210px,2fr) 1fr 1fr;gap:9px;align-items:center}.heritage-fields .check{padding-top:0}.heritage-control p{font-size:13px;color:#ede1be}.heritage-control h2{color:#e9cf96}#defense-cross{max-width:820px}#defense-cross svg{display:block;width:100%}@media(max-width:615px){.heritage-fields{grid-template-columns:1fr 1fr}.heritage-fields label:first-child{grid-column:span 2}}

.fence-section{margin:1rem 0;max-width:820px}.fence-section img{width:100%;height:auto}.fence-section figcaption{font-size:13px}
""")
edit('viewer.mjs',"import {createGlbAssembler} from './castle/assembly/stage4a/glb-scene.mjs';","import {createGlbAssembler} from './castle/assembly/stage4a/glb-scene.mjs';\nimport {createExhibit} from './defense/exhibit.mjs';")
edit('viewer.mjs','let cfnd,stairs,approach;','let cfnd,stairs,approach,exhibit;')
edit('viewer.mjs',"function cameraView(mode,k){","""function cameraView(mode,k){
 if((mode==='fence-near'||mode==='fence-slope')&&exhibit?.enabled(model.value,terrain.value)){
  const [eye,target]=exhibit.camera(mode); orbit.target.fromArray(target); camera.position.fromArray(eye); camera.up.set(0,1,0); camera.lookAt(orbit.target); orbit.update();
  diagnostics.routeCamera={mode,eye:camera.position.toArray(),target:orbit.target.toArray()};return;
 }
 if(mode==='fence-near'||mode==='fence-slope')mode='detail';""")
edit('viewer.mjs'," const support=terrain.value==='A'&&!isPeripheral(k)?-3.4:0;"," if(!p[mode]||!t[mode]){mode='front';view.value=mode;diagnostics.view=mode;}\n const support=terrain.value==='A'&&!isPeripheral(k)?-3.4:0;")
edit('viewer.mjs','  if(trial)shapes.add(trial.group);','''  if(trial)shapes.add(trial.group);
  exhibit?.apply(shapes,k,s,fencePose);''')
edit('viewer.mjs','  routeChart(s);routeCross(s);','''  routeChart(s);routeCross(s);
  if(s==='D3'&&isGate(k)){
    const prior=el('cross-progress').value;
    const q=approach.options.D3;
    const near=q.cross_sections.reduce((i,z,j,a)=>Math.abs(z.at_m-(q.length_m-3.8))<Math.abs(a[i].at_m-(q.length_m-3.8))?j:i,0);
    el('cross-progress').value=Math.round(100*near/Math.max(1,q.cross_sections.length-1));
    routeCross(s);el('defense-cross').replaceChildren(...[...el('route-cross').children].map(e=>e.cloneNode(true)));
    el('cross-progress').value=prior;routeCross(s);
  }else el('defense-cross').textContent='D3と西木戸口門を選ぶと断面を表示します。';''')
edit('viewer.mjs','  await show(true);','''  exhibit=await createExhibit({loader,bytes,decode,diagnostics,onChange:()=>void show(false)});
  await show(true);''')
p=out/'READ-ME-DEFENSE.md'
p.write_text('西木戸口の一体景観（隔離展示）\n\nWindows: 展開先のPowerShellで py -3 -m http.server --bind 127.0.0.1 8774 。ブラウザーで http://127.0.0.1:8774/ を開く。インターネット接続不要。正式な現地整備・経路・史実の確定ではありません。既存の部品確認と地形選択は引き続き可能。展示配置は固定D3およびD4200・D2のみに表示されます。比較木戸は固定姿勢。\n')

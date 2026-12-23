"""Create an additive B-study copy of the prior *offline comparison*, not production app."""
from pathlib import Path
import shutil,json,hashlib,sys
source, assets, view=map(Path,sys.argv[1:])
assert not view.exists(),view
shutil.copytree(source,view)
out=view/'outfall'
report=json.loads((assets/'lining-results.json').read_text())
for f in ('B-partial-stone-lining.glb','C-raised-sill-comparator.glb'):
 shutil.copy2(assets/f,out/f)
for f in ('section-comparison.svg',):
 if (assets/f).exists():shutil.copy2(assets/f,out/f)
p=view/'index.html';s=p.read_text()
old='<option selected value="outfall">北回り＋出口後の斜面</option><option value="stone">同じ切土・石張りの色比較</option>'
new='<option value="bareA">A案：素掘り・固定地形</option><option selected value="liningB">B案：部分石張り（暫定）</option><option value="raisedC">C案：小段比較（不採用）</option><option value="outfall">先行版：出口脇の仮石</option><option value="stone">先行版：石張りの色のみ</option>'
assert s.count(old)==1
s=s.replace(old,new)
if (out/'section-comparison.svg').exists():
 old='<details><summary>側溝から斜面までの連続縦断</summary>'
 s=s.replace(old,'<details><summary>A・B・C案の縦断比較</summary><img width="760" style="max-width:100%" src="./outfall/section-comparison.svg" alt="三案同条件の縦断と障害小段の拡大"></details>'+old)
p.write_text(s)
p=view/'viewer.mjs';s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep("  const mode=isDrain?drain.value:'base';","  const mode=isDrain?drain.value:'base';\n  const viewModes=['outfall','bareA','liningB','raisedC'];\n  const visibleOutfall=viewModes.includes(mode);")
rep("    outfall.objects.visible=mode==='outfall';","    outfall.objects.visible=visibleOutfall;\n    outfall.lining.visible=mode==='liningB';\n    outfall.sill.visible=mode==='raisedC';")
rep("    outfall.stones.visible=el('outfall-stones').checked;","    outfall.stones.visible=mode==='outfall'&&el('outfall-stones').checked;")
rep("  diagnostics.outfall={visible:mode==='outfall',hasStones:mode==='outfall'&&outfall.stones.visible,hasLines:mode==='outfall'&&outfall.lines.visible};","  diagnostics.outfall={visible:visibleOutfall,hasStones:visibleOutfall&&outfall.stones.visible,hasLines:visibleOutfall&&outfall.lines.visible,liningB:visibleOutfall&&outfall.lining.visible,liningMeshCount:outfall.lining.getObjectsByProperty('isMesh',true).length,sillC:visibleOutfall&&outfall.sill.visible};")
rep("  for(const id of ['outfall-lines','outfall-stones'])el(id).disabled=mode!=='outfall';","  el('outfall-lines').disabled=!visibleOutfall;el('outfall-stones').disabled=mode!=='outfall';")
rep("  el('drain-note').textContent=mode==='outfall'?", "  el('drain-note').textContent=mode==='liningB'?'部分石張り10石・追加造成なし。出口以後は暫定の流下線で、実放流先・流量・侵食は未確認。':mode==='raisedC'?'立上がりを持つ小段の比較。不採用。':mode==='bareA'?'素掘りの固定地形。実放流先は未確認。':mode==='outfall'?")
rep("  const objects=new THREE.Group(),lines=new THREE.Group(),pos=",f"""  const lining=(await loader.parseAsync(await bytes('outfall/B-partial-stone-lining.glb',{json.dumps(report['B']['asset'])}),'')).scene;
  const sill=(await loader.parseAsync(await bytes('outfall/C-raised-sill-comparator.glb',{json.dumps(report['C']['asset'])}),'')).scene;
  for(const item of [lining,sill])item.traverse(o=>{{if(o.isMesh)o.geometry.computeVertexNormals();}});
  const objects=new THREE.Group(),lines=new THREE.Group(),pos=""")
rep("  objects.add(stones,lines);modelDrain.add(objects);outfall={objects,stones,lines};","  objects.add(stones,lines,lining,sill);modelDrain.add(objects);outfall={objects,stones,lines,lining,sill};")
rep("    drain.value='outfall';await show(false);","    if(!['outfall','bareA','liningB','raisedC'].includes(drain.value))drain.value='liningB';await show(false);")
p.write_text(s)
(root,tail)=view.parent,view.name
for fn in ['FINAL-SHA256SUMS','README-PARTIAL-LINING.md']:
 if fn=='FINAL-SHA256SUMS':continue # preserve original inventory as historical
 (view/fn).write_text('''# 北回り排水案 B（参考模型・配布試験）
Windowsでは `START-WEST-GATE.cmd` または `py -3 -m http.server --bind 127.0.0.1 8767` でこのディレクトリを配信する。file:// 直開きでは動作しない。
既存のD3地形・門・木柵は変更していない。A/B/Cを同じ視点で比較できる。流下参考線を消すと、布設石の形を見やすい。
既存FINAL-SHA256SUMSは前便を指し、旧配布物と今回の追加レイヤーは別。Bは参考模型で、施工案、地盤・侵食・排水能力・実放流先の確認ではない。
''')
man=[]
for f in sorted(view.rglob('*')):
 if f.is_file():man.append(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(view).as_posix())
(view/'B-viewer.SHA256SUMS').write_text('\n'.join(man)+'\n')

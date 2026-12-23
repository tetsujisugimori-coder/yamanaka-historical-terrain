"""Combine the verified private #86 viewer and the outfall trial. No public site modification."""
from pathlib import Path
import hashlib, json, math, shutil, sys
v,a,out=map(Path,sys.argv[1:])
assert not out.exists()
shutil.copytree(v,out)
g=out/'outfall';g.mkdir()
for n in ('outfall.json','outfall-stones.glb'):shutil.copyfile(a/n,g/n)
def digest(p):
 b=p.read_bytes();return {'sizeBytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
lock=json.dumps(digest(g/'outfall.json'),separators=(',',':'))
f=out/'viewer.mjs'
def edit(p,old,new):
 t=p.read_text();assert t.count(old)==1,old;p.write_text(t.replace(old,new))
edit(f,"let cfnd,stairs,approach,exhibit,altDrain;","let cfnd,stairs,approach,exhibit,altDrain,outfall;")
edit(f,"drain.disabled=!isDrain;","drain.disabled=!isDrain;\n  el('outfall-focus').disabled=!isDrain;")
edit(f,"for(const [key,o] of Object.entries(altDrain.skins))o.visible=key===mode;","""for(const [key,o] of Object.entries(altDrain.skins))o.visible=key===(mode==='outfall'?'earth':mode);
    outfall.objects.visible=mode==='outfall';
    outfall.stones.visible=el('outfall-stones').checked;
    outfall.lines.visible=el('outfall-lines').checked;""")
edit(f,"diagnostics.finalDrain=mode;","""diagnostics.finalDrain=mode;
  diagnostics.outfall={visible:mode==='outfall',hasStones:mode==='outfall'&&outfall.stones.visible,hasLines:mode==='outfall'&&outfall.lines.visible};
  for(const id of ['outfall-lines','outfall-stones'])el(id).disabled=mode!=='outfall';""")
edit(f,"el('drain-note').textContent=mode==='base'?","el('drain-note').textContent=mode==='outfall'?'北回り側溝と先の暫定流下線。仮石は模型上の比較。実際の放流先・流量・侵食は未確認。':mode==='base'?")
edit(f,"  altDrain={model:modelDrain,skins};","""  altDrain={model:modelDrain,skins};
  const ou=decode(await bytes('outfall/outfall.json',LOCK));
  const stones=(await loader.parseAsync(await bytes('outfall/outfall-stones.glb',ou.stone_asset),'')).scene;
  stones.traverse(o=>{if(o.isMesh)o.geometry.computeVertexNormals();});
  const objects=new THREE.Group(),lines=new THREE.Group(),pos=([e,n,z])=>v(e,z+.050,-n);
  function flow(points,color,radius){
    const input=points.filter((_,i)=>i%5===0||i===points.length-1).map(pos);
    const o=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CurvePath(),2,radius,5,false),new THREE.MeshBasicMaterial({color}));
    o.geometry.dispose();
    const path=new THREE.CurvePath();
    for(let i=1;i<input.length;i++)path.add(new THREE.LineCurve3(input[i-1],input[i]));
    o.geometry=new THREE.TubeGeometry(path,Math.max(20,input.length*4),radius,5,false);
    lines.add(o);
    return input;
  }
  flow(ou.existing_north_drain_ENZlocal_m,'#468cba',.025);
  const center=flow(ou.curves_ENZlocal_m.center,'#66d8ef',.027);
  flow(ou.curves_ENZlocal_m.north,'#76a5be',.012);
  flow(ou.curves_ENZlocal_m.south,'#76a5be',.012);
  for(const i of [3,12,center.length-3]){
   if(!center[i+1])continue;
   lines.add(new THREE.ArrowHelper(center[i+1].clone().sub(center[i]).normalize(),center[i],.26,0x66d8ef,.14,.08));
  }
  objects.add(stones,lines);modelDrain.add(objects);outfall={objects,stones,lines};
  for(const id of ['outfall-stones','outfall-lines'])el(id).addEventListener('change',()=>void show(false));
  el('outfall-focus').addEventListener('click',async()=>{
    drain.value='outfall';await show(false);
    const box=new THREE.Box3().setFromPoints([...ou.existing_north_drain_ENZlocal_m,...ou.curves_ENZlocal_m.center,...ou.curves_ENZlocal_m.north,...ou.curves_ENZlocal_m.south].map(pos));
    orbit.target.copy(box.getCenter(v(0,0,0)));
    camera.position.copy(orbit.target).add(v(-7.4,9.7,8.1));orbit.update();draw();
    diagnostics.outfallView={min:box.min.toArray(),max:box.max.toArray(),eye:camera.position.toArray(),target:orbit.target.toArray()};
  });""".replace('LOCK',lock).replace("const o=new THREE.Mesh(new THREE.TubeGeometry(new THREE.CurvePath(),2,radius,5,false),new THREE.MeshBasicMaterial({color}));\n    o.geometry.dispose();","const o=new THREE.Mesh(undefined,new THREE.MeshBasicMaterial({color}));"))
h=out/'index.html'
edit(h,'<option selected value="earth">北回りの局所切土</option>','<option value="earth">北回りの局所切土</option><option selected value="outfall">北回り＋出口後の斜面</option>')
edit(h,'<button id="drain-focus">排水末端を拡大</button>','''<button id="drain-focus">排水末端を拡大</button><button id="outfall-focus">上流・出口・下流を一望</button><br>
<label><input type="checkbox" id="outfall-lines" checked> 流下の参考線</label>
<label><input type="checkbox" id="outfall-stones" checked> 出口脇の仮石</label>''')
edit(h,'<p id="drain-note">読み込み中</p>','''<p id="drain-note">読み込み中</p>
<details><summary>側溝から斜面までの連続縦断</summary><img width="760" style="max-width:100%" src="./outfall/outfall-profile.svg" alt="北回り排水と出口以後の比較縦断"></details>''')
d=json.loads((a/'outfall.json').read_text());o=d['origin_E_N_H_m'][2]
def trace(data):
 x=[0.]
 for p,q in zip(data,data[1:]):x.append(x[-1]+math.dist(p[:2],q[:2]))
 return x,[p[2]+o for p in data]
x1,y1=trace(d['existing_north_drain_ENZlocal_m']);x2,y2=trace(d['curves_ENZlocal_m']['center']);x2=[v+x1[-1] for v in x2]
low=math.floor(min(y1+y2));hi=math.ceil(max(y1+y2))
def X(a):return 58+a*650/x2[-1]
def Y(a):return 33+(hi-a)*182/(hi-low)
lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 278"><rect width="760" height="278" fill="#faf5e9"/>',
'<text x="16" y="21" font-size="15">西木戸口｜北回り側溝から下流斜面まで（模型）</text>']
for z in range(low,hi+1):
 lines.append(f'<path d="M58 {Y(z):.2f}h650" stroke="#d9cbb0"/><text x="8" y="{Y(z)+4:.2f}" font-size="11">{z} m</text>')
for xx, yy,c in [(x1,y1,'#316c90'),(x2,y2,'#15868c')]:
 pts=' '.join(f'{X(a):.2f},{Y(b):.2f}' for a,b in zip(xx,yy))
 lines.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="3"/>')
s=X(x1[-1]);lines.append(f'<path d="M{s} 33v183" stroke="#876849" stroke-dasharray="5 4"/><text x="{s-21}" y="234" font-size="12">出口</text>')
lines.append('<text x="58" y="234" font-size="12">0 m</text><text x="16" y="257" font-size="12">青：既存北回り側溝　緑：斜面上の下流候補　実放流先・流量・侵食は未確認。</text></svg>')
(g/'outfall-profile.svg').write_text(''.join(lines))
(out/'START-WEST-GATE.cmd').write_bytes(b'@echo off\r\ncd /d "%~dp0"\r\nstart "" "http://127.0.0.1:8776/"\r\npy -3 -m http.server --bind 127.0.0.1 8776\r\n')
(out/'FINAL-SHA256SUMS').write_text(''.join(f"{digest(p)['sha256']}  {p.relative_to(out)}\n" for p in sorted(out.rglob('*')) if p.is_file() and p.name!='FINAL-SHA256SUMS'))

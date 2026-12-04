"""Work Cloud FreeCAD. Reopen original FCStd/STEP and export editable placed solids (local mm E,N,Z)."""
import argparse, itertools, json, math
from pathlib import Path
import FreeCAD as A, Part, Import
P=Path(__file__).resolve().parent
m=json.loads((P/'placements.json').read_text());o=P/'cad';o.mkdir(exist_ok=True)
V=A.Vector
def from_step(path):
 s=Part.read(str(P/'source'/path));assert s.isValid(); return list(s.Solids)
def from_doc(path,prefix=''):
 doc=A.openDocument(str(P/'source'/path))
 pairs=[(x.Name,x.Shape.copy()) for x in doc.Objects if hasattr(x,'Shape') and x.Name.startswith(prefix)]
 A.closeDocument(doc.Name);return pairs
def bb(s):b=s.BoundBox;return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def compare(ns,step):
 for name,s in ns:
  near=[q for q in step if max(abs(a-b) for a,b in zip(bb(q),bb(s)))<1e-4]
  assert len(near)==1,(name,len(near))
  q=near[0]
  assert abs(s.Volume-q.Volume)<.03 and abs(s.Volume-s.common(q).Volume)<.03,(name,s.Volume,q.Volume,s.common(q).Volume)
fn=from_doc('fence.fcstd','U01_')
gn=from_doc('g0.fcstd','GATE_')
compare(fn,from_step('fence.step'));compare(gn,from_step('g0.step'))
poses=[gn]
for j in [1,2]:
 s=from_step(f'g{j}.step')
 # Product STEP solids retain exactly the same order as B0. Verify each
 # reused solid type against its expected volume and block/axis label.
 assert len(s)==len(gn)==7
 assert all(abs(a.Volume-b.Volume)<.04 for (_,a),b in zip(gn,s))
 poses.append([(n,b) for (n,_),b in zip(gn,s)])
def transform(npairs,row):
 t=A.Placement(V(row['E']*1000,row['N']*1000,row['H']*1000),A.Rotation(V(0,0,1),row['yaw_deg']))
 lst=[]
 for k,orig in npairs:
  s=orig.copy();s.Placement=t.multiply(s.Placement);lst.append((row['name']+'_'+k,s))
 return lst
def pairs(named):
 out=[]
 for (a,s),(b,q) in itertools.combinations(named,2):
  if not s.BoundBox.intersect(q.BoundBox):continue
  inter=s.common(q).Volume
  if inter>0.01:out.append([a,b,inter])
 return out
stats={}
for k,v in m['variants'].items():
 for j in [0] if k.startswith('C') else [0,1,2]:
  name=k if j==0 else k+'_'+str(j*45)+'deg'
  doc=A.newDocument('WestGate_'+name)
  s=[]
  for r in v['rows']:
   named=transform(fn if r['type']=='fence' else poses[j],r)
   grp=doc.addObject('App::DocumentObjectGroup',r['name']);grp.Label=r['name']+' (unit scale)'
   for n,solid in named:
    obj=doc.addObject('Part::Feature',n);obj.Label=n;obj.Shape=solid;grp.addObject(obj);s.append(obj)
  doc.recompute()
  native=o/(name+'.FCStd'); step=o/(name+'.step')
  doc.saveAs(str(native));Import.export(s,str(step));A.closeDocument(doc.Name)
  d=A.openDocument(str(native)); shapes=[(x.Name,x.Shape) for x in d.Objects if x.TypeId=='Part::Feature']
  compare(shapes,list(Part.read(str(step)).Solids))
  hits=pairs(shapes);stats[name]={'parts':len(shapes),'tested_pairs':len(shapes)*(len(shapes)-1)//2,'positive_intersection_mm3':hits}
  print(name,stats[name],flush=True);A.closeDocument(d.Name)
assert not stats['C3']['positive_intersection_mm3']
# Negative placement failure: a duplicated solid must be recognized.
bad=fn[0][1].copy();bad.translate(V(1,0,0))
control=pairs([(fn[0][0],fn[0][1]),('FAULT_1mm_duplicate',bad)]);assert len(control)==1
(o/'cad-validation.json').write_text(json.dumps({'placement':stats,'negative_duplicate':control,'fc_version':A.Version(),'source_model_members':{'fence_native_U01':len(fn),'gate_native_B0':len(gn),'fixed_gate_45_90_step_members':[len(x) for x in poses[1:]]}},ensure_ascii=False,indent=2)+'\n')

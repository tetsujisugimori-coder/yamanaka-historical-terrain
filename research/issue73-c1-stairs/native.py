"""FreeCAD/STEP re-read of fixed Wave 8, and editable selected stair trial."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,'/usr/lib/freecad-python3/lib')
import FreeCAD as A, Part, Import
fixed,outputs,settings=map(Path,sys.argv[1:4]);outputs.mkdir(exist_ok=False)
records={}
for name in ('stair','landing','foot-100','foot-200'):
 stem=fixed/'cad/stage4b/west-gate-wave8'/('west-gate-'+name)
 d=A.openDocument(str(stem)+'.FCStd')
 d.recompute()
 cad=[o.Shape for o in d.Objects if hasattr(o,'Shape') and not o.InList and not o.Shape.isNull()]
 print(name,cad[0].Volume,flush=True)
 step=Part.read(str(stem)+'.step')
 assert len(cad)==1
 target=cad[0]
 assert step.isValid() and target.isValid()
 assert abs(step.Volume-target.Volume)<0.1
 b=step.BoundBox; a=target.BoundBox
 assert all(abs(getattr(b,k)-getattr(a,k))<.001 for k in ('XMin','XMax','YMin','YMax','ZMin','ZMax'))
 records[name]={'bbox_mm':[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax], 'volume_mm3':step.Volume,'solid_count':len(step.Solids)}
 A.closeDocument(d.Name)
d=A.newDocument('C1_B1_treads')
sh=[]
for i,(x0,x1,y0,y1,z) in enumerate(json.loads(settings.read_text())['designs']['B1']['rows']):
 part=d.addObject('Part::Box','Tread'+str(i+1))
 part.Length=1000*(x1-x0);part.Width=1000*(y1-y0);part.Height=220
 part.Placement.Base=A.Vector(1000*x0,1000*y0,1000*(z-.22))
d.recompute()
for o in d.Objects:sh.append(o.Shape)
assert all(s.isValid() for s in sh)
print('B1 solids valid',flush=True)
assert max(s.common(t).Volume for i,s in enumerate(sh) for t in sh[i+1:])<.001
print('B1 no intersection',flush=True)
d.saveAs(str(outputs/'C1-B1.FCStd'))
print('B1 FCStd saved',flush=True)
Import.export(d.Objects,str(outputs/'C1-B1.step'))
A.closeDocument(d.Name)
d=A.openDocument(str(outputs/'C1-B1.FCStd'))
step=Part.read(str(outputs/'C1-B1.step'))
assert len(step.Solids)==len(d.Objects)==len(sh) and step.isValid()
for a,b in zip(step.Solids,sh):assert abs(a.Volume-b.Volume)<.1
print(json.dumps({'wave8':records,'B1':{'solids':len(sh),'overlap':'below .001 mm^3','native_reload':'PASS'}},indent=2))

"""Export and reopen each CAD solid and both coordinate-system-correct models."""
from pathlib import Path
import json,sys
import FreeCAD as A, Part, Import
from FreeCAD import Vector
base=Path(sys.argv[1]).resolve()
res={}
for label in ['B','C']:
 d=A.newDocument('Drain_'+label)
 rows=[]
 for i,p in enumerate(json.loads((base/(label+'-solids.json')).read_text())):
  vs=[Vector(*[t*1000 for t in v]) for v in p['verts']]
  pol=[Part.Face(Part.makePolygon([vs[a],vs[b],vs[c],vs[a]])) for a,b,c in p['faces']]
  shell=Part.makeShell(pol)
  shape=Part.makeSolid(shell)
  if shape.Volume<0:shape.reverse()
  assert shell.isClosed() and shape.isValid() and len(shape.Solids)==1,(i,shape.Volume,shell.isClosed(),shape.isValid())
  c=d.addObject('Part::Feature',label+f'_stone_{i+1:02}');c.Shape=shape
  c.Label=label+f'-stone-{i+1:02}'
  rows.append(shape.Volume)
 assert all(v>0 for v in rows)
 for i,x in enumerate(d.Objects):
  for y in d.Objects[i+1:]:
   assert x.Shape.common(y.Shape).Volume < .0001
 d.recompute()
 root=base/('West-Gate-Drain-'+label)
 d.saveAs(str(root.with_suffix('.FCStd')))
 Import.export(d.Objects,str(root.with_suffix('.step')))
 A.closeDocument(d.Name)
 test=A.openDocument(str(root.with_suffix('.FCStd')));sol=Part.read(str(root.with_suffix('.step')))
 assert len(sol.Solids)==len(rows)==len(test.Objects)
 assert all(x.Shape.isValid() and abs(x.Shape.Volume-y)<1e-4 for x,y in zip(test.Objects,rows))
 err=abs(sol.Volume-sum(rows))
 assert err<max(1e-3,sum(rows)*1e-9),err
 assert abs(sum(rows)*1e-9)<.2
 res[label]={'solids':len(rows),'step_mm3_delta':err,'gross_solid_m3':sum(rows)*1e-9}
 A.closeDocument(test.Name)
print(json.dumps(res,indent=2))
(base/'cad-reopen.json').write_text(json.dumps(res,indent=2)+'\n')

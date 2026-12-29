"""Read the actual Wave 6 delivered originals, not regenerated files."""
import importlib.util
import json
from pathlib import Path
import sys
from itertools import combinations
def module(name,p):
 spec=importlib.util.spec_from_file_location(name,p); obj=importlib.util.module_from_spec(spec); spec.loader.exec_module(obj); return obj
params=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
mode,root,out=params
root,out=Path(root).resolve(),Path(out).resolve()
asset=root/'cad/stage4b/timber-bay'
if mode=='cad':
 lib=module('wave6_native',root/'scripts/stage4b/wave6/native.py')
 data=json.loads(lib.DESIGN.read_text())
 expected={i['id']:lib.expected_bounds(i,data['types'][i['type']]) for i in data['instances']}
 doc=lib.App.openDocument(str(asset/'timber-floor-bay.FCStd'))
 try:
  shapes={o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'Shape') and not o.Shape.isNull()}
  assert len(shapes)==17 and shapes.keys()==expected.keys()
  step=lib.Part.read(str(asset/'timber-floor-bay.step'))
  assert len(step.Solids)==len(shapes)
  checks={}
  for name,s in shapes.items():
   b=expected[name];lib.validate_solid(s,b)
   candidates=[p for p in step.Solids if lib.close(lib.bounds(p),b)]
   assert len(candidates)==1
   lib.validate_solid(candidates[0],b)
   assert s.cut(candidates[0]).Volume<=lib.TOL and candidates[0].cut(s).Volume<=lib.TOL
   vertices,triangles=s.tessellate(.01)
   checks[name]={'points_m':[tuple(c/1000 for c in v) for v in vertices],'triangles':triangles,'bounds_m':[p/1000 for p in b]}
  contacts=lib.validate_contacts(shapes)
  for mm,reason in [(-1,'volume intersection'),(1,'face contact')]:
   fault=dict(shapes)
   fault['Floor_01']=shapes['Floor_01'].copy()
   fault['Floor_01'].translate(lib.App.Vector(0,0,mm))
   try:lib.validate_contacts(fault)
   except ValueError as e:assert reason in str(e)
   else:raise RuntimeError('expected control rejection')
  with (out/'native.json').open('x') as f:json.dump(checks,f)
  print(f'PASS actual source FCStd/STEP 17, pairs 136, face contacts {contacts}, 2 negatives')
 finally:lib.App.closeDocument(doc.Name)
elif mode=='mesh':
 import bpy
 checks=module('wave5_mesh',root/'scripts/stage4b/wave5/mesh.py')
 expected=json.loads((out/'native.json').read_text())
 for kind in ('blend','glb'):
  source=str(asset/('timber-floor-bay.'+kind))
  if kind=='blend':bpy.ops.wm.open_mainfile(filepath=source)
  else:
   bpy.ops.wm.read_factory_settings(use_empty=True)
   bpy.ops.import_scene.gltf(filepath=source)
  objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
  assert objects.keys()==expected.keys()
  tris=0
  for name,o in objects.items():
   p,f=checks.frame_geometry(o)
   row=expected[name]
   assert checks.near(checks.bounds(p),row['bounds_m'])
   checks.against_transfer(p,f,row['points_m'],row['triangles'])
   tris+=len(f)
  print(f'PASS actual source {kind.upper()} 17 members {tris} triangles against native tessellation')
else:raise ValueError('bad mode')

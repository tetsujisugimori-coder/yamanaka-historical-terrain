"""Read-only OCCT cross-family trial. All measurements below use assembly CAD mm."""
import argparse,json,itertools
from pathlib import Path
import FreeCAD as App
import Part
p=argparse.ArgumentParser()
p.add_argument('castle',type=Path)
a=p.parse_args()
root=a.castle
def read(rel): return json.loads((root/rel).read_text())
def named(rel):
    doc=App.openDocument(str(root/rel))
    try: return {o.Name:o.Shape.copy() for o in doc.Objects if hasattr(o,'Shape') and not o.Shape.isNull() and len(o.Shape.Solids)==1}
    finally: App.closeDocument(doc.Name)
def place(sh,x=0,y=0,z=0,yaw=0):
    sh=sh.copy()
    if yaw: sh.rotate(App.Vector(),App.Vector(0,0,1),yaw)
    sh.translate(App.Vector(x,y,z)); return sh
def bb(sh):
    b=sh.BoundBox
    return [b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
def agg(shapes): return [f(bb(sh)[i+off] for sh in shapes) for f,off in [(min,0),(max,3)] for i in range(3)]
fence=named('cad/stage2c/generated/B0/unit.FCStd')
lock=named('cad/stage3c/generated/assembly.FCStd')
bay=named('cad/stage4b/timber-bay/timber-floor-bay.FCStd')
simple=named('cad/stage3a/generated/B0/assembly.FCStd')
simple={k:s for k,s in simple.items() if k.startswith("GATE_")}
lock_ids={p["id"] for p in read("cad/stage3c/generated/manifest.json")["parts"]}
lock={k:s for k,s in lock.items() if k in lock_ids}
assert len(fence)==7 and len(bay)==17 and len(simple)==7 and len(lock)==23
assert all(s.isValid() for s in [*fence.values(),*lock.values(),*bay.values(),*simple.values()])
baystep=Part.read(str(root/'cad/stage4b/timber-bay/timber-floor-bay.step'))
assert len(baystep.Solids)==17
for s in bay.values():
    m=[t for t in baystep.Solids if max(abs(x-y) for x,y in zip(bb(s),bb(t)))<1e-5]
    assert len(m)==1 and abs(s.Volume-s.common(m[0]).Volume)<1e-3
fenceb=agg(fence.values()); fence_outer=fenceb[3]
ports=read('assembly/stage4b-wave4/catalog.json')['definitions']
def pr(defs,id):return next(x for x in defs if x['id']==id).get('ports') or {}
w4=read('assembly/stage4b-wave4/example.json')
assert pr(ports,'PAL-U01')['right']['type']==pr(ports,'GATE-SIMPLE-01')['left']['type']=='upper-rail-end-v1'
assert abs(w4['instances'][0]['translation_m'][0]+pr(ports,'PAL-U01')['right']['point_m'][0]-pr(ports,'GATE-SIMPLE-01')['left']['point_m'][0])<1e-10
catalog_paths = {
 'YAM-WEST-POST':'cad/stage4b/west-gate-wave2/west-gate-post.step',
 'YAM-WEST-BASE':'cad/stage4b/west-gate-wave3/west-gate-base.step',
 'YAM-WEST-FOOT':'cad/stage4b/west-gate-wave3/west-gate-foot.step',
 'YAM-WEST-LINTEL':'cad/stage4b/west-gate-wave3/west-gate-lintel.step',
 'YAM-WEST-LINTEL-4200':'cad/stage4b/west-gate-wave7/west-gate-lintel-4200.step'
}
def sample(wave):
    cat=read(f'assembly/stage4b-wave{wave}/catalog.json')
    ex=read(f'assembly/stage4b-wave{wave}/example.json')
    cp=next(x for x in ex['instances'] if x['id']=='R-post')['translation_m'][0]*1000
    derived={}
    for x in ex['instances']:
        if x['definition_id'] in catalog_paths:
            s=Part.read(str(root/catalog_paths[x['definition_id']]))
            derived[x['id']]=place(s,*(v*1000 for v in x['translation_m']),yaw=90*x['yaw_quarters'])
    cross=set(v['type'] for v in pr(cat['definitions'],'YAM-WEST-POST').values()) & {'upper-rail-end-v1'}
    assert not cross
    stages=[]
    for off in [-1,0,50,300]:
        # place inner fence boundary at gate post's outer face + off
        # +200mm Y aligns fence centre with post axes (not a certified anchor).
        inputs={side:((1 if side=='R' else -1)*(cp+150+off+fence_outer),200,0) for side in 'LR'}
        results=[]
        for side,(x,y,z) in inputs.items():
            for fn,fs in fence.items():
                fs=place(fs,x,y,z)
                for gn,gs in derived.items():
                    d=fs.distToShape(gs)[0]
                    if d<1e-5:
                        v=gs.common(fs).Volume
                        results.append([side,fn,gn,v])
        stages.append(dict(offset_mm=off,transforms_xyz_mm=inputs,contacts=results,volumetricOverlaps=[r for r in results if r[-1]>1e-3]))
    assert stages[0]['volumetricOverlaps'], 'overlap control failed'
    assert not stages[3]['contacts'], 'separated candidate unexpectedly touching'
    return dict(post_center_mm=cp,post_ports=pr(cat['definitions'],'YAM-WEST-POST'),stages=stages)
lockmanifest=read('cad/stage3c/generated/manifest.json')
lb={n:bb(s) for n,s in lock.items()}
report={
  'scope':'cross-family measured trial, gate fixed-column/support/lintel only, excluding moving leaves and terrain; no field/historical certification',
  'units':'mm',
  'fence':dict(bounds=fenceb,solids=len(fence),ports_m=pr(ports,'PAL-U01'),assembly_4_builtin_port_demo='PASS'),
  'simple':dict(bounds=agg(simple.values()),solids=len(simple),ports_m=pr(ports,'GATE-SIMPLE-01')),
  'lock':dict(bounds=agg(lock.values()),solids=len(lock),mechanism_bounds={n:v for n,v in lb.items() if any(i in n for i in ('Bolt','Stop'))}, pivot_m=lockmanifest['pivot_m'],bolt=dict(travel_mm=140,axis=[1,0,0]), installation='GATE-SIMPLE-01 closed B0 only'),
  'bay':dict(bounds=agg(bay.values()),solids=len(bay),step_unique_shapes=17,posts=[bb(s) for n,s in bay.items() if n.startswith('Post_')],port_count=0),
  'D2':sample(3),
  'D4200':sample(7)
}
print(json.dumps(report,indent=2))

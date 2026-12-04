#!/usr/bin/env python3
"""Read-only fixed assets validation. PYTHONPATH=/usr/lib/freecad/lib /usr/bin/python3 verify_tower.py <worktree>."""
from pathlib import Path
from collections import Counter
import sys, hashlib, itertools, json, struct
import FreeCAD as App, Part
root=Path(sys.argv[1]).resolve()
out=Path(__file__).resolve().parent
manifest=json.loads((out/'roof-one.manifest.json').read_text())
hashes={}
for key,o in manifest['files'].items():
 p=out/o['path']; h=hashlib.sha256(p.read_bytes()).hexdigest()
 if h!=o['sha256']: raise ValueError((p,h,o['sha256']))
 hashes[p.name]=h
raw=(out/'roof-one.glb').read_bytes()
magic,ver,n,jlen,jtyp=struct.unpack('<4sIIII',raw[:20]); assert magic==b'glTF' and ver==2 and n==len(raw) and jtyp==0x4e4f534a
glb=json.loads(raw[20:20+jlen]); expected={p['glb_node'] for p in manifest['parts']}; assert set(x['name'] for x in glb['nodes'] if 'mesh' in x)==expected
def fc(p):
 doc=App.openDocument(str(p)); res={o.Name:o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature'}; App.closeDocument(doc.Name); return res
def bounds(s):
 b=s.BoundBox;return b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax
def sig(s): return tuple(round(x,3) for x in (*bounds(s),s.Volume))
new=fc(out/'roof-one.FCStd'); old=fc(root/'cad/stage4b/timber-edge-support/edge-one.FCStd')
assert set(new)==expected and all(s.isValid() and len(s.Solids)==1 for s in new.values())
exchange=Part.read(str(out/'roof-one.step')); assert len(exchange.Solids)==39
assert Counter(sig(x) for x in new.values())==Counter(sig(x) for x in exchange.Solids)
reused=set()
for k in new.keys() & old.keys():
 a,b=new[k],old[k]
 if sig(a)==sig(b) and abs(a.Volume-a.common(b).Volume)<1e-4:
  reused.add(k)
assert len(reused)==18
remaining_old=sorted(set(old)-reused)
assert remaining_old==['Floor_01','Floor_08']
def is_broad(a,b):
 return all(a[i+3]>=b[i]-1e-8 and b[i+3]>=a[i]-1e-8 for i in range(3))
pairs=[]; touch=[]; positive=[]
for x,y in itertools.combinations(new,2):
 a,b=new[x],new[y]
 if not is_broad(bounds(a),bounds(b)):continue
 v=a.common(b).Volume; gap=a.distToShape(b)[0];pairs.append((x,y))
 if v>1e-5: positive.append((x,y,v))
 if gap<1e-6: touch.append((x,y,round(gap,9)))
assert not positive,positive
checks=[{'node':p['glb_node'],'castle_r1_unit':p['unit_id'],'cad_bounds_m':p['bounds_m'],'lineage':('equal_to_supplied_wave11_geometry' if p['glb_node'] in reused else 'draft_wave12_opened_floor' if p['glb_node'] in remaining_old else 'draft_wave12_upper' if p['unit_id']=='base' else 'draft_wave13_roof_and_duplicate_upper_beam'),'placement_status':'isolation_reference_only'} for p in manifest['parts']]
report={'environment':{'FreeCAD':App.Version()[:3],'kind':'Work Cloud'},'source':{'fixed_castle_head':'d1b4bd3187bbf219a02a44c1c88ae484a6b3d157','fixed_castle_tree':'74400274257338fa9168883794de064c0fb4aad7','references_pr':[84,86],'isolation':True},'assembly':{'unchanged_fixed_bundle':39,'equivalent_wave11_supplied_shape_placements':len(reused),'reused_percent':100*len(reused)/39,'draft_placements':39-len(reused),'members':checks,'fcstd_solid_count':len(new),'step_solid_count':len(exchange.Solids),'glb_mesh_count':sum('mesh' in x for x in glb['nodes']),'all_pairs':len(new)*(len(new)-1)//2,'broad_phase_pairs':len(pairs),'solids_at_contact_distance':len(touch),'positive_volume_pairs':positive,'bounds_cad_mm':bounds(exchange)},'hashes':hashes}
(out/'tower-reuse-and-readback.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in report['assembly'].items() if k!='members'},ensure_ascii=False))

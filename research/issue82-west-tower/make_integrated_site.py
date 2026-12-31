#!/usr/bin/env python3
"""Rebuild CAD structural placement + terrain mesh. Run with FreeCAD's Python."""
import sys,json,itertools,math
from pathlib import Path
import FreeCAD as App, Part, Mesh, numpy as np
base=Path(__file__).resolve().parent; terrain=Path(sys.argv[1]).resolve()
place=json.loads((terrain/'placement.json').read_text())
land=place['adopted']['model']; datum=548.66
V=App.Vector
source=App.openDocument(str(base/'roof-one.FCStd')); proxy=App.openDocument(str(base/'roof-shape-proxy.FCStd'))
doc=App.newDocument('WestTowerSiteReference')
G={k:doc.addObject('App::DocumentObjectGroup',k) for k in ['SourceFrame','SupportProxies','AccessProxy','RoofEnvelope','TerrainContext']}
built={}; meta=[]
def emit(k,o,s,label):
 o_new=doc.addObject('Part::Feature',o);o_new.Label=label;o_new.Shape=s
 G[k].addObject(o_new);built[o]=o_new
 addshape=s.tessellate(1);meta.append({'name':o,'group':k,'points_m':[[q/1000 for q in v] for v in addshape[0]],'triangles':addshape[1]})
 return o_new
def shape_at(obj):
 s=obj.Shape.copy()
 s.rotate(V(),V(0,0,1),land['yaw_deg'])
 s.translate(V(land['e_m']*1000,land['n_m']*1000,(land['base_height_m']-datum)*1000))
 return s
for o in source.Objects:
 if o.TypeId=='Part::Feature': emit('SourceFrame',o.Name,shape_at(o),'Fixed wave13: '+o.Name)
for o in proxy.Objects:
 if o.TypeId=='Part::Feature': emit('RoofEnvelope',o.Name,shape_at(o),'Roof visual envelope: '+o.Name)
for q in land['supports']:
 x,y,sz,b,t=(q[k] for k in ['e_m','n_m','contact_width_m','proxy_bottom_m','proxy_top_m'])
 s=Part.makeBox(sz*1000,sz*1000,(t-b)*1000,V(-sz*500,-sz*500,(b-datum)*1000))
 s.rotate(V(),V(0,0,1),land['yaw_deg']);s.translate(V(x*1000,y*1000,0))
 emit('SupportProxies','Pad_'+q['id'],s,'Conceptual support interface: '+q['id'])
st=place['gate_connection']['stairs']; ex0,ny0,z0=st['start'];ex1,ny1,z1=st['end']; stN=st['risers']; w=st['width_m']
assert abs(ex0-ex1)<1e-8 and ny1>ny0 # this trial explicitly uses N-running stair
y=(ny1-ny0)/stN; rise=(z1-z0)/stN
for i in range(stN):
 top=(z0+rise*(i+1)-datum)*1000
 s=Part.makeBox(w*1000,y*1000,60,V((ex0-w/2)*1000,(ny0+y*i)*1000,top-60))
 emit('AccessProxy',f'AccessTread_{i+1:02d}',s,f'Conceptual staircase, no joinery/detail {i+1:02d}')
# Site-wide sample surface is a Mesh feature; STEP separately carries only exchangeable architectural solids.
grid=np.load(terrain/'terrain.npz')
xx=grid['x']; yy=grid['y']; zz=grid['z']; nx,ny=len(xx),len(yy)
v=[V(float(x*1000),float(y*1000),float((zz[j,i]-datum)*1000)) for j,y in enumerate(yy) for i,x in enumerate(xx)]
tris=[]
for j in range(ny-1):
 for i in range(nx-1):
  k=j*nx+i;tris.extend(((k,k+1,k+nx+1),(k,k+nx+1,k+nx)))
m=doc.addObject('Mesh::Feature','C_Surface');m.Label='Frozen inferred C / D3 edge context (mesh sampling reference)';m.Mesh=Mesh.Mesh([[v[i],v[j],v[k]] for i,j,k in tris]);G['TerrainContext'].addObject(m)
G['SourceFrame'].addProperty('App::PropertyString','SourceStatus');G['SourceFrame'].SourceStatus='Reference only / Draft waves 12 and 13; no formal adoption'
G['TerrainContext'].addProperty('App::PropertyString','CoordinateContract');G['TerrainContext'].CoordinateContract='Project EPSG:6676 metre location with scene EN origin; CAD X=E*1000, Y=N*1000, Z=(H-548.66)*1000.'
G['TerrainContext'].addProperty('App::PropertyString','GateContext');G['TerrainContext'].GateContext='#81 fixed gate and fence remain upstream; included in companion Blender scene, not this STEP assembly.'
viol=[];contacts=[]
def broad(a,b,tol=1e-6):return a.XMin<=b.XMax+tol and b.XMin<=a.XMax+tol and a.YMin<=b.YMax+tol and b.YMin<=a.YMax+tol and a.ZMin<=b.ZMax+tol and b.ZMin<=a.ZMax+tol
pair_count=len(built)*(len(built)-1)//2; tested=0
for (na,a),(nb,b) in itertools.combinations(built.items(),2):
 if not broad(a.Shape.BoundBox,b.Shape.BoundBox):continue
 tested+=1; intersection=a.Shape.common(b.Shape).Volume
 if intersection>1e-4:viol.append([na,nb,intersection])
 if a.Shape.distToShape(b.Shape)[0]<1e-6:contacts.append([na,nb])
base_support=[]
for q in land['supports']:
 a=built[q['id']].Shape;b=built['Pad_'+q['id']].Shape
 area=a.common(b).Area
 # OCCT common on solids returns no face for pure contacts in some versions; check supporting exact XY bounds separately.
 gap=a.distToShape(b)[0]
 aa,bb=a.BoundBox,b.BoundBox
 assert gap<1e-6 and all(abs(f-g)<1e-5 for f,g in [(aa.XMin,bb.XMin),(aa.XMax,bb.XMax),(aa.YMin,bb.YMin),(aa.YMax,bb.YMax),(aa.ZMin,bb.ZMax)])
 base_support.append({'member':q['id'],'gap_mm':gap,'face_overlap_mm2':(bb.XMax-bb.XMin)*(bb.YMax-bb.YMin) if land['yaw_deg']==0 else (q['contact_width_m']*1000)**2,'occt_common_area_mm2':area})
expected_contact=sorted([f'AccessTread_{stN:02d}','Floor_01'])
contact_pass=any(sorted(c)==expected_contact for c in contacts)
assert not viol,viol
assert contact_pass,contacts
doc.recompute(); fp=base/'west-tower-site.FCStd';doc.saveAs(str(fp));Part.export(list(built.values()),str(base/'west-tower-site.step'))
App.closeDocument(doc.Name);d2=App.openDocument(str(fp)); solids=[x.Shape for x in d2.Objects if x.TypeId=='Part::Feature']
assert len(solids)==len(built) and all(s.isValid() for s in solids)
step=Part.read(str(base/'west-tower-site.step')); assert len(step.Solids)==len(built)
from collections import Counter
def sig(shape):
 b=shape.BoundBox
 return tuple(round(a,2) for a in (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax,shape.Volume))
assert Counter(sig(s) for s in step.Solids)==Counter(sig(s) for s in solids)
(base/'site-shapes.json').write_text(json.dumps({'datum_m':datum,'parts':meta},separators=(',',':'))+'\n')
validation={'work':'Work Cloud','freecad':App.Version()[:3],'datum_absolute_height_m':datum,'fcstd_solids':len(solids),'step_solids':len(step.Solids),'terrain_grid_triangles':len(tris),'terrain_mesh_included_in_step':False,'all_pairs':pair_count,'candidate_pairs':tested,'volumetric_overlaps':viol,'touch_pairs':len(contacts),'supports':base_support,'access_last_tread_floor_contact':contact_pass,'access_design_unknowns':'19 geometric treads only; no load path verified, no severe terrain modification measured. Actual entrance, use and safety unverified.'}
(base/'integrated-site-cad-report.json').write_text(json.dumps(validation,indent=2)+'\n')
print(validation)

"""Yamanaka Issue #82 proof-only site fit. No terrain or old model is edited."""
import hashlib,itertools,json,sys
from pathlib import Path
import FreeCAD as App, Part
import numpy as np
from osgeo import gdal
from collections import Counter

ROOT=Path(__file__).resolve().parents[2]
PLACE=ROOT/'research/issue82-west-tower/placement.json'
CASTLE=Path(sys.argv[1]).resolve()
OLD=Path(sys.argv[2]).resolve()
OUT=Path(sys.argv[3]).resolve()
OUT.mkdir(exist_ok=False,parents=True)
V=App.Vector
DATUM=548.66
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
placement=json.loads(PLACE.read_text())
p=placement['adopted']['model']; assert p['yaw_deg']==0.0
man=json.loads((CASTLE/'cover-one.manifest.json').read_text())
for e in man['files'].values():assert sha(CASTLE/e['path'])==e['sha256'],e
assert sha(CASTLE/'cover-one.FCStd')=='4809d64adb7a1fe2d4162a896d675ee7a60cb3575645e795a529b1988e17e2e0'
def read(path):
 d=App.openDocument(str(path))
 try:return {o.Name:o.Shape.copy() for o in d.Objects if o.TypeId=='Part::Feature'}
 finally:App.closeDocument(d.Name)
assert sha(OLD)==json.loads((PLACE.parent/"tower-reuse-and-readback.json").read_text())["hashes"]["roof-one.FCStd"]
official=read(CASTLE/'cover-one.FCStd')
old=read(OLD)
assert len(official)==62 and len(old)==39
assert set(old)<=set(official)
def key(s):
 b=s.BoundBox
 return tuple(round(getattr(b,f),5) for f in ('XMin','YMin','ZMin','XMax','YMax','ZMax'))
for n,s in old.items():
 t=official[n]
 assert key(s)==key(t) and abs(s.Volume-t.Volume)<1e-3 and abs(s.common(t).Volume-s.Volume)<1e-3,n
doc=App.newDocument('YamanakaTowerWave15Fit')
G={r:doc.addObject('App::DocumentObjectGroup',r) for r in ['Existing39','SuppliedRoof23','PriorSiteSupports','PriorAccessTreads']}
parts={}; meshes=[]
def add(name,group,s):
 o=doc.addObject('Part::Feature',name);o.Shape=s;G[group].addObject(o);parts[name]=o
 points,faces=s.tessellate(.8)
 meshes.append(dict(name=name,group=group,points_m=[[t/1000 for t in v] for v in points],triangles=faces))
shift=V(p['e_m']*1000,p['n_m']*1000,(p['base_height_m']-DATUM)*1000)
for name,q in official.items():
 q.translate(shift);add(name,'Existing39' if name in old else 'SuppliedRoof23',q)
for q in p['supports']:
 w=q['contact_width_m']*1000
 add('Pad_'+q['id'],'PriorSiteSupports',Part.makeBox(w,w,(q['proxy_top_m']-q['proxy_bottom_m'])*1000,V(q['e_m']*1000-w/2,q['n_m']*1000-w/2,(q['proxy_bottom_m']-DATUM)*1000)))
st=placement['gate_connection']['stairs']; x,y,z=st['start']; _,end_y,end_z=st['end']
step=(end_y-y)/st['risers']; rise=(end_z-z)/st['risers']; width=st['width_m']
for i in range(st['risers']):
 add('AccessTread_%02d'%(i+1),'PriorAccessTreads',Part.makeBox(width*1000,step*1000,60,V((x-width/2)*1000,(y+step*i)*1000,(z+rise*(i+1)-DATUM)*1000-60)))
overlaps=[]; tested=0
for (n,a),(m,b) in itertools.combinations(parts.items(),2):
 if not a.Shape.BoundBox.intersect(b.Shape.BoundBox):continue
 tested+=1;volume=a.Shape.common(b.Shape).Volume
 if volume>1e-3:overlaps.append([n,m,volume])
assert not overlaps,overlaps
supports={q['id']:parts[q['id']].Shape.distToShape(parts['Pad_'+q['id']].Shape)[0] for q in p['supports']}
assert all(v<1e-6 for v in supports.values()),supports
last=parts['AccessTread_19'].Shape.distToShape(parts['Floor_01'].Shape)[0];assert last<1e-6,last
doc.recompute();fc=OUT/'west-tower-wave15-fit.FCStd';stepfile=OUT/'west-tower-wave15-fit.step'
doc.saveAs(str(fc));Part.export(list(parts.values()),str(stepfile));App.closeDocument(doc.Name)
rd=read(fc);ex=Part.read(str(stepfile))
assert len(rd)==len(ex.Solids)==87
assert Counter(key(s) for s in rd.values())==Counter(key(s) for s in ex.Solids)
assert all(s.isValid() for s in list(rd.values())+list(ex.Solids))
def local_surface():
 gdal.UseExceptions()
 tf=ROOT/'production/phase3b/surface-candidate-1m.tif'
 assert sha(tf)=='a4073c17b33078dd76201b38e87d15b7fdfdbfcf525a734325034d573728b73d'
 raster=gdal.Open(str(tf));gt=raster.GetGeoTransform();A=raster.ReadAsArray().astype('float64')[::-1,:]
 e0,n0,_=placement['absolute_origin_ENH_m']
 xs=gt[0]+gt[1]*(np.arange(raster.RasterXSize)+.5)-e0
 ys=(gt[3]+gt[5]*(np.arange(raster.RasterYSize)+.5)-n0)[::-1]
 take_x=np.flatnonzero((xs>-150)&(xs<-111));take_y=np.flatnonzero((ys>-13)&(ys<26))
 pts=[[float(xs[i]),float(ys[j]),float(A[j,i]-DATUM)] for j in take_y for i in take_x]
 nx,ny=len(take_x),len(take_y);faces=[]
 for j in range(ny-1):
  for i in range(nx-1):
   k=j*nx+i;faces.extend(([k,k+1,k+nx+1],[k,k+nx+1,k+nx]))
 return dict(points_m=pts,triangles=faces)
report=dict(
  base={'head':'4d0aedaa66f4052ee6a1598e28a1e34d83689fa3','tree':'144ec25dd21add6252e047af880859a34b4ae6bf','placement_sha256':sha(PLACE),'old_CAD_sha256':sha(OLD)},
  supply={'head':'dc80e28e1753c19680dfc91c24193ebf18e514f5','tree':'1083fca313c022a44be1774faff0ae3fd6754a31','ticket':'https://github.com/tetsujisugimori-coder/yamanaka-historical-terrain/issues/72#issuecomment-7438785238','assembly':man['assembly_id'],'source_hashes':man['files']},
  retained_actual=39,added_formal_supply=23,reused_provisional=25,removed_from_new_scene='old visual roof shell (old package is not modified)',
  solids=87,all_pairs=87*86//2,candidate_pairs=tested,unintended_positive_intersections=overlaps,zero_gap_support_members_mm=supports,
  last_tread_to_deck_gap_mm=last,site=p['id'],scheme='F4 on inferred C',
  model_east_north_m=[p['e_m'],p['n_m']],rotation_deg=0,model_column_span_m=2.1,
  base_height_m=p['base_height_m'],floor_height_m=p['floor_height_m'],new_ridge_height_m=p['base_height_m']+6.808,
  overhang_X_mm=[-1590,1590],terrain_changed_m3=0.0,foundation_provisional=True,
  approach_reused={'length_m':placement['gate_connection']['length_m'],'max_upslope_pct':placement['gate_connection']['max_up_pct'],'risers':st['risers'],'riser_m':rise,'tread_m':step},
  runtime={'work':'Work Cloud','FreeCAD':App.Version()[:3],'OCCT':Part.OCC_VERSION},diagnostic_limits='Model CAD intersections and seating only. Roof material, local supports and 19 unconnected conceptual treads do not verify structure, fall safety, drainage or a historic entrance. Walls etc not formally supplied. Base terrain is not a measured historic surface.'
)
(OUT/'trial-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
(OUT/'scene-transfer.json').write_text(json.dumps(dict(datum_m=DATUM,parts=meshes,terrain=local_surface(),route_m=placement['gate_connection']['profile_ENH_s_m']),separators=(',',':'))+'\n')
print(json.dumps(report,ensure_ascii=False))

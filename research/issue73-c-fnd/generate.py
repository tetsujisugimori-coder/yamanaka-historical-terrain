"""Create isolated 3D hypotheses and reproducible measurements, in metres.
Run with Debian's Python (NumPy/GDAL/QGIS) using PR74's offline directory.
Positive clearance = object above ground; a negative result does not by itself
identify a failure for components specifically placed in a shallow recess.
"""
from pathlib import Path
import json, sys, math, csv, hashlib
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'issue73-viewer/measure'))
from mesh_geometry import glb,xyz,hull,clip,area

ROOT=Path(sys.argv[1]).resolve()
OUTPUT=Path(sys.argv[2]).resolve()
OUTPUT.mkdir(exist_ok=False)
cfg=json.loads((ROOT/'config.json').read_text())
E,N,H=-191.,-35.,548.66
origin=np.array([E,N,H])
rway=8.; one=.125
P={'C1':{'seat_rel':-.41,'road_rel':-.19},'C2':{'seat_rel':-.25,'road_rel':-.03}}
tfiles=['castle.glb','phase3b.glb','phase3i.glb','phase3i-inner.glb','phase3b.json','phase3c.json']
for p in tfiles:
 path='terrain/'+p; data=(ROOT/path).read_bytes(); a=cfg['assets'][path]
 if hashlib.sha256(data).hexdigest()!=a['sha256'] or len(data)!=a['sizeBytes']: raise ValueError(path)
def bnd(p):return json.loads((ROOT/'terrain'/p).read_text())['bounds']
b1,b2=bnd('phase3b.json'),bnd('phase3c.json')
def contained(pts,b):return (pts[:,0]>b[0])&(pts[:,0]<b[2])&(pts[:,1]>b[1])&(pts[:,1]<b[3])
def ground(kind):
 result=[]
 for path in (['castle.glb'] if kind=='A' else tfiles[1:4]):
  for obj,_,tt in glb(ROOT/'terrain'/path):
   a=xyz(tt); pts=a[:,:,:2].mean(1); name=obj['name']
   if path in ('phase3b.glb','phase3i-inner.glb') and not obj.get('extras',{}).get('surface',False):continue
   if path=='phase3b.glb' or name=='nm-transition':a=a[~contained(pts,b2)]
   if name=='nm-context':a=a[~contained(pts,b1)]
   a -= origin
   a=a[np.all(a.max(1)[:,:2]>=-rway,axis=1)&np.all(a.min(1)[:,:2]<=rway,axis=1)]
   if len(a):result.append(a)
 return np.concatenate(result)
x=np.linspace(-rway,rway,129); eg,ng=np.meshgrid(x,x)
def sample(ts,eg,ng):
 out=np.full(eg.shape,np.nan)
 for a,b,c in ts:
  det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
  if abs(det)<1e-12:continue
  lx,hx=min(a[0],b[0],c[0]),max(a[0],b[0],c[0]); ly,hy=min(a[1],b[1],c[1]),max(a[1],b[1],c[1])
  mask=(eg>=lx-1e-8)&(eg<=hx+1e-8)&(ng>=ly-1e-8)&(ng<=hy+1e-8)
  ee,nn=eg[mask]-a[0],ng[mask]-a[1]
  u=(ee*(c[1]-a[1])-(c[0]-a[0])*nn)/det
  v=((b[0]-a[0])*nn-ee*(b[1]-a[1]))/det
  val=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]); val[np.minimum(np.minimum(u,v),1-u-v)<-1e-8]=np.nan
  out[mask]=np.fmax(out[mask],val)
 return out
ac,cc=ground('A'),ground('C')
gA,gC=sample(ac,eg,ng),sample(cc,eg,ng)
def flat_project(k,ng,eg,gc):
 par=P[k]; seat,rd=par['seat_rel'],par['road_rel']
 # East is heading of passage; positive east follows reference slope.
 # Maintain a 3.5 m wide corridor; include open leaf footprint and both pads.
 # Side/rear taper widths are design parameters, not observed works.
 def taper(d,lo,hi):return np.clip((hi-d)/(hi-lo),0,1)
 arterial=rd+np.sign(eg)*np.maximum(0,np.abs(eg)-.5)*.045 + np.maximum(0,.015*np.abs(ng)) * -1
 corridor=taper(np.abs(ng),2.1,3.9)*taper(np.abs(eg+.15),4.15,7.5)
 target=gc+corridor*(arterial-gc)
 # Both pairs of fixed base footprints fit these MODEL-SPECIFIC benches
 # when centring either four- or six-decimetre comparison model.
 # This one broad common bench is deliberately a comparative envelope.
 rec=taper(np.abs(eg),.5,1.0)*taper(np.abs(ng)-2.2,.6,1.18)*taper(2.2-np.abs(ng),.62,1.14)
 final=target+rec*(seat-target)
 return np.minimum(gc,final) if k=='C1' else final
zgrid={'A':gA,'C':gC,**{k:flat_project(k,ng,eg,gC) for k in P}}
def triang(z):
 pts=np.stack([eg,ng,z],axis=2)
 p,q,r,s=pts[:-1,:-1],pts[:-1,1:],pts[1:,:-1],pts[1:,1:]
 t=np.concatenate([np.stack([p,q,s],2).reshape(-1,3,3),np.stack([p,s,r],2).reshape(-1,3,3)])
 return t[np.isfinite(t).all((1,2))]
def glb_export(path, t):
 import struct
 p=t[:,:,[0,2,1]]*np.array([1,1,-1])
 b=p.astype('<f4').tobytes()
 hdr={'asset':{'version':'2.0','generator':'C-FND research'},'scene':0,'scenes':[{'nodes':[0]}],
 'nodes':[{'name':path.stem,'mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':0}}]}],
 'buffers':[{'byteLength':len(b)}],'bufferViews':[{'buffer':0,'byteLength':len(b)}],
 'accessors':[{'bufferView':0,'componentType':5126,'count':len(t)*3,'type':'VEC3','min':p.min((0,1)).tolist(),'max':p.max((0,1)).tolist()}]}
 h=json.dumps(hdr).encode();h+=b' '*(-len(h)%4)
 path.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(h)+len(b)+28,len(h),0x4e4f534a)+h+struct.pack('<II',len(b),0x4e4942)+b)
 for _,_,read in glb(path):np.testing.assert_allclose(xyz(read),t,rtol=0,atol=1e-6)
tg={'A':ac,'C':cc,**{k:triang(zgrid[k]) for k in P}}
for k in P:glb_export(OUTPUT/(k+'.glb'),tg[k])

def stats(k):
 t=triang(zgrid[k]-gC);d=t[:,:,2]
 # Integrate positive/negative parts exactly on each comparison triangle.
 def volumes(sign):
  zz=d*sign; pos=np.count_nonzero(zz>0,axis=1); total=float(zz[pos==3].mean(1).sum())
  for order in zz[pos==1]:
   hi,*lo=sorted(order,reverse=True); total+=(hi/3)*hi/(hi-lo[0])*hi/(hi-lo[1])
  for order in zz[pos==2]:
   lo,a,b=sorted(order); total+=(lo+a+b)/3+(-lo/3)*lo/(lo-a)*lo/(lo-b)
  return float(total*(one**2/2))
 changed=np.isfinite(d).all(1)&(np.abs(d).max(1)>1.e-6)
 reg=zgrid[k]; mid=64
 return {'cut_m3':volumes(-1),'fill_m3':volumes(1),'changed_intersected_triangles_m2':float(changed.sum()*one**2/2),
          'max_cut_m':float(-np.nanmin(d)),'max_fill_m':float(np.nanmax(d)),
          'passage_center_max_grade':float(np.nanmax(np.abs(np.diff(reg[mid,8:-8])))/one),
          'passage_flat_zone_grade':float(np.nanmax(np.abs(np.diff(reg[mid,36:92])))/one),
          'passage_center_grade_interval_m':[-7.,7.],
          'profile':[[float(xx),[None if not np.isfinite(w) else float(w+H) for w in (gC[mid,i],reg[mid,i],gA[mid,i])]] for i,xx in enumerate(x)],
          'section_support':[[float(xx),[None if not np.isfinite(w) else float(w+H) for w in (gC[i,62],reg[i,62],gA[i,62])]] for i,xx in enumerate(x)]}

# terrain polygon exact footprint clipping (piecewise linear, finite poses).
bounds={k:(t.min(1),t.max(1)) for k,t in tg.items()}
def under(v,s):
 t=tg[s];mn,mx=bounds[s]
 poly=hull(v);foot=area([(*p,0) for p in poly]); a=v.min(0);b=v.max(0)
 cand=np.flatnonzero((mx[:,0]>a[0])&(mn[:,0]<b[0])&(mx[:,1]>a[1])&(mn[:,1]<b[1]))
 cut=[clip(list(t[i]),poly) for i in cand]; cut=[q for q in cut if area(q)>1e-11]
 cover=sum(area(q) for q in cut)
 if not cut or abs(cover-foot)>5e-7:return {'status':'UNKNOWN_COVERAGE','footprint_m2':foot,'covered_m2':cover}
 pts=np.concatenate(cut);lo=pts[np.argmin(pts[:,2])];hi=pts[np.argmax(pts[:,2])]
 return {'status':'MEASURED','min_mm':float((a[2]-hi[2])*1000),'max_mm':float((a[2]-lo[2])*1000),
         'worst_web_m':[float(hi[0]),float(a[2]),float(-hi[1])],'footprint_m2':foot}

def rot(p,a):
 a=math.radians(a)
 return p@np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]])
poses={'closed':(0,0),'left':(90,0),'right':(0,90),'both':(90,90),'intermediate':(45,45),'asymmetric':(30,60)}
measure={}
for k,axis in (('D2',2.),('D4200',1.8)):
 pack=cfg['packs'][k];defs={d['id']:d for d in pack['catalog']['definitions']}
 ck={}
 for r in pack['poses']['closed']['instances']:
  p=r['id'];d=defs[r['definition_id']]
  raw=ROOT/'castle'/d['glb']
  if hashlib.sha256(raw.read_bytes()).hexdigest()!=d['glb_sha256']:raise ValueError(raw)
  if d['id'] not in ck:ck[d['id']]=xyz(np.concatenate([vs for _,vs,_ in glb(raw)]))
  ck[p]=rot(ck[d['id']],90*r['yaw_quarters'])+r['translation_m']
 parts={p:v for p,v in ck.items() if p.startswith(('L-','R-')) and not p.startswith(('L-D','R-D'))}
 def world(p,a,dz):
  val=parts[p]
  if p[2] in 'BR' or p[2:].startswith('pin-'):
   sign=1 if p.startswith('L-') else -1; mid=np.array([-sign*axis,.2,0.])
   val=rot(val-mid,sign*a)+mid
  return val[:,[1,0,2]]*np.array([1,-1,1])+[-.2,0,dz]
 assert np.isclose(world('L-base',0,0)[:,2].min(),-.35,atol=1e-7)
 detail={}
 for s in tg:
  dz=P[s]['seat_rel']+.35 if s in P else 0.
  def row(p,a,shift=0):return under(world(p,a,dz+shift),s)
  def leafs(l,r):
   def grab(side,a):
    vals=[{'part':p,**row(p,a)} for p in parts if p.startswith(side+'-B')]
    if len(vals)!=6 or any(q['status']!='MEASURED' for q in vals):return {'status':'UNKNOWN_COVERAGE'}
    return min(vals,key=lambda q:q['min_mm'])
   return {'L':grab('L',l),'R':grab('R',r)}
  a5=[{'angle_deg':a,**leafs(a,a)} for a in range(0,91,5)]
  supports={p:row(p,0) for p in parts if p.endswith(('foot','base','post'))}
  worst=min((q[side] for q in a5 for side in 'LR'),key=lambda v:v.get('min_mm',-math.inf))
  detail[s]={'shift_m':round(dz,5),'finite_poses':{q:leafs(*ang) for q,ang in poses.items()},'sweep_degree_step':5,'sweep':a5,
         'supports':supports,'min_sampled_leaf':worst,'support_positive_50mm_control':row('L-base',0,.05),
         'support_negative_10mm_control':row('L-base',0,-.01)}
 measure[k]=detail
assert stats('C1')['fill_m3']<1e-10
for k in measure:
 for s in P:
  a=measure[k][s]; assert a['support_positive_50mm_control']['min_mm']>30
  assert a['support_negative_10mm_control']['min_mm']<-.001
  assert a['min_sampled_leaf']['min_mm']>0
  assert all(abs(a['supports'][p]['min_mm'])<.001 and abs(a['supports'][p]['max_mm'])<.001 for p in ('L-base','R-base'))
assert measure['D4200']['C']['finite_poses']['both']['L']['min_mm']< -120
assert measure['D4200']['A']['supports']['L-base']['min_mm']>2800
files={p:{'sizeBytes':(OUTPUT/p).stat().st_size,'sha256':hashlib.sha256((OUTPUT/p).read_bytes()).hexdigest()} for p in ['C1.glb','C2.glb']}
model={'schema':1,'reference_origin_enu_m':origin.tolist(),'crs':'EPSG:6676 local origin offsets; GLB east/up/south metres compared at gate centre',
  'source':{p:cfg[p] for p in ('castle','d2','yamanaka')},'source_terrain_glb':{p:cfg['assets']['terrain/'+p] for p in tfiles},
  'scope_radius_m':rway,'grid_step_m':one,'candidates':{k:{**P[k],**stats(k)} for k in P},'preferred':'C1','approach_tie_in':{'status':'HOLD','screening':'FAIL for a continuous easy walking approach within the modeled centerline; outer tie-in reaches steep existing slope. No stair or ramp confirmed.'},
  'selection_rule':'Both benches must give contact and positive finite leaf clearance. Both footing envelopes remain cut; prefer the no-fill, lower-footprint C1 and hold approach connectivity. Construction, accessibility, drainage, and soil strength remain separate.',
  'gates':measure,'assets':files}
(OUTPUT/'c-fnd.json').write_text(json.dumps(model,indent=2,allow_nan=False)+'\n')
if '--gis' in sys.argv:
 from osgeo import gdal,osr
 from qgis.core import QgsApplication,QgsProject,QgsRasterLayer,QgsCoordinateReferenceSystem
 import os
 os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
 app=QgsApplication([],False); app.initQgis()
 prj=QgsProject.instance();prj.setCrs(QgsCoordinateReferenceSystem(6676));gis=OUTPUT/'qgis';gis.mkdir()
 sr=osr.SpatialReference();sr.ImportFromEPSG(6676)
 def raster(label,z,offset):
  p=gis/(label+'.tif');ds=gdal.GetDriverByName('GTiff').Create(str(p),129,129,1,gdal.GDT_Float32,options=['COMPRESS=DEFLATE'])
  ds.SetProjection(sr.ExportToWkt());ds.SetGeoTransform((44862.121277226666+E-rway-one/2,one,0,-93478.07235405142+N+rway+one/2,0,-one))
  b=ds.GetRasterBand(1);b.SetNoDataValue(-9999.);b.WriteArray(np.where(np.isfinite(z),z+offset,-9999.)[::-1]);ds=None
  l=QgsRasterLayer(str(p),label);assert l.isValid();prj.addMapLayer(l)
  return l
 for k in ('A','C','C1','C2'):l=raster(k,zgrid[k],H)
 prj.viewSettings().setDefaultViewExtent(__import__('qgis.core',fromlist=['QgsReferencedRectangle']).QgsReferencedRectangle(l.extent(), prj.crs()))
 for k in P:raster('delta-'+k,zgrid[k]-gC,0)
 assert prj.write(str(gis/'C-FND.qgz'))
 obj=QgsProject();assert obj.read(str(gis/'C-FND.qgz'));assert len(obj.mapLayers())==6 and all(l.isValid() for l in obj.mapLayers().values())
 for k in P:
  with (gis/f'profiles-{k}.csv').open('w') as f:
   w=csv.writer(f);w.writerow(['axis','offset_m','before_C_m','candidate_m','present_A_m'])
   for label in ('profile','section_support'):
    for pos,z in model['candidates'][k][label]:w.writerow([label,pos,*z])
print(json.dumps({k:{p:v for p,v in stats(k).items() if p not in ('profile','section_support')} for k in P},ensure_ascii=False))
for k in measure:
 for s,a in measure[k].items(): print(k,s,a['min_sampled_leaf'], {p:a['supports'][p] for p in ('L-base','R-base')})

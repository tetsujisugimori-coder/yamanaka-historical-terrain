'''Isolated research, no edits upstream. /usr/bin/python3 with numpy scipy GDAL QGIS.'''
import os,sys,json,math,hashlib,struct
from pathlib import Path
from osgeo import gdal
import numpy as np
from scipy.interpolate import RegularGridInterpolator
gdal.UseExceptions()
OUT=Path(__file__).parent; ROOT=Path(os.environ.get('YT_ROOT','/tmp/nishi/ytc'))
GATE=Path(os.environ.get('GATE_ROOT','/tmp/nishi/gate'))
meta=json.loads((ROOT/'public/data/phase3b.json').read_text())
ORG=meta['origin']; E0,N0=ORG[:2]
Cpath=ROOT/'production/phase3b/surface-candidate-1m.tif'
Apath=ROOT/'production/gis/castle-dem-1m.tif'
D3path=GATE/'approach/D3.glb'
A3path=GATE/'approach/approach.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ras(p):
 d=gdal.Open(str(p)); gt=d.GetGeoTransform(); z=d.ReadAsArray().astype('float64')[::-1,:]
 x=gt[0]+gt[1]*(np.arange(d.RasterXSize)+.5)-E0
 y=(gt[3]+gt[5]*(np.arange(d.RasterYSize)+.5)-N0)[::-1]
 return x,y,z
xa,ya,za=ras(Apath); xc,yc,zc=ras(Cpath)
def bilinear(x,y,z):
 f=RegularGridInterpolator((y,x),z,bounds_error=False,fill_value=np.nan)
 return lambda e,n: f(np.stack(np.broadcast_arrays(n,e),axis=-1))
def triangular(x,y,z):
 dx=x[1]-x[0];dy=y[1]-y[0]
 def at(e,n):
  p,q=np.broadcast_arrays((np.asarray(e)-x[0])/dx,(np.asarray(n)-y[0])/dy)
  i=np.clip(np.floor(p).astype(int),0,len(x)-2);j=np.clip(np.floor(q).astype(int),0,len(y)-2)
  u,v=p-i,q-j
  A=z[j,i];B=z[j,i+1];C=z[j+1,i];D=z[j+1,i+1]
  return np.where((p>=-1e-6)&(p<=len(x)-1+1e-6)&(q>=-1e-6)&(q<=len(y)-1+1e-6),np.where(u>=v,A+(u-v)*(B-A)+v*(D-A),A+u*(D-A)+(v-u)*(C-A)),np.nan)
 return at
A=bilinear(xa,ya,za); C=triangular(xc,yc,zc)
D3json=json.loads(A3path.read_text())
absoluteD3=D3json['origin_E_N_H_m']; dE=absoluteD3[0]-E0;dN=absoluteD3[1]-N0; dH=absoluteD3[2]
raw=D3path.read_bytes()
L=struct.unpack_from('<I',raw,12)[0]; m=json.loads(raw[20:20+L]); pid=m['meshes'][0]['primitives'][0]['attributes']['POSITION']; a=m['accessors'][pid]; v=m['bufferViews'][a['bufferView']]
pts=np.frombuffer(raw,offset=28+L+v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*3,dtype='<f4').reshape((-1,3))
assert len(pts)==337545
xd=np.unique(pts[:,0])+dE;yd=np.unique(-pts[:,2])+dN
zd=np.empty((len(yd),len(xd)),dtype=float); zd[np.searchsorted(yd,-pts[:,2]+dN),np.searchsorted(xd,pts[:,0]+dE)]=pts[:,1]+dH
D=triangular(xd,yd,zd)
seam=D3json['options']['D3']['route'][-1]
SEAM=[seam[1]+dE,seam[2]+dN,seam[3]]
assert np.allclose(SEAM[:2],[-187,-35])
# Existing D3 surface is never mutated. Display it unearthed in its boundary and
# visually blend outside the edge of that separate mesh for contextual terrain.
def context(e,n):
 e,n=np.broadcast_arrays(e,n); c=C(e,n); c=np.where(np.isfinite(c),c,A(e,n))
 inside=(e>=xd[0])&(e<=xd[-1])&(n>=yd[0])&(n<=yd[-1])
 ed,nd=np.clip(e,xd[0],xd[-1]),np.clip(n,yd[0],yd[-1])
 # Blend elevated edge of previous geometric model into C over 3m for VIEWER
 # only, not an accepted earthwork. Main path is reported with grade.
 w=np.clip(np.hypot(e-ed,n-nd)/3,0,1); d=D(ed,nd)
 return np.where(inside,d,(1-w)*d+w*c)
candidates=[
 ('P0',-131.,7.,0.,'Frozen Phase3B wb-building centre; no historical point registration'),
 ('P1',-128.,1.,15.,'C interior and nearer southern connector; rotated provisionally'),
 ('P2',-135.,14.,-10.,'C interior further north; indirect approach'),
]
cols=[('Post_SW',-1.05,-1.05,.30),('Post_SE',1.05,-1.05,.30),('Post_NW',-1.05,1.05,.30),('Post_NE',1.05,1.05,.30),('Pier_W',-.70,0.,.22),('Pier_E',.70,0.,.22)]
def transform(e,n,a,u,v):
 c,s=math.cos(math.radians(a)),math.sin(math.radians(a));return e+u*c-v*s,n+u*s+v*c
def placement(probe,p):
 ident,e,n,a,reason=p
 K=.05; hs=np.arange(-2.4+K/2,2.4,K)
 U,V=np.meshgrid(hs,hs); X,Y=transform(e,n,a,U,V); Z=probe(X,Y)
 dist=np.maximum(abs(U),abs(V)); w=np.clip((2.4-dist)/.70,0,1)
 core=Z[dist<=1.7]
 targets=[float(core.min()),float(core.max()),float((w*Z).sum()/w.sum())]
 supports=[]
 for id,x,y,wid in cols:
  rel=np.linspace(-wid/2,wid/2,11);u,v=np.meshgrid(rel+x,rel+y); xx,yy=transform(e,n,a,u,v)
  hz=probe(xx,yy);sx,sy=transform(e,n,a,x,y)
  supports.append(dict(id=id,e_m=sx,n_m=sy,ground_center_m=float(probe(sx,sy)),ground_min_m=float(hz.min()),ground_max_m=float(hz.max()),contact_width_m=wid))
 # At least 30mm above the highest modeled face; footing proxies have intentional buried 50mm toe below their footprint's lowest ground.
 # Foundation proxy width equals contact width; 6 imported parts remain unscaled.
 baseline=max(c['ground_max_m'] for c in supports)+.03
 for s in supports:
  s['proxy_bottom_m']=s['ground_min_m']-.05;s['proxy_top_m']=baseline
  s['max_exposed_height_m']=baseline-s['ground_min_m']
 def fields(L):
  dz=(L-Z)*w if L is not None else np.zeros_like(Z)
  return dict(level_m=L,cut_m3=float(np.maximum(0,-dz).sum()*K*K),fill_m3=float(np.maximum(0,dz).sum()*K*K),
   changed_m2=float((abs(dz)>=.001).sum()*K*K),max_cut_m=float(max(0,-dz.min())),max_fill_m=float(max(0,dz.max())))
 compare={k:fields(t) for k,t in zip(('F1','F2','F3','F4'),targets+[None])}
 return dict(id=ident,e_m=e,n_m=n,yaw_deg=a,note=reason,ground_at_center_m=float(probe(e,n)),core_height_range_m=[float(core.min()),float(core.max())],
  supports=supports,base_height_m=baseline,floor_height_m=baseline+3.3,ridge_height_m=baseline+6.62,comparison=compare,
  support_adjustment_range_m=[min(s['max_exposed_height_m'] for s in supports),max(s['max_exposed_height_m'] for s in supports)])
models={k:[placement(v,p) for p in candidates] for k,v in [('A1',A),('C',C)]}
adopt=models['C'][0]; e,n=adopt['e_m'],adopt['n_m']
# 3.0 x 2.6 is a source-scale visualization only; not a georeferenced footprint.
def polygon(e,n,a,w,h):
 return [list(transform(e,n,a,u,v)) for u,v in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2),(-w/2,-h/2)]]
# Context connector follows the ground, bends south of the old C moat, and preserves the exact seam elevation.
points=np.array([SEAM[:2],[-183,-35],[-176,-35],[-169,-34.8],[-157,-34],[-150,-32],[-141,-24],[-133,-17],[-131,-9],[-131,-.35]])
groups=[]
for a,b in zip(points[:-1],points[1:]):
 groups.extend(np.linspace(a,b,math.ceil(np.linalg.norm(b-a)/.25)+1)[:-1])
groups.append(points[-1]); xy=np.asarray(groups); h=context(xy[:,0],xy[:,1]); dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
# The surface at the exact inherited route-end may differ from its fixed interpolated deck. Record and carry the difference forward smoothly.
seam_ground_h=float(h[0]); correction=(SEAM[2]-seam_ground_h)*np.maximum(1-dist/2,0); h+=correction
profile=np.column_stack((xy,h,dist))
grades=np.diff(h)/np.diff(dist)*100
ri=adopt['floor_height_m']-float(h[-1]); stairs=dict(start=[e,-.35,float(h[-1])],end=[e,5.8,adopt['floor_height_m']],risers=19,riser_m=ri/19,tread_lengths_m=(5.8+.35)/19,width_m=1.0,
 classification='editable hypothetical stair bay; not a historical opening claim or structural model')
route=dict(profile_ENH_s_m=profile.round(8).tolist(),knots_EN_m=points.tolist(),width_m=1.2,length_m=float(dist[-1]),max_up_pct=float(grades.max()),
 max_down_pct=float(grades.min()),first_seam_model_elevation_difference_before_exact_join_m=seam_ground_h-SEAM[2],net_rise_m=float(h[-1]-h[0]),stairs=stairs,
 classification='conceptual on-surface walk line, no terrain grading; the 3m D3 boundary blend is a visualization context, excavation not authorized and not claimed. Physical usability UNKNOWN.')
x=np.arange(-200,-99.99,.5); y=np.arange(-43,34.01,.5); xx,yy=np.meshgrid(x,y)
np.savez_compressed(OUT/'terrain.npz',x=x,y=y,z=context(xx,yy),z_a=A(xx,yy),z_c=C(xx,yy))
data=dict(schema=1,axes='scene E,N,H m; H absolute as in upstream; web E,H,-N',absolute_origin_ENH_m=ORG,epsg=6676,
 fixed_head='877675c8ea71a7bdfad5c5ab04971b083fa571a5',fixed_tree='70870a8037c4ff726f33c9674cf6ab52a456288c',
 sources=[dict(name=str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name,sha256=digest(p)) for p in [Cpath,Apath,D3path,A3path]],
 method={'A1':'Frozen project 1m DEM; bilinear source-pixel-centre interpolation, no sub-metre evidence.', 'C':'Frozen phase3b original triangular 1m model, not historical.', 'F1_F2_F3':'3.4 m square plateau, graded 0.70 m feather edge, midpoint 0.05 m volume integration; disturbed threshold 0.001 m.', 'F4':'Existing inference untouched; six proxy supports and temporary conceptual access stair (not ground load).'},
 adopted=dict(model=adopt,terrain='C',scheme='F4',reason='Maintain original approximate C location and keep frozen C terrain; use unscaled imported 2.1 m member grid; six placeholder geometric supports.'),
 placements=models, model_frame_plan_EN=polygon(e,n,0,2.1,2.1),archaeological_size_outline_EN=polygon(e,n,0,3,2.6),gate_connection=route,
 exclusions={'historical_footprint_georef':'UNKNOWN','historical_ground_datum_1590':'UNKNOWN','soil_bearing':'UNKNOWN','field_placement':'HOLD'})
(OUT/'placement.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def feature(t,points,**p):
 coords=[[c[0]+E0,c[1]+N0] for c in points]
 if t=='Polygon':coords=[coords]
 elif t=='Point':coords=coords[0]
 return dict(type='Feature',properties=p,geometry=dict(type=t,coordinates=coords))
def group(name,ls):
 d=dict(type='FeatureCollection',name=name,crs=dict(type='name',properties=dict(name='urn:ogc:def:crs:EPSG::6676')),features=ls)
 (OUT/(name+'.geojson')).write_text(json.dumps(d,indent=2)+'\n')
group('tower_plans',[feature('Polygon',polygon(a['e_m'],a['n_m'],a['yaw_deg'],2.1,2.1),name=a['id'],kind='2.1m design column grid') for a in models['C']]+[feature('Polygon',data['archaeological_size_outline_EN'],name='3.0x2.6 archaeology-scale comparator; non-georeferenced')])
group('conceptual_route',[feature('LineString',profile,name='D3 seam to catch stair; not an engineered road',length_m=route['length_m']),feature('LineString',[stairs['start'],stairs['end']],name='Future provisional stairs')])
group('six_supports',[feature('Point',[(p['e_m'],p['n_m'])],**p) for p in adopt['supports']])
print({k:[(m['id'],m['ground_at_center_m'],m['support_adjustment_range_m']) for m in v] for k,v in models.items()})
print(adopt['comparison'],stairs,route['length_m'],route['max_up_pct'],route['max_down_pct'],route['first_seam_model_elevation_difference_before_exact_join_m'])

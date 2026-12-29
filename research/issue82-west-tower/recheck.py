import json,hashlib,subprocess,struct, itertools
from pathlib import Path
from collections import Counter
import numpy as np
from osgeo import gdal
import FreeCAD, Part
root=Path('/tmp/nishi'); checkout=root/'ytc'; terrain=root/'terrain'; tower=root/'tower'; gate=root/'gate'; castle=root/'castle'
read=lambda p:json.loads(p.read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
j=read(terrain/'placement.json'); p=j['adopted']['model']; assert j['adopted']['scheme']=='F4'
assert subprocess.check_output(['git','-C',str(checkout),'rev-parse','HEAD^{tree}'],text=True).strip()==j['fixed_tree']
assert subprocess.check_output(['git','-C',str(castle),'rev-parse','HEAD^{tree}'],text=True).strip()=='74400274257338fa9168883794de064c0fb4aad7'
base=548.66;e0,n0,_=j['absolute_origin_ENH_m']; cd=checkout/'production/phase3b/surface-candidate-1m.tif'; ad=checkout/'production/gis/castle-dem-1m.tif';gd=gate/'approach/D3.glb'
for source,path in zip(j['sources'],(cd,ad,gd,gate/'approach/approach.json')): assert source['sha256']==digest(path),(source,path)
def sample(dem, E, N, triangle):
 ds=gdal.Open(str(dem)); mat=ds.ReadAsArray().astype(np.float64)
 a,b,_,c,_,d=ds.GetGeoTransform()
 i=(E+e0-a)/b-.5
 # Transform descending rows into interpolation with increasing north.
 jj=(N+n0-c)/d-.5
 r=int(np.ceil(jj));col=int(np.floor(i));u=i-col;v=r-jj
 k=mat[r,col];l=mat[r,col+1];m=mat[r-1,col];n=mat[r-1,col+1]
 if not triangle:return (1-u)*(1-v)*k+u*(1-v)*l+(1-u)*v*m+u*v*n
 if u>=v:return k+(l-k)*(u-v)+(n-k)*v
 return k+(m-k)*(v-u)+(n-k)*u
F=FreeCAD.openDocument(str(tower/'west-tower-site.FCStd'))
step=Part.read(str(tower/'west-tower-site.step'))
assert len(step.Solids)==66
solid={o.Name:o.Shape for o in F.Objects if o.TypeId=='Part::Feature'}
assert len(solid)==66 and all(x.isValid() for x in solid.values())
sig=lambda s: tuple(round(a,2) for a in (s.BoundBox.XMin,s.BoundBox.YMin,s.BoundBox.ZMin,s.BoundBox.XMax,s.BoundBox.YMax,s.BoundBox.ZMax,s.Volume))
assert Counter(sig(x) for x in solid.values())==Counter(sig(x) for x in step.Solids)
model_origin=p['base_height_m']; C=[]; A=[]
for q in p['supports']:
 xx,yy,ww=[q[k] for k in ['e_m','n_m','contact_width_m']]
 R=[(x,y) for x,y in itertools.product([xx-ww/2,xx+ww/2],[yy-ww/2,yy+ww/2])]
 kc=[float(sample(cd,x,y,True)) for x,y in R]; ka=[float(sample(ad,x,y,False)) for x,y in R]; C.extend(kc);A.extend(ka)
 assert abs(min(kc)-q['ground_min_m'])<2e-5, (q,min(kc))
 assert abs(max(kc)-q['ground_max_m'])<2e-5,(q,max(kc))
 pad,post=solid['Pad_'+q['id']],solid[q['id']]
 pa,po=pad.BoundBox,post.BoundBox
 assert abs(pa.ZMin/1000+base-(min(kc)-.05))<2e-5
 assert abs(pa.ZMax-po.ZMin)<1e-6 and pad.distToShape(post)[0]<1e-6
 assert abs((pa.XMin+pa.XMax)/2000-xx)<1e-8
 assert abs((pa.YMin+pa.YMax)/2000-yy)<1e-8
 assert abs(pa.XLength/1000-ww)<1e-8
 assert pad.common(post).Volume<1e-6
 assert min(kc)>pa.ZMin/1000+base
assert abs(model_origin-max(C)-.03)<2e-5
r=j['gate_connection']; arr=np.array(r['profile_ENH_s_m']);d=np.linalg.norm(np.diff(arr[:,:2],axis=0),axis=1); slopes=np.diff(arr[:,2])/d*100
assert len(set(d))>1 and min(d)>0 and abs(d.sum()-r['length_m'])<2e-6
assert np.allclose(slopes.max(),r['max_up_pct'],atol=1e-5)
orig=read(gate/'approach/approach.json')
D=orig['options']['D3']['route'][-1]; org=orig['origin_E_N_H_m']; s=[org[0]-e0+D[1],org[1]-n0+D[2],D[3]]; assert np.allclose(arr[0,:3],s,atol=1e-6)
st=r['stairs'];h=st['riser_m'];assert np.allclose(arr[-1,:3],st['start'],atol=1e-6)
assert abs(st['end'][2]-st['start'][2]-19*h)<1e-9 and abs(19*st['tread_lengths_m']-6.15)<1e-8
assert solid['AccessTread_19'].distToShape(solid['Floor_01'])[0]<1e-6
assert solid['AccessTread_19'].common(solid['Floor_01']).Volume<1e-6
for i in range(1,20):
 o=solid[f'AccessTread_{i:02}'].BoundBox;assert abs(o.ZLength-60)<1e-8
 assert abs(o.ZMax/1000+base-(st['start'][2]+h*i))<1e-8
 assert abs(o.XLength-1000)<1e-8 and abs(o.YLength/1000-st['tread_lengths_m'])<1e-8
for k in ['FCStd','step','glb','blend','manifest.json']:
 a=tower/('roof-one.'+k);origin=castle/'cad/stage4b/timber-roof-frame'/a.name
 assert digest(a)==digest(origin),k
web=read(root/'offline/tower/assets.json');assert web['D3']==digest(gd) and web['C3']==digest(gate/'defense/C3.glb') and web['tower']==digest(tower/'roof-one.glb')
def glb(p):
 b=p.read_bytes();assert b[:4]==b'glTF'
 n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n])
assert sum('mesh'in n for n in glb(tower/'roof-one.glb')['nodes'])==39
s=glb(tower/'west-tower-site.glb')
out=[]
for terrain_key,dem,tri in [('A1',ad,False),('C',cd,True)]:
 ds=gdal.Open(str(dem)); mat=ds.ReadAsArray().astype(np.float64)
 gt=ds.GetGeoTransform()
 def read_array(x,y):
  u=(x+e0-gt[0])/gt[1]-.5; v=(y+n0-gt[3])/gt[5]-.5
  i=np.floor(u).astype(int); k=np.ceil(v).astype(int)
  f=u-i; g=k-v
  a,b,c,d=mat[k,i],mat[k,i+1],mat[k-1,i],mat[k-1,i+1]
  if tri:return np.where(f>=g,a+(b-a)*f+(d-b)*g,a+(d-c)*f+(c-a)*g)
  return (a*(1-f)+b*f)*(1-g)+(c*(1-f)+d*f)*g
 # Obtain the original midpoint protocol independently, not its helper implementation.
 for loc in j['placements'][terrain_key]:
  v=np.linspace(-2.375,2.375,96); x,y=np.meshgrid(v,v)
  th=np.deg2rad(loc['yaw_deg']); E=x*np.cos(th)-y*np.sin(th)+loc['e_m']; N=x*np.sin(th)+y*np.cos(th)+loc['n_m']
  z=read_array(E,N); m=np.maximum(np.abs(x),np.abs(y)); w=np.clip((2.4-m)/.7,0,1)
  core=z[m<1.7]; levels=[core.min(),core.max(),np.average(z,weights=w)]
  for n,L in zip(('F1','F2','F3'),levels):
   dz=(L-z)*w
   ans={'cut_m3':np.clip(-dz,0,None).sum()*.0025,'fill_m3':np.clip(dz,0,None).sum()*.0025,'changed_m2':np.count_nonzero(abs(dz)>=.001)*.0025}
   delta={k:abs(x-loc['comparison'][n][k]) for k,x in ans.items()}
   assert max(delta.values())<1e-9,(terrain_key,loc['id'],n,delta)
   out.append((terrain_key,loc['id'],n))
report=dict(volume_cases=len(out),review_scope='fixed Work Cloud files from separate reviewer process; no template internal or field placement',terrain_source_sha_verified=4,base_height_m=model_origin,dem_support_face_bounds_m={'inferredC':[min(C),max(C)],'currentA1':[min(A),max(A)]},fixed_native_step_solids=len(step.Solids),integrated_glb_total_mesh_nodes=sum('mesh' in n for n in s['nodes']),stairs=len([n for n in solid if n.startswith('AccessTread')]),last_tread_to_floor_min_distance_mm=solid['AccessTread_19'].distToShape(solid['Floor_01'])[0],supports=6,route_samples=len(arr),route_m=d.sum(),route_grade_up_pct=slopes.max(),route_grade_down_pct=slopes.min(),all_tower_originals_match=5)
print(json.dumps(report,indent=2,ensure_ascii=False))

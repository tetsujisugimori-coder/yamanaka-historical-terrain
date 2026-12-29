"""Local D3 earthwork variants. Source #81 immutable; no field or hydraulic inference."""
import hashlib,importlib.util,json,math,struct,sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
from osgeo import gdal
gdal.UseExceptions()
repo,off,original,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=True,parents=True)
f=repo/'research/issue73-road-connection/generate.py'
spec=importlib.util.spec_from_file_location('road',f);road=importlib.util.module_from_spec(spec);spec.loader.exec_module(road)
from surfaces import sample
j=json.loads((off/'approach/approach.json').read_text()); d=j['options']['D3'];o=np.array(j['origin_E_N_H_m']);p=np.array(d['drain_ENZ'])
s=off/'approach/D3.glb';f=original/'model/gis/D3.tif'
assert road.digest(s)==d['model']
ds=gdal.Open(str(f));z=ds.ReadAsArray();gt=ds.GetGeoTransform()
x=gt[0]+(np.arange(z.shape[1])+.5)*gt[1]-o[0];y=gt[3]+(np.arange(z.shape[0])+.5)*gt[5]-o[1]
ground=RegularGridInterpolator((y,x),z-o[2],bounds_error=True)
# Fixed selected control lattice recovered from the first measured comparison. Each entry is west and north in 125mm lattice steps and Z relative to 548.66m.
ctrl=[[0,1,-5.31],[0,2,-5.38],[0,3,-5.45],[0,4,-5.52],[0,5,-5.59],[0,6,-5.66],[0,7,-5.73],[1,7,-5.80],[1,8,-5.87],[1,9,-5.94],[1,10,-6.01],[2,15,-6.36],[2,16,-6.43],[3,16,-6.50],[5,21,-6.88],[5,22,-6.95],[6,23,-7.05],[6,24,-7.12],[7,25,-7.22],[7,26,-7.29],[7,27,-7.36]]
P=np.vstack([p[-3],[[p[-3,0]-.125*w,p[-3,1]+.125*n,h] for w,n,h in ctrl]])
xy=P[-1,:2]+[-.15,0];P=np.vstack([P,[*xy,ground(xy[::-1][None,:])[0]]])
length=np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1);slope=-np.diff(P[:,2])*100/length
assert slope.min()>2.5 and slope.max()<57
old=100*-np.diff(p[-3:,2])/np.linalg.norm(np.diff(p[-3:,:2],axis=0),axis=1)
q=np.concatenate([np.linspace(a,b,math.ceil(l/.0375)+1,endpoint=False) for a,b,l in zip(P,P[1:],length)]+[P[-1:]])
B=s.read_bytes();L=struct.unpack_from('<I',B,12)[0];header=json.loads(B[20:20+L]);body=bytearray(B[28+L:])
pr=header['meshes'][header['nodes'][0]['mesh']]['primitives'][0]
def vec(i,k,dt):
 a=header['accessors'][i];b=header['bufferViews'][a['bufferView']]
 return np.frombuffer(body,dtype=dt,count=a['count']*k,offset=b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
W=vec(pr['attributes']['POSITION'],3,'<f4');ind=vec(pr['indices'],1,'<u4').reshape(-1,3)
xy=W[:,[0,2]].astype(float)*[1,-1];before=W[:,1].copy()
mask=np.all((xy>=P[:,:2].min(0)-.65)&(xy<=P[:,:2].max(0)+.65),axis=1)
ids=np.flatnonzero(mask);x=xy[ids];best=np.full(len(ids),np.inf);levels=np.zeros(len(ids))
for a,b in zip(P,P[1:]):
 u=b[:2]-a[:2];t=np.clip(((x-a[:2])*u).sum(1)/(u@u),0,1)
 R=np.linalg.norm(x-(a[:2]+t[:,None]*u),axis=1);m=R<best;best[m]=R[m];levels[m]=a[2]+t[m]*(b[2]-a[2])
lower=np.maximum(0,before[ids]-levels)*np.clip((.315-best)/.215,0,1);W[ids,1]-=lower.astype('f4')
after=W[:,1].copy(); delta=before-after;changed=np.flatnonzero(delta>0)
assert len(changed) and np.all(delta>=0) and max(xy[changed,0])<-9
local=ind[mask[ind].any(1)]
def height(q,values):return sample(np.dstack((xy[local],values[local])),q[:,0],q[:,1])
z0,z1=height(q,before),height(q,after)
assert np.isfinite(np.r_[z0,z1]).all()
oldroute=np.array([row[1:3] for row in d['route']])
rc=np.concatenate([np.linspace(a,b,max(2,1+math.ceil(np.linalg.norm(a-b)/.025))) for a,b in zip(oldroute,oldroute[1:]) if min(np.linalg.norm(a-P[0,:2]),np.linalg.norm(b-P[0,:2]))<=13])
closest=float(cKDTree(rc).query(xy[changed])[0].min());assert closest>.75
ti=ind[np.any(delta[ind]>0,axis=1)]
v=xy[ti];u,k=v[:,1]-v[:,0],v[:,2]-v[:,0]
area=np.abs(u[:,0]*k[:,1]-u[:,1]*k[:,0])*.5
head=header['accessors'][pr['attributes']['POSITION']];head.update(min=W.min(0).tolist(),max=W.max(0).tolist())
header['scenes'][0]['nodes']=[i for i in header['scenes'][0]['nodes'] if i not in (3,5)]
b=json.dumps(header,separators=(',',':'),ensure_ascii=False).encode();b+=b' '*(-len(b)%4)
mesh=out/'D3-drain-comparison.glb';mesh.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(b)+len(body),len(b),0x4e4f534a)+b+struct.pack('<II',len(body),0x4e4942)+body)
def overlay(key,width,color):
 v=np.gradient(q[:,:2],axis=0);n=v/np.linalg.norm(v,axis=1)[:,None];n=n[:,::-1]*[-1,1]
 a,b=np.c_[q[:,:2]-width*n,z1+.018],np.c_[q[:,:2]+width*n,z1+.018]
 tri=np.concatenate([np.stack([a[:-1],b[:-1],a[1:]],1),np.stack([b[:-1],b[1:],a[1:]],1)])
 return road.mesh(key,[('cut comparison display only',color,tri)],out)
report={'scope':'model comparison only; capacity, erosion, real outlet, slopes and construction UNKNOWN',
 'origin_E_N_H_m':o.tolist(),'locked_inputs':{'D3':road.digest(s),'GIS':road.digest(f),'C3':road.digest(off/'defense/C3.glb')},
 'old':{'last_two_gradient_pct':old.tolist(),'horizontal_m':float(np.linalg.norm(np.diff(p[-3:,:2],axis=0),axis=1).sum())},
 'candidate':{'length_m':float(length.sum()),'grade_pct':[float(slope.min()),float(slope.max())],
 'triangle_center_max_rise_mm':float(max(0,np.diff(z1).max())*1000),'depth_max_m':float(delta.max()),'soil_cut_m3':float(np.sum(area*delta[ti].mean(1))),'soil_fill_m3':0.0,'effect_area_m2':float(area.sum()),'changed_vertices':int(len(changed)),'changed_triangles':len(ti),'road_center_nearest_m':closest,'recipient_absolute_ENH':(P[-1]+o).tolist(),'terrain_receiver_rel_to_line_mm':float((z1[-1]-P[-1,2])*1000),'unchanged_walk_mesh':True},
 'assets':{'terrain':road.digest(mesh),'earth':overlay('drain-earth',.046,[.24,.12,.055]),'stone':overlay('drain-stone',.092,[.39,.39,.33])},
 'prior_trace':p.tolist(),'candidate_trace':P.tolist(),'sections':{'q':q.tolist(),'base_Zlocal':z0.tolist(),'cut_Zlocal':z1.tolist()}}
(out/'drain-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
gx,gy=np.meshgrid(np.arange(-12.,-9.875,.125),np.arange(-6,-1.625,.125));pairs=np.c_[gx.ravel(),gy.ravel()]
np.savez(out/'local-cut-window.npz',E=gx,N=gy,baseline=height(pairs,before).reshape(gx.shape),proposal=height(pairs,after).reshape(gx.shape))
print(json.dumps(report['candidate'],indent=2))

"""Verify no changed D3/fitted overlay within opening guard."""
import argparse,hashlib,json,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('output',type=Path);p.add_argument('--overlay',action='append',default=[],type=Path);a=p.parse_args()
sys.path.insert(0,str(a.source/'research/issue73-viewer/measure'))
from mesh_geometry import glb,xyz
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def scene(f):return [(n['name'],xyz(t)) for n,v,t in glb(f)]
def pick(m):
    return m[(m[:,:,0].max(1)>-4)&(m[:,:,0].min(1)<2.5)&(m[:,:,1].max(1)>-3.2)&(m[:,:,1].min(1)<3.2)]
x,y=scene(a.baseline),scene(a.candidate)
assert x[0][0]==y[0][0]
u,v=x[0][1],y[0][1];assert u.shape==v.shape
k0,k1=pick(u),pick(v);assert np.array_equal(k0,k1)
b=dict(x[1:]);assert len(b)==len(x)-1 and all(n in b and np.array_equal(t,b[n])for n,t in y[1:])
sel=np.any(u!=v,axis=(1,2));assert np.array_equal(u[:,:,:2],v[:,:,:2])
d=u[:,:,2]-v[:,:,2];ar=np.abs((u[:,1,0]-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(u[:,2,0]-u[:,0,0])*(u[:,1,1]-u[:,0,1]))*.5
assert d.min()>=0
ids=np.unique(u[d>0][:,:2],axis=0)
o={'provenance':'post-reconnect independent rerun','status':'PASS','guard_EN_m':[-4,2.5,-3.2,3.2],'old_sha256':sha(a.baseline),'candidate_sha256':sha(a.candidate),'identical_in_guard_terrain_triangles':len(k0),'changed_terrain_triangles':int(sel.sum()),'changed_terrain_bounds_min':v[sel].min((0,1)).tolist(),'changed_terrain_bounds_max':v[sel].max((0,1)).tolist(),'changed_vertices':len(ids),'cut_m3':float(ar@d.mean(1)),'fill_m3':0.,'max_cut_m':float(d.max()),'removed':sorted(set(b)-{n for n,_ in y[1:]}),'overlays':[]}
for f in a.overlay:
    t=np.concatenate([t for _,t in scene(f)]);e=float(t[:,:,0].max());assert e<-4
    o['overlays'].append({'name':f.name,'sha256':sha(f),'east_max_m':e})
a.output.write_text(json.dumps(o,indent=2,ensure_ascii=False)+'\n');print(o)

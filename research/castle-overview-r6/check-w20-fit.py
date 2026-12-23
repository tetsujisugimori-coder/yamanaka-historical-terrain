"""Read-only numerical fit screen. No copy of W20 asset into distribution."""
import argparse,sys,json,hashlib
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('r5',type=Path);p.add_argument('w20',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.r5/'notes/seam'))
from terrain_core import TIN,glb
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assets=a.r5/'viewer/assets'
manifest={l.split()[-1].lstrip('*'):l.split()[0] for l in (a.r5/'SHA256SUMS').read_text().splitlines() if l.strip()}
for nm in ('tower.glb','current-A.glb'): assert sha(assets/nm)==manifest['viewer/assets/'+nm]
w20=glb(a.w20); r5=glb(assets/'tower.glb',(0,548.66,0))
posts=['Post_'+x for x in ('SW','SE','NW','NE')]
def box(n,ts):
 t=next(t for k,c,t in ts if k==n).reshape(-1,3)
 return t.min(0),t.max(0)
D=np.array([np.array(box(n,r5))-np.array(box(n,w20)) for n in posts]).reshape(-1,3)
shift=D.mean(0); discrepancy=float(abs(D-shift).max());assert discrepancy<1e-4
data={'baselineR5SHA256':sha(assets/'tower.glb'),'r5ASHA256':sha(assets/'current-A.glb'),'sourceW20GLBSHA256':sha(a.w20),'W20Nodes':len(w20),'sharedPostAABBTranslation_E_H_S':list(shift),'translationAABB_max_residual_m':discrepancy,'scope':'R5 reference pose, not surveyed foundation layout. Test uses centre and 4 corner downward ray sample at each of 9 hypothetical pads; no exact volumetric interference, soil bearing or supply certification. Gaps/overlap refer to a top surface, not anchorage.'}
tile=(-134,-10,-128,-4)
ref={'R5-current-A':TIN([t for n,c,t in glb(assets/'current-A.glb')],tile),
     'R5-frozen-C':TIN([t for n,c,t in r5 if c==85905],tile)}
rows=[]
for n,c,t in w20:
 if not n.startswith('W21Pad_'): continue
 a0,b0=box(n,w20); aa=a0+shift;bb=b0+shift
 x,z=aa[[0,2]];X,Z=bb[[0,2]]
 v=np.array([[x,z],[x,Z],[X,z],[X,Z],[(x+X)/2,(z+Z)/2]])
 r={'part':n,'minWorld_E_H_S':list(aa),'maxWorld_E_H_S':list(bb),'sample_E_S':v.tolist()}
 for k,mesh in ref.items():
  h=mesh.sample(v);d=aa[1]-h
  r[k]={'supportBottom_minus_Ground_m':[None if not np.isfinite(i) else float(i) for i in d],
        'coverage_count':int(np.isfinite(d).sum()),'gap_over10mm':int(sum(d>.01)), 'intrusion_over10mm':int(sum(d<-.01)), 'within10mm':int(sum(abs(d)<=.01))}
 rows.append(r)
assert len(rows)==9
data['pad_rows']=rows
data['summary']={k:{j:sum(r[k][j] for r in rows) for j in ('coverage_count','gap_over10mm','intrusion_over10mm','within10mm')} for k in ref}
data['status']='PARTIAL geometric clearance screen; prototype not imported into package/site, supply HOLD'
print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))

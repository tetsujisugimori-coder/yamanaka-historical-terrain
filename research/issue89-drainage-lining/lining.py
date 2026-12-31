"""Reference-only stone-lining geometry; no water-discharge or construction claim."""
from pathlib import Path
import math, json, hashlib, subprocess, importlib.util, sys
import numpy as np
repo,old,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
def git(*args):return subprocess.check_output(['git','-C',str(repo),*args])
head='e41e1effb08c9db3e3d918a3dec601a4bd69ef01'
tree='abe11a1be632bf59fc6e760fbeae1661e6314f8f'
assert git('rev-parse',head+'^{tree}').decode().strip()==tree
fixed=json.loads(git('show',head+':research/issue84-outfall/outfall-result.json'))
old_report=json.loads((old/'outfall/outfall.json').read_text())
assert all(old_report[k]==v for k,v in fixed.items())
spec=importlib.util.spec_from_file_location('road',repo/'research/issue73-road-connection/generate.py')
road=importlib.util.module_from_spec(spec);spec.loader.exec_module(road)
sys.path.insert(0,str(repo/'research/issue73-viewer/measure'))
from surfaces import sample
from mesh_geometry import glb,xyz
t=old/'gate-final/D3-drain-comparison.glb'
assert road.digest(t)==fixed['terrain_lock']
approach=old/'approach/approach.json'
pathc=np.asarray([r[1:3] for r in json.loads(approach.read_text())['options']['D3']['route']],dtype=float)
g=xyz(glb(t)[0][2])
a=np.asarray(old_report['existing_north_drain_ENZlocal_m'])
b=np.asarray(old_report['curves_ENZlocal_m']['center'])
cat=np.concatenate([a,b]);mn=cat[:,:2].min(0)-1.;mx=cat[:,:2].max(0)+1.
g=g[np.all((g[:,:,:2].max(1)>=mn)&(g[:,:,:2].min(1)<=mx),axis=1)]
def h(p,mesh=g):
 p=np.asarray(p);return sample(mesh,p[:,0],p[:,1])
def route_near(p):
 return np.min(np.stack([road.feet(x,y,p)[1] for x,y in zip(pathc,pathc[1:]) if np.linalg.norm(x-y)>1e-9]),axis=0)
def cumulative(path):return np.r_[0,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
def along(path,values):
 d=cumulative(path);return np.stack([np.interp(values,d,path[:,i]) for i in range(2)],axis=-1)
def slab(path,station,length,width,id,small_step=False):
 d=cumulative(path)
 s=np.linspace(station,station+length,9)
 route=along(path,s)
 end=route[-1]-route[0];u=end/np.linalg.norm(end);v=np.array([-u[1],u[0]])
 assert np.max(abs((route-route[0])@v))<1.e-8
 # Nine stations and three cross rows define one separately removable modeled B solid.
 # Half width is asymmetrical between stones; no bevel glass/blanket layer.
 transverse=np.array([-1.,0.,1.])
 w=np.where((np.arange(9)==0)|(np.arange(9)==8),width*.39,width*.5)
 xy=route[:,None,:]+w[:,None,None]*transverse[None,:,None]*v
 ground=h(xy.reshape(-1,2)).reshape(9,3)
 edge=np.sin(np.linspace(0,np.pi,9))
 if small_step:
  # Alternative sill aligned to same center and exact same immutable terrain (raise includes downstream step).
  lift=np.array([0,0,0,0,0,.005,.070,.080,.080])
 else:
  lift=edge*(.010+.003*(id%3))
 top=np.dstack([xy,ground+lift[:,None]]).reshape(-1,3)
 base=np.dstack([xy,ground-.037]).reshape(-1,3)
 verts=np.r_[top,base]
 f=[]
 for i in range(8):
  for j in range(2):
   p=i*3+j;q=p+1;r=p+3;z=r+1
   f.extend([[p,r,z],[p,z,q]])
 f.extend([[c+27,b+27,a+27] for a,b,c in list(f)])
 loop=list(range(3))+list(range(5,27,3))+[25,24]+list(range(21,0,-3))
 assert len(loop)==20 and len(set(loop))==20
 for i,j in zip(loop,loop[1:]+loop[:1]):f.extend([[i,j+27,j],[i,i+27,j+27]])
 covered=[]
 for q in np.linspace(station+length*.05,station+length*.95,11):
  cen=along(path,[q])[0]
  for v0 in [-.32,-.16,0,.16,.32]:
   covered.append(cen+v*width*v0)
 return verts,np.array(f),np.array(covered)
def read_ray_faces(tris, p):return h(p,tris)
sch=[(a,st,.171,.156+(i%2)*.014) for i,st in enumerate([.105,.281,.457,.633])]+[(b,st,.169,.135+(i%3)*.012) for i,st in enumerate([.065,.239,.413,.587,.761,.935])]
colors=[[.49,.48,.43],[.54,.53,.47],[.43,.44,.40],[.54,.51,.45]]
B=[slab(*v,i) for i,v in enumerate(sch)]
C=[slab(b,.58,.18,.22,0,True)]
def shellcheck(x):
 v,f,p=x
 edges=np.sort(np.c_[f, f[:,0]][:,[[0,1],[1,2],[2,3]]].reshape(-1,2),axis=1)
 assert np.all(np.unique(edges,axis=0,return_counts=True)[1]==2)
 return v[f]
meshB=[shellcheck(z) for z in B];meshC=[shellcheck(z) for z in C]
asset=road.mesh('B-partial-stone-lining',[(f'B-stone-{i+1:02}',colors[i%len(colors)],t) for i,t in enumerate(meshB)],out)
alt=road.mesh('C-raised-sill-comparator',[('C-80mm-sill-NEGATIVE',colors[2],meshC[0])],out)
asset_published=xyz(np.concatenate([t for _,_,t in glb(out/'B-partial-stone-lining.glb')]))
assert np.allclose(asset_published,np.concatenate(meshB),atol=2e-6)
def support(z):
 v,f,p=z;t=v[f]; topface=t[:32];baseface=t[32:64]
 delta_base=h(p)-h(p,baseface);delta_top=h(p,topface)-h(p)
 assert np.isfinite(np.r_[delta_base,delta_top]).all()
 fault_above=h(p)-h(p,baseface+np.array([0,0,.075]))
 return {'samples':len(p),'terrain_above_underside_mm':[float(delta_base.min()*1000),float(delta_base.max()*1000)],
   'top_above_terrain_mm':[float(delta_top.min()*1000),float(delta_top.max()*1000)],'positive_embedding_count':int((delta_base>0).sum()),
   'exposed_top_count':int((delta_top>0).sum()),'lift_75mm_fault_embedding_count':int((fault_above>0).sum()),
   'min_plan_clearance_to_route_axis_m':float(route_near(v[:27,:2]).min())}
records=[support(z) for z in B]
print(records,flush=True)
assert all(r['positive_embedding_count']==r['samples'] and r['lift_75mm_fault_embedding_count']==0 for r in records)
sep=[]
for i,(path,station,length,width) in enumerate(sch):
 if i==0 or path is not sch[i-1][0]:continue
 sep.append(station-sch[i-1][1]-sch[i-1][2])
assert min(sep)>0
def walk(path,step=.002):
 s=cumulative(path);D=np.r_[np.arange(0,s[-1],step),s[-1]]
 return D,along(path,D)
def profile(path):
 s,p=walk(path); native=h(p)
 def altf(ls):
  return np.fmax(native,h(p,np.concatenate([x[:32] for x in ls])))
 return s,p,native,altf(meshB),altf(meshC)
seg=[]
for label,p in [('north_ditch',a),('outfall_capped_center_probe',b)]:
 s,xy,native,q,c=profile(p)
 assert np.isfinite(np.r_[native,q,c]).all()
 def metrics(x):
  ds=np.diff(s);diff=np.diff(x)
  return {'max_step_rise_mm':float(np.maximum(diff,0).max()*1000),'positive_step_count_over_0p2mm':int((diff>.0002).sum()),'descending_grade_pct':[float((-100*diff/ds).min()),float((-100*diff/ds).max())],'samples':len(x)}
 seg.append(dict(section=label,length_m=float(s[-1]),native=metrics(native),B=metrics(q),C=metrics(c),
                 B_lift_max_mm=float((q-native).max()*1000),C_lift_max_mm=float((c-native).max()*1000),
                 raw=dict(station_m=s.tolist(),xy_local_m=xy.tolist(),ground_z_m=native.tolist(),B_z_m=q.tolist(),C_z_m=c.tolist())))
for row in seg:
 print(row['section'],[(k,row[k]) for k in ('native','B','C')],flush=True)
 x=np.array(row['raw']['B_z_m']); idx=np.flatnonzero(np.diff(x)>.0002);print([(row['raw']['station_m'][i],float((x[i+1]-x[i])*1000)) for i in idx[:35]],flush=True)
assert all(np.array_equal(np.diff(z['raw']['B_z_m'])>.0002,np.diff(z['raw']['ground_z_m'])>.0002) for z in seg)
assert seg[1]['C']['max_step_rise_mm']>.2
for k,z in [('B',B),('C',C)]:
 payload=[dict(verts=v.tolist(),faces=f.tolist()) for v,f,_ in z]
 (out/(k+'-solids.json')).write_text(json.dumps(payload,separators=(',',':'))+'\n')
np.savez_compressed(out/'fixed-render-window.npz',triangles=g)
results={'basis_head':head,'basis_tree':tree,'basis_terrain':fixed['terrain_lock'],'crs':'EPSG:6676','origin_ENH':fixed['origin_E_N_H_m'],
 'units':'m ENZ internally; FreeCAD modeled local, mm; GLB m, Y-up',
 'B':{'stone_count':len(B),'lining_total_horizontal_m':sum(q[2] for q in sch),'widths_m':sorted(set(q[3] for q in sch)),
 'runs':[(('ditch' if q[0] is a else 'outlet'),q[1],q[1]+q[2]) for q in sch],'support_checks':records,
 'asset':asset,'distinct_stone_same_run_min_gap_mm':min(sep)*1000,'interpretation':'Reference only; fixed terrain overlaps intended buried portion. No retention on steep slope, hydraulic design or installation claimed.'},
 'C':{'asset':alt,'design':'Raised sill for comparison only; stalls nominal invert'},'terrain_bytes_changed':0,
 'native_terrain_cut_fill_m3':[0,0],'reentry':'Centerline and route plan separation only. Overflow, cross-flow, real recipient, erosion and actual retention UNKNOWN.',
 'profile':seg}
(out/'lining-results.json').write_text(json.dumps(results,separators=(',',':'))+'\n')
print(json.dumps({k:v for k,v in results.items() if k!='profile'},indent=2))
for r in seg:print(r['section'],*(r[k] for k in ('native','B','C')))

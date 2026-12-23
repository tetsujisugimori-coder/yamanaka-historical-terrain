"""Try bounded alternative B1 surface drain corridors, no changes or capacity claim."""
import argparse,heapq,json,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('r5',type=Path);p.add_argument('study',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.r5/'notes/seam'))
from terrain_core import TIN,glb
r=json.loads(a.study.read_text())
g=glb(a.r5/'viewer/assets/gate-B1-cut-test.glb',(-191,548.66,35))
gt=TIN([next(t for n,c,t in g if c==337545)],(-206,32,-192,43),.25)
src=np.array([s['coord_E_S'][0] for s in r['BD']['lateralSections']])
target=np.array(r['BD']['inheritedDrainAndOutlet']['hypothesisOverlaysOnly']['PR86_candidate_trace']['startENegNH'])
step=.125
xs=np.arange(-205,-192.99,step);zs=np.arange(33.5,42.51,step)
X,Z=np.meshgrid(xs,zs);nodes=np.c_[X.ravel(),Z.ravel()]; N=len(nodes); cols=len(xs);Nz=len(zs)
heights=gt.sample(nodes)
# Block the B1 rectangle and a 0.15 m construction margin. No survey or protected feature polygons available.
ob=(nodes[:,0]>=-198.15)&(nodes[:,0]<=-192.975)&(nodes[:,1]>=34.1)&(nodes[:,1]<=35.9)
# The computed profile is an invert only, not drainage width or construction.
vdelta=np.array([-.30,-.25,-.20,-.15,-.10,-.05,0,.05,.10])
levels=heights[:,None]+vdelta
minsink=.02;maxsink=.55
moves=[(x,z) for x,z in [(0,-1),(0,1),(-1,0),(1,0),(-1,-1),(-1,1),(1,-1),(1,1),(-2,-1),(-2,1),(2,-1),(2,1),(-1,-2),(-1,2),(1,-2),(1,2)]]
def length(p,q):return float(np.linalg.norm(p-q))
def feasible(p,q,hi,hj):
 d=length(p,q)
 if not d or not(minsink<=(hi-hj)/d<=maxsink):return False
 f=np.array([.25,.50,.75]); mid=p+(q-p)*f[:,None]
 if np.any((mid[:,0]>=-198.15)&(mid[:,0]<=-192.975)&(mid[:,1]>=34.1)&(mid[:,1]<=35.9)):return False
 hh=gt.sample(mid); v=hi-(hi-hj)*f-hh
 return bool(np.isfinite(v).all() and np.min(v)>=-.30-1e-6 and np.max(v)<=.10+1e-6)
# Cache reverse-search edges and dimensions; use outgoing from the downstream point to possible uphill neighbours.
cost={}; prev={};pq=[]
for i in np.flatnonzero(np.linalg.norm(nodes-target[:2],axis=1)<=.30):
 if ob[i]:continue
 for k,h in enumerate(levels[i]):
  if feasible(nodes[i],target[:2],h,target[2]):
   cost[(i,k)]=length(nodes[i],target[:2]);prev[(i,k)]=None;heapq.heappush(pq,(cost[i,k],i,k))
while pq:
 c,i,k=heapq.heappop(pq)
 if c>cost[(i,k)]+1e-12:continue
 iz,ix=divmod(i,cols); h=levels[i,k]
 for dx,dz in moves:
  x=ix+dx;z=iz+dz
  if not (0<=x<cols and 0<=z<Nz):continue
  j=z*cols+x
  if ob[j]:continue
  dd=step*np.hypot(dx,dz)
  for n in np.flatnonzero((levels[j]>=h+dd*minsink)&(levels[j]<=h+dd*maxsink)):
   cn=c+dd*(1+2*abs(vdelta[n]))
   if cn>=cost.get((j,n),1e9):continue
   if feasible(nodes[j],nodes[i],levels[j,n],h):
    cost[j,n]=float(cn);prev[j,n]=(i,k);heapq.heappush(pq,(float(cn),j,n))
def solve(start):
 # Start no farther than 0.30 m from sample, at 20–120 mm below existing ground.
 poss=[]
 h=gt.sample([start])[0]
 for i in np.flatnonzero(np.linalg.norm(nodes-start,axis=1)<=.30):
  if ob[i]:continue
  for k in range(len(vdelta)):
   if (i,k) not in cost:continue
   for dh in [.02,.07,.12]:
    if feasible(start,nodes[i],h-dh,levels[i,k]):poss.append((cost[i,k],i,k,h-dh))
 if not poss:return {'state':'NO_PATH_WITHIN_SCREEN'}
 _,i,k,h0=min(poss)
 chain=[(start,h0)]
 cur=(i,k)
 while cur is not None:
  j,n=cur;chain.append((nodes[j],levels[j,n]));cur=prev[cur]
 chain.append((target[:2],target[2]))
 points=np.array([np.r_[xz,h] for xz,h in chain]); dist=np.linalg.norm(np.diff(points[:,:2],axis=0),axis=1)
 dense=np.concatenate([np.linspace(u,v,int(np.ceil(np.linalg.norm(u-v)*100))+1) for u,v in zip(points[:-1],points[1:])])
 check=dense[:,2]-gt.sample(dense[:,:2])
 assert np.isfinite(check).all()
 violations=(int(sum(check<-.300001)),int(sum(check>.100001)))
 control={'sample_count':len(check),'max_cut_m':float(-min(check)),'max_fill_m':float(max(check)),'over_cut_limit':violations[0],'over_fill_limit':violations[1]}
 d=points[:,2]-gt.sample(points[:,:2]); slope=-np.diff(points[:,2])/dist
 return {'state':'PATH_CANDIDATE_ONLY' if not any(violations) else 'PATH_FAILED_DENSE_RECHECK','points_E_S_H_m':points.tolist(),'dense_10mm_sample':control,'length_m':float(dist.sum()),'max_cut_at_vertices_m':float(max(-d)),'max_fill_at_vertices_m':float(max(d)),
         'slope_pct':[float(min(slope)*100),float(max(slope)*100)]}
data={'search':'downstream seeded lattice Dijkstra, cuts/fills bounded at vertices and segment quarter points, eight+knight orientation alternatives',
'limits':'hypothetical 2–55% invert grade, cut≤0.30 m/fill≤0.10 m, R5 B1 rectangle plus 0.15 m buffer; no road, wall, geology, discharge or archaeological proof',
'finite_edges':'quarter/midpoint samples can miss terrain breaks; verify cleared alignment independently before adoption',
'grid_m':step,'bounds_E_S_m':[-205,33.5,-193,42.5],'totalLevelsReached':len(cost),'results':[solve(x) for x in src]}
a.output.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
print([(x['state'],x.get('length_m')) for x in data['results']])

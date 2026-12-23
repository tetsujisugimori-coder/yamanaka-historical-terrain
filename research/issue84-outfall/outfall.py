"""D3 receiving slope trial. All geometry and measurements are model-only (metres)."""
import hashlib, importlib.util, json, math, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import RegularGridInterpolator
H=Path(__file__).resolve().parent
mod=importlib.util.spec_from_file_location('road',H.parent/'issue73-road-connection/generate.py')
road=importlib.util.module_from_spec(mod);mod.loader.exec_module(road)
from surfaces import sample
from mesh_geometry import glb,xyz
base,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
g=base/'gate-final';old=json.loads((g/'drain-report.json').read_text())
dem=g/'D3-drain-comparison.glb'
assert road.digest(dem)=={'sha256':'c172eebe9548f48526271d4db3471c3d90ffa5157617f89c88a40faba8c9a483','sizeBytes':12166012}==old['assets']['terrain']
assert hashlib.sha256((g/'drain-report.json').read_bytes()).hexdigest()=='274794d9fa5c1658fba1494d7cd6178bd64a2a32b83e6c56858b4f2839e5add8'
alltris=xyz(glb(dem)[0][2])
O=np.array(old['origin_E_N_H_m']); P=np.array(old['sections']['q'])[:,:2]; q=P[-1]
box=np.array([q-9,q+9])
tri=alltris[np.all((alltris[:,:,:2].max(1)>=box[0])&(alltris[:,:,:2].min(1)<=box[1]),axis=1)]
tricmin=tri[:,:,:2].min(1);tricmax=tri[:,:,:2].max(1)
x=np.arange(box[0,0],box[1,0]+.01,.05)
y=np.arange(box[0,1],box[1,1]+.01,.05)
X,Y=np.meshgrid(x,y);Z=sample(tri,X,Y)
fast=RegularGridInterpolator((y,x),Z,bounds_error=False,fill_value=np.nan)
def height(p):
 p=np.array(p).reshape(-1,2);mask=np.all((tricmax>=p.min(0)-1e-6)&(tricmin<=p.max(0)+1e-6),axis=1);return sample(tri[mask],p[:,0],p[:,1])
def sampled(path,step=.025):
 return np.concatenate([np.linspace(a,b,math.ceil(np.linalg.norm(b-a)/step),endpoint=False) for a,b in zip(path,path[1:])]+[path[-1:]])
def deltas(p):
 return np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1),np.diff(p[:,2])
route=np.array([r[1:3] for r in json.loads((base/'approach/approach.json').read_text())['options']['D3']['route']])
def nearest_dist(pts,path):
 near=np.full(len(pts),np.inf)
 for a,b in zip(path,path[1:]):
  if np.linalg.norm(b-a)<=1e-12:continue
  _,dn=road.feet(a,b,pts); near=np.minimum(near,dn)
 return near
def trace(start,vector):
 p=start; points=[p]
 for i in range(28):
  ang=np.arctan2(vector[1],vector[0])+np.linspace(-1.8,1.8,31)
  dirs=np.c_[np.cos(ang),np.sin(ang)]
  options=p+.20*dirs
  z=fast(options[:,::-1]);z0=fast(p[::-1])
  scores=z0-z+.008*(dirs@vector)
  if not np.isfinite(scores).any():break
  j=int(np.nanargmax(scores)); d=options[j]
  if not np.isfinite(z0) or z0-z[j]<.003:break
  way=sampled(np.array([p,d]))
  zh=height(way)
  if not np.isfinite(zh).all() or np.diff(zh).max()>.004:break
  p=d; points.append(p)
  vector=dirs[j]
 return np.array(points)
center=trace(q,np.array([-1.,0])); records={}; curves={}
paths={'center':center}
for name,delta in [('north',.18),('south',-.18)]:
 paths[name]=trace(q+[0,delta],np.array([-1.,0]))
for k,path in paths.items():
 if len(path)<2:raise ValueError('no trace: '+k)
 s=sampled(path);z=height(s)
 line=np.c_[s,z];curves[k]=line.tolist()
 L,dz=deltas(line)
 records[k]={'length_m':float(L.sum()),'drop_m':float(-dz.sum()),'minimum_grade_pct':float((-100*dz/L).min()),'maximum_grade_pct':float((-100*dz/L).max()),'max_subinterval_rise_m':float(max(0.,dz.max())),'sample_count':len(line),'min_to_route_axis_m':float(nearest_dist(s,route).min()),'endpoint_ENH_m':(line[-1]+O).tolist(),'stop':'maximum trace span' if len(path)==29 else 'rising edge, low gradient, or model coverage; physical destination UNKNOWN'}
# Five loose flank stones, actual solids modelled separately from unchanged D3.
# Shapes and spacing are visual hypotheses, and leave the traced center corridor open.
arrays=[];stone_records=[]
for i,(along,lateral,r) in enumerate([(.23,.27,.098),(.40,-.26,.113),(.63,.24,.113),(.85,-.25,.106),(1.06,.24,.102)]):
 d=np.linalg.norm(np.diff(center,axis=0),axis=1);station=np.r_[0,np.cumsum(d)]
 j=int(np.searchsorted(station,along)-1);a,b=center[j:j+2];u=(b-a)/np.linalg.norm(b-a);n=u[::-1]*[-1,1]
 xy=a+u*(along-station[j])+n*lateral
 theta=np.linspace(0,2*math.pi,7,endpoint=False)+.24*i
 taper=r*(.93+.10*np.sin(3*theta+.35*i))
 ring=xy+np.c_[np.cos(theta),np.sin(theta)]*taper[:,None]*[1.,.81]
 lower=np.c_[ring,height(ring)-.012]
 # bottom sits locally under the displayed surface; grade can be seen through spaces between rocks
 top_xy=xy+(.79*(ring-xy));upper=np.c_[top_xy,height(top_xy)+(.052+.008*np.cos(2*theta+i))]
 mid=np.r_[xy,height(xy)[0]+.074]
 bot=np.mean(lower,axis=0)
 V=np.concatenate([lower,upper,[mid,bot]]);faces=[]
 for k in range(7):
  t=(k+1)%7;faces += [[k,t,k+7],[t,t+7,k+7],[k+7,t+7,14],[t,k,15]]
 tris=V[faces]
 assert np.isfinite(tris).all()
 assert nearest_dist(ring,center).min()>=.10
 assert nearest_dist(ring,route).min()>.75
 color=([.27,.227,.172],[.32,.272,.211],[.236,.205,.162])[i%3]
 arrays.append((f'仮石{i+1}・演出',color,tris))
 stone_records.append({'center_EN_m':xy.tolist(),'lowest_Zlocal_m':float(V[:,2].min()),'highest_Zlocal_m':float(V[:,2].max()),'min_to_trace_axis_m':float(nearest_dist(ring,center).min()),'min_to_route_axis_m':float(nearest_dist(ring,route).min()),'ring_ground_penetration_m':.012})
stone=road.mesh('outfall-stones',arrays,out)
report={'scope':'fixed #86 D3 model only; shallow geometric routing guides, not runoff simulation, actual discharge, or design approval','fixed_parent':'6548f40391d341e559aaaba674b19cef36e5cc6d','origin_E_N_H_m':O.tolist(),'terrain_lock':road.digest(dem),'candidate_extension':records,'curves_ENZlocal_m':curves,'existing_north_drain_ENZlocal_m':np.c_[P,old['sections']['cut_Zlocal']].tolist(),'stone_locations':stone_records,'stone_asset':stone,'additional_cut_fill_m3':[0,0],'additional_ground_change_m2':0,'prior_drain_cut_m3':old['candidate']['soil_cut_m3'],'prior_drain_plan_area_m2':old['candidate']['effect_area_m2'],'variants':{'bare':'no stones / same terrain','partial_lining':'#86 colored display-only comparison, not independent materials or geometry','checks':'not adopted; dams could cause pooling, no hydraulic analysis','flank_stones':'five model-only stones beside path, no bottom lining; provisional display choice only'}}
(out/'outfall.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(records,indent=2))
# Keep a compact editing window over actual fixed triangles (not a smoothed raster mesh).
all_lines=np.concatenate([np.asarray(x) for x in report['curves_ENZlocal_m'].values()]+[np.asarray(report['existing_north_drain_ENZlocal_m'])])
bounds=[all_lines[:,:2].min(0)-1,all_lines[:,:2].max(0)+1]
active=np.all((tricmax>=bounds[0])&(tricmin<=bounds[1]),axis=1)
np.savez_compressed(out/'outfall-ground.npz',triangles=tri[active])

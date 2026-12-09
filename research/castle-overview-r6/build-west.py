"""R6 west isolated surface experiments, metre coordinates E/H/-N."""
import argparse,sys
from pathlib import Path
import json,hashlib,math
import numpy as np
p=argparse.ArgumentParser();p.add_argument('r5',type=Path);p.add_argument('drain_reference',type=Path);p.add_argument('--out',type=Path,default=Path('.'));a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(a.r5/'notes/seam'))
from terrain_core import TIN,glb,grid,write_glb
assets=a.r5/'viewer/assets'
seam=assets/'seam-before.glb'; gate=assets/'gate-B1-cut-test.glb'
manifest={line.split()[-1].lstrip('*'):line.split()[0] for line in (a.r5/'SHA256SUMS').read_text().splitlines() if line.strip()}
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for src in [seam,gate]: assert digest(src)==manifest[str(src.relative_to(a.r5))]
assert digest(a.drain_reference)=='274794d9fa5c1658fba1494d7cd6178bd64a2a32b83e6c56858b4f2839e5add8'
report={'frame':'EPSG:6676 local metres E / H(abs) / -N; source origin E44862.1212772 N-93478.0723541',
 'scope':'reference / unadopted; shaded solids have no field, material, structural or hydraulic certification',
 'parentR5':{'HEAD':'58cee7e7a420eb10345a50a39c4eb3a6be4050cf','tree':'5dc1f789cadcdf572428eba8aa8017e09bc5f500'},
 'sourceSha256':{f.name:digest(f) for f in [seam,gate,a.drain_reference]},'BC':{},'BD':{}}
def regular(x0,x1,z0,z1,d):
 xs=np.linspace(x0,x1,round((x1-x0)/d)+1); zs=np.linspace(z0,z1,round((z1-z0)/d)+1)
 xx,zz,ix=grid(xs,zs)
 return xx,zz,ix
def terrain(name,x,z,h,ix,color):
 return name,np.column_stack([x.ravel(),h.ravel(),z.ravel()]),ix,color
def mk(name,parts):
 file=a.out/(name+'.glb');write_glb(file,parts)
 out=glb(file);assert len(out)==len(parts)
 for (_,_,actual),(_,v,i,_) in zip(out,parts): assert np.array_equal(actual,v.astype('<f4')[i])
 return file.name
def volumes(d,ix,area):
 return {'cut_m3':float(np.maximum(0,-d).ravel()[ix].mean(axis=1).sum()*area),
         'fill_m3':float(np.maximum(0,d).ravel()[ix].mean(axis=1).sum()*area),
         'affected_m2':float(np.any(abs(d.ravel()[ix])>1e-8,axis=1).sum()*area)}
def slopes(coords,ix,where):
 t=coords[ix[where]]; normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 return float(np.max(np.degrees(np.arctan2(np.linalg.norm(normal[:,[0,2]],axis=1),abs(normal[:,1]))))) if len(normal) else None
def bc(d,write):
 bounds=(-200,36,-196,38)
 wpart,tpart=glb(seam)
 ws=regular(-200,-198,36,38,d);ts=regular(-198,-196,36,38,d)
 def sample(part,s):
  x,z=s[:2];return TIN([part[2]],bounds).sample(np.c_[x.ravel(),z.ravel()]).reshape(x.shape)
 w=sample(wpart,ws);t=sample(tpart,ts)
 assert np.isfinite(w).all() and np.isfinite(t).all()
 delta=w[:,-1]-t[:,0]
 raw=abs(delta); bc={}
 z=ts[1][:,0]
 def ribbons(h0,h1,c,name,xpos,zz):
  v0=np.c_[xpos,h0,zz];v1=np.c_[xpos,h1,zz]; v=np.vstack([v0,v1]);k=np.arange(len(zz)-1);n=len(v0)
  return name,v,np.c_[k,k+1,k+n,k+1,k+n+1,k+n].reshape(-1,3),c
 # Keep clip perimeter unchanged (taper); do not conceal the residual at the ends.
 f=np.clip(np.minimum((z-36)/.25,(38-z)/.25),0,1)
 left_ramp=np.clip((ws[0]+199.25)/1.25,0,1)**2
 right_ramp=np.clip(1-(ts[0]+198)/1.25,0,1)**2
 for key in ('baseline','cut','fill','combined','retaining'):
  wl=np.zeros(w.shape);tr=np.zeros(t.shape)
  endw=w[:,-1];endt=t[:,0]
  if key in ('cut','fill','combined'):
   join={'cut':np.minimum(endw,endt),'fill':np.maximum(endw,endt),'combined':(endw+endt)/2}[key]
   wl=(join-endw)[:,None]*left_ramp*f[:,None];tr=(join-endt)[:,None]*right_ramp*f[:,None]
  wnew=w+wl;tnew=t+tr
  gap=abs(wnew[:,-1]-tnew[:,0])
  W=terrain('west-C context + bounded trial',*ws[:2],wnew,ws[2],(.44,.50,.27))
  T=terrain('D3 context + bounded trial',*ts[:2],tnew,ts[2],(.55,.42,.27))
  parts=[W,T]
  retaining_area=None
  if key=='retaining':
   ret=ribbons(wnew[:,-1],tnew[:,0],(.50,.53,.55),'conceptual vertical interface only',np.full(len(z),-198.),z)
   parts.append(ret);retaining_area=float(np.trapz(gap,x=z))
  metrics=[volumes(wl,ws[2],d*d/2),volumes(tr,ts[2],d*d/2)]
  bc[key]={'seam_mean_m':float(gap.mean()),'seam_max_m':float(gap.max()),'interior_max_m':float(gap[f>=1].max()), 'change':{k:sum(m[k] for m in metrics) for k in metrics[0]},'retaining_face_area_m2':retaining_area,'model':mk('bc-'+key,parts) if write else None,
           'max_new_slope_deg_changed':[slopes(g[1],s[2],np.any(abs(v.ravel()[s[2]])>1e-8,axis=1)) for g,s,v in [(W,ws,wl),(T,ts,tr)]]}
 return bc,z,w,t
bc0,bz,bw,bt=bc(.0625,True);bc1,*_=bc(.03125,False)
report['BC']={'window_E_S_m':[-200,36,-196,38],'baseline':bc0,'finer':bc1,'modelCamera':[[ -202.4,550.2,40.3],[-198,546.7,37]],'eligibility':'HOLD: unchanged perimeter keeps the largest end separation; vertical retainer is not storage of stone, historic design or foundation; no protected-area claim. A building-only lift/shift would not fix a data seam and was not modelled.',
 'note':'Second mesh from the R5 seam-before GLB is not extrapolated. All models are separate files, no edits to R5. Cut/fill from linear triangular sampled surface; affected area is area of triangles with at least one changed vertex.'}

items=glb(gate,(-191,548.66,35))
steps=next(t for n,c,t in items if '踊り場' in n)
ground=next(t for n,c,t in items if c==337545)
normal=np.cross(steps[:,1]-steps[:,0],steps[:,2]-steps[:,0])
mask=np.linalg.norm(normal,axis=1)*.99
top=steps[(normal[:,1]>mask)&(normal[:,1]>1e-7)]
bottom=steps[(normal[:,1]<-mask)&(normal[:,1]<-1e-7)]
bounds=(-210,32,-192,43)
gt= TIN([ground],bounds,.25)
st= TIN([bottom],bounds,.25)
# 4 ties preserving model walks. Six experimental lateral drainage sections;
# no hypothesis that these represent historic sources or actual runoff lines.
D=json.loads(a.drain_reference.read_text())
r=np.asarray(D['candidate_trace']); sink=np.c_[r[:,0]-191,r[:,2]+548.66,35-r[:,1]]
srcE=np.array([-197.7,-196.925,-196.15,-195.375,-194.600,-193.825])
srcS=np.repeat(35.95,len(srcE))
src= np.c_[srcE,srcS]; dst=sink[0,[0,2]]
def section(src,dst,count=121):
 frac=np.linspace(0,1,count); pt=src+(dst-src)*frac[:,None]
 h=gt.sample(pt)
 assert np.isfinite(h).all()
 dx=float(np.linalg.norm(dst-src));flat=gt.sample([dst])[0]; intercept=max(flat,sink[0,1])
 # Tilt corridor 2% toward the inherited inlet; excavation only, source endpoint test included.
 line=intercept+.02*dx*(1-frac)
 deficit=np.maximum(0,line-h)
 # Grade-aware cut envelope: enforce slope at least 2% end to end, while the
 # inherited inlet remains fixed. Where the minimum slope lies above local
 # ground this candidate would need filling plus independent support review.
 y=h+dx*frac*.02
 flexible=np.maximum(np.minimum.accumulate(y)-dx*frac*.02,line)
 flexible[-1]=intercept
 assert (np.diff(flexible)<=-(dx/(count-1))*.02+1e-9).all()
 wet= float(np.maximum(0,np.diff(h)).sum())
 clash= np.isfinite(st.sample(pt))
 dxs=np.diff(h)
 return {'length_m':dx,'distance_m':(dx*frac).tolist(),'coord_E_S':pt.tolist(),'surfaceH_m':h.tolist(),'nominal_invert_m':line.tolist(),'sum_uphill_m':wet,'max_upstep_m':float(np.max(np.maximum(0,dxs))),
  'max_cut_to_invert_m':float(np.max(np.maximum(0,h-line))), 'fill_needed_m':float(deficit.max()),
  'grade_aware_invert_m':flexible.tolist(),'grade_aware_cut_m':float(np.maximum(0,h-flexible).max()),'grade_aware_fill_m':float(np.maximum(0,flexible-h).max()), 'grade_aware_slope_pct':[float(x) for x in [min(-np.diff(flexible))*100/(dx/(count-1)),max(-np.diff(flexible))*100/(dx/(count-1))]],
  'crosses_B1_footprint':bool(clash.any()),'invert_upsteps':int((np.diff(line)>1e-6).sum()),'inlet_step_to_existing_m':float(sink[0,1]-line[-1])}
sects=[section(s,dst) for s in src]
def bed_eval(d,write):
 x0,x1=-198,-193.125;z0,z1=34.25,35.75
 xc=np.arange(x0+d/2,x1,d);zc=np.arange(z0+d/2,z1,d)
 X,Z=np.meshgrid(xc,zc);xx=np.c_[X.ravel(),Z.ravel()]
 h=gt.sample(xx); floor=st.sample(xx)
 assert np.isfinite(h).all() and np.isfinite(floor).all()
 # Same B1; retaining supports only where ground is already lower and plan ties cannot occupy steps laterally.
 rails=(xx[:,1]-z0<.20)|(z1-xx[:,1]<.20)
 rr={}
 for k,change in [('as_R5',h),('contact_bed',floor),('cut_plus_end_support',np.where(rails,floor,np.minimum(h,floor))),('support_without_cut',np.where(rails,np.maximum(h,floor),h))]:
  delta=change-h; residual=change-floor
  rr[k]={'samples':int(len(h)),'coverage_m2':len(h)*d*d,'within10mm_m2':int(sum(abs(residual)<=.01))*d*d,
         'interference_gt10mm_m2':int(sum(residual>.01))*d*d,'void_gt10mm_m2':int(sum(residual<-.01))*d*d,
         'max_gap_m':max(0.,float(-min(residual))), 'max_intrusion_m':max(0.,float(max(residual))),
         'cut_m3':float(sum(np.maximum(0,-delta))*d*d), 'fill_m3':float(sum(np.maximum(0,delta))*d*d)}
 if write:
  # Stair B1 and B1-adjacent context; comparative not placed over an opaque R5 terrain.
  px,pz,ix=regular(-203.0,-192.5,33.75,41.25,.0625)
  loc=np.c_[px.ravel(),pz.ravel()]
  h=gt.sample(loc);floor=st.sample(loc)
  assert np.isfinite(h).all()
  rail=(loc[:,1]-z0<.20)|(z1-loc[:,1]<.20)
  sc=(loc[:,0]>x0)&(loc[:,0]<x1)&(loc[:,1]>z0)&(loc[:,1]<z1)&np.isfinite(floor)
  stair=('B1 unchanged',steps.reshape(-1,3),np.arange(steps.size//3).reshape(-1,3),(.69,.54,.37))
  def strip(name,q,e,color,width):
   dir=np.gradient(q,axis=0)[:,[0,2]]
   perp=np.c_[dir[:,1],-dir[:,0]];perp/=np.linalg.norm(perp,axis=1)[:,None]
   off=np.c_[perp[:,0]*width,np.zeros(len(perp)),perp[:,1]*width]
   v=np.vstack([q+off,q-off]);j=np.arange(len(q)-1);n=len(q)
   return (name,v,np.c_[j,j+1,j+n,j+1,j+n+1,j+n].reshape(-1,3),color)
  stones=[(n,t.reshape(-1,3),np.arange(t.size//3).reshape(-1,3),(.55,.54,.49)) for n,c,t in items if n.startswith('B-stone')]
  for k in rr:
   parts=[]
   H=h.copy()
   if k=='contact_bed': H[sc]=floor[sc]
   elif k=='cut_plus_end_support': H[sc]=np.where(rail[sc],floor[sc],np.minimum(h[sc],floor[sc]))
   elif k=='support_without_cut': H[sc&rail]=np.maximum(h[sc&rail],floor[sc&rail])
   parts.append(stair)
   parts.append(terrain('R5 context sampled and local bed candidate',px,pz,H.reshape(px.shape),ix,(.43,.50,.30)))
   # Stones are unchanged; some upstream variant sites are not in the tile.
   parts+= [v for v in stones if v[1].min(0)[0]>=-203]
   if k=='cut_plus_end_support':
    for j,s in enumerate(sects):
     path=np.asarray(s['coord_E_S']); hy=np.asarray(s['grade_aware_invert_m']);hyg=np.asarray(s['surfaceH_m'])
     parts.append(strip('invert: geometry only '+str(j+1),np.c_[path[:,0],hy,path[:,1]],0,(.20,.50,.83),.035))
     parts.append(strip('surface trace (raised 4cm for visibility) '+str(j+1),np.c_[path[:,0],hyg+.04,path[:,1]],0,(.83,.52,.22),.022))
   rr[k]['model']=mk('bd-'+k,parts)
 return rr
bd0=bed_eval(.03125,True);bd1=bed_eval(.015625,False)
report['BD']={'sampled':bd0,'finer':bd1,'camera':[[-205.0,552,43],[-198,546.5,36]],'lateralSections':sects,
 'lateralScreen':'Six direct alternative experimental centerlines (independent of earlier six transects), not six lanes of an adopted drainage network. Invert lines assume 2% fall, not construction or storm capacity. No discharge proof. Surface overlay is raised 40 mm for visibility. Blue is grade-aware suggested invert (not construction), orange is ground. Grade-aware slope is at least 2%, not constant; fill and steep sections remain.',
 'eligibility':'HOLD: point/rail loading, bay movement, road and gate clearances, hydraulic capacity, erosion, geotechnical capacity and terminal receiving conditions not established. Candidate solid surfaces outside step footprint are unchanged. Rendering grids approximate steps whereas calculations use cell-centre TIN; exact R5 underside totals retained separately.'}
r5v=json.loads((a.r5/'verification/B1-support-and-outfall.json').read_text())
report['BD']['R5_exact_baseline']=r5v['support']['after'];report['BD']['inheritedDrainAndOutlet']=r5v['drain']
# Sheet: plan, seam section, six drain longitudinal sections and B1 transverse section
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axs=plt.subplots(2,2,figsize=(13,9),layout='constrained')
ax=axs[0,0]
from matplotlib.patches import Rectangle
for i,s in enumerate(sects):
 coords=np.asarray(s['coord_E_S']);ax.plot(coords[:,0],-coords[:,1],lw=1,label=f'P{i+1}')
ax.plot(sink[:,0],-sink[:,2],'b-',lw=3,label='inherited B candidate axis');ax.add_patch(Rectangle((-198,-35.75),4.875,1.5,fill=False,ec='black',lw=1.5,label='unchanged B1'))
ax.set(title='Plan: six independent alternatives, not built',xlabel='Relative E (m)',ylabel='Relative N (m)',aspect='equal');ax.legend(fontsize=7,ncol=2)
ax=axs[0,1];i=len(bz)//2; n=bw.shape[1]
xc=np.linspace(-200,-198,n);xt=np.linspace(-198,-196,n)
ax.plot(xc,bw[i],label='R5 West C');ax.plot(xt,bt[i],label='R5 Tower D3');ax.axvline(-198,ls=':',color='black')
m=(bw[i,-1]+bt[i,0])/2
ax.plot(xc,bw[i]+(m-bw[i,-1])*np.clip((xc+199.25)/1.25,0,1)**2,ls='--',label='combined West C')
ax.plot(xt,bt[i]+(m-bt[i,0])*np.clip(1-(xt+198)/1.25,0,1)**2,ls='--',label='combined Tower D3')
ax.set(title='BC interior section N = −37 m (end discrepancies not shown)',xlabel='Relative E (m)',ylabel='H (m)');ax.legend(fontsize=8)
ax=axs[1,0]
for i,s in enumerate(sects): ax.plot(s['distance_m'],s['surfaceH_m'],label=f'P{i+1}');ax.plot(s['distance_m'],s['grade_aware_invert_m'],':',color='#496991',alpha=.5)
ax.set(title='BD longitudinal: existing surface vs proposed invert (dotted)',xlabel='Distance from independent starts (m)',ylabel='H (m)');ax.legend(fontsize=8,ncol=3)
ax=axs[1,1];z=np.linspace(33.75,36.25,241); points=np.c_[np.full(len(z),-197.75),z]; g=gt.sample(points);f=st.sample(points);ft=TIN([top],bounds,.25).sample(points); rr=(z<34.45)|(z>35.55);m=np.isfinite(f)
ax.plot(-z,g,label='R5 ground');ax.plot(-z,f,label='B1 underside');ax.plot(-z,ft,label='B1 top');ax.plot(-z,np.where(m,np.where(rr,f,np.minimum(g,f)),g),'--',label='cut + end supports')
ax.set(title='BD transverse at E = −197.75 m',xlabel='Relative N (m)',ylabel='H (m)');ax.legend(fontsize=8)
fig.suptitle('Yamanaka R6 | Geometry comparison only · no historical or construction adoption')
fig.savefig(a.out/'west-comparison.svg',metadata={'Date':None});fig.savefig(a.out/'west-comparison.png',dpi=140)
(a.out/'west-comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

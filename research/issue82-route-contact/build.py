"""Layer a site-fit stair support trial and road paint on the frozen West Tower."""
import hashlib,importlib.util,itertools,json,os,sys,math
from collections import Counter
from pathlib import Path
import numpy as np
import FreeCAD as App,Part
from osgeo import gdal
root=Path(__file__).resolve().parents[2]
prior,d3,out=map(lambda x:Path(x).resolve(),sys.argv[1:])
out.mkdir(parents=True,exist_ok=True)
pdir=root/'research/issue82-west-tower'
base=json.loads((pdir/'placement.json').read_text())
fixed=(root/'research/issue82-wave15-fit/archive-SHA256SUMS').read_text()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for n in ('west-tower-wave15-fit.FCStd','scene-transfer.json'):
 assert any(sha(prior/n) in l and n in l for l in fixed.splitlines()),n
for row,path in zip(base['sources'],[root/'production/phase3b/surface-candidate-1m.tif',root/'production/gis/castle-dem-1m.tif',d3/'D3.glb',d3/'approach.json']):
 assert sha(path)==row['sha256'],path
# Reuse immutable #83 surface construction, without executing its output stages.
defs=(pdir/'terrain.py').read_text().split('candidates=')[0]
defs=defs.replace("OUT=Path(__file__).parent; ROOT=Path(os.environ.get('YT_ROOT','/tmp/nishi/ytc'))","OUT=Path(__file__).parent; ROOT=Path(os.environ['YT_ROOT'])")
os.environ['YT_ROOT']=str(root);os.environ['GATE_ROOT']=str(d3.parent)
ns={'__file__':str(pdir/'terrain.py')}
exec(compile(defs,str(pdir/'terrain.py'),'exec'),ns)
C,A,context=[ns[k] for k in ['C','A','context']]
V=App.Vector;ref=json.loads((prior/'scene-transfer.json').read_text())
datum=ref['datum_m']
sta=base['gate_connection']['stairs'];e,n0,h0=sta['start'];_,n1,h1=sta['end']
N=sta['risers'];dy=(n1-n0)/N;rise=(h1-h0)/N;th=.060
zf=np.array([h0+rise*(i+1)-th for i in range(N)])
p_doc=App.openDocument(str(prior/'west-tower-wave15-fit.FCStd'));parts={o.Name:o.Shape.copy() for o in p_doc.Objects if o.TypeId=='Part::Feature'};App.closeDocument(p_doc.Name)
assert len(parts)==87
added={}; contacts={}
def at(a,b,c):return V(a*1000,b*1000,(c-datum)*1000)
def prism(x,yz,width):
 a=[at(x,y,z) for y,z in yz];w=Part.makePolygon(a+[a[0]])
 return Part.Face(w).extrude(V(width*1000,0,0))
def named(k,s):assert s.isValid() and len(s.Solids)==1,k;added[k]=s
def raw_under(n):return zf[0]-.29+(n-n0)*rise/dy
heel=h0+.025
ins=n0+(heel-raw_under(n0))*dy/rise
def under(n):return max(heel,raw_under(n))
centres=[e-.32,e+.32]
for side,x in zip('WE',centres):
 yz=[(n0,under(n0)),(ins,heel),(n1,under(n1)),(n1,zf[-1])]
 for i in range(N-1,-1,-1):
  yz.append((n0+i*dy,zf[i]))
  if i:yz.append((n0+i*dy,zf[i-1]))
 # Keep a straight underside below each nosing, preserving positive depth.
 # Offset the profile so that trailing end still retains timber.
 named('Stringer_'+side,prism(x-.06,yz,.12))
def top(n):return under(n)
postdata=[]
for side,x in zip('WE',centres):
 for k,y in enumerate([.57,2.65,4.94],1):
  padW=.27;postW=.12
  x0,x1=x-padW/2,x+padW/2;y0,y1=y-padW/2,y+padW/2
  sample=np.array([float(C(xx,yy)) for xx in np.linspace(x0,x1,19) for yy in np.linspace(y0,y1,19)])
  assert np.isfinite(sample).all()
  seat=sample.max()+.04;toe=sample.min()-.035
  # A shallow embedded seat: intentional overlap with inferred ground (not proposed cut).
  pad=Part.makeBox(padW*1000,padW*1000,(seat-toe)*1000,at(x0,y0,toe))
  post_y0=y-postW/2;post_y1=y+postW/2
  post=prism(x-postW/2,[(post_y0,seat),(post_y1,seat),(post_y1,top(post_y1)),(post_y0,top(post_y0))],postW)
  named(f'Pad_{side}{k}',pad);named(f'Post_{side}{k}',post)
  postdata.append(dict(pad=f'Pad_{side}{k}',post=f'Post_{side}{k}',stringer='Stringer_'+side,east_m=x,north_m=y,grade_h_min_m=float(sample.min()),grade_h_max_m=float(sample.max()),top_h_m=float(seat),toe_h_m=float(toe),toe_embed_min_m=float(sample.min()-toe),post_max_m=float(top(post_y1)-seat)))
min_heel=min(float(under(y)-C(x,y)) for x in np.linspace(e-.38,e+.38,15) for y in np.linspace(n0,n1,301))
assert min_heel>.005,min_heel
# Site-only notion of transverse stability: two between-post rails; joint capacity/longitudinal bracing not calculated.
for k,y in enumerate([2.65,4.94],2):
 a=[d for d in postdata if d['post']==f'Post_W{k}'][0]
 b=[d for d in postdata if d['post']==f'Post_E{k}'][0]
 z=max(a['top_h_m'], b['top_h_m'])+.35
 named(f'CrossTie_{k}',Part.makeBox((centres[1]-centres[0]-.12)*1000,90,90,at(centres[0]+.06,y-.045,z)))
allparts=parts|added
def verify(items):
 names=set(items)
 pairs=[]
 for side in ('W','E'):
  for i in range(1,N+1):pairs.append([f'AccessTread_{i:02d}','Stringer_'+side])
 for x in postdata:
  pairs.extend([[x['pad'],x['post']],[x['post'],x['stringer']]])
 pairs.append(['AccessTread_19','Floor_01'])
 for k in (2,3):
  pairs.extend([[f'CrossTie_{k}',f'Post_{side}{k}'] for side in ('W','E')])
 for a,b in pairs:
  assert {a,b} <= names,(a,b,'missing')
  d=items[a].distToShape(items[b])[0]
  assert d<1e-5,(a,b,d)
 bad=[];candidate=0
 for (a,j),(b,k) in itertools.combinations(items.items(),2):
  if not j.BoundBox.intersect(k.BoundBox):continue
  candidate+=1
  v=j.common(k).Volume
  if v>1e-4:bad.append([a,b,v])
 assert not bad,bad
 return pairs,candidate
pairs,candidate=verify(allparts)
faults={}
for label,fixture in [('missing_pad',{k:v for k,v in allparts.items() if k!='Pad_W1'}),('lowered_stringer',allparts.copy()),('intersecting_post',allparts.copy())]:
 if label=='lowered_stringer':
  fixture['Stringer_W']=fixture['Stringer_W'].copy();fixture['Stringer_W'].translate(V(0,0,-1))
 if label=='intersecting_post':
  fixture['BadCopy']=added['Post_W1'].copy()
 try:verify(fixture)
 except AssertionError as ex:faults[label]=str(ex)
 else:raise AssertionError(label)
doc=App.newDocument('WestTowerRouteContact')
obj=[]
for k,s in allparts.items():
 o=doc.addObject('Part::Feature',k);o.Shape=s;obj.append(o)
doc.recompute();doc.saveAs(str(out/'tower-route-contact.FCStd'));Part.export(obj,str(out/'tower-route-contact.step'));App.closeDocument(doc.Name)
check=App.openDocument(str(out/'tower-route-contact.FCStd'))
ex=Part.read(str(out/'tower-route-contact.step'))
def sig(s):
 b=s.BoundBox;return tuple(round(x,4) for x in (b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax,s.Volume/1e6))
rd={o.Name:o.Shape.copy() for o in check.Objects if o.TypeId=='Part::Feature'}
assert all(s.isValid() for s in itertools.chain(rd.values(),ex.Solids))
assert Counter(map(sig,rd.values()))==Counter(map(sig,ex.Solids))==Counter(map(sig,allparts.values()))
verify(rd);App.closeDocument(check.Name)
ref['beforeParts']=len(ref['parts'])
for k,s in added.items():
 v,f=s.tessellate(.8)
 ref['parts'].append(dict(name=k,group='StairStone' if k.startswith('Pad') else 'StairTimber',points_m=[[t/1000 for t in p] for p in v],triangles=f))
# #83 derived display context, resampled on its same 0.5 m TIN; no changes to GIS originals.
x0=np.arange(-198,-111.99,.5);y0=np.arange(-42,20.01,.5);X0,Y0=np.meshgrid(x0,y0);ZZ=context(X0,Y0)
zplot=ns['triangular'](x0,y0,ZZ)
xx=np.arange(-198,-111.99,.25);yy=np.arange(-42,20.01,.25)
X,Y=np.meshgrid(xx,yy);Z=zplot(X,Y)
route=np.array(ref['route_m']);rc=route[:,:2]; road_segments=np.diff(rc,axis=0); ss=(road_segments*road_segments).sum(-1)
def distances(points):
 best=np.full(len(points),np.inf)
 for O,S,L in zip(rc[:-1],road_segments,ss):
  if L==0:continue
  q=points-O;t=np.clip(q@S/L,0,1);g=q-t[:,None]*S
  best=np.minimum(best,(g*g).sum(1))
 return np.sqrt(best)
xp,yp=X.ravel(),Y.ravel()
ref['terrain_full']=dict(x0=float(xx[0]),y0=float(yy[0]),spacing=.25,shape=list(Z.shape),z=np.round(Z-datum,6).ravel().tolist(),road_d=np.round(distances(np.column_stack((xp,yp))),5).tolist())
# Old symbolic #83 ribbon: measure actual rendered TIN at both edges and center.
direction=np.r_[rc[1:2]-rc[:1],rc[2:]-rc[:-2],rc[-1:]-rc[-2:-1]]
direction/=np.linalg.norm(direction,axis=1)[:,None]
normal=direction[:,::-1]*[-1,1]
gap=[];edgeH=[]
for side in [-.20,0,.20]:
 xy=rc+normal*side;gap.extend((route[:,2]+.065-zplot(*xy.T)).tolist())
for side in [-.60,0,.60]:
 xy=rc+normal*side
 edgeH.append([float(t) for t in zplot(*xy.T)])
Avals=np.asarray(A(*rc.T));Cvals=np.asarray(C(*rc.T))
gns=np.linspace(n0,n1,N+1)
tread_ground=[]
for i in range(N):
 ys=np.linspace(gns[i],gns[i+1],9)
 zs=C(*np.meshgrid(np.linspace(e-.5,e+.5,9),ys))
 tread_ground.append(dict(i=i+1,under_tread_gap_m_min=float(zf[i]-zs.max()),under_tread_gap_m_max=float(zf[i]-zs.min())))
j=dict(source_head='de97ab4ad99ffda44a3303438a26b65980611ccf',source_tree='5936ebb78f524646f18253cbe4f26848ed299e20',roof_supply='wave 15 / 23',wall_ladder='not placed; check supply #72',coordinate='EPSG 6676 local EN, absolute heights; CAD mm with Z datum 548.66 m',
 parts_reused=87,provisional_site_parts_added=list(added),solids=len(allparts),candidate_BRep_pairs=candidate,all_pairs=len(allparts)*(len(allparts)-1)//2,contacts=pairs,positive_intersections=0,threshold_mm3=.0001,faults=faults,
 geometry_changed=True,terrain_originals_changed=False,earthwork_m3={'cut':0,'fill':0},earthwork_area_m2=0,pad_plan_area_m2=sum(.27**2 for _ in postdata),pad_points=postdata,min_sampled_stringer_ground_gap_m=min_heel,
 length_m=float(route[-1,3]),old_symbolic_ribbon_gap_mm=[round(min(gap)*1000,3),round(max(gap)*1000,3)],new_surface_offset_mm=0,
 seam_ground_minus_fixed_route_m=float(edgeH[1][0]-route[0,2]),lower_grade_minus_nominal_start_m=float(edgeH[1][-1]-h0),rise_m=rise,tread_m=dy,tread_count=N,tread_ground_prior=tread_ground,
 current_A_minus_inferred_C_range_m=[float(np.nanmin(Avals-Cvals)),float(np.nanmax(Avals-Cvals))],
 notes=['Grounded geometry only; six pad soles intentionally below inferred surface, pads not included in soil work volume.', 'Support capacity, construction, horizontal bracing/anchorage and field safety unverified.', 'Rendering-context resampling is not an earthwork or survey.', 'D3 seam symbolic routing and grade preserved and measured, not definitive practical footpath.'])
(out/'check.json').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
(out/'scene.json').write_text(json.dumps(ref,separators=(',',':'))+'\n')
(out/'profile.csv').write_text('station_m,east_m,north_m,nominal_m,render_left_m,render_center_m,render_right_m,modern_A_m,inferred_C_m\n'+'\n'.join(','.join(f'{v:.6f}' for v in a) for a in zip(route[:,3],rc[:,0],rc[:,1],route[:,2],*edgeH,Avals,Cvals))+'\n')
print(json.dumps({k:v for k,v in j.items() if k not in ('contacts','pad_points','tread_ground_prior')},ensure_ascii=False))

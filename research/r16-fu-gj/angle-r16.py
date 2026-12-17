"""Fixed terrain angle and flank sensitivity (exploratory, not adoption)."""
from pathlib import Path
exec(Path(__file__).with_name('r15-civil.py').read_text().split('target_tol=')[0])
assert max(err)<1
case_specs=[
 ('base',0,0,.60,.60,.60,0),
 ('terminal-minus15',0,-15,.60,.60,.60,0),
 ('terminal-plus15',0,15,.60,.60,.60,0),
 ('route15-terminal-minus15',15,-15,.60,.60,.60,0),
 ('left-narrow',0,15,.60,.30,.60,0),
 ('right-wide',0,15,.60,.60,1.00,0),
 ('asymmetric-crossfall',0,15,.60,.30,.90,2),
 ('narrow-low-disturbance',0,15,.45,.25,.25,0),
 ('contour-axis',0,0,.60,.60,.60,0),
]
def run(spec,N):
 name,turn,skew,h,L,R,cf=spec
 length=1.5; centers=[(x0,y0)]
 for i in range(N):
  a=angle+math.radians(turn)*(i+.5)/N
  x,y=centers[-1]; centers.append((x+length/N*math.cos(a),y+length/N*math.sin(a)))
 X,Y=centers[-1]; end=get(X,Y)
 if name=='contour-axis':
  east=(get(X+.01,Y)-get(X-.01,Y))/.02
  south=(get(X,Y+.01)-get(X,Y-.01))/.02
  contour=math.degrees(math.atan2(east,-south)-angle-math.pi/2)
  skew=max(-45,min(45,(contour+90)%180-90))
 pts=[]
 nstart=math.atan2(before[-1][-1][1]-before[-1][0][1],before[-1][-1][0]-before[-1][0][0])
 def line(a,b,n):return [a+(b-a)*i/n for i in range(n)]
 offs=line(-h-L,-h,12)+line(-h,h,48)+line(h,h+R,12)+[h+R]
 for j,(x,y) in enumerate(centers):
  t=j/N; a=nstart*(1-t)+(angle+math.pi/2+math.radians(turn+skew))*t
  row=[]
  for q in offs:
   # Original deck width and matching virtual band at starting seam.
   qq=q*(h*t+.60*(1-t))/h; xx=x+qq*math.cos(a); yy=y+qq*math.sin(a)
   d=get(xx,yy); z=z0+t*(end-z0)+t*cf/100*min(h,max(-h,q))
   side=L if q<0 else R
   b1=max(0,1-max(0,abs(q)-h)/side)
   b0=max(0,1-max(0,abs(qq)-.60)/.06)
   p=d+(z-d)*(b0*(1-t)+b1*t)
   row.append((xx,yy,d,p))
  pts.append(row)
 def twice(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 def volume(t,sign):
  poly=[(x,y,sign*(z-g)) for x,y,g,z in t]; v=[]
  for a,b in zip(poly,poly[1:]+poly[:1]):
   if a[2]>=0:v.append(a)
   if (a[2]>=0)!=(b[2]>=0):
    k=a[2]/(a[2]-b[2]);v.append((a[0]+k*(b[0]-a[0]),a[1]+k*(b[1]-a[1]),0))
  return sum(abs(twice(v[0],a,b))*(v[0][2]+a[2]+b[2])/6 for a,b in zip(v[1:],v[2:]))
 cut=fill=0; folds=0
 for a,b in zip(pts,pts[1:]):
  for A,B,C,D in zip(a,a[1:],b,b[1:]):
   for tri in ((A,B,C),(C,B,D)):
    folds+=twice(*tri)>=-1e-12; cut+=volume(tri,-1); fill+=volume(tri,1)
 residual=[(p-g)*1000 for x,y,g,p in pts[-1][12:61]]
 inv=[r[12 if cf>0 else 60][3] for r in pts]
 return dict(id=name,route_deg=turn,terminal_skew_deg=skew,width_m=2*h,left_extent_m=L,right_extent_m=R,crossfall_pct=cf,longitudinal_pct=(end-z0)/length*100,max_sampled_terminal_mm=max(map(abs,residual)),left_signed_mm=residual[0],right_signed_mm=residual[-1],extension_cut_m3=cut,extension_fill_m3=fill,import_no_reuse_m3=fill,import_half_reuse_m3=max(0,fill-.5*cut),import_full_reuse_m3=max(0,fill-cut),projection_folds=folds,invert_rises_over_5mm=sum(y-x>.005 for x,y in zip(inv,inv[1:])),outfall='UNKNOWN',historical_support='HOLD'),[dict(offset_m=q,ground_m=t[2],plan_m=t[3]) for q,t in zip(offs,pts[-1])]
rs=[]; profiles={}
for spec in case_specs:
 a,pr=run(spec,48);b,_=run(spec,24)
 a.update(cut_grid_delta_m3=abs(a['extension_cut_m3']-b['extension_cut_m3']),fill_grid_delta_m3=abs(a['extension_fill_m3']-b['extension_fill_m3']))
 rs.append(a);profiles[a['id']]=pr
assert all(r['extension_cut_m3']>=0 and r['extension_fill_m3']>=0 and r['outfall']=='UNKNOWN' for r in rs)
assert all(len(p)==73 for p in profiles.values())
assert len({r['terminal_skew_deg'] for r in rs})>2
assert all(abs(p[0]['ground_m']-p[0]['plan_m'])<1e-8 and abs(p[-1]['ground_m']-p[-1]['plan_m'])<1e-8 for p in profiles.values())
with open('R16-East.csv','w') as f:
 w=csv.DictWriter(f,fieldnames=rs[0]); w.writeheader();w.writerows(rs)
Path('R16-East.json').write_text(json.dumps(dict(epsg=6676,originEN=study['originEN'],mesh_sha256=hashlib.sha256(z.read(glb)).hexdigest(),R15_overlap_samples=len(err),R15_overlap_delta_mm=max(err),cases=rs,terminal_profiles=profiles),ensure_ascii=False,indent=2))
print('4 checks passed; cases',len(rs),'R15 terrain reproduction overlap',len(err),max(err),'mm')
for r in rs:print(r['id'],*[round(r[k],3) for k in ('terminal_skew_deg','max_sampled_terminal_mm','extension_cut_m3','extension_fill_m3')],r['projection_folds'])

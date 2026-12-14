"""R13 isolated geometry; no structural, usability or historical assessment."""
import csv,json,math,sys,hashlib
from pathlib import Path
from terrain import Terrain,PIN
dem=Path(sys.argv[1])
assert hashlib.sha256(dem.read_bytes()).hexdigest()==PIN
terrain=Terrain(dem); j=json.loads(Path(sys.argv[2]).read_text()); out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
origin,u,lateral=[j['axis'][k] for k in ('origin','unit','lateral')]
bridge=next(r for r in j['candidates'] if r['id']=='BR-D')
bank=next(b for b in bridge['banks'] if b['id'].endswith('E'))
s0=bank['station']; s1=bank['portalStation']+1; q0=bridge['q']; width=bridge['width']; h0=bank['innerY']
xy=lambda s,q:[origin[i]+u[i]*s+lateral[i]*q for i in range(2)]
start=xy(s0,q0); end=xy(s1,q0); h1=terrain.interp(*end); rise=h1-h0
routes=[]; shape={}
# Smooth, zero-slope lateral transitions to avoid ribbon folds at the joins.
def lateral_keys(a, skew):
 return [(k/40,a*math.sin(math.pi*k/40)**2*(1+skew*(2*k/40-1))) for k in range(41)]
defs=[('E1',lateral_keys(.39,-.38),'eased-oblique-ramp'),
('E2',lateral_keys(.40,0),'faceted-curve'),
('E3',[(0,0),(1,0)],'stepped'),('E4',[(0,0),(1,0)],'graded')]
for id,keys,mode in defs:
 path=[]
 for (p,q),(r,v) in zip(keys,keys[1:]):
  A=xy(s0+(s1-s0)*p,q0+q); B=xy(s0+(s1-s0)*r,q0+v); N=max(1,math.ceil(math.dist(A,B)/.1))
  path.extend([[a+i/N*(b-a) for a,b in zip(A,B)] for i in range(N)])
 path.append(end); distances=[0.]
 for A,B in zip(path,path[1:]):distances.append(distances[-1]+math.dist(A,B))
 length=distances[-1]; times=len(path); steps=3; stations=[]; spans=[]; differences=[]
 for k,((x,y),di) in enumerate(zip(path,distances)):
  t=di/length; h=h0+rise*(min(steps,math.floor(t*steps+1e-10))/steps if mode=='stepped' else t)
  A=path[max(0,k-1)]; B=path[min(times-1,k+1)];dx,dy=B[0]-A[0],B[1]-A[1];m=math.hypot(dx,dy);nx,ny=-dy/m,dx/m
  observed=lambda q:terrain.interp(x+nx*q,y+ny*q)
  cross=t*(observed(width/2)-observed(-width/2))/width if mode=='graded' else 0.
  row=[h+q*cross-observed(q) for q in (width*(i/16-.5) for i in range(17))]
  differences.append(row); stations.append(dict(east=x,south=y,station=di,design=h,terrain=observed(0),crossPct=100*cross,deltaMin=min(row),deltaMax=max(row)))
  spans.append(([x-nx*width/2,h-width*cross/2,y-ny*width/2],[x+nx*width/2,h+width*cross/2,y+ny*width/2]))
 cut=fill=0.
 for k in range(1,times):
  for p,q,r,v in zip(differences[k-1],differences[k-1][1:],differences[k],differences[k][1:]):
   ar=(distances[k]-distances[k-1])*width/16
   cut+=ar*sum(max(0,-d) for d in (p,q,r,v))/4;fill+=ar*sum(max(0,d) for d in (p,q,r,v))/4
 if mode=='stepped':
  # Exact projected treads/risers in the mesh, not diagonal interpolated ramps.
  spans=[]
  for step in range(steps):
   for t in (step/steps,(step+1)/steps):
    base=s0+(s1-s0)*t
    spans.append(tuple([xy(base,q0+q)[0],h0+rise*step/steps,xy(base,q0+q)[1]] for q in (-width/2,width/2)))
  spans.append(tuple([xy(s1,q0+q)[0],h1,xy(s1,q0+q)[1]] for q in (-width/2,width/2)))
 if mode=='stepped' and sum(1 for idx in range(1,len(spans)) if spans[idx][0][0]==spans[idx-1][0][0] and spans[idx][0][1]!=spans[idx-1][0][1])!=3: raise AssertionError('step mesh')
 def orient(A,B,C):
  return (B[0]-A[0])*(C[2]-A[2])-(B[2]-A[2])*(C[0]-A[0])
 # Opposing triangle signs detect folded quads; non-neighbor outline crossings are independent.
 for (a,b),(c,dd) in zip(spans,spans[1:]):
  o1,o2=orient(a,b,c),orient(c,b,dd)
  if mode!='stepped' or math.dist((a[0],a[2]),(c[0],c[2]))>1e-8:
   assert o1*o2>0,id+' ribbon fold'
 outline=[r[0] for r in spans]+[r[1] for r in spans[::-1]]
 for k in range(len(outline)):
  a,b=outline[k],outline[(k+1)%len(outline)]
  for h in range(k+2,len(outline)):
   if k==0 and h==len(outline)-1:continue
   c,dd=outline[h],outline[(h+1)%len(outline)]
   assert not (orient(a,b,c)*orient(a,b,dd)<-1e-12 and orient(c,dd,a)*orient(c,dd,b)<-1e-12),id+' outline crossing'
 shape[id]=spans
 routes.append(dict(id=id,kind=mode,lengthM=length,riseM=rise,meanPct=100*rise/length,maxLocalGradePct=None if mode=='stepped' else max(abs((B['design']-A['design'])/(B['station']-A['station'])*100) for A,B in zip(stations,stations[1:])),stepRiseM=abs(rise)/steps if mode=='stepped' else None,stepRunM=length/steps if mode=='stepped' else None,widthM=width,startTerrainGapMm=max(map(abs,differences[0]))*1000,endTerrainGapMm=max(map(abs,differences[-1]))*1000,cutApproxM3=cut,fillApproxM3=fill,maxCrossPct=max(abs(v['crossPct']) for v in stations),stations=stations))
data=dict(terrainSha256=PIN,epsg=6676,classification='R12 fixed terrain; R13 proposed isolated geometry, not surveyed construction or approved access',axis=j['axis'],startStation=s0,endStation=s1,endpointDefinition='R12 D portal+1 m center terrain height; not R12 minimax horizontal fit',startXYZ=[start[0],h0,start[1]],endXYZ=[end[0],h1,end[1]],routes=routes,meshRows=shape)
(out/'Actual-East-Study.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
with (out/'Actual-East-Study.csv').open('w',newline='',encoding='utf-8-sig') as f:
 writer=csv.DictWriter(f,fieldnames=list(routes[0])[:-1],extrasaction='ignore');writer.writeheader();writer.writerows(routes)
for r in routes:
 spans=shape[r['id']]
 o=['# E/S metres relative to R12 origin; vertex order E elevation S; not for construction','o '+r['id']]
 for pair in spans:
  for x,z,y in pair:o.append(f'v {x:.9f} {z:.9f} {y:.9f}')
 for i in range(1,len(spans)):
  a=2*i-1; b=2*i; c=2*i+1; d=2*i+2;o.extend([f'f {a} {b} {c}',f'f {c} {b} {d}'])
 (out/(r['id']+'-reference.obj')).write_text('\n'.join(o)+'\n',encoding='utf-8')
assert len({(tuple(r['stations'][0][k] for k in ('east','south','design')),tuple(r['stations'][-1][k] for k in ('east','south','design'))) for r in routes})==1
for r in routes:print({k:round(v,5) if isinstance(v,float) else v for k,v in r.items() if k!='stations'})

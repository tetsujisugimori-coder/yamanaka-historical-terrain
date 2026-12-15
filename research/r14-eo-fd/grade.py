"""R14 research-only E2 ribbon: fixed inputs, no field design or structural certification."""
import sys,json,math,csv
from pathlib import Path
from terrain import Terrain,PIN,cross
dem,study,bridge=map(Path,sys.argv[1:4]); ter=Terrain(dem)
old=json.loads(study.read_text()); br=next(r for r in json.loads(bridge.read_text())['candidates'] if r['id']=='BR-D')
assert old['terrainSha256']==PIN and old['epsg']==6676
e2=next(r for r in old['routes'] if r['id']=='E2'); e4=next(r for r in old['routes'] if r['id']=='E4')
stations=e2['stations']; length=e2['lengthM']; width=e2['widthM']; u=old['axis']['unit']; s0=old['startStation']; s1=old['endStation']
modes=('E5-CUT','E5-FILL','E5-MIX','E5-CANT')
def synth(mode):
 rows=[]; prof=[]; section=[]; along=[]
 for idx,k in enumerate(stations):
  n=len(stations); xy=lambda k:(k['east'],k['south'])
  x,y=xy(k); a,b=xy(stations[max(0,idx-1)]),xy(stations[min(n-1,idx+1)])
  dx,dy=b[0]-a[0],b[1]-a[1]; norm=math.hypot(dx,dy); nx,ny=-dy/norm,dx/norm
  if k["station"]<.32:
   t0=k["station"]/.32; nx,ny=-u[1]*(1-t0)+nx*t0,u[0]*(1-t0)+ny*t0; no=math.hypot(nx,ny);nx,ny=nx/no,ny/no # pinned square joint at bridge deck
  endcross=(ter.interp(x+nx*width/2,y+ny*width/2)-ter.interp(x-nx*width/2,y-ny*width/2))/width
  t=k['station']/length; cant=min(.06,max(-.06,endcross))*t if mode=='E5-CANT' else 0
  along.append(k['station'])
  row=[]
  for i in range(25):
   q=(i-12)*(.60/9) if 3<=i<=21 else (1 if i>12 else -1)*(.60+(.06/3)*(abs(i-12)-9)); ex,sy=x+nx*q,y+ny*q; z0=ter.interp(ex,sy)
   zroad=k['design']+q*cant
   blend=min(1,max(0,(.66-abs(q))/.06))
   dz=(zroad-z0)*blend
   if mode=='E5-CUT': dz=min(0,dz)
   if mode=='E5-FILL': dz=max(0,dz)
   row.append([ex,sy,z0,z0+dz,zroad,q])
  rows.append(row); mid=row[12]
  prof.append([k['station'],mid[2],mid[3],mid[4],cant])
 def ntri(A,B,C):
  return cross(A[:2],B[:2],C[:2])
 def tc(A,B,C):
  return abs(ntri(A,B,C))/2
 def integrate(tri,sgn):
  pts=[(v[0],v[1],sgn*(v[3]-v[2])) for v in tri]
  clipped=[]
  for a,b in zip(pts,pts[1:]+pts[:1]):
   if a[2]>=0:clipped.append(a)
   if (a[2]>=0)!=(b[2]>=0):
    t=a[2]/(a[2]-b[2]);clipped.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),0))
  return sum(tc(clipped[0],a,b)*(clipped[0][2]+a[2]+b[2])/3 for a,b in zip(clipped[1:],clipped[2:]))
 cut=fill=0; folds=0
 for aa,bb in zip(rows,rows[1:]):
  for p,q,r,s in zip(aa,aa[1:],bb,bb[1:]):
   signs=[ntri(p,q,r),ntri(r,q,s)]
   if min(signs)*max(signs)<=0: folds+=1
   for tri in ((p,q,r),(r,q,s)):
    cut+=integrate(tri,-1);fill+=integrate(tri,1)
 outline=[r[0] for r in rows]+[r[-1] for r in rows[::-1]]
 crossings=0
 for i,a in enumerate(outline):
  b=outline[(i+1)%len(outline)]
  for j in range(i+2,len(outline)):
   if i==0 and j==len(outline)-1:continue
   c,d=outline[j],outline[(j+1)%len(outline)]
   if cross(a,b,c)*cross(a,b,d)<-1e-14 and cross(c,d,a)*cross(c,d,b)<-1e-14:crossings+=1
 def residual(row,i): return max(abs(v[4]-v[i]) for v in row if abs(v[5])<=width/2+1e-8)*1000
 def maxslope(aa,bb,i):return max(abs(b[i]-a[i])/math.dist(a[:2],b[:2]) for a,b in zip(aa,bb))
 bmargin=min((v[0]-old['axis']['origin'][0])*u[0]+(v[1]-old['axis']['origin'][1])*u[1]-s0 for row in rows for v in row)
 stats=dict(id=mode,lengthM=length,widthM=width,maxLocalGradePct=e2['maxLocalGradePct'],maxCrossPct=100*max(abs(q[4]) for q in prof),endTerrainGapMm=residual(rows[-1],2),endPreparedGapMm=residual(rows[-1],3),maxUnclosedGapMm=max(residual(row,3) for row in rows),cutApproxM3=cut,fillApproxM3=fill,estimatedImportM3=fill-cut,maxShoulderSectionPct=100*max(abs(b[3]-a[3])/abs(b[5]-a[5]) for row in rows for a,b in list(zip(row,row[1:]))[:3]+list(zip(row,row[1:]))[-3:]),folds=folds,crossings=crossings,bridgePreparedResidualMm=residual([[v[0],v[1],v[2],v[3],v[4],v[5]] for v in rows[0]],3),minBridgeStationDeltaM=bmargin,roadCrossfallDirection='negative q' if prof[-1][4]>0 else 'positive q' if prof[-1][4]<0 else 'none; along descending profile',endExit='UNKNOWN: terminal edge beyond prepared strip is not yet graded')
 obj=['# EPSG:6676 relative East/Elevation/South, research only','o '+mode+'-prepared']
 for row in rows:
  for e,s,z0,z1,_,_ in row:obj.append(f'v {e:.9f} {z1:.9f} {s:.9f}')
 for index in range((len(rows)-1)*25):
  if index%25==24: continue
  a=index+1;obj.extend([f'f {a} {a+1} {a+25}',f'f {a+25} {a+1} {a+26}'])
 Path(mode+'-prepared.obj').write_text('\n'.join(obj)+'\n')
 return stats,rows,prof
catalog={}; base=[]
for r in old['routes']:
 base.append({k:v for k,v in r.items() if k!='stations'}|{'endPreparedGapMm':None,'maxUnclosedGapMm':None})
for m in modes:
 stats,rows,prof=synth(m); catalog[m]={'metrics':stats,'rows':rows,'profile':prof}
output={'terrainSha256':PIN,'epsg':6676,'originEN':[44862.121277226666,-93478.07235405142],'class':'参考設計・実地採用不可','baseline':base,'candidates':catalog,'rowOrder':['E local','S local','terrain z','prepared z','road z','offset'],'bridge':{'deckJointAbsoluteDesignDifferenceMm':0,'deckOriginal34mmScope':'R12 max terrain/design comparison, not proposed seam','oldR12WoodMinClearanceM':br['metrics']['minWoodM'],'newSolidCollision':'NOT_TESTED (sheet geometry only)','bearing':'UNKNOWN','outfall':'UNKNOWN'}}
Path('R14-East-Study.json').write_text(json.dumps(output,separators=(',',':'),ensure_ascii=False)+'\n')
records=base+[x['metrics'] for x in catalog.values()]
Path('R14-East-Summary.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
with Path('R14-East-Study.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in records for k in r)));w.writeheader();w.writerows(records)

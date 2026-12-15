import json,math
from pathlib import Path
D=json.loads(Path('../grade/R14-East-Study.json').read_text())
def area(a,b,c):
 return abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))*.5
def pos(t):
 v=[]
 for p,q in zip(t,t[1:]+t[:1]):
  if p[-1]>=0:v.append(p)
  if (p[-1]>0 and q[-1]<0) or (p[-1]<0 and q[-1]>0):
   f=p[-1]/(p[-1]-q[-1]);v.append((p[0]+f*(q[0]-p[0]),p[1]+f*(q[1]-p[1]),0))
 return sum(area(v[0],b,c)*(v[0][-1]+b[-1]+c[-1])/3 for b,c in zip(v[1:],v[2:]))
for k,d in D['candidates'].items():
 rows=d['rows'];m=d['metrics']; fill=cut=0
 for a,b in zip(rows,rows[1:]):
  for j in range(len(a)-1):
   for idx in [(a[j],a[j+1],b[j]),(b[j],a[j+1],b[j+1])]:
    fill+=pos([(e,s,p-z) for e,s,z,p,*_ in idx]);cut+=pos([(e,s,z-p) for e,s,z,p,*_ in idx])
 def gap(r,i):return max(abs(v[4]-v[i]) for v in r if abs(v[5])<=m['widthM']/2+1e-8)*1000
 g0,g1,gm=gap(rows[-1],2),gap(rows[-1],3),max(gap(row,3) for row in rows)
 print(k,'exact symbolic clipped fill/cut',fill,cut,'claimed fill/cut',m['fillApproxM3'],m['cutApproxM3'],'end before/after max',g0,g1,gm)

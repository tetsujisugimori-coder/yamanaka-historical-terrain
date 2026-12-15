import json,math,copy
from pathlib import Path
P=Path('../grade')
D=json.loads((P/'R14-East-Study.json').read_text())
B=json.loads(Path('original/Actual-East-Study.json').read_text())
def verify(key,c):
 rows=c['rows']; m=c['metrics']; profile=c['profile']
 assert len(rows)==41 and all(len(r)==25 for r in rows)
 def sign(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
 signs=[v for a,b in zip(rows,rows[1:]) for i in range(24) for v in [sign(a[i],a[i+1],b[i]),sign(b[i],a[i+1],b[i+1])]]
 assert min(signs)*max(signs)>0
 assert all(abs(r[12][4]-pf[3])<1e-8 for r,pf in zip(rows,profile))
 assert abs(max(100*abs(r[21][4]-r[3][4])/math.dist(r[3][:2],r[21][:2]) for r in rows)-m['maxCrossPct'])<1e-7
 assert math.dist([rows[0][12][0],rows[0][12][4],rows[0][12][1]],B['startXYZ'])<1e-8
 verts=[tuple(map(float,l.split()[1:])) for l in (P/(key+'-prepared.obj')).read_text().splitlines() if l.startswith('v ')]
 assert len(verts)==1025
 assert max(math.dist(v,(r[0],r[3],r[1])) for v,r in zip(verts,[r for row in rows for r in row]))<1e-8
for key,k in D['candidates'].items():
 verify(key,k);print(key,'independent signs, sections, 1025 OBJ vertices, start point PASS')
key='E5-MIX'
for name,mutate in [('fold',lambda d:d['rows'][2].reverse()),('slope',lambda d:d['metrics'].__setitem__('maxCrossPct',5)),('zenith', lambda d:d['rows'][0][12].__setitem__(4,1000))]:
 x=copy.deepcopy(D['candidates'][key]);mutate(x)
 try:verify(key,x)
 except AssertionError:print(name,'detected')
 else:raise AssertionError('undetected '+name)

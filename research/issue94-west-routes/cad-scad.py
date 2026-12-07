import json,sys
from pathlib import Path
P=Path(sys.argv[1]); data=json.loads((P/'route-geometry.json').read_text())
def mm(p): return [round((a-b)*1000,5) for a,b in zip(p,[-91,-29,559.7243041992188])]
def mesh(p,q):
 v=[mm(x) for x in p+q]
 f=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
 return 'polyhedron(points='+json.dumps(v,separators=(',',':'))+',faces='+json.dumps(f,separators=(',',':'))+',convexity=2);'
lines=['// EPSG:6676 origin as documented, ENU offsets in millimetres.', '// Paneled reference models; coloured route only, not installed.', 'variant="A"; // [A,B,C,D,E,F]']
for k,v in data.items():
 lines.append(f'if(variant=="{k}"){{')
 for p in v['panels']:
  # Risers have no horizontal area: 4-mm thickness in their own normal direction.
  u=[p[1][i]-p[0][i] for i in range(3)]; w=[p[2][i]-p[0][i] for i in range(3)]
  n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]]
  L=sum(x*x for x in n)**.5
  if L<1e-9:continue
  q=[[p0[i]-.004*n[i]/L for i in range(3)] for p0 in p]
  lines.append('color([0.75,0.51,0.29]) '+mesh(p,q))
 for t,b in v['blocks']:
  lines.append(('color([0.49,0.28,0.13]) ' if k=='B' else 'color([0.57,0.60,0.58]) ')+mesh(t,b))
 lines.append('}')
(P/'Nishinomaru-6-alternatives.scad').write_text('\n'.join(lines)+'\n')


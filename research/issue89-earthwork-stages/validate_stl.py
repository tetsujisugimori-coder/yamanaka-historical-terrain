"""Validate independently triangulated solid volume/manifold edge orientation."""
import re,json,math
from pathlib import Path
from collections import Counter

def inspect_stl(text, target_m3):
    v=[tuple(map(float,r)) for r in re.findall(r'vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)',text)]
    if not v or len(v)%3: raise ValueError('incomplete')
    V=0; edges=Counter()
    for a,b,c in zip(v[::3],v[1::3],v[2::3]):
        if len({a,b,c})<3 or not all(math.isfinite(q) for p in [a,b,c] for q in p):raise ValueError('degenerate')
        for l,r in [(a,b),(b,c),(c,a)]:edges[l,r]+=1
        d=(b[1]*c[2]-b[2]*c[1],b[2]*c[0]-b[0]*c[2],b[0]*c[1]-b[1]*c[0])
        V+=sum(x*y for x,y in zip(a,d))/6e9
    if any(n!=1 or edges[b,a]!=1 for (a,b),n in edges.items()): raise ValueError('not watertight and oriented')
    if abs(V-target_m3)>0.05: raise ValueError('volume mismatch')
    return {'stl_volume_m3':V,'residual_m3':V-target_m3,'triangles':len(v)//3,'paired_closed_edges':len(edges)//2}

if __name__=='__main__':
    data=json.loads(Path('geometry/measurements.json').read_text())
    out={}
    count=0
    for m in data['models']:
        name=m['model']; target=m['bank_excavation_m3']
        contents=Path('geometry',f'{name}.stl').read_text()
        out[name]=inspect_stl(contents,target)
        negate=[(re.sub(r'facet normal.*?endfacet','',contents,count=1,flags=re.S),target),(contents,target/1000)]
        for s,v in negate:
            try:inspect_stl(s,v)
            except ValueError:count+=1
            else:raise ValueError(f'false acceptance: {name}')
    print(json.dumps({'conditions':out,'negative_controls_rejected':count},indent=2))

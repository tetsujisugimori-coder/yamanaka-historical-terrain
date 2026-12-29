"""Synthetic ditch voids; reports exact sliced volumes and meshes (CAD mm).
Run: python earthwork.py, then view *.obj or open generated *.scad in OpenSCAD.
"""
from collections import Counter
from dataclasses import dataclass, replace
import csv, json
from pathlib import Path
from math import isfinite
import sys

@dataclass(frozen=True)
class Site:
    L: float = 20.0
    W: float = 8.0
    D: float = 2.0
    side: float = 1.5
    ribs: tuple = (5.,10.,15.)
    H: float = 0.65
    top: float = 0.35
    base: float = 1.05
    swollen: float = 1.20
    compact: float = 0.90
    use: float = 0.85

raw=Site()
wide=replace(raw,top=1.25,base=1.95)
OPTIONS={'A':(raw,False,False),'B':(raw,True,False),'C':(raw,True,True),'B_wide_stage':(wide,True,False)}

def validate(s):
    assert all(isfinite(x) for x in (s.L,s.W,s.D,s.side,s.H,s.top,s.base,s.swollen,s.compact,s.use,*s.ribs))
    assert s.L>0 and s.D>s.H>0 and s.W>2*s.side>0
    assert 0<s.top<s.base<min(s.L,s.W-2*s.side)
    assert sorted(set(s.ribs))==list(s.ribs) and all(s.base/2<x<s.L-s.base/2 for x in s.ribs)
    assert all(b-a>s.base for a,b in zip(s.ribs,s.ribs[1:]))
    assert s.swollen>=1 and s.compact>0 and 0<=s.use<=1

def area(s,d,T,C,below):
    Wd=s.W-2*s.side*d/s.D
    width=s.top+(s.base-s.top)*(d-(s.D-s.H))/s.H if below else 0.
    occupied=(len(s.ribs)*width*Wd if T else 0)
    if C: occupied+=(s.L-(len(s.ribs)*width if T else 0))*width
    return s.L*Wd-occupied

def analytical(s,T,C):
    validate(s)
    k=s.D-s.H
    # Split exactly at the crest discontinuity; each integrand ≤ quadratic.
    def sim(a,b,flag):
        f=lambda x:area(s,x,T,C,flag)
        return (b-a)*(f(a)+4*f((a+b)/2)+f(b))/6
    return sim(0,k,False)+sim(k,s.D,True)

def depth(s,x,y,T,C):
    d=min(s.D,(s.W/2-abs(y))*s.D/s.side)
    def r(v):
        if v>=s.base/2:return s.D
        return s.D-s.H+s.H*max(0,(2*v-s.top)/(s.base-s.top))
    if T: d=min(d,*(r(abs(x-a)) for a in s.ribs))
    if C: d=min(d,r(abs(y)))
    return max(0,d)

def obj(s,T,C,path,step=.1):
    X=round(s.L/step); Y=round(s.W/step)
    v=[]; faces=[]
    meshvol=0.
    for j in range(Y+1):
        y=s.W*(j/Y-.5)
        for i in range(X+1):
            x=s.L*i/X
            v.append((x,y,-depth(s,x,y,T,C)))
    def id(i,j): return j*(X+1)+i
    for j in range(Y):
        for i in range(X):
            a,b,c,d=id(i,j),id(i+1,j),id(i+1,j+1),id(i,j+1)
            faces.extend(((a,b,c),(a,c,d)))
            meshvol+=-(2*v[a][2]+v[b][2]+2*v[c][2]+v[d][2])*s.W*s.L/(6*X*Y)
    with path.open('w',encoding='ascii') as f:
        f.write('# Synthetic earthwork surface; xyz coordinates in mm, Z=0 datum\n')
        for row in v:f.write('v %.6f %.6f %.6f\n'%tuple(a*1000 for a in row))
        for row in faces:f.write('f %d %d %d\n'%tuple(a+1 for a in row))
    ec=Counter(tuple(sorted((f[i],f[(i+1)%3]))) for f in faces for i in range(3))
    assert max(ec.values())==2 and sum(n==1 for n in ec.values())==2*(X+Y)
    return meshvol,len(v),len(faces)

def scad(s,T,C):
    # OpenSCAD source. Polygon extrusion transformation maps 2D (x,z) to
    # global x,z, with extrusion going along -y. For crosswise profile, same
    # solid rotated around global z by 90 degrees.
    out=f'''// Synthetic excavation void (not a historical or safety model). Units mm.
L={s.L*1000}; W={s.W*1000}; D={s.D*1000}; side={s.side*1000};
H={s.H*1000}; crest={s.top*1000}; toe={s.base*1000};
ribs={list(x*1000 for x in s.ribs)}; eps=1;
module prism(pts,len) {{ rotate([90,0,0]) linear_extrude(height=len,center=true) polygon(pts); }}
module rib(length) {{ prism([[-toe/2,-D-eps],[toe/2,-D-eps],[toe/2,-D],[crest/2,-D+H],[-crest/2,-D+H],[-toe/2,-D]], length); }}
difference() {{
  translate([L/2,0,0]) rotate([0,0,90])
    prism([[-W/2,0],[W/2,0],[W/2-side,-D],[-W/2+side,-D]],L);
'''
    if T: out+='  for (x=ribs) translate([x,0,0]) rib(W+2*eps);\n'
    if C: out+='  translate([L/2,0,0]) rotate([0,0,90]) rib(L+2*eps);\n'
    return out+'}\n'

def run_selftests():
    expect_fail=[replace(raw,W=3.),replace(raw,top=2.),replace(raw,ribs=(4.,4.)),replace(raw,ribs=(4.,4.4)),replace(raw,H=2.1),replace(raw,swollen=float('nan'))]
    for bad in expect_fail:
        try: analytical(bad,True,False)
        except AssertionError: continue
        raise ValueError('false acceptance: '+repr(bad))
    A,B,C,S=(analytical(*OPTIONS[k]) for k in OPTIONS)
    assert A==raw.L*raw.D*(raw.W-raw.side) and A>B>C>S
    assert abs(S+(B-S)-B)<1e-12
    assert abs(depth(raw,raw.ribs[0],0,True,False)-(raw.D-raw.H))<1e-12
    assert depth(raw,0,raw.W/2,True,True)==0 and depth(raw,0,0,False,False)==raw.D
    return len(expect_fail)

def main():
    folder=Path(sys.argv[1] if len(sys.argv)>1 else 'geometry')
    folder.mkdir(parents=True,exist_ok=True)
    nf=run_selftests()
    output=[]
    A=analytical(*OPTIONS['A'])
    for name,(s,T,C) in OPTIONS.items():
        V=analytical(s,T,C)
        measured,nv,nfcs=obj(s,T,C,folder/(name+'.obj'))
        assert abs(measured-V)<0.005*V, (name,measured,V)
        (folder/(name+'.scad')).write_text(scad(s,T,C),encoding='utf-8')
        output.append({'model':name,'bank_excavation_m3':V,'retained_relative_to_A_m3':A-V,'loose_by_assumption_m3':V*s.swollen,'usable_compacted_fill_by_assumption_m3':V*s.use*s.compact,'mesh_integral_m3':measured,'mesh_error_m3':measured-V,'vertices':nv,'faces':nfcs})
    with (folder/'volumes.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=output[0].keys());w.writeheader();w.writerows(output)
    late=output[1]['bank_excavation_m3']-output[-1]['bank_excavation_m3']
    data={'assumptions':vars(raw),'wide_stage':vars(wide),'late_trim_bank_m3':late,'negative_controls_rejected':nf,'models':output}
    (folder/'measurements.json').write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps(data,indent=2))
if __name__=='__main__':main()

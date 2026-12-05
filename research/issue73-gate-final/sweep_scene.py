"""Reconstructed B scene verifier. Run with /usr/bin/python3 (NumPy)."""
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('viewer',type=Path);p.add_argument('output',type=Path);p.add_argument('--terrain',type=Path);p.add_argument('--step',type=float,default=1.0);a=p.parse_args()
assert 0<a.step<=5
sys.path.insert(0,str(a.source/'research/issue73-viewer/measure'))
from mesh_geometry import glb,xyz,hull,clip,area
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cfg=json.loads((a.viewer/'config.json').read_text())
d3=a.terrain or a.viewer/'approach/D3.glb';c3=a.viewer/'defense/C3.glb'
geom=[(n['name'],xyz(t)) for n,v,t in glb(d3)]; ground=geom[0][1]
g=ground[(ground[:,:,0].max(1)>-4)&(ground[:,:,0].min(1)<2.5)&(ground[:,:,1].max(1)>-3.2)&(ground[:,:,1].min(1)<3.2)]
gg=g.min(1),g.max(1)
env=[]
for n,t in geom[1:]:
    if n.startswith('B1'):
        select=t[:,:,0].max(1)<=-3.49999
        env.extend([(n+' / treads and nosings',t[select]),(n+' / apron and transition',t[~select])])
    else:env.append((n,t))
env.extend((n['name'],xyz(t)) for n,v,t in glb(c3))
env=[(n,t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)) for n,t in env if len(t)]
eps=1e-6
def rot(v,d):
    c,s=math.cos(math.radians(d)),math.sin(math.radians(d))
    return v@np.array([[c,s,0],[-s,c,0],[0,0,1]])
def scene(v,dz):return v[:,[1,0,2]]*[1,-1,1]+[-.2,0,dz]
def floor(poly,z):
    poly=np.array(poly);lo=poly.min(0);hi=poly.max(0);mn,mx=gg
    if lo[0]<=-4 or hi[0]>=2.5 or lo[1]<=-3.2 or hi[1]>=3.2:raise ValueError('outside guard')
    ids=np.flatnonzero(np.all((mx[:,:2]>lo)&(mn[:,:2]<hi),axis=1))
    chunks=[q for i in ids if len(q:=clip(list(g[i]),list(poly)))>=3 and area(q)>1e-12]
    cover=sum(area(q) for q in chunks)
    if not chunks or abs(cover-area([(*s,0) for s in poly]))>5e-7:raise ValueError(('terrain coverage',cover,lo,hi))
    q=max((q for chunk in chunks for q in chunk),key=lambda q:q[2])
    return float(z-q[2]),list(map(float,q))
def keep(d,key,gap,member,angle,point=None):
    if key not in d or gap<d[key]['reserve_m']:
        d[key]={'reserve_m':gap,'member':member,'angle_deg':float(angle)}
        if point is not None:d[key]['highest_clipped_point_ENZ_m']=point
out={'provenance':'post-reconnect rerun; not initial evidence bytes','fixed_head':'877675c8ea71a7bdfad5c5ab04971b083fa571a5','fixed_tree':'70870a8037c4ff726f33c9674cf6ab52a456288c','D3_sha256':sha(d3),'C3_sha256':sha(c3),'interval_width_deg':a.step,'numerical_pad_m':eps,'gates':{}}
for mode,piv in [('D4200',1.8),('D2',2.)]:
    pack=cfg['packs'][mode]; defs={r['id']:r for r in pack['catalog']['definitions']}
    dz=json.loads((a.viewer/'proposal/c-fnd.json').read_text())['gates'][mode]['C1']['shift_m']
    verts={};src={}
    for r in pack['poses']['closed']['instances']:
        k=r['id'];d=defs[r['definition_id']]
        if not(k.startswith(('L-','R-')) and (k[2:3] in ('B','R') or k[2:].startswith('pin-'))):continue
        f=a.viewer/'castle'/d['glb']; h=sha(f);assert h==d['glb_sha256'];src[d['glb']]=h
        v=xyz(np.concatenate([v for _,v,_ in glb(f)]));verts[k]=rot(v,90*r['yaw_quarters'])+r['translation_m']
    assert len(verts)==20
    n=math.ceil(90/a.step); cuts=np.linspace(0,90,n+1)
    q=out['gates'][mode]={'terrain':{},'other':{},'glb_sources':src,'moving_parts':list(verts),'seat_shift_m':dz,'moving_part_angle_intervals':20*n}
    for k,v in verts.items():
        sign=1 if k[0]=='L' else -1; pivot=np.array([-sign*piv,.2,0.])
        rad=float(np.linalg.norm((v-pivot)[:,:2],axis=1).max())
        for aa,bb in zip(cuts[:-1],cuts[1:]):
            ang=(aa+bb)/2; pad=rad*math.radians((bb-aa)/2)+eps
            w=scene(rot(v-pivot,ang*sign)+pivot,dz);b0,b1=w.min(0),w.max(0)
            h=np.array(hull(w));corners=np.concatenate([h+pad*np.array(t) for t in ((1,1),(-1,1),(-1,-1),(1,-1))])
            poly=hull(np.c_[corners,np.zeros(len(corners))])
            gap,point=floor(poly,b0[2])
            keep(q['terrain'],{'B':'board','R':'rail','p':'pin'}[k[2]],gap,k,ang,point)
            for f,mn,mx in env:
                gap=np.maximum(0,np.maximum(mn-b1,b0-mx)-[pad,pad,eps])
                keep(q['other'],f,float(np.linalg.norm(gap)),k,ang)
    q['status']='PASS' if min(r['reserve_m'] for sec in ('terrain','other') for r in q[sec].values())>0 else 'UNCERTIFIED'
    q['fault_lift_500_mm_rejected']=q['terrain']['board']['reserve_m']<.5
    print(mode,q['status'],q['terrain'],flush=True)
a.output.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')

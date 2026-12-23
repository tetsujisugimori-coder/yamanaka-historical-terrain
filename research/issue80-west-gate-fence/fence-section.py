"""Orthographic side section of one selected fence, using unchanged D3 sample triangles and supplied fence GLB mesh bounds."""
from pathlib import Path
import numpy as np, math,json,struct,sys
d=Path(sys.argv[1]); out=Path(sys.argv[2])
b=(d/'source/fence.glb').read_bytes();n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n])
raw=json.loads((d/'base/measure/road.json').read_text())
data=np.load(d/'base/measure/surfaces.npz');z=data['D3'];q=raw['grid_pitch_m']
a0=np.array([data['E'].min(),data['N'].min()])
C=json.loads((d/'placements.json').read_text())['variants']['C3']['rows']
tags=[]
def tag(n,ss,**kw):
    kv=' '.join(f'{k.replace("_","-")}="{v}"' for k,v in kw.items())
    tags.append(f'<{n} {kv}>{ss}</{n}>' if ss else f'<{n} {kv}/>')
def bl(a):
    X,Y=(a-a0)/q; i,j=int(X),int(Y);u,v=X-i,Y-j
    A,B,C,D=z[j,i],z[j,i+1],z[j+1,i+1],z[j+1,i]
    return A+(B-A)*u+(C-B)*v if v<=u else A+(C-D)*u+(D-A)*v
out.mkdir(parents=True,exist_ok=True)
for j,row in enumerate(C):
    l0=50; r0=50+6*104; B=277; L=60 # 3m visible height
    X=lambda x:l0+(x+3)*104
    Y=lambda z:B-(z-row['H']+.3)*112
    theta=math.radians(row['yaw_deg']); orig=np.array([row['E'],row['N']])
    section=[(float(t),bl(orig+t*np.array([math.cos(theta),math.sin(theta)]))) for t in np.linspace(-3,3,241)]
    tag('rect',None,width='720',height='340',fill='#16251e')
    for h in [0,.5,1,1.5,2]:
        y=Y(h+row['H']); tag('path',None,d=f'M50 {y:.1f} H674',stroke='#476358',fill='none')
        tag('text',str(h),x=9,y=y+6,fill='#d4e6d7',font_size=13)
    points=[]
    for n in g['nodes']:
        if not n['name'].startswith('U01_'):continue
        for p in g['meshes'][n['mesh']]['primitives']:
            ar=g['accessors'][p['attributes']['POSITION']]
            xmin,ymin,zmin=ar['min'];xmax,ymax,zmax=ar['max']
            tag('rect',None,x=round(X(xmin),2),y=round(Y(ymax+row['H']),2),width=round(X(xmax)-X(xmin),2),height=round(Y(ymin+row['H'])-Y(ymax+row['H']),2),fill='#be8b57',stroke='#efd1a2',stroke_width=.8)
    line=' '.join(f'{X(s):.2f},{Y(h):.2f}' for s,h in section)
    tag('polygon',None,points=line+f' {r0},281 {l0},281',fill='#6a936a',fill_opacity='.48')
    tag('polyline',None,points=line,fill='none',stroke='#a7e7a8',stroke_width=3)
    tag('text', ('北側' if 'North' in row['name'] else '南側')+'木柵 C3：柵芯方向の代表断面',x=50,y=29,fill='#f7ecda',font_size=19)
    for t in [-3,-2,-1,0,1,2,3]:
        x=X(t); tag('text',('+' if t>0 else '')+str(t)+' m',x=x-11,y=303,fill='#d4e6d7',font_size=14)
    tag('text','緑：固定D3地表（柵芯の標本）　茶：供給部材の正投影境界　／　高さは柵基準',x=50,y=325,fill='#c5d9c9',font_size=13)
    (out/f'fence-section-{j+1}.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 340" role="img"><g font-family="sans-serif">'+'\n'.join(tags)+'</g></svg>\n')

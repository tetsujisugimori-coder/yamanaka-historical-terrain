"""Apply the retained PR #68 read-only triangle evaluator to Wave 4 fence candidates."""
import argparse, hashlib,json,subprocess
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('castle',type=Path);p.add_argument('yamanaka',type=Path);p.add_argument('--offset-mm',type=int,default=50)
a=p.parse_args()
def git(*args):return subprocess.check_output(['git','-C',str(a.yamanaka),*args])
ref='a9530c0607881ba44a77f5bb67e3079036675415'
assert git('rev-parse',f'{ref}^{{tree}}').strip().decode()=='e905896ad5ac4a43c4b6d4273bb00c523808a8ff'
code=git('show',f'{ref}:research/west-gate-d2-offline/measure.py').decode()
# Reuse source-defined GLB, clipping and surface-picking routines only, not the D2 entry point.
ns=dict(Y=a.yamanaka,load=lambda p:json.loads(p.read_text()))
exec(code[:code.index('\nY=')]+code[code.index('\ndef local_matrix'):code.index('\ncatalog=')],ns)
glb=a.castle/'cad/stage2c/generated/B0/assembly.glb'
assert hashlib.sha256(glb.read_bytes()).hexdigest()=='0a64c2ab5629e43d61b7f3ae719d532bc69322f57b0050af56fe393bb1f5a0cc'
f={n['name']:ns['xyz'](v) for n,v,_ in ns['glb'](glb) if n['name'].startswith('U01_Post_')}
assert len(f)==5
source_terra={m:dict(sha256=hashlib.sha256((a.yamanaka/f'public/data/{m}.glb').read_bytes()).hexdigest()) for m in ns['assets']}
results=[]
for gate,cp in [('D2',2.3),('D4200',2.1)]:
    for side,sign in [('L',-1),('R',1)]:
        x=sign*(cp+.15+a.offset_mm/1000+2.475)
        for id,v in f.items():
            world=v[:,[1,0,2]]*np.array([1,-1,1])+np.array([-191,-35-x,ns['H']])
            for map_id,tri,labels in [('A',ns['current'],ns['an']),('C',ns['terrain'],ns['tn'])]:
                value=ns['clipped_report'](world,tri,labels)
                results.append(dict(gate=gate,side=side,post=id,ground=map_id,**value))
print(json.dumps(dict(scope='mesh triangle/weight footprint extrema, fixed gate support height, no cut/fill, no physics',source=source_terra,offset_mm=a.offset_mm,results=results),ensure_ascii=False,indent=2))

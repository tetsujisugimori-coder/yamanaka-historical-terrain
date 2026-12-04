"""Compress the vetted site overlay into machine-readable web data; original terrain files untouched."""
import json,sys,hashlib,shutil
from pathlib import Path
import numpy as np
src,gate,timber,out=map(Path,sys.argv[1:5])
p=json.loads((src/'placement.json').read_text());q=p['adopted']['model'];x0,y0=q['e_m'],q['n_m']
a=np.load(src/'terrain.npz');x,y,aZ,cZ=a['x'],a['y'],a['z_a'],a['z']
assert np.isfinite(aZ).all() and np.isfinite(cZ).all()
mode={}
# P0 original triangular C is bilinear along this particular patch (height varies with N only).
ix=np.argmin(abs(x-x0));iy=np.argmin(abs(y-y0))
gx=x0+np.arange(-2.4,2.401,.10);gy=y0+np.arange(-2.4,2.401,.10); U,V=np.meshgrid(gx,gy)
from scipy.interpolate import RegularGridInterpolator
f=RegularGridInterpolator((y,x),cZ)
z=f(np.stack([V,U],-1));w=np.minimum(1,np.maximum(0,(2.4-np.maximum(abs(U-x0),abs(V-y0)))/.70))
for k,r in q['comparison'].items():
 level=r['level_m'] if r['level_m'] is not None else q['base_height_m']
 znew=z+w*(level-z) if k!='F4' else z
 mode[k]=dict(elevation=level,cut=r['cut_m3'],fill=r['fill_m3'],area=r['changed_m2'],maxCut=r['max_cut_m'],maxFill=r['max_fill_m'],
              feet=[[s['e_m'],s['n_m'],s['proxy_bottom_m'],s['contact_width_m']]for s in q['supports']],
              z=znew.round(5).tolist(),delta=np.sign(znew-z).astype(int).tolist(),
              profile=dict(x=gy.tolist(),z0=z[:,len(gx)//2].tolist(),z1=znew[:,len(gx)//2].tolist()))
g=p['gate_connection']
data=dict(center=[x0,y0],adoptElevation=q['base_height_m'],path=[row[:3] for row in g['profile_ENH_s_m']],stairs=g['stairs'],regional=dict(x=x.tolist(),y=y.tolist(),A=aZ.round(5).tolist(),C=cZ.round(5).tolist()),local=dict(x=gx.tolist(),y=gy.tolist()),modes=mode)
out.mkdir(exist_ok=True,parents=True)
(out/'scene-data.json').write_text(json.dumps(data,separators=(',',':')))
files={'D3':gate/'approach/D3.glb','C3':gate/'defense/C3.glb','tower':timber/'roof-one.glb','roof':timber/'roof-shape-proxy.glb'}
assert all(f.exists() for f in files.values())
h={k:hashlib.sha256(f.read_bytes()).hexdigest() for k,f in files.items()}; (out/'assets.json').write_text(json.dumps(h,separators=(',',':')))
for k in ['tower','roof']:shutil.copy2(files[k],out/files[k].name)
for n in ['tower.mjs','tower.css','index.html']:shutil.copy2(Path(__file__).parent/n,out/n)

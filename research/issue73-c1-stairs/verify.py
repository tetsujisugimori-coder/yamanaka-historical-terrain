"""Re-read the derivative and assets; report only assertions with concrete scope."""
import json, math, hashlib,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'issue73-viewer/measure'))
from mesh_geometry import glb,xyz
src,gen=map(Path,sys.argv[1:3])
old=json.loads((src/'config.json').read_text())
j=json.loads((gen/'stairs.json').read_text())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def triangles(file):return np.concatenate([xyz(t) for _,_,t in glb(file)])
def verify_source(path,sha):
 assert digest(path)==sha, f'changed asset {path}'
def rot(p,a):
 a=math.radians(a)
 return p@np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]])
gates={}
for k,axis in [('D2',2),('D4200',1.8)]:
 p=old['packs'][k];defs={d['id']:d for d in p['catalog']['definitions']};boxes=[]
 xmin=math.inf; all_min=math.inf; rad=0; angle_n=0
 for i in p['poses']['closed']['instances']:
  d=defs[i['definition_id']];file=src/'castle'/d['glb'];verify_source(file,d['glb_sha256'])
  pts=rot(triangles(file).reshape(-1,3),90*i['yaw_quarters'])+i['translation_m']
  name=i['id']; turn=name.startswith(('L-','R-')) and (name[2] in 'BR' or name[2:].startswith('pin-'))
  sign=1 if name.startswith('L') else -1; pivot=np.array([-sign*axis,.2,0])
  if turn:
   r=float(np.linalg.norm((pts-pivot)[:,:2],axis=1).max());rad=max(rad,r)
   snapshots=[rot(pts-pivot,sign*a)+pivot for a in range(0,91,5)]; angle_n+=len(snapshots)
   xmin=min(xmin,*[float(s[:,1].min()-.2) for s in snapshots])
  else:snapshots=[pts]
  all_min=min(all_min,*[float(s[:,1].min()-.2) for s in snapshots])
 # each material point moves at most r * nearest angular gap; conservative
 # exact swept envelope along E for the new stair solids only.
 gap=rad*math.radians(2.5)
 bound=all_min-gap
 gates[k]={'sampled_minE_m':all_min,'moving_sample_cases':angle_n,'radius_m':rad,
      'maximum_between_sample_displacement_m':gap,'all_parts_west_bound_m':bound}
 assert min(bound-min(i['rows'][-1][1],-3.5) for i in j['designs'].values())>0
 assert not bound-0>0 # shifted stair ending at the gate fails the envelope separation check
g0=triangles(src/'proposal/C1.glb')
rows={}
for k,d in j['designs'].items():
 f=gen/(k+'.glb');verify_source(f,d['asset']['sha256'])
 obs=list(glb(f));ground=xyz(obs[0][2])
 assert np.allclose(g0[:,:,:2],ground[:,:,:2])
 assert np.max(ground[:,:,2]-g0[:,:,2])<=1e-7
 assert np.array_equal(g0[g0[:,:,0].min(1)>=-3.25],ground[ground[:,:,0].min(1)>=-3.25])
 assert len(obs)-1==d['count']
 prev_h=d['high_low_m'][1]-548.66; prev_end=d['rows'][0][0]
 for i,(a,b,c,e,h) in enumerate(d['rows']):
  assert abs(a-prev_end)<1e-7 and abs((h-prev_h)*1000-d['riser_mm'])<1e-5
  got=xyz(obs[i+1][2]).reshape(-1,3)
  np.testing.assert_allclose(got.max(0),[b,e,h],rtol=0,atol=1e-6)
  np.testing.assert_allclose(got.min(0),[a,c,h-.22],rtol=0,atol=1e-6)
  prev_end=b;prev_h=h
 rows[k]={'positive_test':'PASS: rear terrain unchanged, tread solids at design extents', 'path':'HOLD', 'new_stair_gate_sweep_gap_lower_bound_mm':{m:1000*(v['all_parts_west_bound_m']-prev_end) for m,v in gates.items()}}
print(json.dumps({'gates':gates,'candidate_checks':rows,'south_drain':'NOT_TESTED','human_path':'NOT_TESTED','structural_safety':'UNKNOWN'},indent=2))

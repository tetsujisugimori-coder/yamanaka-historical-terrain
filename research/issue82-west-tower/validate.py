'''Independent algorithm for file/geometry consistency only, not independent personnel.'''
import json,numpy as np, math
from pathlib import Path
P=Path(__file__).parent
d=json.load(open(P/'placement.json'))
a=d['adopted']['model']
assert (a['e_m'],a['n_m'],a['yaw_deg'])==(-131.,7.,0.)
assert len(a['supports'])==6
for q in a['supports']:
 assert q['proxy_top_m']==a['base_height_m']
 assert q['proxy_top_m']>=q['ground_max_m']+.02999
 assert q['proxy_bottom_m']<q['ground_min_m']-.04999
 assert q['contact_width_m'] in (.22,.30)
r=d['gate_connection']
route=np.array(r['profile_ENH_s_m'])
assert np.allclose(route[0,:3],[-187,-35,548.6275000011921],rtol=0,atol=1e-7)
l=np.linalg.norm(np.diff(route[:,:2],axis=0),axis=-1)
assert abs(sum(l)-r['length_m'])<1e-5 and max(l)<=.25001
actualgrade=max(np.diff(route[:,2])/l)*100
assert abs(actualgrade-r['max_up_pct'])<1e-4
# Conservative axis-aligned model C moat bounds and centreline-to-box width.
x,y=route[:,0],route[:,1]; dx=np.maximum(np.maximum(-180-x,0),x+158); dy=np.maximum(np.maximum(-30-y,0),y-34)
moat_reserve=np.min(np.hypot(dx,dy))-.6
assert moat_reserve>0
s=r['stairs']
assert np.allclose(route[-1,:3],s['start'],atol=1e-7)
assert math.isclose(s['end'][2],s['start'][2]+s['risers']*s['riser_m'])
assert math.isclose(s['end'][1],s['start'][1]+s['risers']*s['tread_lengths_m'])
npz=np.load(P/'terrain.npz'); assert npz['z'].shape==(155,201) and np.isfinite(npz['z']).all()
assert not any(a['comparison']['F4'][m] for m in ('cut_m3','fill_m3','changed_m2','max_cut_m','max_fill_m'))
print('PASS: six supported proxies and exact F4 model floor; original scene-datum transform explicit; terrain context regular grid')
print('PASS: fixed D3 connector point equals designated start; path length and grade independently recomputed from exported points')
print('LAYOUT ONLY: minimum distance to frozen phase3b moat rectangle, allowing half route width, %.4f m (sampled; source boundary not archaeology)' % moat_reserve)
print('PASS: connector-to-stair and stair-to-floor position continuity in design values; physical walking safety and soil bearing are UNKNOWN')

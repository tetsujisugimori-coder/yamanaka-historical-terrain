"""Verify approach numerical/GLB provenance and finite modeled clearances."""
import json,sys,math
from pathlib import Path
import numpy as np
from surfaces import YY
from mesh_geometry import clip,area
from surfaces import glb,xyz,digest,H0
from generate import grade_segment,miters,polygon,glb_bounds,triangles

def reject(ok,label):
    if not ok:raise ValueError(label)
def rows(j):return [ (np.array(u[1:3]),np.array(v[1:3]),u[3]-H0,v[3]-H0,u[4]) for u,v in zip(j['route'][::2],j['route'][1::2])]
def route_check(j):
    r=rows(j);width=j['width_m']/2; m=miters(r)
    reject(width>=.6,'narrow route')
    reject(all(np.allclose(a[1],b[0],rtol=0,atol=1e-6) for a,b in zip(r,r[1:])),'disconnected route')
    reject(all(abs(a[3]-b[2])<(.195 if 'stair' in a[4] or 'stair' in b[4] else .001) for a,b in zip(r,r[1:])),'unintended discontinuity')
    polys=[list(polygon(s,m[i],m[i+1],width)) for i,s in enumerate(r)]
    def convex(q):
        edges=np.roll(q,-1,axis=0)-q; nxt=np.roll(edges,-1,axis=0);return np.min(edges[:,0]*nxt[:,1]-edges[:,1]*nxt[:,0])>1e-8
    reject(all(convex(np.array(p)) and area(p)>0 for p in polys),'folding footprint')
    reject(all(area(clip(a,b))<1e-7 for i,a in enumerate(polys) for b in polys[i+1:]),'lapping deck footprints')
    reject(j['outside_tread_max_sampled_terrain_protrusion_mm']<1.,'terrain protrusion')
    reject(j['outside_seat_max_sampled_gap_mm']<1.,'sampled tread undercut')
    reject(j['max_ramp_grade_pct']<15.,'design ramp grade')
    return r
def opening(p74,p77,g,gen):
    from generate import AX,AY
    from scipy.interpolate import RegularGridInterpolator
    cfg=json.loads((p74/'config.json').read_text())
    cfnd=json.loads((p77/'proposal/c-fnd.json').read_text())
    # Surface values at every vertex untouched across protected gate region;
    # hence the prior piecewise linear terrain is unchanged there exactly.
    a=np.load(gen/'surfaces.npz'); x,y=a['E'],a['N']
    left_changed=float(x[np.abs(a['R5']-a['C1'])>1.e-7].max())
    reject(left_changed<=-2.125,'new grading within protected region')
    # Triangles can span an extra pitch beyond any edited node.
    upper_x=left_changed+.125
    bb=glb_bounds(p74); nom=[]
    for mode,axis in [('D4200',1.8),('D2',2.)]:
        p=cfg['packs'][mode];defs={v['id']:v for v in p['catalog']['definitions']}
        assets={}; shift=cfnd['gates'][mode]['C1']['shift_m']
        for row in p['poses']['both']['instances']:
            d=defs[row['definition_id']]
            path=p74/'castle'/d['glb']; reject(digest(path)['sha256']==d['glb_sha256'],'source gate asset SHA')
            pos=np.concatenate([xyz(v) for _,v,_ in glb(path)])
            a=math.radians(90*row['yaw_quarters'])
            rot=np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]])
            w=(pos@rot+row['translation_m'])[:,[1,0,2]]*np.array([1,-1,1])+np.array([-.2,0,shift])
            assets[row['id']]=(w.min(0),w.max(0))
        corridor=(float(-.3),.3)
        # Conservative AABB envelope: open leafs/support left/right are out
        # of the 0.60m wide person strip; overhead beam remains above envelope.
        human_top=.18+1.8  # worst local nominal walk height plus stature
        open_overlap=[]
        min_headroom=math.inf
        for key,(lo,hi) in assets.items():
            if hi[1]>corridor[0] and lo[1]<corridor[1] and hi[0]>-2.125 and lo[0]<4:
                min_headroom=min(min_headroom,float(lo[2]-human_top))
                if lo[2]<human_top and hi[2]>-.35:open_overlap.append(key)
        reject(not open_overlap,'blocked open-gate body envelope '+mode+str(open_overlap))
        reject(bb[mode]['moving_e_lower_bound_m']>upper_x,'altered ground enters swept envelope')
        reject(g['new_deck_moving_separation_m'][mode]>.70,'stairs overlap moving envelope')
        nom.append(dict(mode=mode,axis_half_spacing_m=axis,body_width_m=.6,body_height_m=1.8,minimum_overhead_reserve_m=min_headroom,changed_ground_x_bound_m=upper_x,
                        all_angle_east_west_terrain_separation_m=bb[mode]['moving_e_lower_bound_m']-upper_x,
                        last_fixed_C1_pose_leaf_metrics=cfnd['gates'][mode]['C1']['finite_poses']))
    return nom

def main():
    p74,p77,gen=map(Path,sys.argv[1:4])
    j=json.loads((gen/'approach.json').read_text()); z=j['options'][j['selected']]
    route=route_check(z); cs=[]
    from copy import deepcopy
    for what,mutate in [
             ('raise_unintended_riser',lambda x:x['route'][10].__setitem__(3,x['route'][10][3]+.25)),
             ('route_disconnection',lambda x:x['route'][7].__setitem__(1,x['route'][7][1]+.33)),
             ('terrain_protrusion',lambda x:x.__setitem__('outside_tread_max_sampled_terrain_protrusion_mm',10.)),
             ('body_corridor_too_narrow',lambda x:x.__setitem__('width_m',.4))]:
        m=deepcopy(z);mutate(m)
        try:route_check(m)
        except ValueError:cs.append(what);continue
        raise ValueError('negative accepted '+what)
    for k,d in j['options'].items():
        p=gen/(k+'.glb');reject(digest(p)==d['model'],'model digest')
        ob=glb(p);reject(len(ob)==(4 if k=='R5' else 3),'meshes missing')
        grids=np.load(gen/'surfaces.npz')
        np.testing.assert_allclose(xyz(ob[0][2]),triangles(grids[k]),rtol=0,atol=1e-6)
    dr=z['drain_ENZ'];reject(all(b[2]<a[2] for a,b in zip(dr,dr[1:])),'drain grade')
    receipt={'verified_R5_faces_and_centerline':len(route),'negatives':cs,'published_parts':opening(p74,p77,z,gen),
             'limits':'Station + finite sampled tread support; AABB upright body only at open gate. No gait, shock, construction, hydrology, no continuous terrain clearance from existing C1 asserted.'}
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':main()

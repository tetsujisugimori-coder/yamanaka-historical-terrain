"""Check finite independent inputs plus exact 2D clipped triangle footprint for new construction."""
import copy, json, math, sys
from pathlib import Path
import numpy as np
from generate import Q,H0,old,glb,xyz,digest,table,at,interp,YY
from mesh_geometry import clip,area

def require(ok,name):
    if not ok:raise ValueError(name)
def check(route):
    r=table(route);lengths=np.array([np.linalg.norm(t-s) for s,t,*_ in r])
    require(np.isfinite(lengths).all() and lengths.min()>.01,'degenerate row');
    require(route['width_m']>=1.50,'narrower than declared 1.50 m')
    require(abs(lengths.sum()-route['length_m'])<1e-6,'length mismatch')
    for i,(u,v) in enumerate(zip(r,r[1:])):
        require(np.max(np.abs(u[1]-v[0]))<1e-7,'plan seam open')
        require(abs(u[3]-v[2])<(.194 if 'stair' in u[4] or 'stair' in v[4] else .001),'unintended height discontinuity')
    n=next(i for i,a in enumerate(r) if not a[4].startswith('extension'))
    require(abs(lengths[:n].sum()-route['extension_length_m'])<1e-6,'extension length mismatch')
    require(max(abs(b-a)/d for (_,_,a,b,k),d in zip(r[:n],lengths[:n]) if 'stair' not in k)<=.150001,'grade beyond design comparison limit')
    return r,n
def exact_surface(X,Y,Z,rows,n,width):
    mm=old.miters(rows); max_above=-math.inf; bottom_gap=-math.inf; active=0; min_cover=math.inf
    for i,seg in enumerate(rows[:n]):
        s,t,a,b,_=seg;d=t-s
        deck=old.polygon(seg,mm[i],mm[i+1],width)
        west,south=deck.min(0);east,north=deck.max(0);x0,y0=X[0,0],Y[0,0]
        ii=np.arange(max(0,math.floor((west-x0)/Q)),min(X.shape[1]-1,math.ceil((east-x0)/Q)))
        jj=np.arange(max(0,math.floor((south-y0)/Q)),min(Y.shape[0]-1,math.ceil((north-y0)/Q)))
        cov=0
        for j in jj:
            for i0 in ii:
                u,v=X[j,i0],Y[j,i0]
                tiles=np.array([[u,v,Z[j,i0]],[u+Q,v,Z[j,i0+1]],[u+Q,v+Q,Z[j+1,i0+1]],[u,v+Q,Z[j+1,i0]]])
                for aa in [[0,1,2],[0,2,3]]:
                    out=np.asarray(clip(list(tiles[aa]),list(deck)))
                    if len(out)<3:continue
                    cov+=area(out)
                    h=a+(b-a)*np.clip(((out[:,:2]-s)@d)/(d@d),0,1)
                    max_above=max(max_above,float(np.max(out[:,2]-h)))
                    bottom_gap=max(bottom_gap,float(np.max(h-.38-out[:,2])))
                    active+=1
        min_cover=min(min_cover,cov/area(deck))
    return dict(mesh_clipped_sections=n,intersection_polygons=active,minimum_footprint_coverage=min_cover,
                max_terrain_over_deck_mm=1000*max_above,max_support_gap_mm=1000*bottom_gap)
def main(p,m,g):
    j=json.loads((g/'road.json').read_text()); a=np.load(g/'surfaces.npz'); original=np.load(m/'surfaces.npz')
    X,Y=a['E'],a['N']; B=a['Reference']
    assert j['fixed_R5_GLB']==digest(p/'approach/R5.glb');assert j['fixed_R5_surface']==digest(m/'surfaces.npz')
    k=j['selected'];t=j['options'][k];r,n=check(t)
    report={}
    for name,row in j['options'].items():
        if 'model' not in row:continue
        require(digest(g/(name+'.glb'))==row['model'],'model digest')
        z=a[name]; edited=np.abs(z-B)>1e-9
        require(float(X[edited].max()+Q)<-2.125,'edits enter protected gate area')
        mask=(X>=-18)&(X<=8)&(Y>=-12)&(Y<=10)
        same=(X>=-2.125)&mask
        for grid in [B,z]:
            require(np.max(np.abs(grid[same]-at(interp(original['E'],original['N'],original['R5']),np.c_[X[same],Y[same]])))<1e-10,'protected gate differs')
        ob=glb(g/(name+'.glb')); pb=glb(p/'approach/R5.glb')
        require(all(np.array_equal(a0[2],b0[2]) for a0,b0 in zip(ob[1:4],pb[1:4])),'copied R5 feature triangles altered')
        old.X,old.Y,old.PITCH=X,Y,Q
        expected=old.triangles(z)
        np.testing.assert_allclose(xyz(ob[0][2]),expected,rtol=0,atol=1e-6)
        vcalc=old.volume(B,z)
        require(max(abs(row['soil'][k]-v) for k,v in vcalc.items())<1e-8,'earthwork mismatch')
        if name==k:
            report.update(exact_surface(X,Y,z,r,n,t['width_m']/2))
            require(report['minimum_footprint_coverage']>1-1e-6,'terrain clip coverage')
    base=json.loads((p/'approach/approach.json').read_text())['options']['R5']
    inherited=table(base)
    require(all(np.allclose(u[0],v[0],rtol=0,atol=1e-8) and np.allclose(u[1],v[1],rtol=0,atol=1e-8) and abs(u[2]-v[2])+abs(u[3]-v[3])<1e-8 for u,v in zip(r[n:],inherited)),'R5 centerline mismatch')
    root=np.array(j['road_source']['point_EN_m'])
    require(np.linalg.norm(root-r[0][0])<1e-8,'T1 tie position')
    prim=at(interp(X,Y,a['A']),root).item()
    require(abs(r[0][2]-prim)<1e-7,'no reference point tie')
    assert all(float(v)>0 for v in t['continuous_new_deck_to_gate_east_west_separation_m'].values())
    neg=[]
    for what,edit in [
        ('route_plan_gap',lambda v:v['route'][2].__setitem__(2,v['route'][2][2]+.2)),
        ('route_step_25cm',lambda v:v['route'][2].__setitem__(3,v['route'][2][3]+.25)),
        ('width_loss',lambda v:v.__setitem__('width_m',.55)),
        ('plan_distance_incorrect',lambda v:v.__setitem__('length_m',1.)),
    ]:
        w=copy.deepcopy(t);edit(w)
        try:check(w)
        except ValueError:neg.append(what);continue
        raise ValueError('negative accepted '+what)
    # Synthetic center earthen protrusion and unsupported tread below.
    nz=a[k].copy();mid=(r[2][0]+r[2][1])/2;ci=np.argmin(abs(X[0]-mid[0]));cj=np.argmin(abs(Y[:,0]-mid[1]))
    nz[cj,ci]=r[2][2]+.35
    fault=exact_surface(X,Y,nz,r,4,.75)['max_terrain_over_deck_mm']
    require(fault>250,'protrusion fault not detected');neg.append('terrain_center_spike')
    print(json.dumps({**report,'negatives':neg,'all_reference_segments':len(r),'P3_endpoint_Z_gap_mm':(r[n][2]-r[n-1][3])*1000,
                      'T1_reference_point_Z_difference_mm':(r[0][2]-prim)*1000,
                      'fixed_originals_unchanged':True,'gate_new_work_separation_m':t['continuous_new_deck_to_gate_east_west_separation_m'],
                      'limits':'One digitized modern road tie point and reference surface only; gate open human AABB prior PR78, no new field clearance/slope safety claim.'},indent=2))
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))

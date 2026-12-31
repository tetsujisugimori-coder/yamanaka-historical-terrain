"""Build isolated continuous exterior-to-interior approach model, E/N/Z metres."""
import argparse, json, math, struct
from pathlib import Path
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from surfaces import E0,N0,H0,PITCH,YY,dem,terrain,locked,digest,glb,xyz,sample

EXPECTED_C1='acc376f240361eb45f27f5929c0e3afabb2e4ee07a0e6ddee19afdf3238e920c'
EXPECTED_B1='081ce9e4f5e978448987c60efa8d95cf6c168b8174e5266dfe10bf205d5040c8'
EXPECTED_DEM='4da1dea8ef87e7bb0dbeb3a0edbf9959f2e93b5753343bb9224eee44bd10c850'
PARENT='e4fd0f498c32d2f83df9b9834110fbc43f5f9846'
TREE='681e0fe24dbaa50ad07586e20905d78a5f07124d'
AX=np.arange(-18.,8.0001,PITCH); AY=np.arange(-12.,10.0001,PITCH)
X,Y=np.meshgrid(AX,AY)
def major(z):
    return RegularGridInterpolator((AY,AX),z, bounds_error=True)
def at(inter,x,y):
    return inter((y,x)).item()
def triangles(z):
    a=np.stack([X,Y,z],axis=2)
    p,q,r,s=a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]
    ts=np.concatenate([np.stack([p,q,r],2).reshape(-1,3,3),np.stack([p,r,s],2).reshape(-1,3,3)])
    return ts[np.isfinite(ts).all(axis=(1,2))]
def volume(base,target):
    signed=triangles(target-base)[:,:,2]
    def integral(zz):
        pos=(zz>0).sum(1); total=float(zz[pos==3].mean(1).sum())
        for hi,a,b in np.sort(zz[pos==1],1)[:,::-1]: total+=hi**3/(3*(hi-a)*(hi-b))
        for a,b,c in np.sort(zz[pos==2],1): total+=(a+b+c)/3-a**3/(3*(a-b)*(a-c))
        return total*PITCH**2/2
    return dict(cut_m3=integral(-signed),fill_m3=integral(signed),
                area_m2=float((np.abs(signed).max(1)>1.e-7).sum()*PITCH**2/2),
                max_cut_m=float(np.maximum(-signed,0).max()),max_fill_m=float(np.maximum(signed,0).max()))
def grade_segment(w,h,steps,kind):
    w=np.asarray(w); d=w[1]-w[0]
    n=steps or 1
    sta=[]
    for i in range(n):
        a,b=i/n,(i+1)/n
        s=w[0]+a*d;t=w[0]+b*d
        ya=h[0]+(h[1]-h[0])*a;yb=h[0]+(h[1]-h[0])*b
        # ascending riser at leading edge, descending riser at trailing edge.
        if steps: ya=yb=max(ya,yb)
        sta.append((s,t,ya,yb,kind))
    return sta
def geom(name,arrays,out):
    allbytes=bytearray(); views=[]; acc=[]; meshes=[];nodes=[];colors=[]
    for label,col,tri in arrays:
        coords=(tri[:,:,[0,2,1]]*np.array([1,1,-1])).reshape(-1,3).astype('<f4')
        if not len(coords): continue
        i=len(views); byte=coords.tobytes()
        views.append({'buffer':0,'byteOffset':len(allbytes),'byteLength':len(byte)})
        allbytes.extend(byte)
        acc.append({'bufferView':i,'componentType':5126,'count':len(coords),'type':'VEC3','min':coords.min(0).tolist(),'max':coords.max(0).tolist()})
        meshes.append({'primitives':[{'attributes':{'POSITION':i},'material':i}]}); nodes.append({'name':label,'mesh':i})
        colors.append({'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':col+[1.],'metallicFactor':0,'roughnessFactor':1}})
    d={'asset':{'version':'2.0','generator':'West approach isolated research'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,
       'meshes':meshes,'materials':colors,'buffers':[{'byteLength':len(allbytes)}],'bufferViews':views,'accessors':acc}
    h=json.dumps(d,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
    p=out/(name+'.glb');p.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(h)+len(allbytes)+28,len(h),0x4e4f534a)+h+struct.pack('<II',len(allbytes),0x4e4942)+allbytes)
    re=glb(p); assert len(re)==len(nodes)
    assert all(np.isfinite(x[2]).all() for x in re)
    return digest(p)
def perp(v): return np.array([-v[1],v[0]])
def miters(steps):
    a=[(t-s)/np.linalg.norm(t-s) for s,t,*_ in steps]
    a=[a[0],*a,a[-1]]
    return [(perp(u)+perp(v))/(1+u@v) for u,v in zip(a,a[1:])]
def polygon(seg, begin,end,width):
    s,t,*_=seg
    return np.asarray([s-begin*width,t-end*width,t+end*width,s+begin*width])
def deck(seg, m,n,w):
    _,_,za,zb,_=seg
    xy=polygon(seg,m,n,w)
    p=np.c_[xy,[za,zb,zb,za]]
    q=p.copy();q[:,2]-=.38
    v=np.vstack([p,q])
    return v[[[0,1,2],[0,2,3],[4,6,5],[4,7,6],[0,4,5],[0,5,1],[1,5,6],[1,6,2],[2,6,7],[2,7,3],[3,7,4],[3,4,0]]]
def interval_grade(steps):
    return [float((b-a)/np.linalg.norm(q-p)) for p,q,a,b,k in steps if 'stair' not in k]
def project(seg,m,n,gx,gy,width):
    s,t,za,zb,_=seg
    delta=t-s; norm=float(delta@delta)
    xp,yp=gx-s[0],gy-s[1]
    r=(xp*delta[0]+yp*delta[1])/norm
    z=za+(zb-za)*np.clip(r,0,1)
    xx,yy=gx-(s[0]+np.clip(r,0,1)*delta[0]),gy-(s[1]+np.clip(r,0,1)*delta[1])
    c=polygon(seg,m,n,width)
    signed=np.ones(gx.shape,dtype=bool)
    for a,b in zip(c,np.roll(c,-1,axis=0)):
        d=b-a
        signed &= (d[0]*(gy-a[1])-d[1]*(gx-a[0])) >=-1e-9
    return np.sqrt(xx**2+yy**2),z,signed
def glb_bounds(pr74):
    cfg=json.loads((pr74/'config.json').read_text()); res={}
    def rot(p,a):
        a=np.radians(a);return p@np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    for name,axis in [('D4200',1.8),('D2',2.)]:
        pack=cfg['packs'][name]; defs={d['id']:d for d in pack['catalog']['definitions']}
        gate={}
        for v in pack['poses']['closed']['instances']:
            d=defs[v['definition_id']]; raw=pr74/'castle'/d['glb']
            if digest(raw)['sha256']!=d['glb_sha256']:raise ValueError('gate hash '+d['id'])
            vertices=np.concatenate([xyz(v) for _,v,_ in glb(raw)])
            gate[v['id']]=rot(vertices,v['yaw_quarters']*90)+v['translation_m']
        sweep=[]
        static=[]
        for k,v in gate.items():
            if k.startswith(('L-','R-')) and (k[2] in 'BR' or k[2:].startswith('pin-')):
                sign=1 if k[0]=='L' else -1
                p=v-np.array([-sign*axis,.2,0]); sweep.append(-np.max(np.hypot(p[:,0],p[:,1])))
            else:
                static.append((k,[v[:,1].min()-.2,-v[:,0].max(),v[:,2].min()],[v[:,1].max()-.2,-v[:,0].min(),v[:,2].max()]))
        # Rotation radius is conservative over all angles, even outside 0–90.
        res[name]={'moving_e_lower_bound_m':float(min(sweep)),'static_closed_bounds_m':static}
    return res
def diagnostics(A,C,C1,B1):
    a=major(A); c=major(C); f=major(C1); b=major(B1)
    endpoint=lambda v: [H0+at(v,x,0) for x in (-8.,-7.)]
    res={name:endpoint(v) for name,v in [('DEM1A',a),('existing_C',c),('C1',f),('B1_terrain',b)]}
    return {k:{'west_e_minus8_m':q[0],'east_e_minus7_m':q[1],'outward_west_delta_m':q[0]-q[1],'eastward_grade_pct':(q[1]-q[0])*100} for k,q in res.items()}

def main():
    ap=argparse.ArgumentParser()
    for a in ['prior74','prior77','output']:ap.add_argument(a,type=Path)
    args=ap.parse_args(); p74,p77,out=args.prior74,args.prior77,args.output
    out.mkdir()
    model=json.loads((p77/'stairs/stairs.json').read_text())['designs']['B1']
    if model['asset']['sha256']!=EXPECTED_B1: raise ValueError('wrong parent B1 digest')
    for path,sha in [(p77/'proposal/C1.glb',EXPECTED_C1),(p77/'stairs/B1.glb',EXPECTED_B1),(YY/'production/gis/castle-dem-1m.tif',EXPECTED_DEM)]:
        if digest(path)['sha256']!=sha: raise ValueError('fixed input digest '+str(path))
    A=dem(X,Y); C=terrain(p74,X,Y,'C')
    # No extrapolation, and no mix of present-day DEM with historic hypotheses.
    if np.count_nonzero(np.isnan(C)):
        raise ValueError(f'unsupported C coverage: {np.isnan(C).sum()}')
    reg=np.abs(X)<=8.000001; reg&=np.abs(Y)<=8.000001
    def inherit(path):
        t=xyz(glb(path)[0][2]); orig=sample(t,X[reg],Y[reg])
        if not np.isfinite(orig).all(): raise ValueError('local terrain coverage')
        result=C.copy();result[reg]=orig
        return result
    C1=inherit(p77/'proposal/C1.glb')
    B1=inherit(p77/'stairs/B1.glb')
    fixed_treads=[xyz(tr) for ob,_,tr in glb(p77/'stairs/B1.glb') if ob['name'].startswith('tread')]
    if len(fixed_treads)!=9:raise ValueError('B1 tread count')
    bg=major(B1); c=major(C)
    high,low=np.array(model['high_low_m'])-H0
    endpoint_specs={'P1':(-10.5,0),'P2':(-10.5,6),'P3':(-9.25,-6),'P4':(-12.,-7.0)}
    candidates={}
    for k,(x,y) in endpoint_specs.items():
        candidates[k]={'E_N_m':[x,y],'C_m':H0+at(c,x,y),'DEM1A_m':H0+at(major(A),x,y),'local_abs_longitudinal_grade_pct':100*abs(at(c,x+.5,y)-at(c,x-.5,y))}
    formats={
        'R1':('P1',[(-7.95,0)],'直線延長'),
        'R2':('P2',[(-9.,2.75),(-8.3,4.5),(-7.95,0)],'折返し'),
        'R3':('P4',[(-10.,-4.1),(-7.95,0)],'斜面横断'),
        'R4':('P1',[(-8.5,0),(-7.95,0)],'切通し寄り'),
        'R5':('P3',[(-7.95,0)],'斜面横断＋二つの踊り場')}
    results={}
    bound=glb_bounds(p74)
    geometry={}
    for k,(ep,knots,title) in formats.items():
        start=np.array(endpoint_specs[ep]); p=[start,*map(np.asarray,knots),np.array([-7.,0.])]
        cumulative=np.cumsum([0,*[np.linalg.norm(b-a) for a,b in zip(p,p[1:])]])
        init=at(c,*start)
        # The station levels are a transparent design rule, not sampled historical stairs.
        cap=low-init
        rows=[]
        levels=init+cap*cumulative/cumulative[-2]; levels[-1]=low
        for i,(a,b) in enumerate(zip(p,p[1:])):
            rise=levels[i+1]-levels[i]
            ns=math.ceil(abs(rise)/.182) if abs(rise)>.22 else 0
            if k=='R5' and i==0:
                from scipy.optimize import minimize,LinearConstraint
                unit=(b-a)/np.linalg.norm(b-a)
                end=b-unit*.8
                coords=a+np.linspace(0,1,ns+1)[:,None]*(end-a)
                natural=np.array([at(bg,*q) for q in coords])
                dif=np.diff(np.eye(ns+1),axis=0)
                guess=np.linspace(init,low,ns+1)
                fun=lambda z: float(np.square(z-natural).sum()+4*np.square(np.diff(z,2)).sum())
                opt=minimize(fun,guess,method='SLSQP',bounds=[(init,init)]+[(None,None)]*(ns-1)+[(low,low)],constraints=[LinearConstraint(dif,.13,.19)],options={'ftol':1.e-9})
                if not opt.success:raise ValueError(opt.message)
                for ia in range(ns):
                    rows.extend(grade_segment(coords[ia:ia+2],opt.x[ia:ia+2],1,'outer-stair'))
                rows.extend(grade_segment([end,b],[low,low],0,'corner-landing'))
            else:
                rows+=grade_segment([a,b],levels[i:i+2],ns,'outer-stair' if ns else 'lower-landing')
        outer=len(rows)
        for a,b,_,_,h in model['rows']:
            rows.append((np.array([a,0]),np.array([b,0]),h,h,'B1-stair'))
        rows+=grade_segment([[-3.5,0],[-2.75,0]],[high,high],0,'upper-landing')
        for x0 in np.arange(-2.75,4.,.125):
            # Follow C1 east of the independent landing, smoothing entry over 1 m.
            def val(x):
                w=min((x+2.75)/.625,1.);return (1-w)*high+w*at(bg,x,0)
            rows+=grade_segment([[x0,0],[x0+.125,0]],[val(x0),val(x0+.125)],0,'interior-road')
        mm=miters(rows); width=.75; target=B1.copy()
        soil=np.full(X.shape,np.nan);near=np.full(X.shape,np.inf)
        # Taper crossfall only within the modeled work envelope. Soil may need retaining.
        surface=np.full(X.shape,np.nan)
        for i,seg in enumerate(rows):
            # Gate foundations and swept terrain are protected. Last edited strip ends x=-2.125.
            if seg[4]=='B1-stair' or seg[0][0]>=-2.125:continue
            q,z,inside=project(seg,mm[i],mm[i+1],X,Y,width)
            inside &= X < -2.125
            # Lowest winning horizontal surface at shared stair seam, protecting each nosing.
            surface[inside]=np.fmin(surface[inside],z[inside])
            eligible=(q<near)&(q<1.65)&(X<-2.125)
            near[eligible]=q[eligible]
            soil[eligible]=z[eligible]-.18
        blend=np.clip((1.65-near)/.9,0,1)
        target=np.where(np.isfinite(soil),B1+blend*np.nan_to_num(soil-B1),B1)
        # Exclude any footprint cells protruding above the deck (tight upper bound).
        target=np.minimum(target,np.where(np.isfinite(surface),surface-.10,np.inf))
        if k=='R4':target=np.minimum(target,B1) # cut-only counterfactual
        decks=[deck(seg,mm[i],mm[i+1],width) for i,seg in enumerate(rows) if seg[4]!='interior-road' or seg[0][0]<-2.125]
        ext=np.concatenate(decks[:outer]); rest=np.concatenate([*fixed_treads,*decks[outer+9:]])
        drain=[]; ds=[]; outfall=None
        if k=='R5':
            # Western, downhill side of the diagonal; cut only. Pick the outlet
            # against the BEFORE-ditch terrain; its recipient is a model hillside,
            # not a verified physical drainage watercourse.
            steps=rows[:outer-1]
            vec=steps[0][1]-steps[0][0];side=perp(vec/np.linalg.norm(vec))
            toe=steps[0][0]+side*1.2
            crest=steps[-1][1]+side*1.2
            pre=major(target)
            path=[crest+(toe-crest)*u for u in np.linspace(0,1,32)]
            heights=[]
            for pnt in path:
                lev=at(pre,*pnt)-.12
                if heights:lev=min(lev,heights[-1]-.025*np.linalg.norm(path[1]-path[0]))
                heights.append(lev)
            found=None
            for l in np.arange(.5,3.51,.125):
                t=toe+[-l,0.]
                if at(pre,*t)<heights[-1]-.12-.025*l:
                    found=t; break
            if found is None:raise ValueError('No terrain outlet closure')
            path.append(found);heights.append(at(pre,*found))
            drain=[(*p,float(h)) for p,h in zip(path,heights)]
            outfall={'recipient':'same R5 pre-ditch hypothesis (west slope)','mouth_matches_pre_ditch_surface_m':heights[-1]-at(pre,*found)}
            # Cut a 0.3 m radius invert and taper to the original. No excavation
            # touches the walking corridor; ends are tapered to the outfall.
            for i,(a,b) in enumerate(zip(drain,drain[1:])):
                seg=(np.asarray(a[:2]),np.asarray(b[:2]),a[2],b[2],'drain')
                u=seg[1]-seg[0];m=perp(u/np.linalg.norm(u))
                q,zz,_=project(seg,m,m,X,Y,.15)
                if i+1<len(drain)-1:
                    fac=np.clip((.38-q)/.23,0.,1.)
                    target-=fac*np.where(np.isfinite(surface),0.,np.maximum(0.,target-zz))
                xy=polygon(seg,m,m,.10)
                top=np.c_[xy,[a[2]+.015,b[2]+.015,b[2]+.015,a[2]+.015]]
                ds.extend(top[[[0,1,2],[0,2,3]]])
        colored=[('仮説造成面',[.27,.38,.24],triangles(target)),
                 ('城外取付け・外側階段',[.61,.49,.32],ext),('B1・門前水平踊り場',[.72,.60,.41],rest)]
        if ds:colored.append(('排水案・概念側溝',[.11,.47,.59],np.asarray(ds)))
        geomdata=geom(k,colored,out)
        geometry[k]=target
        lr=[float(np.linalg.norm(b-a)) for a,b,*_ in rows]
        rises=[float(rows[i][2]-rows[i-1][3]) for i in range(1,len(rows))]
        riser=[abs(r) for r in rises if abs(r)>1e-7]
        tread=[w for w,seg in zip(lr,rows) if seg[4]=='outer-stair']
        grade=interval_grade(rows)
        v=volume(B1,target)
        west_edges=[polygon(seg,mm[i],mm[i+1],width)[:,0].max().item() for i,seg in enumerate(rows) if seg[4]!='interior-road']
        station=[0,*np.cumsum(lr)]; profile=[]
        for i,(a,b,za,zb,group) in enumerate(rows):
            profile.extend([[float(station[i]),*a,za+H0,group],[float(station[i+1]),*b,zb+H0,group]])
        plan=[list(map(float,g)) for g in p]
        samples=[]
        pub=major(target)
        for ix,(aa,bb,za,zb,kind) in enumerate(rows):
            dd=bb-aa; norm=perp(dd/np.linalg.norm(dd))
            mp=(aa+bb)/2
            cross=np.linspace(-1.5,1.5,25)
            nearby=mp+cross[:,None]*norm
            samples.append({'at_m':float((station[ix]+station[ix+1])/2),'deck_m':float(H0+(za+zb)/2),'kind':kind,
              'points':[[float(s),H0+at(bg,*q),H0+at(pub,*q)] for s,q in zip(cross,nearby)]})
        if drain:
            ex,ny,z=drain[-1]
            outlet={'center_ENZ_m':[ex,ny,z+H0],**outfall,'physical_discharge':'UNKNOWN'}
        else:outlet=None
        # Compare terrain solid below each non-road tread at interior stations.
        final=major(target); floor_gaps=[]; penetration=[]
        for s,t,za,zb,which in rows[:outer]:
            d=(t-s)/np.linalg.norm(t-s); n=perp(d)
            for r in (.15,.35,.65,.85):
                for h in (-.50,0,.50):
                    px,py=s+(t-s)*r+n*h;g=at(final,px,py)
                    e=za+(zb-za)*r
                    floor_gaps.append(max(0.,e-.38-g))
                    penetration.append(max(0.,g-e))
        bound_here={mode:float(d['moving_e_lower_bound_m']-max(west_edges)) for mode,d in bound.items()}
        results[k]={'start':ep,'title':title,'model':geomdata,'length_m':float(sum(lr)),'total_rise_m':float(rows[-1][3]-init),
                    'outer_treads':len(tread),'all_b1_treads':9,'outer_tread_mm':[1000*min(tread),1000*max(tread)] if tread else [],
                    'max_discrete_riser_mm':1000*max(riser),'max_ramp_grade_pct':100*max(map(abs,grade)),
                    'width_m':1.5,'upper_landing_m':[.75,1.5],'lower_landing_axis_m':float(np.linalg.norm(p[-1]-p[-2])),
                    'soil':v,'plan_EN':plan,'route':profile,'drain_ENZ':drain,'outlet':outlet,'cross_sections':samples,
                    'foundation_volume_overlap_not_assessed':True,'new_deck_moving_separation_m':bound_here,
                    'outside_seat_max_sampled_gap_mm':1000*max(floor_gaps),'outside_tread_max_sampled_terrain_protrusion_mm':1000*max(penetration)}
    np.savez_compressed(out/'surfaces.npz',E=X,N=Y,A=A,C=C,C1=C1,B1=B1,**geometry)
    j={'schema':1,'baseline':{'HEAD':PARENT,'tree':TREE,'C1_sha256':EXPECTED_C1,'B1_sha256':EXPECTED_B1,'DEM1A_sha256':EXPECTED_DEM},
       'origin_E_N_H_m':[E0,N0,H0],'crs':'EPSG:6676','grid_pitch_m':PITCH,'source_B1_direction_recheck':diagnostics(A,C,C1,B1),
       'extent_local_E_N_m':[AX.min(),AY.min(),AX.max(),AY.max()],'start_candidates':candidates,'selected':'R5','options':results,
       'full_historic_route':'UNKNOWN','field_acceptance':'HOLD','hydraulic_capacity':'UNKNOWN','retaining_structure':'UNKNOWN',
       'approach_surface_asset':digest(out/'surfaces.npz')}
    (out/'approach.json').write_text(json.dumps(j,ensure_ascii=False,indent=2,default=lambda v:v.item())+'\n')
    for k in results:
        print(k,{q:results[k][q] for q in ('length_m','total_rise_m','outer_treads','outer_tread_mm','max_discrete_riser_mm','max_ramp_grade_pct','soil','outside_seat_max_sampled_gap_mm','outside_tread_max_sampled_terrain_protrusion_mm')})
    print(j['source_B1_direction_recheck'])

if __name__=='__main__': main()

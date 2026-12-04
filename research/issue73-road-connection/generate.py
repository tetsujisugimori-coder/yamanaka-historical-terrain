"""West gate road tie-in: isolated derived hypothesis, never a road survey.

Usage: /usr/bin/python3 generate.py PR78_OFFLINE PR78_EDITABLE/MODEL NEW_DIR
"""
import json,math,struct,sys
from pathlib import Path
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import minimize, LinearConstraint
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'issue73-west-approach'))
import importlib.util
_sp=importlib.util.spec_from_file_location('r5_generator',H.parent/'issue73-west-approach'/'generate.py')
old=importlib.util.module_from_spec(_sp);_sp.loader.exec_module(old)
from surfaces import E0,N0,H0,YY,dem,glb,xyz,digest
Q=.125
def load(p):
    return json.loads(p.read_text())
def range_(a):return [float(np.min(a)),float(np.max(a))]
def interp(x,y,z):return RegularGridInterpolator((y[:,0],x[0]),z,bounds_error=False,fill_value=np.nan)
def at(f,p):return f(np.asarray(p)[...,::-1])
def table(r):
    return [(np.array(a[1:3]),np.array(b[1:3]),a[3]-H0,b[3]-H0,a[4]) for a,b in zip(r['route'][::2],r['route'][1::2])]
def feet(p,q,r):
    pts=np.asarray(r);d=q-p;a=np.clip(((pts-p)@d)/(d@d),0,1)
    return a,np.linalg.norm(pts-(p+a[...,None]*d),axis=-1)
def mesh(name,arrays,out):
    data=bytearray(); acc=[]; views=[]; nodes=[]; meshes=[]; mats=[]
    def block(a,kind,comp):
        i=len(views)
        views.append({'buffer':0,'byteOffset':len(data),'byteLength':a.nbytes})
        acc.append({'bufferView':i,'componentType':comp,'count':len(a),'type':kind,
                    'min':np.atleast_1d(a.min(axis=0)).tolist(),'max':np.atleast_1d(a.max(axis=0)).tolist()})
        data.extend(a.tobytes())
        data.extend(bytes(-len(data)%4))
        return i
    for text,col,tri in arrays:
        coords=(tri[:,:,[0,2,1]]*np.array([1,1,-1])).reshape(-1,3).astype('<f4')
        coords, order=np.unique(coords,axis=0,return_inverse=True)
        pi=block(coords,'VEC3',5126)
        ii=block(order.astype('<u4'),'SCALAR',5125)
        nodes.append({'name':text,'mesh':len(meshes)})
        meshes.append({'primitives':[{'attributes':{'POSITION':pi},'indices':ii,'material':len(mats)}]})
        mats.append({'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':col+[1.],'metallicFactor':0,'roughnessFactor':1}})
    dic={'asset':{'version':'2.0','generator':'Yamanaka R5 road tie-in'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],
         'nodes':nodes,'meshes':meshes,'materials':mats,'buffers':[{'byteLength':len(data)}],'bufferViews':views,'accessors':acc}
    j=json.dumps(dic,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    file=out/(name+'.glb')
    file.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(j)+len(data),len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x4e4942)+data)
    return digest(file)
def corners(points):
    """Round plan turns locally; preserve endpoint tangents and 0.8 m P3 seam."""
    rounded=[points[0]]
    for a,b,c in zip(points,points[1:],points[2:]):
        u,l=b-a,np.linalg.norm(b-a);v,k=c-b,np.linalg.norm(c-b)
        if l<.9 or k<.9:
            rounded.append(b)
            continue
        extent=min(2.3,l*.43,k*.43)
        st=b-u/l*extent;en=b+v/k*extent
        rounded.extend((1-t)**2*st+2*t*(1-t)*b+t*t*en for t in np.linspace(0,1,7))
    return np.array([*rounded,points[-1]])
def make(xs,ys,location,opts,prior,model,out):
    out.mkdir()
    pfile=prior/'approach/approach.json'
    source=load(pfile);r5=source['options']['R5']
    glbfile=prior/'approach/R5.glb'
    if digest(glbfile)!=r5['model'] or digest(model/'surfaces.npz')!=source['approach_surface_asset']:
        raise ValueError('fixed R5 bytes mismatch')
    if source['options']['R5']!=load(H.parent/'issue73-west-approach'/'result-lock.json')['options']['R5']:
        # The released JSON carries the full profile while the git lock suppresses arrays.
        lock=load(H.parent/'issue73-west-approach'/'result-lock.json')
        assert source['baseline']==lock['baseline']
        assert r5['model']==lock['options']['R5']['model']
        assert r5['soil']==lock['options']['R5']['soil']
    assert digest(YY/'production/gis/castle-dem-1m.tif')['sha256']==source['baseline']['DEM1A_sha256']
    arr=np.load(model/'surfaces.npz')
    X,Y=np.meshgrid(np.arange(xs[0],xs[1]+Q/2,Q),np.arange(ys[0],ys[1]+Q/2,Q))
    assert source['crs']=='EPSG:6676'
    measured=dem(X,Y)
    assert np.isfinite(measured).all() and measured.min()>-100
    r5_local=interp(arr['E'],arr['N'],arr['R5'])
    # Outside historical evidence: blend from the edge value of inherited R5 to
    # measured DEM over an explicit strip OUTSIDE the PR78 domain. Never label
    # this blended comparison reference as "historical ground".
    left,bottom,right,top=source['extent_local_E_N_m']
    px=np.clip(X,left,right);py=np.clip(Y,bottom,top)
    rr=r5_local(np.stack([py,px],-1))
    edge_d=np.hypot(X-px,Y-py)
    w=np.clip(1-edge_d/6,0,1)
    base=w*rr+(1-w)*measured
    sample=interp(X,Y,base)
    st=table(r5);p3=st[0][0]; p3z=st[0][2]; end=st[0][1]-p3; direction=end/np.linalg.norm(end)
    edge=location['point_EN_m']
    ea=np.asarray(edge); startZ=at(interp(X,Y,measured),ea).item()
    contextA=at(interp(X,Y,measured),p3).item()
    roadCheck={**location,'sampled_1m_DEM_approx_m':startZ+H0,'verified_road_surface':False}
    extras={}; samples={}
    tr0=old.triangles
    old.X,old.Y,old.PITCH=X,Y,Q
    reused=[(n['name'],c,xyz(t)) for (n,_,t),c in zip(glb(glbfile)[1:],[[.61,.49,.32],[.72,.60,.41],[.11,.47,.59]])]
    for key,opt in opts.items():
        title,knots,style=opt['title'],opt['via_EN_m'],opt['mode']
        before=p3-direction*.8
        points=np.array([ea,*knots,before,p3])
        points=corners(points)
        lengths=np.linalg.norm(np.diff(points,axis=0),axis=1)
        prefix=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            # 0.5m or finer profile fitting. Keep miter curvature explicit at knots.
            sta=max(1,math.ceil(lengths[i]/.5))
            prefix.extend(a+u*(b-a) for u in np.linspace(0,1,sta,endpoint=False))
        prefix.append(p3); p=np.asarray(prefix)
        l=np.linalg.norm(np.diff(p,axis=0),axis=1)
        natural=at(sample,p)
        grade_limit=opt['ramp_grade_fraction']
        base_z=natural.copy();base_z[0]=startZ;base_z[-1]=p3z
        # Two successive ramp portions at upper end form a short P3 tie landing.
        length=np.cumsum(np.r_[0,l])
        finish=np.linalg.norm(p-p3,axis=1)<=.80001
        bounds=[(startZ,startZ)]+[(p3z,p3z) if f else (None,None) for f in finish[1:-1]]+[(p3z,p3z)]
        diff=np.diff(np.eye(len(p)),axis=0)
        limits=np.array([grade_limit*l[i] if style=='ramp' else min(.18,.55*l[i]) for i in range(len(l))])
        # Minimize centerline disturbance in metre units, not construction cost.
        optz=minimize(lambda z: np.square(z-natural).sum()+3*np.square(np.diff(z,2)).sum(),
                      np.interp(length,[0,length[-1]],[startZ,p3z]),bounds=bounds,
                      constraints=[LinearConstraint(diff,-limits,limits)],method='SLSQP',
                      options={'maxiter':400,'ftol':1e-8})
        if not optz.success:
            extras[key]={'title':title,'status':'FAIL','reason':'no profile under design limits','length_m':float(np.sum(l)),
                         'plan_EN':points.tolist(),'rise_m':float(p3z-startZ)}
            continue
        z=optz.x; rows=[]
        for i,(a,b) in enumerate(zip(p,p[1:])):
            slope=abs(z[i+1]-z[i])/l[i]
            isstep=style!='ramp' and slope>grade_limit+1e-8
            rows+=old.grade_segment([a,b],z[i:i+2],int(isstep),'extension-stair' if isstep else 'extension-ramp')
        mm=old.miters(rows+st[:1])[:len(rows)+1]
        width=.75
        near=np.full(X.shape,np.inf);soil=np.full(X.shape,np.nan);tops=np.full(X.shape,np.nan)
        for i,seg in enumerate(rows):
            poly=old.polygon(seg,mm[i],mm[i+1],width)
            edge=np.roll(poly,-1,axis=0)-poly; next_edge=np.roll(edge,-1,axis=0)
            if np.min(edge[:,0]*next_edge[:,1]-edge[:,1]*next_edge[:,0])<=0:
                raise ValueError('folded miter at approach station '+str((key,i)))
            rho,zi,inside=old.project(seg,mm[i],mm[i+1],X,Y,width)
            tops[inside]=np.fmin(tops[inside],zi[inside])
            eligible=(rho<near)&(rho<2.0)
            near[eligible]=rho[eligible];soil[eligible]=zi[eligible]-.13
        # Let the approach construction terminate at the precise P3 station plane.
        # Allow side taper into soil, but not under the first inherited tread.
        plane=(((X-p3[0])*direction[0]+(Y-p3[1])*direction[1])<=1.e-9)
        berm=np.clip((2.0-near)/1.25,0,1)
        grading=base+berm*np.nan_to_num(soil-base,nan=0.)
        grading=np.minimum(grading,np.where(np.isfinite(tops),tops-.085,np.inf))
        # At T1 preserve road-facing half of the digitized local neighborhood;
        # only the southwest model boundary point is vertically tied.
        rc=location['local_road_side_protection']
        alongroad=(X-ea[0])*rc['normal_EN'][0]+(Y-ea[1])*rc['normal_EN'][1]
        nearroad=np.hypot(X-ea[0],Y-ea[1])<rc['radius_m']
        road_open=~(nearroad&(alongroad<=0))
        grading=np.where(plane&road_open,grading,base)
        no_touch=(nearroad&(alongroad<=0))
        assert np.array_equal(grading[no_touch],base[no_touch])
        maxedge = np.max(X[np.abs(grading-base)>1e-7])
        assert maxedge<=-2.125
        new=[old.deck(s,mm[i],mm[i+1],width) for i,s in enumerate(rows)]
        drainage,ditch,outfall=[],[],None
        # Real feature in 3D: interception line on lower (west) side of the
        # southern tie-in, terminating at an unmodified surface contour, not a
        # measured drainage asset or physical performance claim.
        changed=interp(X,Y,grading)
        stop=rows[-1][1]; prolong=rows[0][0]
        if np.linalg.norm(stop-prolong)>1:
            existing=np.array(r5['drain_ENZ']); ends=existing[-1]
            candidates=[]
            for dx,dy in [(-.9,0),(-1.4,.25),(-2,.5),(-2.75,.75),(-3.5,.75),(-4.,.75),(-4.5,1.25)]:
                ep=ends[:2]+[dx,dy]; lev=at(changed,ep).item()
                if np.isfinite(lev) and lev<ends[2]-.025*np.linalg.norm(ep-ends[:2]):
                    candidates.append((ep,lev))
            if candidates:
                ep,lev=candidates[0]
                # Preserve prior last invert and join via a bounded monotone
                # recipient trace; no hydraulic inference and no walking overlap.
                drainage=[ends.tolist(),[*ep.tolist(),lev]]
                q=ep-ends[:2]; unit=old.perp(q/np.linalg.norm(q))
                u=np.array([ends[:2]-unit*.09,ep-unit*.09,ep+unit*.09,ends[:2]+unit*.09])
                ff=np.c_[u,np.array([ends[2],lev,lev,ends[2]])+.012]
                ditch=ff[[[0,1,2],[0,2,3]]]
                outfall={'ENH_m':[*ep,lev+H0],'invert_gradient_pct':100*(ends[2]-lev)/np.linalg.norm(q),'recipient':'model only'}
        count=len(rows); contacts=[]
        for i,(s,t,a,b,k) in enumerate(rows):
            n=old.perp((t-s)/np.linalg.norm(t-s))
            for u in (.15,.4,.6,.85):
                pt=s+u*(t-s)+np.asarray([-.58,-.3,0,.3,.58])[:,None]*n
                g=at(changed,pt); topZ=a+(b-a)*u
                contacts.extend([(float(np.max(g-topZ)),float(np.max(topZ-.38-g)))])
        station=np.r_[0,np.cumsum(l)]
        profile=[]
        allr=rows+st; lengths=np.array([np.linalg.norm(b-a) for a,b,*_ in allr]); s2=np.r_[0,np.cumsum(lengths)]
        for i,(a,b,y1,y2,k) in enumerate(allr):
            profile += [[s2[i],*a,y1+H0,k],[s2[i+1],*b,y2+H0,k]]
        cross=[]
        for i,(a,b,c,d,k) in enumerate(allr):
            mid=(a+b)/2; n=old.perp((b-a)/lengths[i]); s=np.linspace(-1.5,1.5,25)
            pos=mid+s[:,None]*n
            cross.append({'at_m':float((s2[i]+s2[i+1])/2),'deck_m':float((c+d)/2+H0),'kind':k,
                          'points':np.c_[s,H0+at(sample,pos),H0+at(changed,pos)].tolist()})
        assembly=[('仮説造成面と現況比較の接続地表',[.27,.38,.24],tr0(grading)),*reused,
                  ('取付き通路・派生比較',[.67,.48,.28],np.concatenate(new))]
        if len(ditch):assembly.append(('側溝末端の参考線',[.13,.48,.67],ditch))
        geometry=mesh(key,assembly,out)
        trans=np.abs(np.array([u[3]-v[2] for u,v in zip(rows,allr[1:])]))
        intended=[('stair' in u[4] or 'stair' in v[4]) for u,v in zip(rows,allr[1:])]
        samples[key]=grading
        extsteps=np.where(['stair' in s[4] for s in rows])[0]
        extgrade=[abs(t-s)/ll for (_,_,s,t,k),ll in zip(rows,l) if k!='extension-stair']
        feetstats=np.asarray(contacts).max(0)*1000
        extras[key]={'start':location['id'],'title':title,'status':'PARTIAL',
                    'length_m':float(s2[-1]),'extension_length_m':float(s2[count]),
                    'total_rise_m':float(st[-1][3]-startZ),'width_m':1.50,
                    'outer_treads':int(len(extsteps))+r5['outer_treads'],'extension_treads':int(len(extsteps)),
                    'extension_tread_range_mm':range_(1000*l[extsteps]) if len(extsteps) else [],
                    'extension_max_riser_mm':float(1000*np.max(trans)),
                    'extension_unintended_vertical_gap_mm':float(1000*max([m for m,i in zip(trans,intended) if not i],default=0)),
                    'extension_max_ramp_pct':float(100*max(extgrade,default=0)),
                    'extension_height_change_m':float(p3z-startZ),
                    'new_work_max_east_m_including_triangle':float(maxedge+Q),
                    'continuous_new_deck_to_gate_east_west_separation_m':{
                        mode:float(bb['moving_e_lower_bound_m']-max(v[:,0].max() for v in new)) for mode,bb in old.glb_bounds(prior).items()},
                    'support_gap_mm_positive_sample':float(max(0,feetstats[1])),
                    'protrusion_mm_positive_sample':float(max(0,feetstats[0])),
                    'model':geometry,'road_reference_protected_vertices':int(np.count_nonzero(no_touch)),'plan_EN':points.tolist(),'route':profile,'seam_station_m':float(s2[count]),
                    'soil':old.volume(base,grading),'r5_soil_separate':r5['soil'],
                    'drain_ENZ':r5['drain_ENZ']+drainage[1:],'new_drain_ENZ':drainage,'outlet':outfall,'cross_sections':cross,
                    'upper_landing_m':r5['upper_landing_m'],'road_start_reference':roadCheck}
    sel=max((k for k,v in extras.items() if v.get('model')),key=lambda k:opts[k]['rank'])
    np.savez_compressed(out/'surfaces.npz', E=X,N=Y,A=measured,Reference=base,Blend_Weight=w,**samples)
    result={'schema':1,'fixed_R5_HEAD':'efe236279044cca14be31116301c1746377a600e','fixed_R5_tree':'7a88a9b6a6ef4aaa5240f16f32f5357a55a82d07',
            'fixed_R5_GLB':digest(glbfile),'fixed_R5_surface':digest(model/'surfaces.npz'),'origin_E_N_H_m':[E0,N0,H0],
            'scene_extent_m':[min(xs),min(ys),max(xs),max(ys)],'crs':'EPSG:6676','grid_pitch_m':Q,'selected':sel,
            'road_source':roadCheck,'P3_DEM_m':H0+contextA,'P3_R5_start_m':H0+p3z,'options':extras,
            'baseline_label':'PR78 R5 unchanged as input; 6 m taper to present DEM beyond its bounds. This blended surface is not a source map or field measurement.'}
    (out/'road.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,default=lambda a:a.item())+'\n')
    for k,v in extras.items():
        print(k,{n:v.get(n) for n in ['status','length_m','extension_length_m','extension_treads','extension_max_ramp_pct','soil','protrusion_mm_positive_sample','support_gap_mm_positive_sample','outlet']})
if __name__=='__main__':
    p,m,o=map(Path,sys.argv[1:4]); conf=load(H/'candidates.json')
    make(conf['extent_x_m'],conf['extent_y_m'],conf['endpoint'],conf['options'],p,m,o)

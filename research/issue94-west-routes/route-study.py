import csv,json,math,hashlib,sys
from pathlib import Path
import numpy as np
from generate import Ground, ORIGIN
P=Path(sys.argv[1])
root=json.loads((P/'terrain.json').read_text())
G={k:Ground(np.concatenate([np.array(t) for _,t in a])) for k,a in root.items()}
C=G['C__inferred']; A=G['A__current']
LABELS={"A":"地山を削った階段","B":"木材による踏段・土留め","C":"石材による踏段","D":"斜面を斜めに横切る通路","E":"直線的な傾斜路","F":"傾斜路と階段の混合方式"}
WIDTH=1.2
START=(-91,-29); END=(-73,-27); ELBOW=(-81,-29)
def construct(points):
    p=np.asarray(points,dtype=float)
    v=np.diff(p,axis=0); l=np.linalg.norm(v,axis=1); u=v/l[:,None]
    c=np.r_[0,np.cumsum(l)]; normals=np.c_[-u[:,1],u[:,0]]
    q=np.r_[normals[:1], (normals[1:]+normals[:-1])/2, normals[-1:]]
    q/=np.linalg.norm(q,axis=1)[:,None]
    def xy(s,t=0):
        i=max(0,min(len(l)-1,int(np.searchsorted(c,s,side='right')-1)))
        f=(s-c[i])/l[i]; zero=p[i]+f*v[i]
        direction=(1-f)*q[i]+f*q[i+1]
        return zero+t*direction/np.linalg.norm(direction)
    return float(c[-1]),xy,c
def get(g,xy):
    v=g.sample(*map(float,xy))
    if v is None: raise ValueError(f'unsupported {xy}')
    return v
def arr(xy,s,step):
    return np.array([[get(T,xy(float(q),float(t))) for t in step] for q in s for T in [C,A]]).reshape(len(s),2,len(step))
def shapes(case):
    points=[START,ELBOW,END] if case in 'ABCF' else ([START,(-85,-26.75),(-79,-30.25),END] if case=='D' else [START,END])
    L,xy,c=construct(points); z0=get(C,xy(0)); z1=get(C,xy(L))
    nodes=[(0,z0),(L,z1)]
    if case=='F':
        x=1.0; y=L-1.0
        nodes=[(0,z0),(x,z0+.08),(y,z1-.08),(L,z1)]
    section=[]; riser=0
    for i,((x,z),(y,w)) in enumerate(zip(nodes,nodes[1:])):
        if case in 'ABC' or case=='F' and i==1:
            nr=math.ceil(abs(w-z)/.18)
            s=np.linspace(x,y,nr+2); h=np.linspace(z,w,nr+1)
            for j in range(nr+1):section.append((float(s[j]),float(s[j+1]),float(h[j]),float(h[j])))
            riser+=nr
        else:section.append((x,y,z,w))
    return L,xy,c,section,riser
def study(case,res):
    L,xy,c,ss,risers=shapes(case)
    rows=[]; panels=[]; blocks=[]; zs=[]; allweights=[]; cross=[]; outlets=[]; slopes=[]; hmin=999.; hmax=-999.
    offsets=np.linspace(-WIDTH/2,WIDTH/2,13 if res<.1 else 7); ts=(offsets[:-1]+offsets[1:])/2
    dk=np.diff(offsets)
    for i,(x,y,a,b) in enumerate(ss):
        n=max(3,math.ceil((y-x)/res)); edges=np.unique(np.r_[np.linspace(x,y,n+1),c[(c>x)&(c<y)]])
        mids=(edges[:-1]+edges[1:])/2
        z=a+(b-a)*(mids-x)/(y-x)
        z=z[:,None]-ts*.025
        material_depth=.08 if case=='C' else .0
        zformation=z-material_depth
        ground=arr(xy,mids,ts)
        delta=zformation-ground[:,0,:]
        wt=np.diff(edges)[:,None]*dk[None,:]
        hmin=min(hmin,float(delta.min()));hmax=max(hmax,float(delta.max()))
        cross.extend(abs(get(C,xy(float(d),WIDTH/2))-get(C,xy(float(d),-WIDTH/2)))/WIDTH for d in mids)
        for d,e0,e1,zoffs in zip(mids,edges[:-1],edges[1:],(z[:,0]+ts[0]*.025)):
            left,right=xy(d,-WIDTH/2),xy(d,WIDTH/2)
            m=xy(d)
            outlets.append((get(C,xy(float(d),WIDTH/2+.3))-(float(zoffs)-.015))/.3)
            rows.append([d,*m,float(zoffs),get(C,m),get(A,m),get(C,left),get(C,right)])
        allweights.append((float((np.maximum(-delta,0)*wt).sum()),float((np.maximum(delta,0)*wt).sum()),float((wt*(np.abs(delta)>.02)).sum())))
        slopes.append((b-a)/(y-x))
        for e0,e1 in zip(edges[:-1],edges[1:]):
            if case=='C': continue # Stone tops are the only visible treads
            if case=='B' and i>0: e0=max(e0,x+.09) # Do not place soil tops over timber
            if e0>=e1: continue
            zA=a+(b-a)*(e0-x)/(y-x); zB=a+(b-a)*(e1-x)/(y-x)
            panels.append([[*xy(e0,-WIDTH/2),zA+.015],[*xy(e1,-WIDTH/2),zB+.015],[*xy(e1,WIDTH/2),zB-.015],[*xy(e0,WIDTH/2),zA-.015]])
        if i and a!=ss[i-1][3]:
            old=ss[i-1][3];left,right=xy(x,-WIDTH/2),xy(x,WIDTH/2)
            step_bottom=min(a,old) if case=='A' or case=='F' else min(a,old,a-(.14 if case=='B' else .08))
            step_top=max(a,old) if case=='A' or case=='F' else max(old,a-(.14 if case=='B' else .08))
            if step_top-step_bottom>1e-7:panels.append([[*left,step_bottom+.015],[*right,step_bottom-.015],[*right,step_top-.015],[*left,step_top+.015]])
            zs.append(abs(a-old))
        if (case=='B' and i>0) or case=='C':
            s0=x; s1=x+.09 if case=='B' else y; depth=.14 if case=='B' else .08
            poly=np.asarray([[*xy(s0,-WIDTH/2),a+.015],[*xy(s1,-WIDTH/2),b+.015],[*xy(s1,WIDTH/2),b-.015],[*xy(s0,WIDTH/2),a-.015]])
            blocks.append([poly.tolist(),(poly-[0,0,depth]).tolist()])
    wts=np.sum(allweights,axis=0).tolist()
    z0,z1=ss[0][2],ss[-1][3]; travel=sum(math.hypot(v-u,t-s) for u,v,s,t in ss)+sum(zs)
    m={"name":LABELS[case],"plan_m":L,"modeled_travel_m":travel,"rise_m":z1-z0,"mean_gradient_pct":100*(z1-z0)/L,"max_ramp_pct":100*max(map(abs,slopes)),"max_existing_center_pct":100*max(abs((a[4]-b[4])/(a[0]-b[0])) for a,b in zip(rows,rows[1:])),"max_existing_cross_pct":100*max(cross),"width_m":WIDTH,"risers":risers,"riser_mm":[1000*min(zs),1000*max(zs)] if zs else [],"min_stair_tread_m":min(y-x for x,y,a,b in ss if a==b) if zs else None,"cut_m3":wts[0],"fill_m3":wts[1],"changed_over_20mm_m2":wts[2],"footprint_m2":WIDTH*L,"crossfall_pct":2.5,"right_outlet_rise_count":sum(v>.01 for v in outlets),"right_outlet_tested":len(outlets),"right_outlet_max_rise_mm":max(max(outlets)*300,0),"min_depth_m":hmin,"max_fill_m":hmax,"wood_m3":len(blocks)*WIDTH*.09*.14 if case=='B' else 0.,"stone_m3":L*WIDTH*.08 if case=='C' else 0.,"min_terminal_margin_m":min(math.dist((r[1],r[2]),p) for r in rows for p in [START,END]),"sources":"#95 C existing triangle heights; midpoint strip volume estimator excludes side tie-ins"}
    return m,rows,panels,blocks
D={}; models={}
for name in LABELS:
    m,rows,p,b=study(name,.05); coarse=study(name,.15)[0]
    m['max_integral_difference_m3']=max(abs(m[k]-coarse[k]) for k in ('cut_m3','fill_m3'))
    D[name]=m; models[name]={'panels':p,'blocks':b}
    with (P/f'route-{name}.csv').open('w') as f:
        writer=csv.writer(f); writer.writerow(('chainage_m','local_e_m','local_n_m','surface_z_m','C_z_m','A_z_m','C_left_z_m','C_right_z_m')); writer.writerows(rows)
with (P/'route-geometry.json').open('w') as f: json.dump(models,f,separators=(',',':'))
(P/'comparison.json').write_text(json.dumps(D,ensure_ascii=False,indent=2)+'\n')
for k,m in D.items(): print(k, ' '.join(f'{x}={m[x]:.4f}' for x in ['plan_m','rise_m','max_ramp_pct','max_existing_cross_pct','cut_m3','fill_m3','max_fill_m','max_integral_difference_m3']), m['risers'],m['riser_mm'])


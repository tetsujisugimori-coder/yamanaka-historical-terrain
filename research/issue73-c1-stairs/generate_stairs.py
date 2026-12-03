"""Isolated derivative from a verified C-FND offline bundle. E,N,Z local metres."""
import sys, json, hashlib, struct, math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'issue73-viewer/measure'))
from mesh_geometry import glb,xyz
src,out=map(Path,sys.argv[1:3]); out.mkdir()
cfg=json.loads((src/'proposal/c-fnd.json').read_text())
raw=(src/'proposal/C1.glb').read_bytes()
assert hashlib.sha256(raw).hexdigest()==cfg['assets']['C1.glb']['sha256']
t=np.concatenate([xyz(tri) for _,_,tri in glb(src/'proposal/C1.glb')])
ax=np.unique(t[:,:,0]); ay=np.unique(t[:,:,1]); E,N=np.meshgrid(ax,ay)
Z=np.full(E.shape,np.nan);v=t.reshape(-1,3);Z[np.searchsorted(ay,v[:,1]),np.searchsorted(ax,v[:,0])]=v[:,2]
mid=np.where(ay==0)[0][0]; along=lambda x:float(np.interp(x,ax,Z[mid]))
H=548.66
def mesh(z):
    p=np.stack([E,N,z],2)
    a,b,c,d=p[:-1,:-1],p[:-1,1:],p[1:,1:],p[1:,:-1]
    q=np.concatenate([np.stack([a,b,c],2).reshape(-1,3,3),np.stack([a,c,d],2).reshape(-1,3,3)])
    return q[np.isfinite(q).all((1,2))]
def box(x0,x1,y0,y1,z0,z1):
    p=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]])
    return p[[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]]
def write_glb(name,groups):
    b=b''; nodes=[]; meshes=[]; access=[]; views=[]
    for label,arr,col in groups:
        p=(arr[:,:,[0,2,1]]*np.array([1,1,-1])).reshape(-1,3).astype('<f4');bs=p.tobytes();i=len(nodes)
        views.append({'buffer':0,'byteOffset':len(b),'byteLength':len(bs)})
        access.append({'bufferView':i,'componentType':5126,'count':len(p),'type':'VEC3','min':p.min(0).tolist(),'max':p.max(0).tolist()})
        nodes.append({'name':label,'mesh':i});meshes.append({'primitives':[{'attributes':{'POSITION':i},'material':i}]});b+=bs
    d={'asset':{'version':'2.0','generator':'C1 stairs isolated model'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,
    'meshes':meshes,'materials':[{'doubleSided':True,'pbrMetallicRoughness':{'baseColorFactor':col+[1.0],'metallicFactor':0,'roughnessFactor':1}} for _,_,col in groups],
    'buffers':[{'byteLength':len(b)}],'bufferViews':views,'accessors':access}
    h=json.dumps(d,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
    p=out/(name+'.glb');p.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(h)+len(b)+28,len(h),0x4e4f534a)+h+struct.pack('<II',len(b),0x4e4942)+b)
    actual=list(glb(p));assert len(actual)==len(groups)
    for (_,_,tr),(_,expected,_) in zip(actual,groups): np.testing.assert_allclose(xyz(tr),expected,atol=5e-7,rtol=0)
    return {'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'sizeBytes':p.stat().st_size}
def design(name,lo,hi,count,midwidth=0,shift=0):
    bottom,top=along(lo),along(hi);rise=(top-bottom)/count
    stride=(hi-lo-midwidth)/count; xmin=lo; rows=[]
    for i in range(count):
        xmax=xmin+stride+(midwidth if i+1==count//2 else 0)
        y=shift*math.sin(math.pi*(i+.5)/count)
        rows.append([xmin,xmax,y-.75,y+.75,bottom+rise*(i+1)]);xmin=xmax
    # Lower only, and interpolate the excavation at corridor boundaries. The
    # support on the underside is not assumed; clearance/floating is measured.
    target=Z.copy()
    for a,b,c,d,h in rows:
        # Every triangle crossing a tread has all vertices within one mesh pitch of its footprint.
        # Cap all such nodes, including around step nosings, so no triangle rises above a tread.
        m=(E>=a-.125)&(E<=b+.125)&(N>=c-.125)&(N<=d+.125)
        target[m]=np.minimum(target[m],h)
    groups=[('C1 derivative ground',mesh(target),[.30,.40,.23])]
    for i,(a,b,c,d,h) in enumerate(rows): groups.append((f'tread {i+1}',box(a,b,c,d,h-.22,h),[.64,.55,.39]))
    delta=np.nan_to_num(Z-target)
    vol=float(np.mean(np.stack([delta[:-1,:-1],delta[:-1,1:],delta[1:,1:],delta[:-1,:-1],delta[1:,1:],delta[1:,:-1]]),axis=0).sum()*.125**2)
    path=[[lo,bottom+H]]+[[p,h+H] for a,b,c,d,h in rows for p in (a,b)]
    diagnostics=[]
    for a,b,c,d,h in rows:
        m=(E>a)&(E<b)&(N>c+.1)&(N<d-.1)
        g=target[m]; assert np.isfinite(g).all() and g.size
        diagnostics.append({'seat_gap_mm':float((h-.22-g.max())*1000),'min_embed_mm':float((g.min()-h+.22)*1000)})
    return {'asset':write_glb(name,groups),'high_low_m':[top+H,bottom+H],'riser_mm':rise*1000,'tread_mm':stride*1000,
            'width_mm':1500,'extra_cut_m3':vol,'fill_m3':0,'count':count,'rows':rows,'profile':path,'seat_checks':diagnostics,
            'middle_landing_extra_mm':midwidth*1000,'path_offset_m':shift}
opts={'B1':design('B1',-7,-3.5,9),'B2':design('B2',-7.5,-3.5,10,.6),'B3':design('B3',-7,-3.5,9,0,.7),'B4':design('B4',-7.25,-3.5,10)}
(out/'stairs.json').write_text(json.dumps({'schema':1,'source':{'head':'02132743c5b6c44acfaee695b9ed22e1d3d47cee','tree':'4750e49020327a93414cc7ea21dd9daea5ecab6b','C1':cfg['assets']['C1.glb']},'designs':opts,'selected':'B1','release':'HOLD'},indent=2)+'\n')
for k,b in opts.items(): print(k,{p:b[p] for p in ('high_low_m','riser_mm','tread_mm','extra_cut_m3')})

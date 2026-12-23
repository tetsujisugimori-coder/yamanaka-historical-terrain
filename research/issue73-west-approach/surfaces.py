"""Read fixed originals into an isolated local east/north/elevation grid."""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from osgeo import gdal
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'issue73-viewer'/'measure'))
from mesh_geometry import glb,xyz
E0,N0,H0=44671.121277226666,-93513.07235405142,548.66
YY=Path(__file__).resolve().parents[2]
PITCH=.125

def digest(p):
    b=p.read_bytes()
    return dict(sha256=hashlib.sha256(b).hexdigest(),sizeBytes=len(b))

def locked(p,d):
    if digest(p)!={k:d[k] for k in ('sha256','sizeBytes')}: raise ValueError('fixed file mismatch: '+str(p))
    return p

def get_tri(p,frame=None):
    return np.concatenate([xyz(f) for _,_,f in glb(p)])-np.array(frame or [0,0,0])

def sample(ts,x,y):
    out=np.full(x.shape,np.nan); xf=x.ravel(); yf=y.ravel(); flat=out.ravel()
    order=np.argsort(xf); sx=xf[order]
    for a,b,c in ts:
        det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(det)<1e-12: continue
        ids=order[np.searchsorted(sx,min(a[0],b[0],c[0])-1e-8):np.searchsorted(sx,max(a[0],b[0],c[0])+1e-8,side='right')]
        ids=ids[(yf[ids]>=min(a[1],b[1],c[1])-1e-8)&(yf[ids]<=max(a[1],b[1],c[1])+1e-8)]
        ex,ny=xf[ids]-a[0],yf[ids]-a[1]
        u=(ex*(c[1]-a[1])-ny*(c[0]-a[0]))/det
        v=((b[0]-a[0])*ny-(b[1]-a[1])*ex)/det
        ok=(np.minimum(np.minimum(u,v),1-u-v)>=-1e-8)
        af=ids[ok]
        flat[af]=np.fmax(flat[af],a[2]+u[ok]*(b[2]-a[2])+v[ok]*(c[2]-a[2]))
    return out

def terrain(pr74, x,y,k):
    cfg=json.loads((pr74/'config.json').read_text()); paths={'A':['castle.glb'],'C':['phase3b.glb','phase3i.glb','phase3i-inner.glb']}
    def box(file):
        p='terrain/'+file
        return json.loads(locked(pr74/p,cfg['assets'][p]).read_text())['bounds']
    b1,b2=box('phase3b.json'),box('phase3c.json')
    def inside(pts,b):return (pts[:,0]>b[0])&(pts[:,0]<b[2])&(pts[:,1]>b[1])&(pts[:,1]<b[3])
    ts=[]
    for name in paths[k]:
        p='terrain/'+name
        for o,_,f in glb(locked(pr74/p,cfg['assets'][p])):
            a=xyz(f); mid=a[:,:,:2].mean(1)
            if name in ('phase3b.glb','phase3i-inner.glb') and not o.get('extras',{}).get('surface',False):continue
            if name=='phase3b.glb' or o['name']=='nm-transition':a=a[~inside(mid,b2)]
            if o['name']=='nm-context':a=a[~inside(mid,b1)]
            a = a-np.array([-191.,-35.,548.66])
            a=a[(a[:,:,0].max(1)>=x.min())&(a[:,:,0].min(1)<=x.max())&(a[:,:,1].max(1)>=y.min())&(a[:,:,1].min(1)<=y.max())]
            if len(a):ts.append(a)
    return sample(np.concatenate(ts),x,y)

def dem(x,y):
    ds=gdal.Open(str(YY/'production/gis/castle-dem-1m.tif'))
    origin,dx,_,north,_,dy=ds.GetGeoTransform(); a=ds.ReadAsArray().astype(float)
    i=(E0+x-origin)/dx-.5;j=(N0+y-north)/dy-.5
    l,m=i.astype(int),j.astype(int);p,q=i-l,j-m
    return (1-p)*(1-q)*a[m,l]+p*(1-q)*a[m,l+1]+(1-p)*q*a[m+1,l]+p*q*a[m+1,l+1]-H0

if __name__=='__main__':
    pr74=Path(sys.argv[1])
    xx=np.arange(-26,8.001,.5); yy=np.arange(-12,12.001,.5); x,y=np.meshgrid(xx,yy)
    z=terrain(pr74,x,y,'C');a=dem(x,y)
    print('west corridor relative heights C | DEM (center)')
    for xi in np.arange(-23,3,.5):
        i=np.where(xx==xi)[0][0]; ys=np.array([-6,-4,-2,0,2,4,6]); j=np.searchsorted(yy,ys)
        print(f'{xi:5.1f}',np.round(z[j,i],2),round(a[j[3],i],2))

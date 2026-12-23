import struct
import json
import numpy as np
def local_matrix(n):
    if "matrix" in n: return np.array(n["matrix"]).reshape(4,4).T
    x,y,z,w=n.get("rotation",(0,0,0,1))
    a=np.eye(4); a[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])*np.array(n.get("scale",(1,1,1)))
    a[:3,3]=n.get("translation",(0,0,0))
    return a
def glb(p):
    raw=p.read_bytes(); magic,version,sz,jslen,jtype=struct.unpack_from("<4s4I",raw)
    assert (magic,version,sz,jtype)==(b"glTF",2,len(raw),0x4E4F534A)
    j=json.loads(raw[20:20+jslen]); blen,btype=struct.unpack_from("<2I",raw,20+jslen)
    assert btype==0x004e4942 and 28+jslen+blen==len(raw)
    b=raw[28+jslen:]
    def arr(ix):
        a=j["accessors"][ix]; v=j["bufferViews"][a["bufferView"]]
        assert v["buffer"]==0 and not a.get("sparse")
        dtype=np.dtype({5126:"<f4",5125:"<u4",5123:"<u2",5121:"u1"}[a["componentType"]])
        width={"SCALAR":1,"VEC3":3}[a["type"]]
        return np.ndarray((a["count"],width),dtype,buffer=b,offset=v.get("byteOffset",0)+a.get("byteOffset",0),strides=(v.get("byteStride",dtype.itemsize*width),dtype.itemsize))
    def walk(ix,parent):
        n=j["nodes"][ix]; m=parent@local_matrix(n)
        if "mesh" in n:
            pr=j["meshes"][n["mesh"]]["primitives"]; f=[]; v=[]
            for q in pr:
                assert q.get("mode",4)==4
                pos=arr(q["attributes"]["POSITION"])@m[:3,:3].T+m[:3,3]
                ids=arr(q["indices"]).ravel() if "indices" in q else np.arange(len(pos))
                v.append(pos); f.append(pos[ids.reshape(-1,3).astype(np.int64)])
            yield n,np.concatenate(v),np.concatenate(f)
        for a in n.get("children",[]):yield from walk(a,m)
    return [a for ix in j["scenes"][j.get("scene",0)]["nodes"] for a in walk(ix,np.eye(4))]

def xyz(pts): return np.asarray(pts)[...,[0,2,1]]*np.array([1,-1,1])
def clip(poly,other):
    """Clip CCW polygon against edges of CCW convex polygon. Keep 3rd coordinate."""
    for p,q in zip(other,other[1:]+other[:1]):
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            fa=(q[0]-p[0])*(a[1]-p[1])-(q[1]-p[1])*(a[0]-p[0])
            fb=(q[0]-p[0])*(b[1]-p[1])-(q[1]-p[1])*(b[0]-p[0])
            if fa>=-1e-10:out.append(a)
            if (fa<-1e-10)!=(fb<-1e-10):out.append(a+(b-a)*fa/(fa-fb))
        poly=out
        if not poly:break
    return poly
def area(poly):
    if len(poly)<3:return 0.
    p=np.asarray(poly);x=p[:,0]-p[0,0];y=p[:,1]-p[0,1]
    return abs(float(x@np.roll(y,-1)-y@np.roll(x,-1)))/2
def hull(poly):
    pts=sorted(set(tuple(np.round(row[:2],10)) for row in poly))
    def side(seq):
        out=[]
        for p in seq:
            while len(out)>=2:
                a,b=out[-2:]; d=(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
                if d>1e-9:break
                out.pop()
            out.append(p)
        return out[:-1]
    return side(pts)+side(reversed(pts))
def fit(p):
    return [*np.min(p,axis=0).tolist(),*np.max(p,axis=0).tolist()]
def polygon_box(p):return hull(p)
def height_at(t,x,y):
    a,b,c=t
    det=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
    if abs(det)<1e-12:return None
    u=((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/det
    v=((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/det
    if min(u,v,1-u-v)<-1e-9:return None
    return float(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))

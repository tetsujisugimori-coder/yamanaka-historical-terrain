"""Issue 94: reuse pinned display-GLB surface triangles. Work Cloud, NumPy, Blender 4.x."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import struct
import numpy as np

ORIGIN = (44862.121277226666, -93478.07235405142)
BOUNDS = (-202, -43, 22, 30)
SOURCES = {
    "castle": "85ecb2cc61e1279dc11bcb5a1fdedeec3fc22c406cbdc163500ed8378949171d",
    "phase3b": "894f76faa3b601bbfb65ec1f153de972f62c3b502135ac9e46e51bdaa4c42a4c",
    "phase3i": "67efa0217e1e3e41b15ec5aba2508d65e4f73bacff165da9bca67d0dd18b8830",
    "phase3i-inner": "a02c5a909314af12e094ea65dc30df96887c5b215d3eedf9f0db4b803fdbe83a",
}
REGIONS = {"phase3b":(-202,-43,-100,30), "phase3i-inner":(-100,-43,-68,30), "phase3i":(-68,-43,22,30)}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def meshes(path, names=None, expected=None):
    raw = path.read_bytes()
    if expected and sha(raw) != expected:
        raise ValueError("source SHA mismatch: "+path.name)
    if len(raw)<28 or struct.unpack_from("<4sII", raw)!= (b"glTF",2,len(raw)):
        raise ValueError("bad GLB header")
    size, typ = struct.unpack_from("<I4s", raw,12)
    length, kind = struct.unpack_from("<I4s", raw,20+size)
    if (typ,kind)!=(b"JSON", b"BIN\x00") or 28+size+length!=len(raw):
        raise ValueError("bad GLB chunks")
    data = json.loads(raw[20:20+size])
    def read(idx):
        a = data["accessors"][idx]
        v = data["bufferViews"][a["bufferView"]]
        dtype = {5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]]
        columns = {"SCALAR":1, "VEC3":3}[a["type"]]
        offset = v.get("byteOffset",0) + a.get("byteOffset",0)
        if v.get("buffer") != 0 or v.get("byteStride", columns*np.dtype(dtype).itemsize)!=columns*np.dtype(dtype).itemsize or a.get("sparse"):
            raise ValueError("unsupported accessor")
        return np.frombuffer(raw,dtype,count=a["count"]*columns,offset=28+size+offset).reshape(-1,columns)
    found = set()
    for node in data["nodes"]:
        name = node.get("name")
        if "mesh" not in node or (names and name not in names):
            continue
        if name in found or {"translation","matrix","rotation","scale","children"} & node.keys():
            raise ValueError("ambiguous or transformed terrain mesh: "+str(name))
        found.add(name)
        parts = []
        for p in data["meshes"][node["mesh"]]["primitives"]:
            if p.get("mode",4)!=4:
                raise ValueError("not triangles")
            a = read(p["attributes"]["POSITION"]).astype("float64")
            ids = read(p["indices"]).reshape(-1,3)
            if ids.max()>=len(a) or not np.isfinite(a).all():
                raise ValueError("invalid geometry")
            a = a[:,(0,2,1)]
            a[:,1] *= -1 # glTF E,Up,S to native E,N,Up
            parts.append(a[ids])
        yield name, np.concatenate(parts)
    if names and found!=set(names):
        raise ValueError("missing named mesh")

def clip(poly, axis, limit, sign):
    out=[]
    for v,w in zip(poly,poly[1:]+poly[:1]):
        a=(v[axis]-limit)*sign >= 0
        b=(w[axis]-limit)*sign >= 0
        if a:
            out.append(v)
        if a!=b:
            t=(limit-v[axis])/(w[axis]-v[axis])
            out.append(v+t*(w-v))
    return out

class Ground:
    def __init__(self,tri):
        self.tri = tri
        self.cells = {}
        for i,t in enumerate(tri):
            lo=np.floor(t[:,:2].min(axis=0)).astype(int)
            hi=np.floor(t[:,:2].max(axis=0)).astype(int)
            for e in range(lo[0],hi[0]+1):
                for n in range(lo[1],hi[1]+1):
                    self.cells.setdefault((e,n),[]).append(i)

    def sample(self,e,n):
        values=[]
        for i in self.cells.get((math.floor(e),math.floor(n)),[]):
            a,b,c=self.tri[i].tolist()
            den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-13:
                continue
            u=((b[1]-c[1])*(e-c[0])+(c[0]-b[0])*(n-c[1]))/den
            v=((c[1]-a[1])*(e-c[0])+(a[0]-c[0])*(n-c[1]))/den
            if min(u,v,1-u-v)>=-1e-8:
                values.append(a[2]*u+b[2]*v+c[2]*(1-u-v))
        return max(values) if values else None

def cropped(tri,box):
    e0,n0,e1,n1=box
    mn=tri.min(axis=1); mx=tri.max(axis=1)
    for t in tri[(mn[:,0]<=e1)&(mx[:,0]>=e0)&(mn[:,1]<=n1)&(mx[:,1]>=n0)]:
        p=list(t)
        for aa,bb,cc in [(0,e0,1),(0,e1,-1),(1,n0,1),(1,n1,-1)]:
            p=clip(p,aa,bb,cc)
            if not p:break
        for j in range(1,len(p)-1):
            a,b,c=p[0],p[j],p[j+1]
            cr=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
            if abs(cr)>1e-10:
                yield [a,b,c] if cr>0 else [a,c,b]

def geometric_assessment(rows):
    if len(rows)<2 or any(r[-1] is None for r in rows):
        return {"support":"FAIL","max_abs_grade_pct":None}
    grades=[100*abs(b[-1]-a[-1])/(b[0]-a[0]) for a,b in zip(rows,rows[1:])]
    return {"support":"PASS","max_abs_grade_pct":round(max(grades),3),"multilevel_review":"REQUIRED" if max(grades)>25 else "NOT_INDICATED","safe_walk":"NOT_TESTED"}

def sampled(line, surface, interval=.25):
    points=[]; distance=0
    for i,((e,n),(e1,n1)) in enumerate(zip(line,line[1:])):
        span=math.hypot(e1-e,n1-n); count=math.ceil(span/interval)
        for j in range(int(i>0),count+1):
            q=j/count; x=e+(e1-e)*q;y=n+(n1-n)*q
            points.append([distance+q*span,x,y,surface.sample(x,y)])
        distance+=span
    return points

def generate(data,out,config):
    out.mkdir(parents=True,exist_ok=True)
    meshes_a=list(meshes(data/"castle.glb",["A_castle_current"],SOURCES["castle"]))
    cut={"A__current":[(meshes_a[0][0],np.array(list(cropped(meshes_a[0][1],BOUNDS))))],"C__inferred":[]}
    slices={}
    for key,box in REGIONS.items():
        names={"wb-gate.surface.path","wb-moat.surface.earth","wb-bailey.surface.grass"} if key=="phase3b" else None
        sub=[]
        for nm,tri in meshes(data/(key+".glb"),names,SOURCES[key]):
            t=np.array(list(cropped(tri,box)))
            if t.size:
                sub.append(t)
                cut["C__inferred"].append((nm,t))
        slices[key]=Ground(np.concatenate(sub))
    cground=Ground(np.concatenate([t for _,t in cut["C__inferred"]]))
    aground=Ground(cut["A__current"][0][1])
    stations=config["stations_EN"]
    if tuple(config["origin_EN"]) != ORIGIN or config["crs"]!="EPSG:6676":
        raise ValueError("coordinate-frame mismatch")
    routes=config["routes"]
    path={}
    coords={}
    for label,points in routes.items():
        pts=[stations[k] for k in points]
        c=sampled(pts,cground); a=sampled(pts,aground)
        path[label]=[c,a]
        coords[label]={"distance_m":round(c[-1][0],3),"sample_count":len(c),**geometric_assessment(c)}
    seams={}
    for ii,(l,r) in enumerate(zip(list(slices),list(slices)[1:])):
        x=REGIONS[l][2]; samples=[]
        for n in np.arange(-43,30.001,.25):
            h=slices[l].sample(x,n); j=slices[r].sample(x,n)
            samples.append((float(n),h,j))
        good=[abs(a-b) for _,a,b in samples if a is not None and b is not None]
        seams[f"{l} -> {r}"]={"shared_sample_count":len(good),"tested":len(samples),"maximum_height_divergence_m":round(max(good),6) if good else None}
    outmeta={"model":"Issue94 / research-only","ground_change":{"cut_m3":0,"fill_m3":0,"graded_area_m2":0,"scope":"No earthworks in this candidate; not a statement of historical volumes."},
      "C_access_mode":"observation-stations-only","not_historic_route":True,
      "station_E_N_A_C":{k:[*v,aground.sample(*v),cground.sample(*v)] for k,v in stations.items()},
      "routes":coords,"seams":seams,"source_sha256":SOURCES,"crs":"EPSG:6676","origin_EN":ORIGIN,"units":"m",
      "triangles":{k:sum(len(t) for _,t in vs) for k,vs in cut.items()},"history":{"B":"No new evidenced geometry","C":"Phase 3i and Phase 3B reference terrain","D":"display station markers; no inferred water flow shown"}}
    (out/"metrics.json").write_text(json.dumps(outmeta,ensure_ascii=False,indent=2)+"\n")
    gj={"type":"FeatureCollection","name":"issue94-research-stations-and-comparison","crs":{"type":"name","properties":{"name":"EPSG:6676"}},"features":[]}
    for k,(e,n) in stations.items():
        gj["features"].append({"type":"Feature","properties":{"id":k,"basis":"D marker, not historical point"},"geometry":{"type":"Point","coordinates":[ORIGIN[0]+e,ORIGIN[1]+n]}})
    for label,(cs,aa) in path.items():
        with (out/(label+".csv")).open("w") as f:
            w=csv.writer(f);w.writerow(["distance_m","local_e_m","local_n_m","C_z_m","A_z_m"])
            for a,b in zip(cs,aa):w.writerow([*(f"{x:.8f}" if x is not None else "" for x in a),f"{b[-1]:.8f}" if b[-1] is not None else ""])
        gj["features"].append({"type":"Feature","properties":{"id":label,"basis":"not accepted walk","grade":coords[label]["max_abs_grade_pct"]},
         "geometry":{"type":"LineString","coordinates":[[ORIGIN[0]+x,ORIGIN[1]+y] for _,x,y,_ in cs]}})
    (out/"reference.geojson").write_text(json.dumps(gj,ensure_ascii=False)+"\n")
    with (out/"terrain.json").open("w") as f:
        json.dump({k:[(nm,t.tolist()) for nm,t in vs] for k,vs in cut.items()},f,separators=(",",":"))
    print(json.dumps(outmeta,ensure_ascii=False,indent=2))

if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("data",type=Path);arg.add_argument("output",type=Path)
    p=arg.parse_args()
    generate(p.data,p.output,json.loads(Path(__file__).with_name("assembly.json").read_text()))

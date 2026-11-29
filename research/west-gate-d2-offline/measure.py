"""Audit fixed-source GLB positions and sampled pose / rendered terrain overlap.
Requires Python 3.10+ and numpy. Run from the scratch audit directory.
"""
import hashlib,itertools,json,os,struct,subprocess
from collections import Counter
from pathlib import Path
import numpy as np

Y=Path(os.environ.get("D2_YAMA_REPO","y"))
C=Path(os.environ.get("D2_CASTLE_REPO","c"))
def load(path): return json.loads(path.read_text())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def git(p,ref): return subprocess.check_output(["git","-C",str(p),"rev-parse",ref],text=True).strip()
assert git(Y,"HEAD")=="b1891f33553f4c38815b3adb31984a8432831481"
assert git(C,"HEAD")=="c2f2ed8f5170d372208d739276eb0bca4d5c110a"
assert git(Y,"HEAD^{tree}")=="ece27faf32f981d481882b81b6c861b54a19c515"
assert git(C,"HEAD^{tree}")=="a1a81970fda151a06a2748c540d9a1339b826bfb"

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
def clipped_report(p,triangles,names):
    h=hull(p);bounds=np.array(fit(p)); area0=area(h); z=[]
    for tri,id in zip(triangles,names):
        clipped=clip(list(tri),h); ac=area(clipped)
        if ac>1e-10:z.append((id,ac,min(float(v[2]) for v in clipped),max(float(v[2]) for v in clipped)))
    if not z:return {"status":"UNKNOWN","reason":"no triangles"}
    low=min(i[2] for i in z); high=max(i[3] for i in z)
    cover=sum(i[1] for i in z)
    return {"status":"MEASURED" if abs(cover-area0)<1e-7 else "UNKNOWN_COVERAGE","triangle_count":len(z),"terrain_meshes":sorted(set(i[0] for i in z)),"footprint_area":area0,"triangle_intersection_area_sum":cover,
      "terrain_min_max":[low,high],"underside_min_max_above_terrain":[bounds[2]-high,bounds[2]-low],
      "top_min_max_above_terrain":[bounds[5]-high,bounds[5]-low],"bounds_e_n_h":bounds.tolist()}

geo=load(Y/"public/data/phase3b.json"); inner=load(Y/"public/data/phase3c.json")
xf=[x for x in inner["stations"] if x["id"]=="ic-station-westgate"][0]
origin=geo["origin"]
assets={n:glb(Y/f"public/data/{n}.glb") for n in ["phase3b","phase3i","phase3i-inner","castle"]}
cparts={n["name"]:xyz(v) for n,v,_ in assets["phase3b"] if n["name"].startswith("wb-gate.gate.")}
cside={n["name"]:xyz(v) for n,v,_ in assets["phase3b"] if n["name"].startswith("wb-gate.side.")}
cp=[(np.min(q,axis=0)+np.max(q,axis=0))/2 for n,q in cparts.items() if ".post." in n]
ce,cn,_=tuple((cp[0]+cp[1])/2)
support_list=set(n["extras"]["groundHeight"] for n,_,_ in assets["phase3b"] if n["name"].startswith("wb-gate.gate."))
assert len(support_list)==1
H=support_list.pop()

def triset(fnames):
    rows=[];labels=[]
    for glb_name in fnames:
        for n,_,tt in assets[glb_name]:
            g=n["name"]; tt=xyz(tt)
            if glb_name in ["phase3b","phase3i-inner"] and n.get("extras",{}).get("surface") is not True:continue
            if glb_name=="phase3i" and g=="nm-context":
                ctr=np.mean(tt,axis=1);a,b,c,d=geo["bounds"];tt=tt[~((ctr[:,0]>a)&(ctr[:,0]<c)&(ctr[:,1]>b)&(ctr[:,1]<d))]
            if (glb_name=="phase3i" and g=="nm-transition") or glb_name=="phase3b":
                ctr=np.mean(tt,axis=1);a,b,c,d=inner["bounds"];tt=tt[~((ctr[:,0]>a)&(ctr[:,0]<c)&(ctr[:,1]>b)&(ctr[:,1]<d))]
            if len(tt)==0:continue
            mn=tt.min(axis=1);mx=tt.max(axis=1)
            tt=tt[(mn[:,0]<ce+8)&(mx[:,0]>ce-8)&(mn[:,1]<cn+8)&(mx[:,1]>cn-8)]
            rows.extend(tt);labels+=([glb_name+":"+g]*len(tt))
    return rows,labels
terrain,tn=triset(["phase3i","phase3b","phase3i-inner"])
current,an=triset(["castle"])
def ground(e,n,terr,names):
    points=[(z,id) for t,id in zip(terr,names) if (z:=height_at(t,e,n)) is not None]
    return None if not points else {"height":max(p[0] for p in points),"hits":points}

catalog=load(C/"assembly/stage4b-wave3/catalog.json")
defs={}
for d in catalog["definitions"]:
    g=C/d["glb"]; assert sha(g)==d["glb_sha256"]
    objs=glb(g); assert {n["name"] for n,_,_ in objs}==set(d["nodes"])
    vs=np.concatenate([v for n,v,_ in objs]); defs[(d["id"],d["revision"])]=(d,xyz(vs))
prov={}
for fn in ["SHA256SUMS","wave2-SHA256SUMS","wave3-SHA256SUMS"]:
    lines=(C/"docs/stage4b"/fn).read_text().splitlines()
    for line in lines:
        hash,p=line.split(maxsplit=1); assert sha(C/p)==hash,(fn,p)
    prov[fn]={"entries":len(lines),"file_sha256":sha(C/"docs/stage4b"/fn),"status":"PASS"}
direct={}
for (id,version),(d,_) in defs.items():
    m=load(C/d["manifest"]); files={}
    for key, row in m.get("files",{}).items():
        if isinstance(row,dict) and "sha256" in row:
            path=row.get("repository_path")
            if not path:path=str(Path(d["manifest"]).parent/row["path"])
            assert sha(C/path)==row["sha256"], (id, key, path)
            files[key]={"path":path,"sha256":row["sha256"],"bytes":(C/path).stat().st_size}
    direct[id]={"revision":version,"glb":d["glb"],"glb_sha256":d["glb_sha256"],"manifest":d["manifest"],"manifest_sha256":sha(C/d["manifest"]),"manifest_files":files}

def rotate(p,deg):
    a=np.radians(deg); r=np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
    return p@r
def place(p):
    return p[..., [1,0,2]]*np.array([1.,-1.,1.])+np.array([ce-.2,cn,H])
poses=load(Path("poses.json"))
assembly_id="YAM-WEST-GATE-SUPPORT-D2"
closed=load(C/"assembly/stage4b-wave3/example.json")
assert len(closed["instances"])==31 and len(closed["connections"])==14
assert {p["id"]:p for p in closed["instances"]}=={p["id"]:p for p in poses["closed"]["instances"]}
assert len({ig["id"] for ig in closed["instances"]})==31
pose_result={}; near=[]
for name,model in poses.items():
    assert len(model["instances"])==31 and len(model["connections"])==14
    rows={}
    for obj in model["instances"]:
        d,v=defs[(obj["definition_id"],obj["revision"])]
        p=place(rotate(v,90*obj["yaw_quarters"])+obj["translation_m"])
        row=clipped_report(p,terrain,tn)
        row["id"]=obj["definition_id"];row["revision"]=obj["revision"]
        if name=="closed" and any(obj["id"].endswith(s) for s in ("post","foot","base")):
            row["current_A_sensitivity"]=clipped_report(p,current,an)
        rows[obj["id"]]=row
        # CAD-supported cuboids except pivot/bearing. No AABB promotion for these.
        if obj["definition_id"] not in {"YAM-WEST-PIVOT","YAM-WEST-BEARING"}:
            for n,q in cside.items():
                bb=p[:,2]; qb=q[:,2]; overlap=min(bb.max(),qb.max())-max(bb.min(),qb.min())
                if overlap<=1e-7:continue
                a0=area(clip([np.array((*x,0.)) for x in hull(p)],hull(q)))
                if a0>1e-8:near.append({"pose":name,"d2":obj["id"],"c_adjacent":n,"cross_section_m2":float(a0),"vertical_overlap_m":float(overlap),"rectangular_extrusion_intersection_m3":float(a0*overlap)})
    by_id={obj["id"]:obj for obj in model["instances"]}
    joins=[]
    for entry in model["connections"]:
        sides=[]
        for side in ("a","b"):
            q=entry[side]
            instance=by_id[q["instance_id"]]
            d,_=defs[(instance["definition_id"],instance["revision"])]
            port=d["ports"][q["port"]]
            yaw=90*instance["yaw_quarters"]
            point=place(rotate(np.array(port["point_m"]),yaw)+instance["translation_m"])
            direction=rotate(np.array(port["outward"]),yaw)[[1,0,2]]*np.array([1,-1,1])
            sides.append({**q,"type":port["type"],"point_local_Enh":point.tolist(),"outward_Enh":direction.tolist()})
        a,b=sides
        distance=float(np.linalg.norm(np.array(a["point_local_Enh"])-b["point_local_Enh"]))
        dot=float(np.dot(a["outward_Enh"],b["outward_Enh"]))
        compatible=a["type"]==b["type"] and distance<1e-7 and abs(dot+1)<1e-9
        assert compatible,(name,a,b,distance,dot)
        joins.append({"a":a,"b":b,"nominal_port_separation_m":distance,"outward_dot":dot,"nominal_connection":"MATCH"})
    pose_result[name]={"parts":rows,"nominal_joins":joins,"connections":model["connections"],"definition_counts":dict(Counter(p["definition_id"] for p in model["instances"]))}

c_ground={n:clipped_report(p,terrain,tn) for n,p in cparts.items()}
side_positions={}
for name,e,n in [("C_left",ce,cp[1][1]),("C_right",ce,cp[0][1]),("D2_left",ce,cn+2.3),("D2_right",ce,cn-2.3),("centre",ce,cn),("observation_eye",*xf["eye"])]:
    side_positions[name]={"local_e_n":[e,n],"EPSG6676_e_n":[origin[0]+e,origin[1]+n],"restored_terrain":ground(e,n,terrain,tn),"current_terrain":ground(e,n,current,an)}

body={"schema":1,"source":{"yamanaka_head":git(Y,"HEAD"),"yamanaka_tree":git(Y,"HEAD^{tree}"),"castle_head":git(C,"HEAD"),"castle_tree":git(C,"HEAD^{tree}"),"castle_supply_assembly_id":assembly_id,"castle_workshop_catalog_baseline_id_not_supply_head":catalog["baseline_commit"],"supply_doc_sha256":sha(C/"docs/stage4b/west-gate-wave3.md"),"castle_aggregate_hash_lists":prov,"parts":direct,
   "yamanaka_glb_sha256":{n:sha(Y/f"public/data/{n}.glb") for n in assets}, "yamanaka_production_d0_sha256":sha(Y/"src/assets/west-gate-left-leaf-d0.glb")},
   "transform":{"survey_control_fit":"NOT_ESTABLISHED","orientation":"e=Y+y_align, n=-X+n_align, h=Z+H; GLB (x,y,z) -> (e,h,s)=(-z+y_align,y+H,x-n_align); yaw -90 degrees around viewer Y; one rigid placement, 1x vertical and scale", "assembly_input_unit":"m; CAD / 1000","assembly_origin_web":[float(ce-.2),H,float(-cn)],"EPSG_origin_e_n_h":origin,"gate_centre_web":[float(ce),H,float(-cn)],"gate_centre_EPSG_e_n_h":[float(ce+origin[0]),float(cn+origin[1]),H],"c_post_centres_xnh":np.asarray(cp).tolist()},
   "sample_scope":{"terrain":"GLB triangles, nominal 1x, same patch-centroid exclusion used by main; vertical footprint polygon clip. D2 curved parts use conservative hull/minimum AABB height. Coverage check sums projected clipped areas; uppermost point-ray separately recorded.", "opening_poses":"4 supplied poses only, no angle-interpolation or real-solid guarantee", "adjacent_geometry":"C side-fence posts/rails vs D2 box parts at each sample only; curved hardware excluded", "survey_or_site":"UNKNOWN"},
   "terrain_rows":{"projected_c_triangles":len(terrain),"projected_current_triangles":len(current),"seat_and_eye":side_positions,"c_parts":c_ground},
   "d2_poses":pose_result,"d2_vs_C_side_fence_positive_box_intersections":near,"observation_original_station":xf,"no_new_C_design":"4.2m study requires separately designed parts, not scaling or relocating the fixed assets; Castle prior calculated nominal 40mm→−360mm centre rail gap only for relocation thought experiment."}
print(json.dumps(body,ensure_ascii=False,indent=2))

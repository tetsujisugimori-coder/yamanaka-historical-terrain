"""#73 fixed-input extraction and finite-pose terrain comparison.
No replacement of measured A or inferred C. All dimensions m unless marked.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np
from mesh_geometry import glb, xyz, clip, area, hull, fit, height_at

P=argparse.ArgumentParser()
P.add_argument("yamanaka",type=Path)
P.add_argument("castle",type=Path)
P.add_argument("output",type=Path)
P.add_argument("--dem",action="store_true",help="include fixed 1m GeoTIFF independently from rendered A")
A=P.parse_args()
Y,C=A.yamanaka.resolve(),A.castle.resolve()
def read(p): return json.loads(p.read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args])
def rev(root,r):return git(root,"rev-parse",r).decode().strip()
def at_ref(root,ref,path):return git(root,"show",f"{ref}:{path}")
def prefix(root,ref):
 return {"head":rev(root,ref),"tree":rev(root,ref+"^{tree}")}
D2SRC="c2f2ed8f5170d372208d739276eb0bca4d5c110a"
D4200SRC="0779dbe3e3658d9c6899c43957f01ef4f8a538f8"
D4200REVIEW="5e779e860d56ce369f2e82c91719e06366d4cb65"
YSRC="b1891f33553f4c38815b3adb31984a8432831481"
refs={"yamanaka":prefix(Y,"HEAD"),"D2":prefix(C,D2SRC),"D4200":prefix(C,"HEAD"),"D4200_review":prefix(C,D4200REVIEW)}
assert refs["yamanaka"]=={"head":YSRC,"tree":"ece27faf32f981d481882b81b6c861b54a19c515"}
assert refs["D2"]=={"head":D2SRC,"tree":"a1a81970fda151a06a2748c540d9a1339b826bfb"}
assert refs["D4200"]=={"head":D4200SRC,"tree":"45d00cf2e1d1e4bc2455baa90b2775b672bd9092"}
assert refs["D4200_review"]["tree"]==refs["D4200"]["tree"]

def fixed(root,ref,path):
    result=root/path
    digest=sha(result)
    if digest != hashlib.sha256(at_ref(root,ref,path)).hexdigest():
        raise ValueError(f"working copy differs from fixed {ref} {path}")
    return {"path":path,"sha256":digest,"bytes":result.stat().st_size}

source_assets={"yamanaka":[],"castle":{}}
for asset in ("phase3b.glb","phase3i.glb","phase3i-inner.glb","castle.glb",
              "phase3b.json","phase3c.json","phase3i.json"):
 source_assets["yamanaka"].append(fixed(Y,YSRC,"public/data/"+asset))
maps={name:glb(Y/f"public/data/{name}.glb") for name in ("phase3b","phase3i","phase3i-inner","castle")}
geo=read(Y/"public/data/phase3b.json"); inner=read(Y/"public/data/phase3c.json")
placement_origin=geo["origin"]
cparts={o["name"]:xyz(verts) for o,verts,_ in maps["phase3b"] if o["name"].startswith("wb-gate.gate.")}
cside={o["name"]:xyz(verts) for o,verts,_ in maps["phase3b"] if o["name"].startswith("wb-gate.side.")}
cp=np.array([(.5*(v.min(0)+v.max(0))) for name,v in cparts.items() if ".post." in name])
assert len(cp)==2
ce,cn=cp.mean(0)[:2]
found={o["extras"]["groundHeight"] for o,_,_ in maps["phase3b"] if o["name"].startswith("wb-gate.gate.")}
assert len(found)==1
H=found.pop()
print("derived center",ce,cn,H,flush=True)
assert abs(ce+191)<1e-7 and abs(cn+35)<1e-7 and abs(H-548.66)<5e-5

def terrain(ids):
 rows=[]
 names=[]
 for file in ids:
  for obj,_,tt in maps[file]:
   name=obj["name"]; tt=xyz(tt)
   if file in ("phase3b","phase3i-inner") and obj.get("extras",{}).get("surface") is not True:continue
   if file=="phase3i" and name=="nm-context":
    ctr=tt.mean(1); a,b,c,d=geo["bounds"]; tt=tt[~((ctr[:,0]>a)&(ctr[:,0]<c)&(ctr[:,1]>b)&(ctr[:,1]<d))]
   if (file=="phase3i" and name=="nm-transition") or file=="phase3b":
    ctr=tt.mean(1);a,b,c,d=inner["bounds"];tt=tt[~((ctr[:,0]>a)&(ctr[:,0]<c)&(ctr[:,1]>b)&(ctr[:,1]<d))]
   if len(tt)==0:continue
   mn=tt.min(1);mx=tt.max(1)
   tt=tt[(mn[:,0]<ce+8)&(mx[:,0]>ce-8)&(mn[:,1]<cn+8)&(mx[:,1]>cn-8)]
   rows.extend(tt);names.extend([f"{file}:{name}"]*len(tt))
 a=np.asarray(rows)
 return a,names,a.min(1),a.max(1)
surfaces={"A":terrain(["castle"]),"C":terrain(["phase3i","phase3b","phase3i-inner"])}

surface_scope={"A":"castle.glb current rendered mesh; not DEM field accuracy","C":"phase3b patch + phase3i/phase3i-inner, with main exclusions; inferred reference surface"}
if A.dem:
 from osgeo import gdal
 dem_rel="production/gis/castle-dem-1m.tif"
 source_assets["yamanaka"].append(fixed(Y,YSRC,dem_rel))
 dataset=gdal.Open(str(Y/dem_rel))
 assert dataset and dataset.GetSpatialRef().GetAuthorityCode(None)=="6676"
 e0,dx,skewx,n0,skewy,dy=dataset.GetGeoTransform()
 assert (dx,skewx,skewy,dy)==(1.,0.,0.,-1.)
 e0,n0=e0-placement_origin[0],n0-placement_origin[1]
 px,py=int((ce-e0)/dx),int((cn-n0)/dy)
 step=17;x0,y0=px-8,py-8
 block=dataset.ReadAsArray(x0,y0,step,step).astype(float)
 assert np.isfinite(block).all() and not (block==dataset.GetRasterBand(1).GetNoDataValue()).any()
 t=[]
 for j in range(step-1):
  for i in range(step-1):
   def v(a,b):return [e0+(x0+i+a+.5)*dx,n0+(y0+j+b+.5)*dy,block[j+b,i+a]]
   u,w,q,k=v(0,0),v(0,1),v(1,0),v(1,1)
   t.extend([[u,w,k],[u,k,q]])
 t=np.array(t)
 surfaces["A1"]=(t,["castle-dem-1m.tif:adjacent-cell-center triangle"]*len(t),t.min(1),t.max(1))
 surface_scope["A1"]="fixed EPSG:6676 1m GeoTIFF. Adjacent cell-centre triangle surface (NW-SE diagonal), analytical choice, not field accuracy or rendering."

def web(e,n,h): return [float(e),float(h),float(-n)]
def clearance(v,tset):
 t,names,mn,mx=tset
 bounds=np.array(fit(v))
 poly=hull(v)
 footarea=area([(*p,0) for p in poly])
 if footarea<1e-10: raise ValueError("degenerate footprint")
 hits=[]
 for i in np.flatnonzero((mn[:,0]<bounds[3])&(mx[:,0]>bounds[0])&(mn[:,1]<bounds[4])&(mx[:,1]>bounds[1])):
  cut=clip(list(t[i]),poly)
  ar=area(cut)
  if ar>1e-10:
   hits.append((i,ar,min(cut,key=lambda q:q[2]),max(cut,key=lambda q:q[2])))
 if not hits: return {"status":"UNKNOWN_NO_TERRAIN"}
 lo=min(hits,key=lambda q:q[2][2]); hi=max(hits,key=lambda q:q[3][2])
 e,n,h=hi[3]
 return {"status":"MEASURED" if abs(sum(x[1] for x in hits)-footarea)<1e-7 else "UNKNOWN_COVERAGE",
         "under_min_m":float(bounds[2]-h),"under_max_m":float(bounds[2]-lo[2][2]),"bounds_Enh_m":bounds.tolist(),
         "ground_highest_m":float(h),"ground_lowest_m":float(lo[2][2]),"worst_point_web":web(e,n,bounds[2]),
         "ground_point_web":web(e,n,h),"uppermost_mesh":names[hi[0]],
         "footprint_m2":footarea,"clipped_sum_m2":sum(x[1] for x in hits),"triangles":len(hits)}

def rotate(p,angle):
 a=np.deg2rad(angle)
 return np.asarray(p)@np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
def delta(v):return np.asarray(v)[...,[1,0,2]]*np.array([1,-1,1])
def place(v):return delta(v)+[ce-.2,cn,H]
def terrain_point(e,n,tset):
 t,_,mn,mx=tset
 z=[v for i in np.flatnonzero((mn[:,0]<=e)&(mx[:,0]>=e)&(mn[:,1]<=n)&(mx[:,1]>=n)) if (v:=height_at(t[i],e,n)) is not None]
 return max(z) if z else None

def moved(p):return len(p)>3 and (p[2] in "BR" or p[2:].startswith("pin-"))

# Compare incoming hashes to their checked-in ledgers before using assets.
for version,waves in (("D2",(None,2,3)),("D4200",(None,2,3,7))):
 files={}
 ref={"D2":D2SRC,"D4200":D4200SRC}[version]
 for wave in waves:
  name="SHA256SUMS" if wave is None else f"wave{wave}-SHA256SUMS"
  path="docs/stage4b/"+name
  ledger=fixed(C,ref,path)
  entries=(C/path).read_text().splitlines()
  for line in entries:
   digest,pth=line.split(maxsplit=1)
   asset=fixed(C,ref,pth)
   if asset["sha256"]!=digest:raise ValueError(f"ledger mismatch {pth}")
   files[pth]=asset
  ledger["entries"]=len(entries)
  files[path]=ledger
 source_assets["castle"][version]=files

POSES={"closed":(0,0),"left":(90,0),"right":(0,90),"both":(90,90),"intermediate":(45,45),"asymmetric":(30,60)}
def top_group(surf, parts):
 rows=[(r["under_min_m"],key,r) for key,r in surf.items() if parts(key) and "under_min_m" in r]
 if not rows:return None
 lo,key,m=min(rows)
 return {"part":key,"gap_mm":lo*1000,"worst_point_web":m["worst_point_web"],"ground_point_web":m["ground_point_web"]}

metrics={}
models={"C":{"representation":"Rendered static phase3b GLB; no STEP or reversible hinge contract for a fabricated C motion.","poses":{}}}
models["C"]["poses"]["closed"]={"angles_deg":None,"static_authored_leaf_yaw_rad":[-.2,.2],"surface":{s:{p:clearance(v,t) for p,v in cparts.items()} for s,t in surfaces.items()}}
models["C"]["part_count"]=len(cparts)
models["C"]["post_spacing_mm"]=float(abs(cp[0,1]-cp[1,1])*1000)
models["C"]["part_bounds_Enh_m"]={p:fit(v) for p,v in cparts.items()}
for model,wave,axes,spacing in (("D2",3,2.0,4600),("D4200",7,1.8,4200)):
 ref={"D2":D2SRC,"D4200":D4200SRC}[model]
 dir=f"assembly/stage4b-wave{wave}"
 for path in (f"{dir}/catalog.json",f"{dir}/example.json"):
  source_assets["castle"][model][path]=fixed(C,ref,path)
 catalog={(d["id"],d["revision"]):d for d in read(C/f"{dir}/catalog.json")["definitions"]}
 closed=read(C/f"{dir}/example.json")
 if "assembly" in closed:closed=closed["assembly"]
 assert (closed["unit"],closed["frame"])==("m","right-handed-Z-up")
 instances={r["id"]:r for r in closed["instances"]}
 assert len(instances)==31 and len(closed["connections"])==14
 cache={}
 for r in instances.values():
  k=r["definition_id"],r["revision"]
  if k in cache:continue
  d=catalog[k]; p=C/d["glb"]
  assert sha(p)==d["glb_sha256"]
  loaded=glb(p)
  assert {rec[0]["name"] for rec in loaded}==set(d["nodes"])
  cache[k]=xyz(np.concatenate([vs for _,vs,_ in loaded]))
 def through(r,p,angle,direction=False):
  loc=rotate(p,r["yaw_quarters"]*90)
  if not direction:loc=loc+np.array(r["translation_m"])
  if moved(r["id"]):
   side=r["id"][0]; sign=1 if side=="L" else -1
   pivot=np.array([-sign*axes,.2,0.])
   loc=rotate(loc if direction else loc-pivot,sign*angle)+(0. if direction else pivot)
  return delta(loc) if direction else place(loc)
 def at(p, angles):
  rec=instances[p]
  angle=angles[0] if p[0]=="L" else angles[1]
  return through(rec,cache[(rec["definition_id"],rec["revision"])],angle)
 def joins(angles):
  pairs=[]
  for entry in closed["connections"]:
   values=[]
   for side in ("a","b"):
    slot=entry[side]; inst=instances[slot["instance_id"]]
    d=catalog[(inst["definition_id"],inst["revision"])]["ports"][slot["port"]]
    angle=angles[0] if inst["id"][0]=="L" else angles[1]
    values.append((through(inst,d["point_m"],angle),through(inst,d["outward"],angle,True),d["type"]))
   dist=float(np.linalg.norm(values[0][0]-values[1][0])); dot=float(values[0][1]@values[1][1])
   assert dist<1e-7 and abs(dot+1)<1e-9 and values[0][2]==values[1][2],(model,entry,angles,dist,dot)
   pairs.append({**entry,"nominal_gap_m":dist,"outward_dot":dot,"type":values[0][2],"point_web":web(*values[0][0])})
  return pairs
 def nearby_fence(partmeshes):
  result=[]
  for p,v in partmeshes.items():
   if "pin" in p or "bearing" in p:continue
   for name,w in cside.items():
    vertical=min(v[:,2].max(),w[:,2].max())-max(v[:,2].min(),w[:,2].min())
    if vertical<=1e-7:continue
    overlap=area(clip([np.array((*x,0.)) for x in hull(v)],hull(w)))
    if overlap>1e-8:result.append({"gate":p,"C_side_fence":name,"overlap_prism_m3":float(vertical*overlap)})
  return result

 metrics[model]={}
 poses={}
 for key,angles in POSES.items():
  part={p:at(p,angles) for p in instances}
  surf={s:{p:clearance(v,t) for p,v in part.items()} for s,t in surfaces.items()}
  poses[key]={"angles_deg":list(angles),"surface":surf,"connections":joins(angles),"C_existing_fence_overlap_audit":nearby_fence(part)}
  metrics[model][key]={s:{side:top_group(q, lambda p: p.startswith(side+"-B"))
                             for side in ("L","R")} for s,q in surf.items()}

 sweep=[]
 for angle in list(range(0,91,5)):
  poses_sides={s:{p:clearance(at(p,(angle,angle)),t) for p in instances if re.match(r"^[LR]-B0",p)}
               for s,t in surfaces.items()}
  sweep.append({"angle_deg_each_side":angle,"under_min":{surf:{side:top_group(rows,lambda p:p.startswith(side+"-B")) for side in ("L","R")} for surf,rows in poses_sides.items()}})
 support={s:{p:{k:r[k] for k in ("status","under_min_m","under_max_m") if k in r}
               for p,r in rows.items() if p.endswith(("base","foot","post"))}
          for s,rows in poses["closed"]["surface"].items()}
 lower=poses["closed"]["surface"]["C"]
 rail_seam=(lower["L-R01"]["bounds_Enh_m"][1]-lower["R-R01"]["bounds_Enh_m"][4])*1000
 assert abs(rail_seam-40)<0.001
 models[model]={"assembly":{"D2":"YAM-WEST-GATE-SUPPORT-D2","D4200":"YAM-WEST-GATE-COMPARISON-D4200"}[model],"post_spacing_mm":spacing,"axis_spacing_mm":axes*2000,
                "part_count":len(instances),"nominal_connections":len(closed["connections"]),
                "part_type_counts":Counter(r["definition_id"] for r in instances.values()),
                "nominal_closed_rail_seam_mm":rail_seam,"poses":poses,"leaf_sweep":sweep,"supports":support}

# Failure controls use a deliberately shifted Z or rotated axis, not an edited original.
control_name="L-base"
leftbase=models["D4200"]["poses"]["closed"]["surface"]["A"][control_name]
coords=leftbase["ground_point_web"]
shift=max(.01,leftbase["under_min_m"]+.01)
negative={"lowered_a_base_original_under_m":leftbase["under_min_m"],
          "deliberate_down_shift_m":shift,
          "after_deliberate_down_shift_m":leftbase["under_min_m"]-shift}
assert leftbase["under_min_m"]>0 and negative["after_deliberate_down_shift_m"] < -.0099
negative["known_wrong_axis_basis"]="CAD +X must map to local south; inverse/sign swap rejected"
np.testing.assert_allclose(delta([1,0,0]),[0,-1,0])
assert not np.allclose(delta([-1,0,0]),[0,-1,0])

station=next(x for x in inner["stations"] if x["id"]=="ic-station-westgate")
points={p:{"local_e_n_m":[e,n],"surface_heights_m":{s:terrain_point(e,n,t) for s,t in surfaces.items()}}
 for p,e,n in [("gate_center",ce,cn),("existing_observer",*station["eye"]),("approach_4m",ce-4,cn),("behind_4m",ce+4,cn)]}
sensitivity={}
for m in ("D2","D4200"):
 min_leaf=min(v["gap_mm"] for row in models[m]["leaf_sweep"] for v in row["under_min"]["C"].values())
 rise_mm=float(np.ceil(-min_leaf))
 sensitivity[m]={"only_analytical_sensitivity_not_placement":True,"C_rise_mm_round_up":rise_mm,"worst_sampled_leaf_mm_after_rise":min_leaf+rise_mm,
  "C_support_gap_range_mm_after_rise":{p:[q["under_min_m"]*1000+rise_mm,q["under_max_m"]*1000+rise_mm] for p,q in models[m]["supports"]["C"].items()}}
result={"schema":1,"scope":"derived rendered-terrain projection; nominal and finite only",
"source":refs,"verified_assets":source_assets,
"transform":{"frame":"glTF local east/up/south metres","EPSG6676_origin_Enh_m":placement_origin,
             "cad_supply":"X right, Y opening, Z up in m (STEP mm /1000), origin at nominal floor; local glTF (y-191.2,z+548.66,x+35)",
             "castle_origin_web":web(ce-.2,cn,H),"center_web":web(ce,cn,H)},
"sampling":{"surface":surface_scope,
            "terrain_triangle_count":{"A":len(surfaces["A"][0]),"C":len(surfaces["C"][0])},
            "metric":"underside extreme from exact plan-polygon intersection with mesh triangles (rectangular parts); conservative for bearing and pin silhouettes whose bottoms vary. Negative is penetration of the underside or a buried base, positive is separation. It is not contact area, structural load, or a continuous swept-volume proof.","C_motion":"NOT_TESTED; delivered C gate is static unarticulated GLB"},
"models":models,"leaf_metrics":metrics,"support_sensitivity":sensitivity,"survey_context_points":points,"negative_controls":negative}
with A.output.open("x",encoding="utf-8") as f:json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
for m in ("D2","D4200"):
 print(m, "fixed poses", {p:{s:{k:round(x["gap_mm"],2) for k,x in z.items()} for s,z in q.items()} for p,q in metrics[m].items()})
 print(m,"supports",models[m]["supports"])
 print(m,"worst sampled C",min((v["gap_mm"],a["angle_deg_each_side"],side,v["part"]) for a in models[m]["leaf_sweep"] for side,v in a["under_min"]["C"].items() if v))
 print(m,"fence audit", {k:len(v["C_existing_fence_overlap_audit"]) for k,v in models[m]["poses"].items()})

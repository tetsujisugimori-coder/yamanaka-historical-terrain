"""Read-only upstream STEP reuse and new D2/D4200 same-pose comparison."""
import argparse, importlib.util, json, math, os
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("castle", type=Path)
p.add_argument("out", type=Path)
a=p.parse_args()
root=a.castle.resolve()
s=importlib.util.spec_from_file_location("castle_wave7_sweep",root/"scripts/stage4b/wave7/sweep.py")
lib=importlib.util.module_from_spec(s);s.loader.exec_module(lib)
original=lib.BASE_DOC
baseline=lib.read(original)
result={"scope":"Nominal finite real STEP; one-part convex controls, 0.001 mm and 0.001 mm³ reporting thresholds; no continuous/site conformance claim","software":{"FreeCAD":".".join(lib.FC.Version()[:3]),"OCCT":lib.Part.OCC_VERSION},"models":{}}
doc=root/"assembly/stage4b-wave7/example.json"
candidate=lib.read(doc)
result["negative_controls"]=lib.negative_checks(baseline,candidate)
for name,doc,pivot,new in [("D2",root/"assembly/stage4b-wave3/example.json",2000,False),("D4200",doc,1800,True)]:
 shapes=lib.read(doc)
 # Both have support parts; Wave 7 library's 'new' also changes contact areas.
 def expected_area(n,m,_new):
  original_area=ea(n,m,new)
  return original_area
 ea=lib.expected_area
 lib.expected_area=expected_area
 try:
  positions,pairs=lib.evaluate(shapes,pivot,True)
 finally:lib.expected_area=ea
 failures=[r for r in pairs if r["failures"]]
 result["models"][name]={"placements":len(shapes),"poses":positions,"STEP_pair_count":len(pairs),"pair_angle_count":sum(r["samples"] for r in pairs),"failure_pairs":failures,
                         "closest_undesignated":min((x["minimum_mm"],x["parts"],x["closest_ab_deg"]) for x in pairs if x["designated_contact_mm2"] is None)}
 print(name,len(pairs),sum(r["samples"] for r in pairs),len(failures),flush=True)
with a.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)

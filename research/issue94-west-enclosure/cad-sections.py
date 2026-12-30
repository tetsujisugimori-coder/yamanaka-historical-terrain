"""Editable 3D transect polylines (not proposed road geometry)."""
import csv,math,sys
from pathlib import Path
import FreeCAD as App
import Part

root=Path(sys.argv[1])
doc=App.newDocument("Issue94ReferenceTransects")
count=0
for p in sorted(root.glob("*_comparison.csv")):
    with p.open() as handle:
        pnts=list(csv.DictReader(handle))
    for mode in ("A","C"):
        def xyz(r):
            v=[1000*float(r[k]) for k in ["local_e_m","local_n_m",mode+"_z_m"]]
            assert all(math.isfinite(x) for x in v)
            return App.Vector(*v)
        o=doc.addObject("Part::Feature",mode+"_"+p.stem)
        o.Shape=Part.makePolygon([xyz(r) for r in pnts])
        o.addProperty("App::PropertyString","Evidence","Research")
        o.Evidence="Survey comparison wire. Local ENU in mm (EPSG:6676 source in m). Not a submission of a footpath."
        assert len(o.Shape.Edges)==len(pnts)-1
        count+=1
assert count==8
doc.recompute()
p=root/"nishinomaru-transects.FCStd"
doc.saveAs(str(p));App.closeDocument(doc.Name)
chk=App.openDocument(str(p))
assert len(chk.Objects)==8 and all(o.Shape.isValid() for o in chk.Objects)
print("FreeCAD FCStd 8 editable survey wires re-opened; not proposed routes")

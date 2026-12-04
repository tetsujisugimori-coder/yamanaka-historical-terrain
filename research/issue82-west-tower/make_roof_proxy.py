#!/usr/bin/env python3
"""Make optional spatial envelope slabs; roof material, joinery and historic dimensions unspecified."""
from pathlib import Path
import FreeCAD as App, Part, json
out=Path(__file__).resolve().parent
V=App.Vector
doc=App.newDocument('RoofEnvelope')
src=App.openDocument(str(out/'roof-one.FCStd'))
rows=[]
for i,(a,b) in enumerate([(-1600,0),(0,1600)]):
 lo=lambda x:6620-.5*abs(x)
 p=[V(a,-1520,lo(a)), V(b,-1520,lo(b)), V(b,-1520,lo(b)+60), V(a,-1520,lo(a)+60)]
 s=Part.Face(Part.makePolygon(p+[p[0]])).extrude(V(0,3040,0))
 assert s.isValid() and all(s.common(o.Shape).Volume<1e-5 for o in src.Objects if o.TypeId=='Part::Feature')
 o=doc.addObject('Part::Feature',('EnvelopeWest' if i==0 else 'EnvelopeEast'));o.Shape=s;o.Label=o.Name+' (spatial envelope, not roof design)'
 verts,tris=s.tessellate(.1)
 rows.append({'name':o.Name,'verts_m_z_up':[[x/1000 for x in v] for v in verts],'tris':tris})
assert doc.Objects[0].Shape.common(doc.Objects[1].Shape).Volume<1e-5
doc.recompute()
doc.saveAs(str(out/'roof-shape-proxy.FCStd'))
Part.export(doc.Objects,str(out/'roof-shape-proxy.step'))
assert len(Part.read(str(out/'roof-shape-proxy.step')).Solids)==2
(out/'roof-shape-proxy.mesh.json').write_text(json.dumps({'unit':'metre','frame':'CAD x east,y north,z up; gltf X,Z,-Y','roof_proxy_only':True,'building_skin_not_located':True,'extents_m':[3.20,3.04,6.68],'shapes':rows},indent=2)+'\n')

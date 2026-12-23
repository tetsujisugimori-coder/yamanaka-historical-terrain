"""Create EPSG:6676 overlays, preserving fixed model source unchanged."""
from pathlib import Path
import sys,json
from osgeo import ogr,osr
from qgis.core import QgsApplication,QgsProject,QgsCoordinateReferenceSystem,QgsVectorLayer,QgsRectangle,QgsReferencedRectangle
out=Path(sys.argv[1]).resolve();old=Path(sys.argv[2])
o=json.loads((out/'lining-results.json').read_text())['origin_ENH']
doc=json.loads((old/'outfall/outfall.json').read_text())
app=QgsApplication([],False);app.initQgis()
p=out/'West-Gate-Drain-GIS.gpkg'
if p.exists():raise FileExistsError(p)
ds=ogr.GetDriverByName('GPKG').CreateDataSource(str(p))
S=osr.SpatialReference();S.ImportFromEPSG(6676)
def add(l,g,*,idx=None):
 f=ogr.Feature(l.GetLayerDefn());f.SetGeometry(g)
 if idx is not None:f.SetField('trial',idx)
 assert not l.CreateFeature(f)
paths={'north_ditch':doc['existing_north_drain_ENZlocal_m'],**{k+'_capped_hypothesis':v for k,v in doc['curves_ENZlocal_m'].items()}}
names=[]
for name,coords in paths.items():
 l=ds.CreateLayer(name,S,ogr.wkbLineString25D);g=ogr.Geometry(ogr.wkbLineString25D)
 for x,y,z in coords:g.AddPoint(x+o[0],y+o[1],z+o[2])
 add(l,g);l=None;names.append(name)
for mode in 'BC':
 name=mode+'_stone_reference';l=ds.CreateLayer(name,S,ogr.wkbPolygon25D);l.CreateField(ogr.FieldDefn('trial',ogr.OFTString))
 for i,ob in enumerate(json.loads((out/(mode+'-solids.json')).read_text()),1):
  vv=ob['verts'];ring=ogr.Geometry(ogr.wkbLinearRing)
  ii=list(range(3))+list(range(5,27,3))+[25,24]+list(range(21,0,-3))
  for j in ii+ii[:1]:
   x,y,z=vv[j];ring.AddPoint(x+o[0],y+o[1],z+o[2])
  g=ogr.Geometry(ogr.wkbPolygon25D);g.AddGeometry(ring);assert g.IsValid()
  add(l,g,idx=f'{mode}-{i:02}')
 l=None;names.append(name)
ds=None
project=QgsProject.instance();q=QgsCoordinateReferenceSystem('EPSG:6676');project.setCrs(q)
for n in names:project.addMapLayer(QgsVectorLayer(str(p)+'|layername='+n,n,'ogr'))
project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(QgsRectangle(o[0]-20,o[1]-8,o[0]-8,o[1]+1),q))
project.setTitle('山中城・西木戸口 北回り排水 部分石張り参考模型 / 実放流先未確認')
pr=out/'West-Gate-Drain-GIS.qgz';assert project.write(str(pr));project.clear()
assert project.read(str(pr)) and len(project.mapLayers())==6 and all(l.isValid() and l.crs().authid()=='EPSG:6676' for l in project.mapLayers().values())
counts={l.name():l.featureCount() for l in project.mapLayers().values()}
assert counts['B_stone_reference']==10 and counts['C_stone_reference']==1
print('QGIS readback:',counts,flush=True);project.clear()

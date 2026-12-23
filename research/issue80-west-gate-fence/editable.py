"""Separate GIS project and integrated Blender model by reference to immutable PR79."""
from pathlib import Path
import sys,json,math
P=Path(__file__).resolve().parent; m=json.loads((P/'placements.json').read_text())
mode=(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])[0]
if mode=='blender':
 import bpy
 base=P/'base/blender/west-gate-road.blend'
 bpy.ops.wm.open_mainfile(filepath=str(base))
 variants=[]
 for k in m['variants']:
  old=set(bpy.data.objects)
  bpy.ops.import_scene.gltf(filepath=str(P/(k+'.glb')))
  added=set(bpy.data.objects)-old
  n=sum(x.type=='MESH' for x in added);assert n==m['variants'][k]['parts'],(k,n)
  c=bpy.data.collections.new(k+' '+m['variants'][k]['title']);bpy.context.scene.collection.children.link(c)
  for x in added:
   for a in list(x.users_collection):a.objects.unlink(x)
   c.objects.link(x)
  if k!='C3':c.hide_viewport=True;c.hide_render=True
  variants.append((c.name,n))
 out=P/'west-gate-fence.blend'
 bpy.ops.wm.save_as_mainfile(filepath=str(out))
 bpy.ops.wm.open_mainfile(filepath=str(out))
 for c,n in variants:assert len([x for x in bpy.data.collections[c].objects if x.type=='MESH'])==n
 print('Integrated original + placed variants opened again:',variants)
else:
 from qgis.core import QgsApplication,QgsProject,QgsVectorLayer,QgsCoordinateReferenceSystem,QgsMapLayer
 from osgeo import ogr,osr
 out=P/'gis';out.mkdir(exist_ok=True)
 for p in (P/'base/gis').glob('*'):
  if p.suffix!='.qgz':
   from shutil import copy2
   copy2(p,out/p.name)
 app=QgsApplication([],False);app.initQgis()
 p=QgsProject.instance();assert p.read(str(P/'base/gis/west-gate-road.qgz'))
 # redirect every layer to the identical file in sibling persistent project collection
 for l in list(p.mapLayers().values()):
  from qgis.core import QgsDataProvider
  si=l.source().split('|',1)
  f=out/Path(si[0]).name; assert f.is_file(),l.source()
  l.setDataSource(str(f)+('|' + si[1] if len(si)>1 else ''),l.name(),l.providerType(),QgsDataProvider.ProviderOptions())
  assert l.isValid(),l.source()
 srs=osr.SpatialReference();srs.ImportFromEPSG(6676)
 f=out/'fence-placement.gpkg'
 if f.is_file():raise FileExistsError(f)
 gp=ogr.GetDriverByName('GPKG').CreateDataSource(str(f));E,N,H=m['origin_E_N_H_m']
 for k,opt in m['variants'].items():
  ly=gp.CreateLayer(k,srs,ogr.wkbLineString25D)
  for label,ty in [('ID',ogr.OFTString),('Variant',ogr.OFTString),('UnitScale',ogr.OFTReal)]:ly.CreateField(ogr.FieldDefn(label,ty))
  for r in opt['rows']:
   a=math.radians(r['yaw_deg']);w=2.475 if r['type']=='fence' else 1.05
   sh=ogr.Geometry(ogr.wkbLineString25D)
   for d in [-w,w]:sh.AddPoint(E+r['E']+d*math.cos(a),N+r['N']+d*math.sin(a),H+r['H'])
   ft=ogr.Feature(ly.GetLayerDefn());ft.SetGeometry(sh);ft.SetField('ID',r['name']);ft.SetField('Variant',k);ft.SetField('UnitScale',1.);assert ly.CreateFeature(ft)==0
 gp=None
 for k in m['variants']:
  l=QgsVectorLayer(str(f)+'|layername='+k,k+' '+m['variants'][k]['title'],'ogr');assert l.isValid() and l.featureCount()==m['variants'][k]['placements']; p.addMapLayer(l)
  p.layerTreeRoot().findLayer(l.id()).setItemVisibilityChecked(k=='C3')
 output=out/'west-gate-fence.qgz';assert p.write(str(output))
 p.clear(); assert p.read(str(output));assert all(x.isValid() for x in p.mapLayers().values());print('QGIS reopened',len(p.mapLayers()),'valid layers')
 p.clear()

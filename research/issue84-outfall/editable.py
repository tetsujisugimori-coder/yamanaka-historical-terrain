"""Editable local outputs from the very same trial, not public GIS survey."""
from pathlib import Path
import json,sys
import numpy as np
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
mode,inpath,out=args
source,out=Path(inpath),Path(out)
out.mkdir(exist_ok=True,parents=True)
d=json.loads((source/'outfall.json').read_text());origin=np.array(d['origin_E_N_H_m'])
lines={'ditch':d['existing_north_drain_ENZlocal_m'],**d['curves_ENZlocal_m']}
if mode=='qgis':
 from osgeo import ogr,osr
 from qgis.core import QgsApplication,QgsProject,QgsCoordinateReferenceSystem,QgsVectorLayer
 app=QgsApplication([],False);app.initQgis()
 S=osr.SpatialReference();S.ImportFromEPSG(6676)
 path=out/'west-gate-outfall.gpkg';ds=ogr.GetDriverByName('GPKG').CreateDataSource(str(path))
 layers=[]
 for k,points in lines.items():
  ly=ds.CreateLayer(k,S,ogr.wkbLineString25D);f=ogr.Feature(ly.GetLayerDefn());g=ogr.Geometry(ogr.wkbLineString25D)
  for p in points:g.AddPoint(*(origin+p))
  f.SetGeometry(g);assert ly.CreateFeature(f)==0
  layers.append(k);f=None;ly=None
 ly=ds.CreateLayer('flank_stone_positions',S,ogr.wkbPoint)
 for stone in d['stone_locations']:
  f=ogr.Feature(ly.GetLayerDefn());g=ogr.Geometry(ogr.wkbPoint);g.AddPoint_2D(*(origin[:2]+stone['center_EN_m']))
  f.SetGeometry(g);assert ly.CreateFeature(f)==0
 layers.append('flank_stone_positions');f=None;ly=None;ds=None
 project=QgsProject.instance();project.setCrs(QgsCoordinateReferenceSystem('EPSG:6676'))
 for k in layers:project.addMapLayer(QgsVectorLayer(str(path)+'|layername='+k,k,'ogr'))
 import math
 from qgis.core import QgsRectangle
 flat=np.concatenate([np.asarray(val) for val in lines.values()])
 b0=flat[:,:2].min(0)+origin[:2]-1;b1=flat[:,:2].max(0)+origin[:2]+1
 project.viewSettings().setDefaultViewExtent(__import__('qgis.core',fromlist=['QgsReferencedRectangle']).QgsReferencedRectangle(QgsRectangle(*b0,*b1),project.crs()))
 path=out/'west-gate-outfall.qgz';assert project.write(str(path));project.clear()
 assert project.read(str(path)) and len(project.mapLayers())==5 and all(l.isValid() for l in project.mapLayers().values())
 print('QGIS reopen PASS: 4 paths, 1 flank marker layer; EPSG:6676',flush=True);project.clear()
elif mode=='blender':
 import bpy
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(source/'outfall-stones.glb'))
 assert len(bpy.context.scene.objects)==5
 t=np.load(source/'outfall-ground.npz')['triangles']
 v,i=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
 mesh=bpy.data.meshes.new('D3 NE receiving slope - fixed #86');mesh.from_pydata(v.tolist(),[],i.reshape(-1,3).tolist());mesh.update()
 ground=bpy.data.objects.new('D3 NE receiving slope - fixed #86',mesh);bpy.context.collection.objects.link(ground)
 mat=bpy.data.materials.new('Untested ground appearance');mat.diffuse_color=(.22,.17,.12,1);mesh.materials.append(mat)
 for k,points in lines.items():
  c=bpy.data.curves.new(k,'CURVE');c.dimensions='3D';c.bevel_depth=.014;s=c.splines.new('POLY');s.points.add(len(points)-1)
  for a,p in zip(s.points,points):a.co=(p[0],p[1],p[2]+.03,1.)
  m=bpy.data.materials.new(k);m.diffuse_color=(.11,.52,.71,1);c.materials.append(m)
  bpy.context.collection.objects.link(bpy.data.objects.new(k,c))
 p=out/'west-gate-outfall.blend';bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);bpy.ops.wm.open_mainfile(filepath=str(p))
 assert len(bpy.context.scene.objects)==10
 print('Blender reopen PASS: 1 ground mesh, 5 stones, 4 paths')
else:raise ValueError(mode)

"""Create independent local editing layers; base D3 bytes stay fixed."""
from pathlib import Path
import sys,json,numpy as np
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
mode,q,o=args;q,o=Path(q),Path(o);o.mkdir(exist_ok=True,parents=True)
a=np.load(q/'local-cut-window.npz');r=json.loads((q/'drain-report.json').read_text())
O=np.array(r['origin_E_N_H_m']); keys=['baseline','proposal']; paths=[r['prior_trace'],r['candidate_trace']]
if mode=='qgis':
 from osgeo import gdal,ogr,osr
 from qgis.core import QgsApplication,QgsProject,QgsCoordinateReferenceSystem,QgsRasterLayer,QgsVectorLayer
 app=QgsApplication([],False);app.initQgis()
 S=osr.SpatialReference();S.ImportFromEPSG(6676)
 pr=QgsProject.instance();pr.setCrs(QgsCoordinateReferenceSystem('EPSG:6676'))
 for k in keys:
  Z=a[k];f=o/(k+'.tif')
  ds=gdal.GetDriverByName('GTiff').Create(str(f),Z.shape[1],Z.shape[0],1,gdal.GDT_Float32,options=['COMPRESS=DEFLATE'])
  ds.SetProjection(S.ExportToWkt());ds.SetGeoTransform((a['E'][0,0]+O[0]-.0625,.125,0,a['N'][-1,0]+O[1]+.0625,0,-.125))
  b=ds.GetRasterBand(1);b.SetNoDataValue(-9999);b.WriteArray(np.flipud(np.where(np.isfinite(Z),Z+O[2],-9999)));b.FlushCache();b=None;ds=None
  pr.addMapLayer(QgsRasterLayer(str(f),k))
 f=o/'west-gate-drain.gpkg';ds=ogr.GetDriverByName('GPKG').CreateDataSource(str(f))
 for k,path in zip(keys,paths):
  l=ds.CreateLayer(k,S,ogr.wkbLineString25D);g=ogr.Geometry(ogr.wkbLineString25D)
  for p in path:g.AddPoint(*np.array(p)+O)
  fe=ogr.Feature(l.GetLayerDefn());fe.SetGeometry(g);assert l.CreateFeature(fe)==0
  fe=None;l=None
 ds=None
 for k in keys:pr.addMapLayer(QgsVectorLayer(str(f)+'|layername='+k,k,'ogr'))
 ff=o/'west-gate-drain.qgz';assert pr.write(str(ff));pr.clear()
 assert pr.read(str(ff)) and len(pr.mapLayers())==4 and all(v.isValid() for v in pr.mapLayers().values())
 print('QGIS reopen 4 EPSG:6676 layers PASS',flush=True)
 pr.clear()
else:
 import bpy
 bpy.ops.wm.read_factory_settings(use_empty=True);E,N=a['E'],a['N'];nr,nc=E.shape;ix=np.arange(nr*nc).reshape(nr,nc)
 for k,path in zip(keys,paths):
  Z=a[k];valid=np.isfinite(Z);g=bpy.data.collections.new(k);bpy.context.scene.collection.children.link(g)
  v=np.dstack((E,N,np.nan_to_num(Z))).reshape(-1,3)
  f=np.stack([ix[:-1,:-1],ix[:-1,1:],ix[1:,1:],ix[1:,:-1]],-1).reshape(-1,4)
  m=bpy.data.meshes.new(k);m.from_pydata(v.tolist(),[],f[valid.ravel()[f].all(1)].tolist());m.update();g.objects.link(bpy.data.objects.new(k,m))
  line=bpy.data.curves.new(k,'CURVE');line.dimensions='3D';line.bevel_depth=.015;sp=line.splines.new('POLY');sp.points.add(len(path)-1)
  for a0,b in zip(sp.points,path):a0.co=(*b,1.)
  g.objects.link(bpy.data.objects.new(k+' profile',line));g.hide_render=(k=='baseline');g.hide_viewport=(k=='baseline')
 file=o/'west-gate-drain-local.blend';bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
 bpy.ops.wm.open_mainfile(filepath=str(file));assert len(bpy.context.scene.objects)==4
 print('Blender open and reopen four editable objects in two collections PASS')

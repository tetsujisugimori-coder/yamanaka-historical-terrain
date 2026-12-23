'''Generate self-contained georeferenced QGIS project adjacent to source files.'''
import os,sys,json,numpy as np
from pathlib import Path
from osgeo import gdal,osr
from qgis.core import *
from qgis.PyQt.QtGui import QColor
HERE=Path(__file__).parent
os.chdir(HERE)
qgs=QgsApplication([],False)
qgs.setPrefixPath('/usr',True)
qgs.initQgis()
d=json.load(open('placement.json')); e0,n0=d['absolute_origin_ENH_m'][:2]
a=np.load('terrain.npz'); x,y=a['x'],a['y']; dx,dy=np.diff(x)[0],np.diff(y)[0]
crs=osr.SpatialReference(); crs.ImportFromEPSG(6676)
def write_tif(name,z):
 p=Path(name+'.tif')
 ds=gdal.GetDriverByName('GTiff').Create(str(p),len(x),len(y),1,gdal.GDT_Float32,['COMPRESS=DEFLATE'])
 ds.SetProjection(crs.ExportToWkt()); ds.SetGeoTransform((e0+x[0]-dx/2,dx,0,n0+y[-1]+dy/2,0,-dy))
 b=ds.GetRasterBand(1); b.SetNoDataValue(-9999); b.WriteArray(np.where(np.isfinite(z),z,-9999)[::-1]); ds.FlushCache()
 return p
pr=QgsProject.instance(); qcrs=QgsCoordinateReferenceSystem('EPSG:6676'); pr.setCrs(qcrs);pr.setFilePathStorage(Qgis.FilePathType.Relative)
pr.setTitle('山中城 西櫓原寸試作―場所・造成・六支持の比較');pr.setBackgroundColor(QColor('#e6e8df'))
layerlist=[]
spec={'A1':('z_a','現況A1（供給DEMに基づく比較）'), 'C':('z_c','推定地表 C（史実復元ではない）'), 'Context':('z','展示用継ぎ目・旧D3＋推定C')}
Z=np.array(a['z_c'])
for f,v in [('F1','切土主体'),('F2','盛土主体'),('F3','切盛均衡')]:
 h=d['adopted']['model']['comparison'][f]['level_m']; mx,my=np.meshgrid(x,y); c=d['adopted']['model']
 q=np.maximum(np.abs(mx-c['e_m']),np.abs(my-c['n_m'])); w=np.clip((2.4-q)/.7,0,1)
 p=write_tif('surface_'+f,np.where(np.isfinite(Z),Z+(h-Z)*w,np.nan));lay=QgsRasterLayer(str(p.resolve()),f+' '+v+'（比較）')
 assert lay.isValid();pr.addMapLayer(lay);layerlist.append(lay);pr.layerTreeRoot().findLayer(lay.id()).setItemVisibilityChecked(False)
for p,(k,v) in spec.items():
 src=write_tif('surface_'+p,a[k]); lay=QgsRasterLayer(str(src.resolve()),v)
 assert lay.isValid();pr.addMapLayer(lay);layerlist.append(lay)
 if p!='Context':pr.layerTreeRoot().findLayer(lay.id()).setItemVisibilityChecked(False)
gpkg=HERE/'tower-edit.gpkg'
gpkg.unlink(missing_ok=True)
for i,(fn,color,label) in enumerate([('conceptual_route','#e7ab49','試作導線と仮設段'),('tower_plans','#f6f4c6','全配置候補の通り芯（発掘寸法対照は無測地）'),('six_supports','#d8553e','F4の基礎形状候補6点')]):
 lay=QgsVectorLayer(str((HERE/(fn+'.geojson')).resolve()),fn,'ogr');assert lay.isValid();lay.setCrs(qcrs)
 o=QgsVectorFileWriter.SaveVectorOptions(); o.driverName='GPKG';o.layerName=fn
 if i>0:o.actionOnExistingFile=QgsVectorFileWriter.CreateOrOverwriteLayer
 result=QgsVectorFileWriter.writeAsVectorFormatV3(lay,str(gpkg),pr.transformContext(),o)
 assert result[0]==QgsVectorFileWriter.NoError,result
 p=QgsVectorLayer(str(gpkg)+'|layername='+fn,label,'ogr')
 assert p.isValid() and p.featureCount()>0 and p.crs().authid()=='EPSG:6676'
 sym=p.renderer().symbol();sym.setColor(QColor(color))
 if fn=='conceptual_route':sym.setWidth(.8)
 if fn=='tower_plans':sym.setOpacity(.38)
 if fn=='six_supports':sym.setSize(4)
 pr.addMapLayer(p);layerlist.append(p)
ext=QgsRectangle(e0-193,n0-41,e0-104,n0+29);pr.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(ext,qcrs))
file=str(HERE/'NishiYagura-terrain.qgz');pr.setFileName(file)
assert pr.write()
q=QgsProject();assert q.read(file); assert all(l.isValid() for l in q.mapLayers().values()) and len(q.mapLayers())==9
print(Qgis.QGIS_VERSION,len(q.mapLayers()),[(l.name(),l.crs().authid(),l.featureCount() if l.type()==Qgis.LayerType.Vector else 'valid raster') for l in q.mapLayers().values()])
sys.stdout.flush()
# Do not call qgis finalizers here: Debian headless Qt can crash destroying rasters after all evidence is written.
os._exit(0)

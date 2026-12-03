"""Editable QGIS project and layers. EPSG:6676, vertical design datum as input."""
import sys,json
from pathlib import Path
import numpy as np
from osgeo import gdal,osr
from qgis.core import QgsApplication,QgsProject,QgsVectorLayer,QgsRasterLayer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'issue73-viewer/measure'))
from mesh_geometry import glb,xyz
origin=(44862.121277226666-191,-93478.07235405142-35,548.66)
src,gen,out=map(lambda s:Path(s).resolve(),sys.argv[1:4]);out.mkdir()
data=json.loads((gen/'stairs.json').read_text())
app=QgsApplication([],False);app.initQgis()
project=QgsProject.instance()
def raster(name,path):
 t=xyz(list(glb(path))[0][2]).reshape(-1,3)
 ax=np.unique(t[:,0]);ay=np.unique(t[:,1])[::-1];z=np.full((len(ay),len(ax)),-9999.,dtype='f4')
 z[np.searchsorted(-ay,-t[:,1]),np.searchsorted(ax,t[:,0])]=t[:,2]+origin[2]
 file=out/(name+'.tif');f=gdal.GetDriverByName('GTiff').Create(str(file),len(ax),len(ay),1,gdal.GDT_Float32)
 f.SetGeoTransform((origin[0]+ax[0]-.0625,.125,0,origin[1]+ay[0]+.0625,0,-.125))
 s=osr.SpatialReference();s.ImportFromEPSG(6676);f.SetProjection(s.ExportToWkt())
 f.GetRasterBand(1).SetNoDataValue(-9999.);f.GetRasterBand(1).WriteArray(z);f=None
 v=QgsRasterLayer(str(file),name);assert v.isValid();project.addMapLayer(v)
raster('C1-reference',src/'proposal/C1.glb')
for key,d in data['designs'].items():
 raster(key+'-derivative',gen/(key+'.glb'))
 features=[]
 for i,(a,b,c,e,h) in enumerate(d['rows'],1):
  xy=[(a,c),(b,c),(b,e),(a,e),(a,c)]
  features.append({'type':'Feature','properties':{'tread':i,'H_design_m':h+origin[2]},'geometry':{'type':'Polygon','coordinates':[[[origin[0]+x,origin[1]+y] for x,y in xy]]}})
 fn=out/(key+'-treads.geojson');fn.write_text(json.dumps({'type':'FeatureCollection','crs':{'type':'name','properties':{'name':'EPSG:6676'}},'features':features}))
 v=QgsVectorLayer(str(fn),key+' treads','ogr');assert v.isValid() and v.featureCount()==d['count'];project.addMapLayer(v)
project.setCrs(next(iter(project.mapLayers().values())).crs());project.setFileName(str(out/'C1-stairs.qgz'));assert project.write()
project.clear();assert project.read(str(out/'C1-stairs.qgz'))
assert len(project.mapLayers())==9 and all(v.isValid() and v.crs().authid()=='EPSG:6676' for v in project.mapLayers().values())
print('QGIS nine layers reloaded, EPSG:6676',flush=True)

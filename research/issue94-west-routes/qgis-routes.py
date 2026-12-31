import sys
from pathlib import Path
from qgis.core import QgsApplication,QgsProject,QgsVectorLayer,QgsCoordinateReferenceSystem,QgsVectorFileWriter
P=Path(sys.argv[1]); app=QgsApplication([],False);app.initQgis();p=QgsProject.instance();p.setCrs(QgsCoordinateReferenceSystem('EPSG:6676'))
source=QgsVectorLayer(str(P/'comparison-EPSG6676.geojson'),'全案の縦断比較','ogr')
assert source.isValid() and source.featureCount()==18 and source.crs().authid()=='EPSG:6676'
opts=QgsVectorFileWriter.SaveVectorOptions();opts.driverName='GPKG';opts.layerName='comparison_profiles'
err,*_=QgsVectorFileWriter.writeAsVectorFormatV3(source,str(P/'Nishinomaru-Routes.gpkg'),p.transformContext(),opts)
assert not err
layer=QgsVectorLayer(str(P/'Nishinomaru-Routes.gpkg')+'|layername=comparison_profiles','西ノ丸：6試験断面とA/C地表','ogr')
assert layer.isValid() and layer.featureCount()==18
p.addMapLayer(layer);assert p.write(str(P/'Nishinomaru-Routes.qgz'))
p.clear();assert p.read(str(P/'Nishinomaru-Routes.qgz')) and next(iter(p.mapLayers().values())).featureCount()==18
print('EPSG:6676, 18 profile features, QGZ re-opened')


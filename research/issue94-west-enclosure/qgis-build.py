"""QGIS editable layers. GeoPackage frame explicitly EPSG:6676."""
import sys
from pathlib import Path
from qgis.core import (QgsApplication,QgsCoordinateReferenceSystem,QgsProject,QgsVectorFileWriter,QgsVectorLayer)
root=Path(sys.argv[1]).resolve()
app=QgsApplication([],False);app.initQgis(); project=QgsProject.instance()
project.setCrs(QgsCoordinateReferenceSystem("EPSG:6676"))
gpkg=root/"nishinomaru-survey.gpkg"
for k,name in [("Point","observation_stations_D"),("LineString","rejected_comparison_sections")]:
    source=QgsVectorLayer(str(root/"reference.geojson")+"|geometrytype="+k,name,"ogr")
    assert source.isValid()
    assert source.featureCount()==(6 if k=="Point" else 4)
    assert source.crs().authid()=="EPSG:6676"
    options=QgsVectorFileWriter.SaveVectorOptions();options.driverName="GPKG";options.layerName=name
    if gpkg.exists():options.actionOnExistingFile=QgsVectorFileWriter.CreateOrOverwriteLayer
    r=QgsVectorFileWriter.writeAsVectorFormatV3(source,str(gpkg),project.transformContext(),options)
    assert r[0]==QgsVectorFileWriter.NoError,r
    assert project.addMapLayer(QgsVectorLayer(str(gpkg)+"|layername="+name,name,"ogr")).isValid()
project.setTitle("山中城 #94 西ノ丸 / C照合断面とD観察点・未採用")
full=project.layerTreeRoot().findLayers()[0].layer().extent()
project.viewSettings().setDefaultViewExtent(__import__('qgis.core',fromlist=['QgsReferencedRectangle']).QgsReferencedRectangle(full,project.crs()))
path=root/"nishinomaru-survey.qgz";assert project.write(str(path))
project.clear();assert project.read(str(path))
assert project.crs().authid()=="EPSG:6676"
assert sorted(l.featureCount() for l in project.mapLayers().values())==[4,6]
print("QGIS GeoPackage/QGZ re-opened: 6 station points and 4 comparison lines, EPSG:6676")

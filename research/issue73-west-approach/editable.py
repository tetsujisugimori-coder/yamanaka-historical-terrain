"""MODE gis|blender|freecad OUT GEN. Each output directory must be new."""
import sys,json
from pathlib import Path
arg=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
mode,gen,out=arg[0],Path(arg[1]),Path(arg[2]);out.mkdir()
d=json.loads((gen/'approach.json').read_text());r=d['options']['R5']
if mode=='gis':
    import numpy as np
    from osgeo import gdal,ogr,osr
    from qgis.core import (QgsApplication,QgsProject,QgsRasterLayer,QgsVectorLayer,QgsCoordinateReferenceSystem,QgsRectangle)
    gdal.UseExceptions()
    a=np.load(gen/'surfaces.npz');x,y=a['E'],a['N'];e,n,h=d['origin_E_N_H_m'];q=d['grid_pitch_m']
    app=QgsApplication([],False);app.initQgis(); project=QgsProject.instance()
    project.setCrs(QgsCoordinateReferenceSystem('EPSG:6676'))
    srs=osr.SpatialReference();srs.ImportFromEPSG(6676)
    def raster(key,z):
        p=out/(key+'.tif')
        t=gdal.GetDriverByName('GTiff').Create(str(p),z.shape[1],z.shape[0],1,gdal.GDT_Float32,options=['COMPRESS=DEFLATE'])
        t.SetProjection(srs.ExportToWkt());t.SetGeoTransform((e+x.min()-q/2,q,0,n+y.max()+q/2,0,-q))
        t.GetRasterBand(1).WriteArray(z[::-1]);t.FlushCache();t=None
        layer=QgsRasterLayer(str(p),key)
        if not layer.isValid():raise ValueError(key)
        project.addMapLayer(layer);return p
    for k in ['A','C','C1','B1','R5']: raster(k,a[k]+h)
    raster('R5-minus-B1-m',a['R5']-a['B1'])
    dzdy,dzdx=np.gradient(a['C'],q); raster('C-gradient-percent',100*np.hypot(dzdx,dzdy))
    src=gdal.Open(str(out/'C.tif'))
    path=out/'linework.gpkg'
    gp=ogr.GetDriverByName('GPKG').CreateDataSource(str(path))
    lay=gp.CreateLayer('existing_C_contours_1m',srs,ogr.wkbLineString)
    lay.CreateField(ogr.FieldDefn('elev_m',ogr.OFTReal))
    gdal.ContourGenerate(src.GetRasterBand(1),1.,0.,[],0,0,lay,-1,0)
    for k,v in d['options'].items():
        poly=g=ogr.Geometry(ogr.wkbLineString25D)
        for _,xe,yn,zh,_ in v['route']:g.AddPoint(e+xe,n+yn,zh)
        la=gp.CreateLayer(k+'_station_centerline',srs,ogr.wkbLineString25D)
        f=ogr.Feature(la.GetLayerDefn());f.SetGeometry(g);la.CreateFeature(f)
    lay=gp.CreateLayer('R5_drain_concept',srs,ogr.wkbLineString25D);g=ogr.Geometry(ogr.wkbLineString25D)
    for xe,yn,zh in r['drain_ENZ']:g.AddPoint(e+xe,n+yn,h+zh)
    f=ogr.Feature(lay.GetLayerDefn());f.SetGeometry(g);lay.CreateFeature(f);gp=None
    for k in ['existing_C_contours_1m',*[k+'_station_centerline' for k in d['options']],'R5_drain_concept']:
        v=QgsVectorLayer(str(path)+'|layername='+k,k,'ogr')
        if not v.isValid() or v.featureCount()==0:raise ValueError(k)
        project.addMapLayer(v)
    project.viewSettings().setDefaultViewExtent(__import__('qgis.core',fromlist=['QgsReferencedRectangle']).QgsReferencedRectangle(QgsRectangle(e+x.min(),n+y.min(),e+x.max(),n+y.max()),project.crs()))
    from qgis.core import Qgis
    project.setFilePathStorage(Qgis.FilePathType.Relative)
    file=out/'west-approach.qgz'
    if not project.write(str(file)):raise ValueError('QGIS write')
    project.clear()
    if not project.read(str(file)) or not all(v.isValid() for v in project.mapLayers().values()):raise ValueError('QGIS reopen')
    print('QGIS reopened',len(project.mapLayers()),'valid layers')
elif mode=='blender':
    import bpy
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(gen/'R5.glb'))
    if len(bpy.data.objects)!=4:raise ValueError('Blender mesh inventory')
    # Link terrain/stair originals in separate editable collections for comparison, hidden by default.
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'west-approach-R5.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(out/'west-approach-R5.blend'))
    print('Blender reopened',[(x.name,len(x.data.vertices)) for x in bpy.data.objects if x.type=='MESH'])
elif mode=='freecad':
    import FreeCAD as App, Part, Import
    doc=App.newDocument('R5Clearance')
    # Four working envelopes and solid tread mesh variants from the analytic section,
    # not manufacturing parts or structural specification.
    n=0
    for a,b in zip(r['route'][::2],r['route'][1::2]):
        if 'stair' not in a[-1]: continue
        dx=b[1]-a[1];dy=b[2]-a[2];l=(dx**2+dy**2)**.5
        o=doc.addObject('Part::Feature',f'Tread{n:02}'); n+=1
        thickness=.22 if a[-1]=='B1-stair' else .38
        o.Shape=Part.makeBox(1000*l,1500,1000*thickness,App.Vector(0,-750,0))
        import math
        o.Placement=App.Placement(App.Vector(1000*a[1],1000*a[2],1000*(a[3]-d['origin_E_N_H_m'][2]-thickness)),App.Rotation(App.Vector(0,0,1),math.degrees(math.atan2(dy,dx))))
    doc.recompute();fixed=out/'R5-treads.FCStd';step=out/'R5-treads.step';doc.saveAs(str(fixed))
    solids=[o.Shape for o in doc.Objects]
    Import.export(doc.Objects,str(step))
    reread=Part.read(str(step)); App.closeDocument(doc.Name)
    doc=App.openDocument(str(fixed))
    if len(reread.Solids)!=n or len(doc.Objects)!=n or not reread.isValid():raise ValueError('STEP or native re-read')
    assert abs(sum(x.Volume for x in solids)-reread.Volume)<.1
    print('FreeCAD STEP/native re-read',n,'solid envelopes',reread.Volume)
else:raise ValueError(mode)

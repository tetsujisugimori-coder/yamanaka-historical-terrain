"""Editable engineering originals: isolated QGIS, FreeCAD/STEP, Blender."""
import sys,json,math
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
mode,g,o=args[0],Path(args[1]).resolve(),Path(args[2]).resolve()
o.mkdir()
j=json.loads((g/'road.json').read_text());choice=j['selected'];v=j['options'][choice];e,n,h=j['origin_E_N_H_m'];pitch=j['grid_pitch_m']
if mode=='gis':
    import numpy as np
    from osgeo import gdal,ogr,osr
    from qgis.core import QgsApplication,QgsProject,QgsRasterLayer,QgsVectorLayer,QgsCoordinateReferenceSystem,Qgis,QgsReferencedRectangle,QgsRectangle
    gdal.UseExceptions()
    app=QgsApplication([],False);app.initQgis();p=QgsProject.instance();p.setCrs(QgsCoordinateReferenceSystem('EPSG:6676'))
    srs=osr.SpatialReference();srs.ImportFromEPSG(6676)
    a=np.load(g/'surfaces.npz');X,Y=a['E'],a['N'];x0,y1=X[0,0],Y[-1,0]
    def img(key,z):
        f=o/(key+'.tif');ds=gdal.GetDriverByName('GTiff').Create(str(f),z.shape[1],z.shape[0],1,gdal.GDT_Float32,options=['COMPRESS=DEFLATE'])
        ds.SetProjection(srs.ExportToWkt());ds.SetGeoTransform((e+x0-pitch/2,pitch,0,n+y1+pitch/2,0,-pitch))
        ds.GetRasterBand(1).WriteArray(z[::-1].astype('float32'));ds.FlushCache();ds=None
        lay=QgsRasterLayer(str(f),key)
        assert lay.isValid();p.addMapLayer(lay);p.layerTreeRoot().findLayer(lay.id()).setItemVisibilityChecked(key==choice)
        return f
    aa=img('A1-DEM-display',a['A']+h)
    img('R5-edge-and-modern-DEM-baseline-m',a['Reference']+h)
    for k in j['options']:
        if k in a:img(k,a[k]+h)
    diff=img('cut-fill-regional-m',a[choice]-a['Reference'])
    img('comparison-transition-weight',a['Blend_Weight'])
    pth=o/'research.gpkg';gp=ogr.GetDriverByName('GPKG').CreateDataSource(str(pth));types=[]
    def add(name,kind,pts):
        lay=gp.CreateLayer(name,srs,kind);geom=ogr.Geometry(kind)
        for x,y,z in pts:geom.AddPoint(e+x,n+y,z)
        f=ogr.Feature(lay.GetLayerDefn());f.SetGeometry(geom);assert lay.CreateFeature(f)==0;types.append(name)
    for k,r in j['options'].items():
        if 'route' in r:add(k+'_approach',ogr.wkbLineString25D,[x[1:4] for x in r['route']])
    add('T1_approximate_modern_road_reference_not_survey',ogr.wkbPoint25D,[(*j['road_source']['point_EN_m'],j['road_source']['sampled_1m_DEM_approx_m'])])
    add('Gate_protected_center',ogr.wkbPoint25D,[(0,0,h)])
    if len(v['drain_ENZ'])>1:add('existing_R5_and_concept_outlet_not_hydraulic',ogr.wkbLineString25D,[(x,y,h+z) for x,y,z in v['drain_ENZ']])
    layer=gp.CreateLayer('A1_contours_2m',srs,ogr.wkbLineString);layer.CreateField(ogr.FieldDefn('elev',ogr.OFTReal));ds=gdal.Open(str(aa))
    gdal.ContourGenerate(ds.GetRasterBand(1),2,0,[],0,0,layer,-1,0);layer=None;ds=None;types.append('A1_contours_2m');gp=None
    for t in types:
        l=QgsVectorLayer(str(pth)+'|layername='+t,t,'ogr');assert l.isValid() and l.featureCount()>0;p.addMapLayer(l)
        p.layerTreeRoot().findLayer(l.id()).setItemVisibilityChecked(t.startswith(choice) or t.startswith('T1') or t.startswith('Gate'))
    p.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(QgsRectangle(e+X.min(),n+Y.min(),e+X.max(),n+Y.max()),p.crs()))
    p.setFilePathStorage(Qgis.FilePathType.Relative);f=o/'west-gate-road.qgz';assert p.write(str(f))
    p.clear();assert p.read(str(f)) and all(x.isValid() for x in p.mapLayers().values());print('QGIS reopened valid layers',len(p.mapLayers()))
elif mode=='cad':
    import FreeCAD as App, Part, Import
    from generate import table,old
    rows=table(v);m=old.miters(rows)
    doc=App.newDocument('WestGateRoadConnection');vol=0.
    for i,seg in enumerate(rows):
        if not seg[4].startswith('extension'):break
        ring=old.polygon(seg,m[i],m[i+1],.75)
        z=[seg[2],seg[3],seg[3],seg[2]]
        pts=[App.Vector(1000*x,1000*y,1000*t) for (x,y),t in zip(ring,z)]
        # Miter polygons can be twisted for a sloped ramp, so model two welded
        # triangular wedges using the very same glTF diagonal in plan.
        def wedge(inds):
            points=[pts[k] for k in inds]
            return Part.Face(Part.makePolygon(points+[points[0]])).extrude(App.Vector(0,0,-380))
        solid=wedge([0,1,2]).fuse(wedge([0,2,3])).removeSplitter()
        assert solid.isValid() and len(solid.Solids)==1 and solid.Volume>1
        obj=doc.addObject('Part::Feature',f'ApproachSection{i+1:03}');obj.Shape=solid;vol+=solid.Volume
    doc.recompute();native=o/'road-deck.FCStd'; step=o/'road-deck.step';nn=len(doc.Objects)
    doc.saveAs(str(native));Import.export(list(doc.Objects),str(step));App.closeDocument(doc.Name)
    d2=App.openDocument(str(native));s2=Part.read(str(step))
    assert len(d2.Objects)==len(s2.Solids)==nn and s2.isValid();assert abs(vol-s2.Volume)<1.e2
    print('CAD variants reopened',nn,'solids;',vol,'mm3; STEP diff',s2.Volume-vol)
elif mode=='blender':
    import bpy
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(g/(choice+'.glb')))
    existing={x.name:len(x.data.polygons) for x in bpy.data.objects if x.type=='MESH'}
    assert len(existing)>=5
    if len(args)>3:
        prior=Path(args[3]).resolve()
        cfg=json.loads((prior/'config.json').read_text())
        levels=json.loads((prior/'proposal/c-fnd.json').read_text())['gates']
        from mathutils import Matrix
        for mode in ('D4200','D2'):
            c=bpy.data.collections.new('固定門 '+mode+' 両開き');bpy.context.scene.collection.children.link(c)
            pack=cfg['packs'][mode];catalog={o['id']:o for o in pack['catalog']['definitions']}
            count=0
            for row in pack['poses']['both']['instances']:
                p=prior/'castle'/catalog[row['definition_id']]['glb']
                old=set(bpy.data.objects)
                bpy.ops.import_scene.gltf(filepath=str(p)); added=set(bpy.data.objects)-old
                roots=[x for x in added if x.parent not in added]
                transform=(Matrix.Translation((-.2,0,levels[mode]['C1']['shift_m'])) @ Matrix.Rotation(-math.pi/2,4,'Z') @
                           Matrix.Translation(row['translation_m']) @ Matrix.Rotation(math.pi/2*row['yaw_quarters'],4,'Z'))
                for root in roots:root.matrix_world=transform@root.matrix_world
                for obj in added:
                    for previous in list(obj.users_collection):previous.objects.unlink(obj)
                    c.objects.link(obj)
                count+=1
            if mode=='D2':c.hide_viewport=True;c.hide_render=True
            print('GATE',mode,count,'fixed source placements')
    blend=o/'west-gate-road.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend));bpy.ops.wm.open_mainfile(filepath=str(blend))
    assert all(len(bpy.data.objects[k].data.polygons)==v for k,v in existing.items())
    print('BLEND reread',[(k,n) for k,n in existing.items()])
else:raise ValueError(mode)

"""Create an editable researched crop, explicit unadopted comparison context."""
from pathlib import Path
import bpy,gzip,json,sys,subprocess,hashlib,math
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
repo=Path(sys.argv[sys.argv.index('--')+2])
data=json.loads((out/'terrain.json').read_text())
metric=json.loads((out/'metrics.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc["frame"]="EPSG:6676 local ENU in metres. Absolute height. Add (44862.121277226666,-93478.07235405142) to EN."
sc["basis"]="A current / B no new geometry / C hypothesis / D presentation"
def collection(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
def material(name,c):
    t=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    t.diffuse_color=(*c,1);t.use_nodes=True
    t.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*c,1)
    return t
def mesh(name,col,tri,color):
    verts=[];faces=[]; ref={}
    for t in tri:
        ids=[]
        for v in t:
            key=tuple(round(i,7) for i in v)
            if key not in ref: ref[key]=len(verts);verts.append(key)
            ids.append(ref[key])
        if len(set(ids))==3:faces.append(ids)
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);col.objects.link(o)
    m.materials.append(material(name,color))
    for p in m.polygons:p.use_smooth=True
    return o
def color(n):
    if 'moat' in n:return (.145,.174,.096)
    if 'rampart' in n:return (.315,.33,.18)
    if 'path' in n or 'earth' in n:return (.38,.27,.142)
    if 'bailey' in n:return (.28,.34,.16)
    return (.223,.277,.15)
A=collection("A_current_terrain")
C=collection("C_existing_reconstruction")
D=collection("D_candidate_context_not_adopted")
for key,vs in data.items():
    for n,t in vs:
        o=mesh(n,C if key.startswith('C') else A,t,color(n) if key.startswith('C') else (.404,.405,.302))
        o["basis"]="C existing displayed triangles" if key.startswith("C") else "A measured terrain mesh"
fixed='a724ebd24c4d4b7ba4bc33ddd17e3b7e1302125c'
assets=json.loads(subprocess.check_output(['git','-C',str(repo),'show',fixed+':exhibits/west/assets.json']))
context={}
for k,shift in [("gate",(-191,-35,548.66)),("tower",(0,0,548.66))]:
    blob=gzip.decompress(subprocess.check_output(['git','-C',str(repo),'show',fixed+':exhibits/west/'+k+'.glb.gz']))
    assert hashlib.sha256(blob).hexdigest()==assets[k]['sha256']
    f=out/(k+'.source.glb');f.write_bytes(blob)
    old=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(f))
    fresh=set(sc.objects)-old
    retained=[]
    for ob in sorted(fresh,key=lambda x:x.name):
        if ob.type!='MESH':continue
        keep=(not ob.name.startswith('Frozen_C_Ground_terrain') if k=='tower' else
              ob.name.startswith(('WestGate','C3_')))
        if not keep: continue
        ob.data=ob.data.copy()
        matrix=ob.matrix_world.copy()
        ob.parent=None;ob.matrix_world=matrix
        ob.location+=Vector(shift)
        retained.append(ob)
    assert len(retained)==(45 if k=='gate' else 69),(k,len(retained))
    for ob in fresh:
        if ob not in retained:bpy.data.objects.remove(ob,do_unlink=True)
    for ob in retained:
        for orig in list(ob.users_collection):orig.objects.unlink(ob)
        D.objects.link(ob)
        ob.name='Context_'+k+'_'+ob.name
        ob["basis"]="D/C placement overlay from #92; contact and use not allocated here"
    context[k]={'draw_meshes':len(retained),'source_sha256':assets[k]['sha256'],'source_head':fixed,'applied_ENU_m':shift}
    f.unlink()
bpy.context.view_layer.update()
station_cols=collection("D_station_points_only")
for k,(e,n,zA,zC) in metric["station_E_N_A_C"].items():
    if zC is None:raise ValueError("no station support")
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.42,location=(e,n,zC+.48))
    ob=bpy.context.object
    ob.name='Station_'+k
    ob["ground_clearance_intentional_m"]=.06
    ob["basis"]="D visualization; not terrain, path, or evidence"
    for orig in list(ob.users_collection):orig.objects.unlink(ob)
    station_cols.objects.link(ob)
    ob.data.materials.append(material("D Viewpoint Marker",(.38,.65,.77)))
camera_data=bpy.data.cameras.new("Survey camera")
cam=bpy.data.objects.new("Survey camera",camera_data)
sc.collection.objects.link(cam);sc.camera=cam
def view(pos,target,lens):
    cam.location=pos
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    camera_data.lens=lens
def active(mode):
    bpy.ops.object.select_all(action='DESELECT')
    activecols=[A] if mode=="A" else [C,D,station_cols]
    for co in [A,C,D,station_cols]:
        for ob in co.objects:
            selected=co in activecols
            ob.hide_render=not selected
            ob.hide_set(not selected)
            if selected:ob.select_set(True)
    return [o for c in activecols for o in c.objects]
sc.render.engine='BLENDER_EEVEE_NEXT';sc.eevee.taa_render_samples=12
sc.render.resolution_x=960;sc.render.resolution_y=560;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Diffuse sky');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.58,.68,.82,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.55
sun=bpy.data.lights.new('Sun','SUN');sun.energy=2.3
ob=bpy.data.objects.new("Sun",sun);sc.collection.objects.link(ob);ob.rotation_euler=(.55,-.55,-.5)
bpy.context.preferences.filepaths.save_version=0
outcomes={}
view((-161,-190,690),(-92,-4,557),35)
for mode in ["A","C"]:
    selected=active(mode)
    assert len(selected) and all(o.type=='MESH' for o in selected)
    path=out/(mode+".glb")
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_animations=False,export_extras=True)
    outcomes[mode]={"meshes":len(selected),"polygons":sum(len(o.data.polygons) for o in selected),
                    "SHA256":hashlib.sha256(path.read_bytes()).hexdigest(),"bytes":path.stat().st_size}
    sc.render.filepath=str(out/(mode+".png"));bpy.ops.render.render(write_still=True)
view((-91,-29,metric["station_E_N_A_C"]["earth_bridge_west"][3]+1.7),(-73,-27,569.446),24)
sc.render.filepath=str(out/"bridge-eye.png");bpy.ops.render.render(write_still=True)
view((-161,-190,690),(-92,-4,557),35)
path=out/"nishinomaru-issue94.blend";bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(path))
assert len(bpy.data.collections)==4
for mode in ["A","C"]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out/(mode+".glb")))
    objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    assert len(objects)==outcomes[mode]["meshes"]
    assert sum(len(o.data.polygons) for o in objects)==outcomes[mode]["polygons"]
(out/"exports.json").write_text(json.dumps({"context":context,"GLB_roundtrip":outcomes},indent=2)+"\n")

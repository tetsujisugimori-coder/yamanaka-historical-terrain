"""Build verified CAD scenes in Blender; renders are local, trial terrain only."""
from pathlib import Path
import bpy, json, sys
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
d=json.loads((out/'scene-transfer.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.unit_settings.system='METRIC'
groups=['Existing39','SuppliedRoof23','PriorSiteSupports','PriorAccessTreads','TerrainContext']
palette={'Existing39':(.36,.187,.077),'SuppliedRoof23':(.23,.12,.045),'PriorSiteSupports':(.48,.42,.32),'PriorAccessTreads':(.62,.36,.16),'TerrainContext':(.29,.34,.16)}
col={}
def mesh(n,g,p,f):
 if g not in col:
  col[g]=bpy.data.collections.new(g);s.collection.children.link(col[g])
 m=bpy.data.materials.get(g)
 if not m:
  m=bpy.data.materials.new(g);m.diffuse_color=(*palette[g],1);m.use_nodes=True
  m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=m.diffuse_color
 data=bpy.data.meshes.new(n);data.from_pydata(p,[],f);data.update()
 o=bpy.data.objects.new(n,data);col[g].objects.link(o);o.data.materials.append(m)
 o['design']='Site fit / no field approval'
for p in d['parts']:mesh(p['name'],p['group'],p['points_m'],p['triangles'])
mesh('Inferred_C_native_triangles','TerrainContext',d['terrain']['points_m'],d['terrain']['triangles'])
meshcount=len([o for o in s.objects if o.type=='MESH']); assert meshcount==88
bpy.ops.wm.save_as_mainfile(filepath=str(out/'west-tower-wave15-fit.blend'),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out/'west-tower-wave15-fit.blend'));s=bpy.context.scene
assert len([o for o in s.objects if o.type=='MESH'])==88
bpy.ops.export_scene.gltf(filepath=str(out/'west-tower-wave15-fit.glb'),export_format='GLB',export_extras=True,export_animations=False)
s.render.engine='BLENDER_WORKBENCH';s.display.shading.light='STUDIO';s.display.shading.color_type='MATERIAL';s.display.shading.show_shadows=True;s.display.shading.show_cavity=True
s.render.resolution_x=1100;s.render.resolution_y=825;s.render.resolution_percentage=100
def picture(name,target,offset,typ='ORTHO',scale=18):
 a=bpy.data.cameras.new(name); c=bpy.data.objects.new(name,a);s.collection.objects.link(c)
 c.location=Vector(target)+Vector(offset);c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler()
 a.type=typ;a.ortho_scale=scale;a.lens=33;s.camera=c
 s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
picture('tower-roof-oblique',(-131,4.4,7.4),(8,-12,6))
picture('tower-approach-eye',(-131,5,6.5),(0,-11,-.5),'PERSP')
picture('tower-site-plan',(-131,3.5,5.5),(.01,.01,20),scale=20)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out/'west-tower-wave15-fit.glb'))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(obs)==88
print('READBACK',len(obs),'meshes',bpy.app.version_string)

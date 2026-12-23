"""Editable Blender assembly and real 3D renderings, offline.”
"""
import bpy, sys,json,math
from mathutils import Vector,Matrix
from pathlib import Path
src,gen,out=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:]);out.mkdir()
cfg=json.loads((src/'config.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(gen/'B1.glb'))
new=[o for o in bpy.data.objects if o.type=='MESH'];assert len(new)==10
pack=cfg['packs']['D4200'];defs={d['id']:d for d in pack['catalog']['definitions']}
for r in pack['poses']['both']['instances']:
 before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(src/'castle'/defs[r['definition_id']]['glb']))
 q=Matrix.Translation(Vector((-.2,0,-.06)))@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation(Vector(r['translation_m']))@Matrix.Rotation(r.get('yaw_rad',r.get('yaw_radians',math.pi/2*r.get('yaw_quarters',0))),4,'Z')
 objects=[o for o in set(bpy.data.objects)-before if o.parent is None]
 for o in objects:o.matrix_world=q@o.matrix_world
scene=bpy.context.scene;scene.unit_settings.system='METRIC'
scene['scope']='B1, D4200 both open. ENU metres relative E=-191/N=-35/H=548.66, no history or safety certification'
scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=False
scene.render.resolution_x=1000;scene.render.resolution_y=650;scene.render.resolution_percentage=100;scene.world.color=(.32,.32,.32)
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
bpy.ops.object.light_add(type='SUN',location=(-3,-4,9));light=bpy.context.object;light.data.energy=2;light.rotation_euler=(.40,-.55,-.25)
bpy.ops.object.light_add(type='AREA',location=(-6,1,8));bpy.context.object.data.energy=1200;bpy.context.object.data.size=7
def setup(eye,target,scale):
 cam.location=eye;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=scale
setup((-9,-6,4),(-2,0,.3),12)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'C1-B1-D4200.blend'),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out/'C1-B1-D4200.blend'));scene=bpy.context.scene;cam=scene.camera
assert len([o for o in scene.objects if o.name.startswith('tread ')])==9
for name,a,b,c in [('west',(-10,-3,2.5),(-2,0,.3),10),('east',(8,3,4),(-2,0,.3),13),('side',(-3,-13,4),(-3,0,.3),11),('top',(-2.8,-.001,13),(-2.8,0,.3),12)]:
 setup(a,b,c);scene.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)

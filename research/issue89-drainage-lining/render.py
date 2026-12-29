"""Native Blender visualization, same camera across A/B/C; imported CAD mesh GLB plus fixed terrain triangles."""
import sys,math,bpy,numpy as np
from pathlib import Path
from mathutils import Vector
base=Path(sys.argv[sys.argv.index('--')+1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
tri=np.load(base/'fixed-render-window.npz')['triangles']
def geom(name,tri):
 v,i=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
 m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],i.reshape(-1,3).tolist());m.update()
 o=bpy.data.objects.new(name,m);s.collection.objects.link(o)
 return o
terrain=geom('Fixed #86 D3 terrain local triangles - not changed',tri)
ground=bpy.data.materials.new('Earth ochre - interpretive lighting');ground.diffuse_color=(.26,.167,.080,1);terrain.data.materials.append(ground)
def get(file):
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(base/file))
 return [o for o in bpy.data.objects if o not in before and o.type=='MESH']
b=get('B-partial-stone-lining.glb')
c=get('C-raised-sill-comparator.glb'); assert (len(b),len(c))==(10,1)
cn=bpy.data.cameras.new('Same camera A/B/C');cam=bpy.data.objects.new('Same camera A/B/C',cn);s.collection.objects.link(cam);s.camera=cam
light=bpy.data.lights.new('Diffuse daylight','SUN');light.energy=2.;light.angle=math.radians(13)
o=bpy.data.objects.new('Diffuse daylight',light);s.collection.objects.link(o);o.rotation_euler=(.48,-.72,.37)
s.world=bpy.data.worlds.new('Muted day');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.54,.61,.66,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.65
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=20;s.cycles.use_denoising=False
s.render.threads_mode='FIXED';s.render.threads=6;s.render.resolution_x=900;s.render.resolution_y=650;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';cn.type='ORTHO'
def scene(mode):
 for o in b:o.hide_render=mode!='B';o.hide_viewport=mode!='B'
 for o in c:o.hide_render=mode!='C';o.hide_viewport=mode!='C'
def view(n,target,offset,scale):
 cn.ortho_scale=scale;cam.location=Vector(target)+Vector(offset);cam.rotation_euler=(-Vector(offset)).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(base/(n+'.png'));bpy.ops.render.render(write_still=True)
for mode in 'ABC':
 scene(mode)
 view('render-'+mode+'-detail',(-12.05,-2.27,-8.16),(-3.8,1.9,4.8),1.95)
scene('B')
view('render-B-ditch',(-10.7,-4.56,-5.95),(-4,-2.8,6),3.8)
view('render-B-overview',(-13.3,-2.72,-8.19),(-7.5,-3.1,12),8.7)
p=base/'West-Gate-Drain-Comparison.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(p));print('BLEND REOPEN',len([o for o in bpy.data.objects if o.type=='MESH']))

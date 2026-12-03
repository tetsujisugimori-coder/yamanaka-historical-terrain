"""Render actual terrain and fixed gate assets at a common close/pose and camera.
blender -b -t 3 --python render.py -- OFFLINE_DIR GEOMETRY_DIR NEW_PNG_DIR
Uses Blender mesh data and Cycles, separate from browser-operation evidence.
"""
import sys,json,math
from pathlib import Path
from mathutils import Matrix,Vector
import bpy
root,geometry,out=map(lambda p:Path(p).resolve(),sys.argv[sys.argv.index('--')+1:])
out.mkdir(exist_ok=False)
data=json.loads((root/'config.json').read_text())
metrics=json.loads((geometry/'c-fnd.json').read_text())
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'issue73-viewer/measure'))
from mesh_geometry import glb,xyz
def mat(name,c):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
 m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*c,1)
 return m
def load_mesh(n,verts,mat):
 m=bpy.data.meshes.new(n);m.from_pydata(verts,[],[(i,i+1,i+2) for i in range(0,len(verts),3)]);m.update()
 o=bpy.data.objects.new(n,m);bpy.context.collection.objects.link(o);o.data.materials.append(mat);return o
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=16;scene.cycles.use_denoising=False
scene.render.resolution_x=820;scene.render.resolution_y=650;scene.render.resolution_percentage=100
scene.world.color=(.35,.35,.35);scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG'
bpy.ops.object.camera_add(location=(-10.,-8.,7.2));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.4))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=13.;scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(-3,-4,9));light=bpy.context.object;light.data.energy=1350;light.data.shape='DISK';light.data.size=5.5
bpy.ops.object.light_add(type='SUN',location=(8,-2,10));bpy.context.object.data.energy=1.5;bpy.context.object.rotation_euler=(.58,-.5,-.15)
terrain_color={'C':(.42,.32,.17),'C1':(.28,.37,.18),'C2':(.43,.35,.25)}
gates=[]
pack=data['packs']['D4200'];defs={r['id']:r for r in pack['catalog']['definitions']}
for r in pack['poses']['both']['instances']:
 d=defs[r['definition_id']];mesh=glb(root/'castle'/d['glb'])
 label=r['id']
 color=(.24,.125,.062) if any(t in label for t in ['-B','-R','-post','lintel']) else (.32,.30,.26)
 for _,_,t in mesh:
  o=load_mesh(label,xyz(t).reshape(-1,3).tolist(),mat(label,color))
  o.matrix_world=Matrix.Translation(Vector((-.2,0,0))) @ Matrix.Rotation(-math.pi/2,4,'Z') @ Matrix.Translation(Vector(r['translation_m'])) @ Matrix.Rotation(r.get('yaw_radians',math.pi/2*r.get('yaw_quarters',0)),4,'Z')
  # Closed-catalog yaw is in quarters; compound supplied pose encodes continuous yaw as yaw_rad in schema.
  if 'yaw_rad' in r:
   o.matrix_world=Matrix.Translation(Vector((-.2,0,0))) @ Matrix.Rotation(-math.pi/2,4,'Z') @ Matrix.Translation(Vector(r['translation_m'])) @ Matrix.Rotation(r['yaw_rad'],4,'Z')
  gates.append((o,o.matrix_world.copy()))
bounds=[json.loads((root/f'terrain/{p}.json').read_text())['bounds'] for p in ('phase3b','phase3c')]
for key in ('C','C1','C2'):
 if key=='C':
  terrain=[]
  for source in ('phase3i','phase3b','phase3i-inner'):
   for n,_,ts in glb(root/f'terrain/{source}.glb'):
    if source in ('phase3b','phase3i-inner') and not n.get('extras',{}).get('surface'):continue
    for t in xyz(ts):
     e,nn,h=t.mean(0)
     if not (-199<e<-183 and -43<nn<-27):continue
     skip=bounds[0] if n['name']=='nm-context' else bounds[1] if n['name']=='nm-transition' or source=='phase3b' else None
     if skip and skip[0]<e<skip[2] and skip[1]<nn<skip[3]:continue
     terrain.extend((t-[-191.,-35.,548.66]).tolist())
 else:
  terrain=xyz(glb(geometry/f'{key}.glb')[0][2]).reshape(-1,3).tolist()
 surface=load_mesh('terrain_'+key,terrain,mat(key,terrain_color[key]))
 dz=metrics['gates']['D4200'][key]['shift_m']
 for o,m in gates:o.matrix_world=Matrix.Translation(Vector((0,0,dz)))@m
 scene.render.filepath=str(out/f'{key}-D4200-both.png');bpy.ops.render.render(write_still=True)
 surface.hide_render=True
print('rendered three same-camera D4200 both-open candidates')

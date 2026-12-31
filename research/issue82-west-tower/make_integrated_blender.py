#!/usr/bin/env python3
"""Work Cloud Blender: scene/editable output and fixed context asset transform."""
import bpy,json,hashlib,sys,math
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
based=Path(__file__).resolve().parent
terrain,gate=[Path(p).resolve() for p in sys.argv[sys.argv.index('--')+1:]]
placement=json.loads((terrain/'placement.json').read_text())
route=placement['gate_connection']
site=json.loads((based/'site-shapes.json').read_text()); datum=site['datum_m']
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene
scene.unit_settings.system='METRIC'
def col(name):
 c=bpy.data.collections.new(name);scene.collection.children.link(c);return c
cmap={name:col(name) for name in ['SourceFrame','SupportProxies','AccessProxy','RoofEnvelope','TerrainContext','RouteCentreline','FixedGateD4200Both','FixedC3Fence','LightingAndCameras']}
def mat(name,rgb):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=.88
 return m
palette={
 'timber':mat('wood / inherited lower frame',(.23,.115,.046)),
 'floor':mat('wood / working floor',(.46,.28,.145)),
 'upper':mat('wood / draft upper frame',(.35,.16,.066)),
 'roofparts':mat('wood / draft rafters and roof frame',(.49,.268,.109)),
 'SupportProxies':mat('neutral / foundation fit proxy',(.41,.38,.29)),
 'AccessProxy':mat('wood / unproved access treads',(.56,.35,.185)),
 'RoofEnvelope':mat('slate / outline only',(.115,.135,.138)),
 'RouteCentreline':mat('ochre / path hypothesis',(.52,.30,.10)),
 'TerrainContext':mat('soil green / terrain reference',(.21,.27,.10)),
 }
def mesh(name,group,vertices,faces,matname=None):
 me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces);me.update()
 o=bpy.data.objects.new(name,me);cmap[group].objects.link(o)
 if matname:me.materials.append(palette[matname])
 return o
for p in site['parts']:
 n=p['name'];g=p['group'];matname=g
 if g=='SourceFrame':matname=('floor' if n.startswith('Floor') else 'upper' if n.startswith('Upper') else 'roofparts' if n.startswith(('Roof','Ridge')) else 'timber')
 mesh(n,g,p['points_m'],p['triangles'],matname)['scope']='archaeological site hypothesis only; no field adoption or structural verification'
grid=np.load(terrain/'terrain.npz');x=grid['x'].tolist();y=grid['y'].tolist();z=grid['z']
nx,ny=len(x),len(y)
v=[(xx,yy,float(z[j,i])-datum) for j,yy in enumerate(y) for i,xx in enumerate(x)]
f=[]
for j in range(ny-1):
 for i in range(nx-1):
  k=j*nx+i;f.extend(((k,k+1,k+nx+1),(k,k+nx+1,k+nx)))
ob=mesh('C_with_D3_context','TerrainContext',v,f,'TerrainContext')
for p in ob.data.polygons:p.use_smooth=True
path=route['profile_ENH_s_m'];v=[]
for i,(e,n,h,s) in enumerate(path):
 a=path[max(i-1,0)];b=path[min(i+1,len(path)-1)];d=Vector((b[0]-a[0],b[1]-a[1]));d.normalize()
 # Centreline painted ribbon, not a constructed path surface.
 for side in [-1,1]:v.append((e-d.y*side*.20,n+d.x*side*.20,h-datum+.065))
f=[(k,k+2,k+3,k+1) for k in range(0,len(v)-2,2)]
mesh('Conceptual_walk_line','RouteCentreline',v,f,'RouteCentreline')['width_scope']='symbolic narrow paint; 1.2 m design corridor is only in placement data'
def import_glb(path):
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(path))
 new=[o for o in bpy.data.objects if o not in before]
 return {o.name:(o.data,o.matrix_world.copy()) for o in new if o.type=='MESH'},new
cfg=json.loads((gate/'config.json').read_text());pack=cfg['packs']['D4200'];pose=pack['poses']['both'];defs={d['id']:d for d in pack['catalog']['definitions']}
T=Matrix.Translation;Rot=lambda a:Matrix.Rotation(a,4,'Z')
def frozen(path,wanted):
 h=hashlib.sha256(path.read_bytes()).hexdigest();assert h==wanted,(str(path),h,wanted);return path
cache={}
offset=json.loads((gate/'proposal/c-fnd.json').read_text())['gates']['D4200']['C1']['shift_m']
gt=T(Vector((-191.2,-35,offset)))@Rot(-math.pi/2)
ct=0
for i in pose['instances']:
 d=defs[i['definition_id']]
 k=d['glb']
 if k not in cache:
  mm,new=import_glb(frozen(gate/'castle'/k,d['glb_sha256']))
  # Source GLBs are flat; preserve their import coordinate matrix. Avoid later Blender renaming on repeated names.
  cache[k]={meshname:(me,M) for meshname,(me,M) in mm.items()}
  for o in new:bpy.data.objects.remove(o,do_unlink=True)
 tr=gt@T(Vector(i['translation_m']))@Rot(i['yaw_quarters']*math.pi/2)
 for n in d['nodes']:
  options=cache[k]
  me,M=options.get(n,next((p for name,p in options.items() if name.removesuffix('.001')==n),(None,None)))
  assert me is not None,(n,options.keys())
  o=bpy.data.objects.new('Gate_'+i['id']+'_'+n,me);cmap['FixedGateD4200Both'].objects.link(o);o.matrix_world=tr@M;ct+=1
defense=json.loads((gate/'defense/assets.json').read_text())
fmesh,new=import_glb(frozen(gate/'defense/C3.glb',defense['models']['C3']['sha256']))
ft=T(Vector((-191,-35,0)))
for n,(me,t) in fmesh.items():
 o=bpy.data.objects.new('Fence_'+n,me);cmap['FixedC3Fence'].objects.link(o);o.matrix_world=ft@t
for o in new:bpy.data.objects.remove(o,do_unlink=True)
assert len(fmesh)==14,(len(fmesh),fmesh.keys())
def point(name,location,typ):
 data=bpy.data.cameras.new(name) if typ=='CAMERA' else bpy.data.lights.new(name,typ)
 o=bpy.data.objects.new(name,data);o.location=location;cmap['LightingAndCameras'].objects.link(o);return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
sun=point('Late-morning neutral light',(-165,-35,35),'SUN');aim(sun,(-132,0,0));sun.data.energy=2.0;sun.data.angle=.15
scene.world=bpy.data.worlds.new('Slate sky');scene.world.use_nodes=True
b=scene.world.node_tree.nodes['Background'];b.inputs['Color'].default_value=(.38,.50,.64,1);b.inputs['Strength'].default_value=.48
camera=point('Ortho comparison camera',(-159,-26,30),'CAMERA');scene.camera=camera;camera.data.type='ORTHO'
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=False;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.15
scene.render.resolution_x=1260;scene.render.resolution_y=820;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=95
frames=[
 ('01-West-quarter-oblique.jpg',(-225,-115,87),(-153,-8,4),121,True,None),
 ('02-West-tower-frame.jpg',(-138,-.5,11),(-131,4.80,7.65),15.2,False,None),
 ('03-West-gate-to-tower-eye.jpg',(-184.3,-35.0,2.0),(-135,-7,6.2),0,True,30),
 ('04-West-tower-foundation.jpg',(-136,3,6.5),(-131,7,4.72),6.7,False,None),
 ('05-West-gate-passage-eye.jpg',(-193.1,-35.0,1.60),(-135,-7,5.2),0,True,30),
]
def view(row):
 n,pos,target,scale,roof,lens=row
 camera.location=pos;aim(camera,target);camera.data.type='PERSP' if lens else 'ORTHO';camera.data.clip_end=500
 if lens:camera.data.lens=lens
 else:camera.data.ortho_scale=scale
 cmap['RoofEnvelope'].hide_render=not roof
 scene.render.filepath=str(based/n)
view(frames[0]);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(based/'west-tower-site.blend'),compress=True)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if o.type=='MESH':o.select_set(True)
exp=based/'west-tower-site.glb';bpy.ops.export_scene.gltf(filepath=str(exp),export_format='GLB',export_yup=True,export_extras=True,use_selection=True,export_animations=False)
export_expected=len([o for o in bpy.context.scene.objects if o.type=='MESH'])
for frame in frames:
 view(frame);bpy.ops.render.render(write_still=True)
bpy.ops.wm.open_mainfile(filepath=str(based/'west-tower-site.blend')); bc=len([o for o in bpy.context.scene.objects if o.type=='MESH']);assert bc==export_expected,(bc,export_expected)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(exp));gc=len([o for o in bpy.context.scene.objects if o.type=='MESH']);assert gc==export_expected,(gc,export_expected)
(based/'integrated-site-mesh-report.json').write_text(json.dumps({'work':'Work Cloud','version':bpy.app.version_string,'fixed_gate_meshes':ct,'gate_pose':'D4200 both from pinned stage4a catalog (no continuous movement checked)','fixed_fence_meshes':len(fmesh),'blend_meshes_on_readback':bc,'glb_meshes_on_readback':gc,'images':[f[0] for f in frames]},indent=2)+'\n')

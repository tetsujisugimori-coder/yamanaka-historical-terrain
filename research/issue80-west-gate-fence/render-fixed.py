import bpy, json, math, os, sys
from mathutils import Matrix,Vector
from pathlib import Path
base=Path('/tmp/yama-defense/base'); out=Path('/tmp/yama-defense/web')
argv=sys.argv[sys.argv.index('--')+1:]
variant_dir=Path(argv[0]) if argv else Path('/tmp/yama-defense/model')
bpy.ops.wm.read_factory_settings(use_empty=True)
def import_glb(p):
 old=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(p))
 return [o for o in set(bpy.data.objects)-old if o.type=='MESH']
earth=import_glb(base/'approach/D3.glb')
cfg=json.loads((base/'config.json').read_text())
old=cfg['packs']['D4200']
cf=json.loads((base/'proposal/c-fnd.json').read_text())
shift=cf['gates']['D4200']['C1']['shift_m']
defs={d['id']:d for d in old['catalog']['definitions']}
templates={}
for i in old['poses']['both']['instances']:
 d=defs[i['definition_id']]
 if d['id'] not in templates:
  new=import_glb(base/'castle'/d['glb'])
  templates[d['id']]={ob.name:(ob.data,ob.matrix_world.copy()) for ob in new if ob.name in d['nodes']}
  for ob in new:bpy.data.objects.remove(ob,do_unlink=True)
 for name in d['nodes']:
  data,source_matrix=templates[d['id']][name]
  ob=bpy.data.objects.new('gate-'+i['id']+'-'+name,data)
  bpy.context.collection.objects.link(ob)
  local=Matrix.Translation(Vector(i['translation_m'])) @ Matrix.Rotation(i['yaw_quarters']*math.pi/2,4,'Z')
  ob.matrix_world=Matrix.Translation(Vector((-.2,0,shift))) @ Matrix.Rotation(-math.pi/2,4,'Z') @ local @ source_matrix
outdir=Path(os.environ.get('FIGDIR',str(out/'evidence')));outdir.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=False
s.render.threads_mode='FIXED';s.render.threads=6;s.render.resolution_x=1060;s.render.resolution_y=660;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.world=bpy.data.worlds.new('Cloudy sky');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.52,.66,.72,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.65
light=bpy.data.lights.new('daylight','SUN');light.energy=2.1;light.angle=math.radians(16)
o=bpy.data.objects.new('daylight',light);bpy.context.collection.objects.link(o);o.rotation_euler=(.7,-.4,-.55)
cam=bpy.data.cameras.new('Document camera')
c=bpy.data.objects.new('Document camera',cam);bpy.context.collection.objects.link(c);s.camera=c;cam.clip_end=450
def render(name,eye,at,lens=40,scale=None):
 c.location=eye;c.rotation_euler=(Vector(at)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
 cam.type='ORTHO' if scale else 'PERSP';cam.ortho_scale=scale or 10;cam.lens=lens
 s.render.filepath=str(outdir/f'blender-{name}.png');bpy.ops.render.render(write_still=True)
def var(k):
 for ob in list(bpy.data.objects):
  if ob.name.startswith('placed-'):bpy.data.objects.remove(ob,do_unlink=True)
 if not k:return []
 placed=import_glb(variant_dir/(k+'.glb'))
 for ob in placed:ob.name='placed-'+ob.name
 return placed
near=((-16,-6,5.2),(-.2,0,1.1),36)
requested=argv[1:] or ['views']
if 'views' in requested:
 for p in ['BASE','C1','C2','C3','D1','D2','D3','D4']:
  if p=='BASE': var(None)
  elif (variant_dir/(p+'.glb')).exists():var(p)
  else:continue
  if p in ['D1','D2','D3','D4']:
   pos=[ob.matrix_world @ Vector(v) for ob in bpy.data.objects if ob.name.startswith('placed-') for v in ob.bound_box]
   focus=Vector(tuple(sum(v[a] for v in pos)/len(pos) for a in range(3)))
   render('option-'+p,focus+Vector((-6,-5,3.4)),focus,43)
  else:render('option-'+p,*near)
if 'adopted' in requested:
 info=json.loads((out/'site/defense/assets.json').read_text())
 k=info['adopted']
 if k=='BASE':var(None)
 else:var(k)
 for p,eye,at,ln,sc in [
 ('overview',(-86,-36,90),(-16,-25,-2.6),43,92),
 ('road',(-36.84174,-49.5115,-1.654),(-25,-58,-3.5),35,None),
 ('walking',(-10.6,2.7,-1.1),(-1,0,1.2),37,None),
 ('interior',(6,-1.8,3.15),(-2,0,1.05),38,None),
 ('slope',(-4,7,4.3),(-.2,3.8,1),42,None),
 ('adopted',*near,None)
 ]:render(p,eye,at,ln,sc)

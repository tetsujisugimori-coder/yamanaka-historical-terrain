"""Build A/B reference views from validated CAD tessellation and unchanged base surface."""
from pathlib import Path
import bpy,json,numpy as np,sys
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1])
data=json.loads((out/'scene.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
COL={}
def mesh(n,g,p,f,c=None):
 if g not in COL:
  COL[g]=bpy.data.collections.new(g);sc.collection.children.link(COL[g])
 m=bpy.data.meshes.new(n);m.from_pydata(p,[],f);m.update()
 o=bpy.data.objects.new(n,m);COL[g].objects.link(o);o['scope']='site-only reference not historic/as-built'
 if c:
  t=bpy.data.materials.get(g) or bpy.data.materials.new(g)
  t.diffuse_color=(*c,1);t.use_nodes=True
  t.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*c,1)
  m.materials.append(t)
 return o
pal={'Existing39':(.36,.187,.077),'SuppliedRoof23':(.23,.12,.045),'PriorSiteSupports':(.48,.42,.32),'PriorAccessTreads':(.62,.36,.16),'StairStone':(.40,.36,.31),'StairTimber':(.29,.127,.054),'EntryStone':(.55,.485,.405)}
A={p['name'] for p in data['parts']};B={p['name'] for p in data['parts_B']}
base={p['name']:p for p in data['parts']+data['parts_B']}
for n,p in base.items():
 o=mesh(n,p['group'],p['points_m'],p['triangles'],pal[p['group']]);o['scenario']='both' if n in A&B else ('A' if n in A else 'B')
t=data['terrain_full'];rows,cols=t['shape'];X,Y=np.meshgrid(t['x0']+t['spacing']*np.arange(cols),t['y0']+t['spacing']*np.arange(rows));z=np.array(t['z'])
ix,jx=np.meshgrid(np.arange(cols-1),np.arange(rows-1));i=(jx*cols+ix).ravel()
f=np.vstack((np.column_stack((i,i+1,i+cols+1)),np.column_stack((i,i+cols+1,i+cols))))
terrain=mesh('Frozen_C_Ground_terrain','Terrain',list(zip(X.ravel(),Y.ravel(),z)),f.tolist()); terrain['scenario']='both'
for p in terrain.data.polygons:p.use_smooth=True
E,N=X.ravel(),Y.ravel()
jit=.6*np.sin(E*.17+np.cos(N*.16)*1.8)+.26*np.cos(N*.32+E*.21)+.14*np.sin(E*3.5-N*3)
grass=np.clip(.52+jit*.48,0,1)[:,None]
soil=np.array([.33,.235,.137]);grassRGB=np.array([.265,.332,.147]);basecol=soil*(1-grass)+grassRGB*grass
original=np.array(t['road_d'])
extn=np.clip(N,-.35,5.11)
extended=np.sqrt((E+131)**2+(N-extn)**2)
de=np.minimum(original,extended)
for n,d in [('color_A',original),('color_B',de)]:
 c=terrain.data.color_attributes.new(name=n,type='FLOAT_COLOR',domain='POINT')
 alpha=np.clip((.65-d)/.30,0,1)[:,None]
 road=np.array([.43,.31,.18])
 colors=np.column_stack((basecol*(1-alpha)+road*alpha,np.ones(len(z))))
 c.data.foreach_set('color',colors.astype('f').ravel())
m=bpy.data.materials.new('Ground reference color only');m.use_nodes=True
attribute=m.node_tree.nodes.new('ShaderNodeVertexColor');attribute.layer_name='color_B'
m.node_tree.links.new(attribute.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
terrain.data.materials.append(m)
def active(mode):
 attribute.layer_name='color_'+mode
 terrain.data.color_attributes.active_color=terrain.data.color_attributes['color_'+mode]
 for o in sc.objects:
  if o.type=='MESH':
   flag=o.get('scenario','both') not in ('both',mode)
   o.hide_render=flag;o.hide_set(flag)
def rendering(mode,path):
 active(mode);sc.render.filepath=str(out/path);bpy.ops.render.render(write_still=True)
def glb(mode):
 active(mode);bpy.ops.object.select_all(action='DESELECT')
 for o in sc.objects:
  if o.type=='MESH' and not o.hide_get():o.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(out/f'tower-mode-{mode}.glb'),export_format='GLB',use_selection=True,export_animations=False,export_extras=True,export_all_vertex_colors=False)
cd=bpy.data.cameras.new('SameCamera');cam=bpy.data.objects.new('SameCamera',cd);sc.collection.objects.link(cam);sc.camera=cam
cam.location=(-124.2,-7.7,8.4);cam.rotation_euler=(Vector((-131,3.9,7.05))-cam.location).to_track_quat('-Z','Y').to_euler(); cd.lens=39
sc.render.engine='CYCLES';sc.cycles.samples=8;sc.cycles.use_denoising=False
sc.render.resolution_x=850;sc.render.resolution_y=580;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new('Sky');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(.45,.56,.65,1);bg.inputs['Strength'].default_value=.60
d=bpy.data.lights.new('Sun','SUN');d.energy=2.3;d.angle=.15
o=bpy.data.objects.new('Sun',d);sc.collection.objects.link(o);o.rotation_euler=(.58,-.5,-.6)
rendering('A','compare-A.png');rendering('B','compare-B.png')
glb('A');glb('B')
active('B');bpy.ops.wm.save_as_mainfile(filepath=str(out/'tower-lower-entry.blend'),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(out/'tower-lower-entry.blend'))
assert sum(o.type=='MESH' for o in bpy.context.scene.objects)==105
for mode,names in [('A',A),('B',B)]:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(out/f'tower-mode-{mode}.glb'))
 finds={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
 assert set(finds)==names|{'Frozen_C_Ground_terrain'},(mode,set(finds)^names)
 for k in names:
  o=finds[k]; y=np.array([list(o.matrix_world@w.co) for w in o.data.vertices]);x=np.array(base[k]['points_m'])
  assert np.max(np.abs(y.min(0)-x.min(0)))<.000031 and np.max(np.abs(y.max(0)-x.max(0)))<.000031,k
 print(f'{mode}: {len(finds)} named meshes, CAD bounds within 0.031mm')

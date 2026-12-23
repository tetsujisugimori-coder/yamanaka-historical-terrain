"""Blender render and glTF from validated CAD. Source geometry and terrain provenance kept separate."""
from pathlib import Path
import argparse,bpy,json,math,numpy as np,sys
from mathutils import Vector
out=Path(sys.argv[sys.argv.index('--')+1]); data=json.loads((out/'scene.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system='METRIC'
COL={}
def mesh(n,g,p,f,c=None):
 if g not in COL:
  COL[g]=bpy.data.collections.new(g);scene.collection.children.link(COL[g])
 t=bpy.data.meshes.new(n);t.from_pydata(p,[],f);t.update()
 ob=bpy.data.objects.new(n,t);COL[g].objects.link(ob)
 if c is not None:
  m=bpy.data.materials.get(g) or bpy.data.materials.new(g)
  m.diffuse_color=(*c,1);m.use_nodes=True
  bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*c,1);bs.inputs['Roughness'].default_value=.87
  t.materials.append(m)
 return ob
pal={'Existing39':(.36,.187,.077),'SuppliedRoof23':(.23,.12,.045),'PriorSiteSupports':(.48,.42,.32),'PriorAccessTreads':(.62,.36,.16),'StairStone':(.40,.36,.31),'StairTimber':(.29,.127,.054)}
for p in data['parts']:
 mesh(p['name'],p['group'],p['points_m'],p['triangles'],pal[p['group']])['evidence']='Fixed CAD or isolated site-only proxy; no as-built or historic guarantee'
t=data['terrain_full'];rows,cols=t['shape']; X,Y=np.meshgrid(t['x0']+.25*np.arange(cols),t['y0']+.25*np.arange(rows));z=np.array(t['z']);xy=np.column_stack((X.ravel(),Y.ravel()))
i,j=np.meshgrid(np.arange(cols-1),np.arange(rows-1));i=(j*cols+i).ravel()
f=np.vstack((np.column_stack((i,i+1,i+cols+1)),np.column_stack((i,i+cols+1,i+cols))))
terrain=mesh('D3_Context_Inferred_C_Surface','Terrain',np.column_stack((xy,z)).tolist(),f.tolist());terrain['evidence']='Reference surface with recolor; not measured historical terrain'
m=bpy.data.materials.new('Soils / vertex colors');m.use_nodes=True;m.diffuse_color=(.3,.35,.18,1)
v=m.node_tree.nodes.new('ShaderNodeVertexColor');v.layer_name='ground_color'
p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Roughness'].default_value=.96;m.node_tree.links.new(v.outputs['Color'],p.inputs['Base Color'])
terrain.data.materials.append(m)
for p in terrain.data.polygons:p.use_smooth=True
c=terrain.data.color_attributes.new(name='ground_color',type='FLOAT_COLOR',domain='POINT')
terrain.data.color_attributes.active_color=c
def paint(old):
 if old:
  colors=np.tile([.25,.36,.125,1],(len(z),1))
 else:
  E,N=xy.T
  jit=.6*np.sin(E*.17+np.cos(N*.16)*1.8)+.26*np.cos(N*.32+E*.21)+.14*np.sin(E*3.5-N*3)
  grass=np.clip(.52+jit*.48,0,1)[:,None]
  soil=np.array([.33,.235,.137]);grassRGB=np.array([.265,.332,.147]);base=soil*(1-grass)+grassRGB*grass
  d=np.array(t['road_d']);alpha=np.clip((.65-d)/.30,0,1)[:,None]
  road=np.array([.40,.291,.175]); colors=np.column_stack((base*(1-alpha)+road*alpha,np.ones(len(z))))
 c.data.foreach_set('color',colors.astype('f').ravel())
road=np.array(data['route_m']);E,N,H,_=road.T
a=np.column_stack((E,N));dr=np.r_[a[1:2]-a[:1],a[2:]-a[:-2],a[-1:]-a[-2:-1]]
dr/=np.linalg.norm(dr,axis=1)[:,None]
norm=dr[:,::-1]*[-1,1]
vs=[[*(pt+sg*.20*d),h-data['datum_m']+.065] for pt,d,h in zip(a,norm,H) for sg in (-1,1)]
oldr=mesh('OldAboveSurfaceStudyRibbon','BaselineRibbon',vs,[(i,i+2,i+3,i+1) for i in range(0,len(vs)-2,2)],(.50,.30,.10))
def set_mode(before):
 paint(before);oldr.hide_render=not before;oldr.hide_set(not before)
 for g in ['StairTimber','StairStone']:
  COL[g].hide_render=before
  for o in COL[g].objects:o.hide_set(before)
def camera(pos,target,lens=44,ortho=None):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.type='ORTHO' if ortho else 'PERSP';cam.data.lens=lens;cam.data.ortho_scale=ortho or 10
def render(n):
 scene.render.filepath=str(out/(n+'.png'));bpy.ops.render.render(write_still=True)
cd=bpy.data.cameras.new('Compare');cam=bpy.data.objects.new('Compare',cd);scene.collection.objects.link(cam);scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=False
scene.render.resolution_x=1100;scene.render.resolution_y=715;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Sky');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes['Background'];bg.inputs['Color'].default_value=(.34,.46,.58,1);bg.inputs['Strength'].default_value=.6
def light(n,position,target,power):
 d=bpy.data.lights.new(n,'SUN');d.energy=power;d.angle=.17
 o=bpy.data.objects.new(n,d);scene.collection.objects.link(o);o.location=position
 o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Sun',(-169,-12,32),(-133,6,4),2)
set_mode(False)
camera((-124,-4,8.4),(-131,4,7),ortho=15)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'tower-route-contact.blend'),compress=True)
bpy.ops.object.select_all(action='DESELECT')
for ob in scene.objects:
 if ob.type=='MESH' and ob!=oldr:ob.select_set(True)
# Explicitly not export lights/camera or the comparison ribbon.
bpy.ops.export_scene.gltf(filepath=str(out/'tower-route-contact.glb'),export_format='GLB',use_selection=True,export_animations=False,export_extras=True)
for n,pos,aim,scale,compare in [
 ('stair-side',(-119,-2,7.8),(-131,3.2,7.1),16,True),
 ('route-overview',(-209,-95,55),(-153,-14,3),85,True),
 ('approach-eye',(-131.7,-8.2,5.8),(-131,5.8,7),None,False),
 ('seam-eye',(-190,-36.4,1.9),(-154,-32,1.1),None,False)]:
 camera(pos,aim,ortho=scale)
 if compare:
  set_mode(True);render(n+'-before')
 set_mode(False);render(n+'-after')
bpy.ops.wm.open_mainfile(filepath=str(out/'tower-route-contact.blend'))
assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==105
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out/'tower-route-contact.glb'))
obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(obs)==104
mp={o.name:o for o in obs}
for p in data['parts']:
 o=mp[p['name']]; pp=np.array([list(o.matrix_world@x.co) for x in o.data.vertices]);src=np.array(p['points_m'])
 assert np.max(np.abs(pp.min(0)-src.min(0)))<.00003 and np.max(np.abs(pp.max(0)-src.max(0)))<.00003,o.name
print('fixed and trial parts CAD→Blender→GLB checked:',len(obs)-1, 'mesh material/terrain count:',len(obs))

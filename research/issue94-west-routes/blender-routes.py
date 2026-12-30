import bpy, math, csv, json, sys
from pathlib import Path
from mathutils import Vector
P=Path(sys.argv[-1]); D=json.loads((P/'route-geometry.json').read_text()); terrain=json.loads((P/'terrain.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
def mat(s,color):
 m=bpy.data.materials.new(s);m.diffuse_color=(*color,1);return m
def coll(name):
 c=bpy.data.collections.new(name);S.collection.children.link(c);return c
def obj(name,verts,faces,c,material):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
 o=bpy.data.objects.new(name,mesh);c.objects.link(o);o.data.materials.append(material);return o
def poly(name,polys,c,material):
 vertices=[]; faces=[]; unique={}
 for p in polys:
  f=[]
  for v in p:
   q=tuple(round(float(x),8) for x in v)
   if q not in unique:
    unique[q]=len(vertices);vertices.append(q)
   f.append(unique[q])
  if len(set(f))==len(f):faces.append(f)
 return obj(name,vertices,faces,c,material)
m=mat('C／既存の推定地形・未変更',(.235,.32,.22)); a=mat('A／現況地形・未変更',(.32,.40,.35)); r=mat('C試験案／土の踏面',(.75,.51,.29)); wood=mat('C試験案／木の土留め',(.49,.28,.13)); stone=mat('C試験案／石張り踏面',(.57,.60,.58))
A=coll('A_現況参照_非表示'); C=coll('C_既存参考地形_無改変'); A.hide_render=True; A.hide_viewport=True
for layer in ('A__current','C__inferred'):
 polys=[]
 for _,mesh in terrain[layer]:
  polys.extend(t for t in mesh if min(v[0] for v in t)<=-65 and max(v[0] for v in t)>=-99 and min(v[1] for v in t)<=-20 and max(v[1] for v in t)>=-36)
 poly(layer,polys,A if layer.startswith('A') else C,a if layer.startswith('A') else m)
allc={}
for code,v in D.items():
 c=coll('試験案_'+code+'／他案と排他的'); allc[code]=c
 o=poly('試験案_'+code+' 踏面・蹴込',v['panels'],c,r)
 solids=[]
 for top,bottom in v['blocks']:
  solids.extend([top,bottom[::-1]]+[[top[i],bottom[i],bottom[(i+1)%4],top[(i+1)%4]] for i in range(4)])
 if solids:poly('試験案_'+code+' 比較材',solids,c,wood if code=='B' else stone)
 for ob in S.objects:ob.select_set(False)
 for ob in c.objects:ob.select_set(True)
 bpy.ops.export_scene.gltf(filepath=str(P/f'route-{code}.glb'),export_format='GLB',use_selection=True,export_yup=True)
 if code!='A': c.hide_render=True;c.hide_viewport=True
S.render.engine='BLENDER_WORKBENCH'
S.render.resolution_x=1100;S.render.resolution_y=650;S.render.resolution_percentage=100
sh=S.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.show_shadows=True;sh.show_cavity=True;sh.cavity_type='BOTH';sh.background_type='WORLD'
S.world=bpy.data.worlds.new('Backdrop');S.world.color=(.08,.10,.12)
cam=bpy.data.objects.new('比較専用カメラ／観察点とは別',bpy.data.cameras.new('camera')); S.collection.objects.link(cam);S.camera=cam
cam.location=(-89,-48,586); cam.rotation_euler=(Vector((-82,-28,565))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.type='ORTHO';cam.data.ortho_scale=31; cam.data.clip_end=500
S['provenance']='Yamanaka #95 8437b1ec5a91c64514e015a3088a88915f5a454a; local ENU metres; profile prototype only; no walk or construction.'
S['warning']='Reference ground remains uncut; intersections with candidate panels are intended section overlaps, not an installed surface.'
# Save context version; terrain plotted separately from six trial panels.
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Nishinomaru-6-alternatives.blend'))
C.hide_render=True
for code,c in allc.items():
 c.hide_render=False
 S.render.filepath=str(P/f'route-{code}.png')
 bpy.ops.render.render(write_still=True)
 c.hide_render=True


"""Blender CLI edit master for the two isolated hypotheses. No upstream writes."""
import sys
from pathlib import Path
import bpy
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
target=p/'C-FND.blend'
assert not target.exists()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for k in ('C1','C2'):
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(p/(k+'.glb')))
 imported=list(set(bpy.data.objects)-before)
 assert len(imported)==1 and imported[0].type=='MESH'
 o=imported[0]; o.name=k+'_reference_only';o['source_coord']='origin local E -191 / N -35 / H 548.66; axis ENU'; o['ground']='inferred comparison not historic'
 print(k,len(o.data.vertices),len(o.data.polygons),tuple(o.dimensions))
 if k=='C2':o.hide_set(True);o.hide_render=True
scene=bpy.context.scene
scene.unit_settings.system='METRIC';scene.unit_settings.length_unit='METERS'
scene['terrain_status']='preliminary design; no site changes'
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
assert all(k+'_reference_only' in bpy.data.objects for k in ('C1','C2'))
print('Blender source re-open PASS')

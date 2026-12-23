#!/usr/bin/env python3
"""Run Blender part readbacks for fixed external mesh and optional separate local proxy."""
from pathlib import Path
import bpy, json
out=Path(__file__).resolve().parent
manifest=json.loads((out/'roof-one.manifest.json').read_text())
expected={x['glb_node']:x['bounds_m'] for x in manifest['parts']}
def verify():
 found={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
 assert set(found)==set(expected)
 bbox=lambda vs:[*(min(v[i] for v in vs) for i in range(3)),*(max(v[i] for v in vs) for i in range(3))]
 errors={k:max(abs(a-b) for a,b in zip(bbox([o.matrix_world@v.co for v in o.data.vertices]),expected[k])) for k,o in found.items()}
 assert max(errors.values())<2e-6,errors
 return {'members':len(found),'triangles':sum(len(o.data.polygons) for o in found.values()),'max_boundary_error_m':max(errors.values())}
bpy.ops.wm.open_mainfile(filepath=str(out/'roof-one.blend'))
blend=verify()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out/'roof-one.glb'))
glb=verify()
bpy.ops.wm.read_factory_settings(use_empty=True)
rows=json.loads((out/'roof-shape-proxy.mesh.json').read_text())['shapes']
bpy.context.scene.unit_settings.system='METRIC'
material=bpy.data.materials.new('faded slate grey | optional spatial envelope only');material.diffuse_color=(.26,.26,.24,1);material.use_nodes=True
shader=material.node_tree.nodes['Principled BSDF'];shader.inputs['Base Color'].default_value=(.26,.26,.24,1)
shader.inputs['Roughness'].default_value=.86
for item in rows:
 name=item['name'];me=bpy.data.meshes.new(name)
 me.from_pydata(item['verts_m_z_up'],[],item['tris']);me.update()
 ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(material)
 ob['status']='OPTIONAL REFERENCE ENVELOPE / NOT MEMBER DESIGN'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'roof-shape-proxy.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(out/'roof-shape-proxy.glb'), export_format='GLB',export_yup=True,export_extras=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(out/'roof-shape-proxy.glb'));assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==2
(out/'tower-mesh-readback.json').write_text(json.dumps({'blender':bpy.app.version_string,'fixed_blend':blend,'fixed_glb':glb,'proxy_glb_meshes':2},indent=2)+'\n')

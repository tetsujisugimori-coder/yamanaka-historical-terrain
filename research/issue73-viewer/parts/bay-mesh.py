"""Reopen supplied Wave 6 original Blender and GLB, without storing scene changes."""
import bpy,json,sys
from pathlib import Path
p=Path(sys.argv[sys.argv.index('--')+1])
manifest=json.loads((p/'timber-floor-bay.manifest.json').read_text())
expected={x['glb_node']:x['bounds_m'] for x in manifest['parts']}
for ext in ('blend','glb'):
    path=str(p/f'timber-floor-bay.{ext}')
    if ext=='blend':bpy.ops.wm.open_mainfile(filepath=path)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=path)
    objs={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    assert set(objs)==set(expected)
    triangle_count=0
    for name,o in objs.items():
        v=[o.matrix_world@v.co for v in o.data.vertices]
        b=[op(x[i] for x in v) for op in (min,max) for i in range(3)]
        assert max(abs(x-y) for x,y in zip(b,expected[name]))<1e-6
        o.data.calc_loop_triangles()
        triangle_count+=len(o.data.loop_triangles)
    assert triangle_count==204
    print(f'PASS fixed {ext}: 17 meshes / 204 triangles / bounds in metres match manifest')

"""In Blender: opens every .glb of a folder that is stored compressed (Draco) and writes it again so that any engine can read it, with its animations.
blender -b --factory-startup --disable-autoexec -P scripts/github/undraco.py -- <folder>"""
import bpy, sys
from pathlib import Path

for f in sorted(Path(sys.argv[-1]).rglob("*.glb")):
    if b"KHR_draco_mesh_compression" not in f.read_bytes(): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(f))
    for o in [o for o in bpy.data.objects if o.name.startswith("Icosphere") and not o.users_scene]: bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=str(f), export_format="GLB", export_animation_mode="ACTIONS")
    print("DONE", f.name, len(bpy.data.actions))

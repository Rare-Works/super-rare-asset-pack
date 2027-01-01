"""In Blender: turns every .fbx in a folder into a .glb at the same place, with its colors and glass that can be seen, and takes the .fbx away. Run: blender -b --factory-startup --disable-autoexec -P fbx_to_glb.py -- <folder>"""
import contextlib, io, re, sys
from pathlib import Path
import bpy

for f in sorted(Path(sys.argv[-1]).rglob("*.fbx")):
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(f))
        for m in bpy.data.materials:  # these files mark every material as see-through
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED": n.inputs["Alpha"].default_value = 0.4 if re.search("glass|window", m.name, re.I) else 1
        bpy.ops.export_scene.gltf(filepath=str(f.with_suffix(".glb")), export_format="GLB", export_extras=False, export_cameras=False, export_lights=False)
    assert f.with_suffix(".glb").stat().st_size > 500, f; f.unlink()

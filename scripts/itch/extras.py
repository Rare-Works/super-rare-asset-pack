"""Step 3, in Blender: three models whose own files are empty (a computer, a mouse pad, sauces) come out of the maker's all-in-one scene.
Run: blender -b --factory-startup -P extras.py"""
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent.parent
CLEAN, WORK = ROOT / "clean", ROOT / "work"

def save(path, objects):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objects: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_animations=False, export_cameras=False, export_lights=False)

bpy.ops.wm.read_factory_settings(use_empty=True)
office = next(WORK.glob("mreliptik*/office_pack/gLTF/all_objects.glb"))
bpy.ops.import_scene.gltf(filepath=str(office))
def stand(o):  # its middle on the pivot, its foot on the ground
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo, hi = ([f(p[i] for p in pts) for i in range(3)] for f in (min, max))
    o.matrix_world = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ o.matrix_world
for name, file in (("PC", "desktop"), ("Mousepad", "mousepad")):
    o = bpy.data.objects[name]; stand(o)
    save(CLEAN / "mreliptik__office-low-poly-pack" / f"{file}.glb", [o, *o.children_recursive])

bpy.ops.wm.open_mainfile(filepath=str(next(WORK.glob("hauntedgato__lo-fi-burger*/**/lo-fi_assets_2_full_tray.blend"))), use_scripts=False)
o = bpy.data.objects["sauces"]; bpy.context.window.scene = o.users_scene[0]
place = o.matrix_world.copy(); o.parent = None; o.matrix_world = place; bpy.context.view_layer.update(); stand(o); bpy.context.view_layer.update()
save(next(CLEAN.glob("hauntedgato__lo-fi-burger*")) / "lo-fi_assets_2_sauces.glb", [o])

"""Step 2 of the second round, in Blender: one .glb per model, with its pictures inside, on the ground, with its middle at 0, 0, in metres.
Run: blender -b --factory-startup --disable-autoexec -P more_models.py -- <unpacked downloads> <pictures of more_textures.py> <part> <of>"""
import re, sys
from pathlib import Path
import bpy
from mathutils import Matrix

SRC, PICS, part, of = Path(sys.argv[-4]), Path(sys.argv[-3]), int(sys.argv[-2]), int(sys.argv[-1])
CLEAN = Path(__file__).resolve().parent.parent.parent / "clean"
SCALE = {"SecurityCamera": .001, "StreetLight": .01}  # saved in millimetres and centimetres

def material(name, color, orm=None, normal=None, glow=None, alpha=False, sharp=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nodes, link = m.node_tree.nodes, m.node_tree.links.new
    body = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    def tex(path, space="sRGB"):
        t = nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(path), check_existing=True); t.image.colorspace_settings.name = space
        if sharp: t.interpolation = "Closest"
        return t
    c = tex(color); link(c.outputs["Color"], body.inputs["Base Color"])
    if alpha: link(c.outputs["Alpha"], body.inputs["Alpha"]); m.surface_render_method = "BLENDED"
    body.inputs["Roughness"].default_value = 1 if orm is None else .5; body.inputs["Metallic"].default_value = 0
    if orm:
        split = nodes.new("ShaderNodeSeparateColor"); link(tex(orm, "Non-Color").outputs["Color"], split.inputs["Color"])
        link(split.outputs["Green"], body.inputs["Roughness"]); link(split.outputs["Blue"], body.inputs["Metallic"])
    if normal:
        n = nodes.new("ShaderNodeNormalMap"); link(tex(normal, "Non-Color").outputs["Color"], n.inputs["Color"]); link(n.outputs["Normal"], body.inputs["Normal"])
    if glow: link(tex(glow).outputs["Color"], body.inputs["Emission Color"]); body.inputs["Emission Strength"].default_value = 1
    return m

def from_set(folder, name, **more):
    there = {k: p for k in ("color", "orm", "normal", "glow") if (p := folder / f"{name}_{k}.png").exists()}
    return material(name, **there, **more)

def dress(o, m):
    for p in o.data.polygons: p.material_index = 0
    o.data.materials.clear(); o.data.materials.append(m)

def stand(meshes, scale=1, sink=0):
    """Flattens the scene to the meshes, in metres, on the ground."""
    bpy.context.view_layer.update()
    for o in meshes: w = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix.Scale(scale, 4) @ w
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
    for o in meshes: o.matrix_world = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] + sink)) @ o.matrix_world
    return [round(b - a, 2) for a, b in zip(lo, hi)]

def export(path, objects, **more):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objects: o.hide_set(False); o.select_set(True)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_extras=False, export_cameras=False, export_lights=False, **{"export_animations": False, **more})

def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (bpy.ops.import_scene.fbx if f.suffix.lower() == ".fbx" else bpy.ops.wm.obj_import)(filepath=str(f))
    return [o for o in bpy.data.objects if o.type == "MESH" and o.data.polygons]

def prop(f, pack):
    meshes, folder = load(f), PICS / f.stem
    sets = sorted({p.stem.rsplit("_", 1)[0] for p in folder.glob("*_color.png")})
    if len(sets) == 1:
        m = from_set(folder, sets[0])
        for o in meshes: dress(o, m)
    else:  # the bottle with its rag: each part has its own pictures
        for o in meshes:
            name = o.material_slots[0].material.name; dress(o, from_set(folder, name, alpha=name == "Bottle"))
    size = stand(meshes, SCALE.get(f.stem, 1)); export(CLEAN / pack / f"{f.stem}.glb", meshes); print("MADE", f.stem, size, len(meshes))

def car(f, pack):
    own = "police" if "Police" in f.stem else "taxi" if "Taxi" in f.stem else ""
    for p in sorted(f.parent.glob("*.png")):
        kind = "police" if "police" in p.stem.lower() else "taxi" if "taxi" in p.stem.lower() else ""
        if kind != own or "alpha" in p.stem: continue
        meshes = load(f); m = material(p.stem, p, sharp=True, alpha=f.stem == "Car_Shadow")
        for o in meshes: dress(o, m)
        size = stand(meshes, .72, .01 if f.stem == "Car_Shadow" else 0)
        export(CLEAN / pack / f"{p.stem.lower()}.glb", meshes); print("MADE", p.stem, size)

def people(f, pack):
    for rig, name in (("Armature", "man"), ("FemaleTrial_Rig", "woman")):
        bpy.ops.wm.open_mainfile(filepath=str(f), use_scripts=False, load_ui=False)
        r = bpy.data.objects[rig]; meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == r]
        for o in list(bpy.data.objects):
            if o != r and o not in meshes: bpy.data.objects.remove(o)
        r.data.pose_position = "REST"; bpy.context.view_layer.update()
        z = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]; scale = 1.75 / (max(z) - min(z))
        r.location = (0, 0, 0); r.scale = (scale,) * 3; bpy.context.view_layer.update()
        for o in bpy.context.view_layer.objects: o.select_set(o == r or o in meshes)
        bpy.context.view_layer.objects.active = r
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        for a in bpy.data.actions:
            for c in (c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves):
                if c.data_path.endswith(".location"):
                    for k in c.keyframe_points: k.co.y *= scale; k.handle_left.y *= scale; k.handle_right.y *= scale
        r.data.pose_position = "POSE"
        for t in list(r.animation_data.nla_tracks): r.animation_data.nla_tracks.remove(t)
        export(CLEAN / pack / f"{name}.glb", [r, *meshes], export_animations=True, export_animation_mode="ACTIONS"); print("MADE", name)

jobs = [(prop, f, p.name) for p in sorted(SRC.glob("3dmodelscc0__*")) for f in sorted(p.rglob("*")) if f.suffix.lower() in (".fbx", ".obj")]
jobs += [(car, f, "ggbot__psx-style-cars") for f in sorted((SRC / "ggbot__psx-style-cars").rglob("*.obj"))]
jobs += [(people, next(SRC.glob("barnabe-wild__*/**/*.blend")), "barnabe-wild__low-poly-rigged-character")]
for do, f, pack in jobs[part::of]:
    try: do(f, pack)
    except Exception as e: print("FAILED", f.name, repr(e)[:300])

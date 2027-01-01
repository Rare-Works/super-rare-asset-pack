"""Turns the .fbx and .obj models of the Godot store packs into .glb. No script inside a model is run.
Run: blender -b --factory-startup --disable-autoexec -P scripts/godot/blend.py     (work/godotstore -> work/blend)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.dont_write_bytecode = True
import bpy, re
from mathutils import Matrix, Vector
from names import english

ROOT = Path(__file__).resolve().parents[2] / "work"
SRC, OUT = ROOT / "godotstore", ROOT / "blend"


def load(f):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if f.suffix == ".fbx": bpy.ops.import_scene.fbx(filepath=str(f))
    else: bpy.ops.wm.obj_import(filepath=str(f))
    return list(bpy.data.objects)


def save(out, objects=None):
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects or bpy.data.objects: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_yup=True, export_animations=False, export_apply=False)


def pictures(folder):
    """Hooks up the pictures the model asks for: their files have a second name in brackets."""
    there = {re.sub(r"\(.*", "", f.stem): f for f in folder.rglob("*.png")}
    for im in bpy.data.images:
        name = re.sub(r"\.png(\.\d+)?$", "", im.name)
        if name in there: im.filepath = str(there[name]); im.source = "FILE"; im.reload()
    for m in bpy.data.materials:
        for n in list(m.node_tree.nodes):
            if n.type == "TEX_IMAGE" and n.image and not n.image.size[0]: print("@@ no picture", m.name, n.image.name)


def free(objects, scale):
    """Each object on its own, at a real size, standing where its maker put its middle."""
    for o in objects:
        m = o.matrix_world.copy(); m.translation = (0, 0, 0); o.parent = None; o.matrix_world = Matrix.Scale(scale, 4) @ m


def whole(objects, scale):
    tops = [o for o in objects if not o.parent]
    for o in tops: o.matrix_world = Matrix.Scale(scale, 4) @ o.matrix_world


def rename():
    for x in (*bpy.data.objects, *bpy.data.materials):
        x.name = english(re.sub(r"^\w*刀\d?_", "", x.name))
    for o in bpy.data.objects:
        if o.data: o.data.name = o.name


def one(pattern): return next(iter(sorted(SRC.glob(pattern))))


for f in [*SRC.glob("kyle-fuji__low-poly-bedroom*/**/*.fbx"), *SRC.glob("ak-studio-art__*/**/*.obj")]:
    for o in load(f):
        if f.suffix == ".obj": o.data.transform(o.matrix_world); o.matrix_world = Matrix()
        if o.name.endswith("Drawer"): o.animation_data_clear(); o.location = (0, 0, 0)  # they were pulled out, and a move in the file keeps them there
    save(OUT / f.relative_to(SRC).parts[0] / f"{f.stem}.glb")

for pack, scale in {"chinese-classical-garden-wall": .1, "chinese-fantasy-sword-pack1-free": .1, "chinese-sword-pack-1-free": .1, "egg-free": .02, "low-poly-kitchen-s-knife-pack-free": .1}.items():
    folder = SRC / f"vvaytoyek__{pack}"
    for f in sorted(folder.rglob("*.fbx")):
        objects = load(f); pictures(folder)
        for o in objects:  # the knives have an English name behind the Chinese one
            if m := re.search(r"[A-Z][A-Za-z' -]+\d?$", o.name): o.name = m[0].replace("  ", " ").replace("Bonning", "Boning").replace("Kinfe", "Knife").replace("'", "").lower(); o.name = re.sub(r"(?<=[a-z])(\d)$", r" \1", o.name)
        free(objects, scale); rename()
        for o in objects: save(OUT / folder.name / f"{o.name}.glb", [o])

for pack, scale, name in (("chinese-four-corner-pavilion-free", .1, "pavilion"), ("old-fashioned-sewing-machine", .1, "sewing machine")):
    objects = load(one(f"vvaytoyek__{pack}/*.fbx"))
    for o in [o for o in objects if "取出放置位" in o.name]: objects.remove(o); bpy.data.objects.remove(o)  # shows where the cover goes when it is off
    whole(objects, scale); rename(); save(OUT / f"vvaytoyek__{pack}" / f"{name}.glb")

folder = SRC / "vvaytoyek__old-fashioned-wood-cabinet"; objects = load(one(f"{folder.name}/*.fbx")); pictures(folder); whole(objects, .1); rename()
for m in bpy.data.materials:
    if m.name == "glass": n = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); n.inputs["Alpha"].default_value = .25; n.inputs["Roughness"].default_value = .05
for name in ("wood cabinet 1", "wood cabinet 2"):
    top = bpy.data.objects[name]; top.location = (0, 0, 0); save(OUT / folder.name / f"{name}.glb", [top, *top.children_recursive])

folder = SRC / "vvaytoyek__chinese-chess-stone-table"; objects = load(one(f"{folder.name}/*.fbx")); pictures(folder)
for look, name in (("亮色组", "light"), ("深色组", "dark"), ("纯色组", "plain")):
    top = bpy.data.objects[look]; parts = list(top.children_recursive); top.location = (0, 0, 0); top.scale = top.scale * .1; bpy.context.view_layer.update()
    save(OUT / folder.name / name / f"table with all pieces {name}.glb", [top, *parts])
    done = set()
    for o in parts:
        what = re.sub(r"\s*\d$", "", english(o.name))
        if what in done: continue
        done.add(what); m = o.matrix_world.copy(); m.translation = (0, 0, 0); o.parent = None; o.matrix_world = m
        o.name = f"{what} {name}"; save(OUT / folder.name / name / f"{what} {name}.glb", [o])

objects = load(one("salt-lake-manor__human-skeleton/*.fbx"))
for m in bpy.data.materials:  # its pictures are not in the download
    for n in [n for n in m.node_tree.nodes if n.type in ("TEX_IMAGE", "NORMAL_MAP", "SEPARATE_COLOR", "SEPRGB")]: m.node_tree.nodes.remove(n)
    n = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); n.inputs["Base Color"].default_value = (.76, .68, .53, 1); n.inputs["Roughness"].default_value = .75; m.name = "bone"
top = [o for o in objects if not o.parent and o.name.startswith("SK_")]; body = [x for o in top for x in (o, *o.children_recursive)]
print("@@ skeleton", [o.name for o in top], len(body)); save(OUT / "salt-lake-manor__human-skeleton" / "whole" / "human skeleton.glb", body)
for o in objects:
    if o in body: continue
    c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8; where = [round(v, 2) for v in c]
    o.matrix_world = Matrix.Translation(-c) @ o.matrix_world; o.name = o.name.replace(".", "_"); save(OUT / "salt-lake-manor__human-skeleton" / "parts" / f"{o.name}.glb", [o]); print("@@ part", o.name, where)
print("@@ done")

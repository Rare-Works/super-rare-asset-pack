"""Runs inside Blender, started by build.py: changes the pictures and colors, turns .obj into .glb, and puts whole lamps together."""
import bpy, contextlib, hashlib, io, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
job = json.loads(Path(sys.argv[-1]).read_text("utf-8")); SRC = Path(job["src"]); PLAN = job["plan"]
linear = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4

def load(src):
    """One model of the repo, upright, pointing to +X, with the pictures it may have."""
    old = set(bpy.data.objects); f = SRC / src; isobj = f.suffix == ".obj"
    if isobj: bpy.ops.wm.obj_import(filepath=str(f), forward_axis="Y", up_axis="Z")
    else: bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in old and o.type == "MESH"]
    for o in new:
        if isobj: o.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ o.matrix_world
        for s in o.material_slots:
            if s.material and not s.material.get("done"): paint(s.material)
            if s.material and f.stem == "Kleine_Runde": s.material.use_backface_culling = False   # its glass faces inward, and a game would not draw it
    return new

def paint(m):
    m["done"] = True; nodes, links = m.node_tree.nodes, m.node_tree.links; main = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    for n in [n for n in nodes if n.type == "TEX_IMAGE"]:
        i = n.image; data = i.packed_file.data if i.packed_file else Path(bpy.path.abspath(i.filepath)).read_bytes(); what = PLAN[hashlib.md5(data).hexdigest()]
        if isinstance(what, str): n.image = bpy.data.images.load(what, check_existing=True); continue
        for l in list(n.outputs[0].links):
            to = l.to_socket; links.remove(l)
            if to.type == "RGBA": to.default_value = (*map(linear, what[:3]), 1)
        nodes.remove(n)
        if len(what) > 3: m.name = "poster"; main.inputs["Roughness"].default_value = .6; main.inputs["Metallic"].default_value = 0

def save(objects, to):
    if to.parent.name in ("traffic lights", "traffic lights on a pole", "advertising"): at(objects, 0, 0, -math.pi / 2)   # their front was at the side
    to.parent.mkdir(parents=True, exist_ok=True); assert not to.exists(), to; bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
        for s in o.material_slots:
            if s.material and "done" in s.material: del s.material["done"]
    with contextlib.redirect_stdout(io.StringIO()): bpy.ops.export_scene.gltf(filepath=str(to), export_format="GLB", use_selection=True, export_extras=False, export_cameras=False, export_lights=False, export_animations=False, export_image_format="JPEG", export_jpeg_quality=90)

def at(objects, x, z, turn=0):
    for o in objects: o.matrix_world = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(turn, 4, "Z") @ o.matrix_world
    return objects

def fresh(): bpy.ops.wm.read_factory_settings(use_empty=True)

for pack, src, name in job["pieces"]: fresh(); save(load(src), Path(job["out"][pack]) / f"{name}.glb")

where = {n: s for _, s, n in job["pieces"]}; H, A, P = "lamp heads for a pole top/", "arms/", "poles/"; HANG, ARM = "lamp heads that hang/", "lamp heads for an arm/"
# whole lamp: pole, its height in meters, arm, where the arm holds the head (x, z from the top), head
LAMPS = [("old town lantern", P + "dark pole 4 m", 4, None, 0, 0, H + "old town lantern"), ("green bell lamp", P + "green pole 3.5 m", 3.5, None, 0, 0, H + "green bell in a fork"), ("basket lamp", P + "dark pole 4 m", 4, None, 0, 0, H + "glass bowl in a basket"),
    ("basket lamp with an arm", P + "dark pole 4 m", 4, A + "short arm with a cup", .7, 0, H + "glass bowl in a basket"), ("globe lamp", P + "dark pole 4 m", 4, None, 0, 0, H + "globe with hoops"), ("mushroom lamp", P + "steel pole 4 m", 4, None, 0, 0, H + "mushroom"),
    ("park lamp with a flat hat", P + "steel pole 4 m", 4, None, 0, 0, H + "flat hat, milk glass"), ("park lamp with a red hat", P + "steel pole 4 m", 4, None, 0, 0, H + "flat red hat, clear glass"), ("park lamp with a light ring", P + "steel pole 4.5 m", 4.5, None, 0, 0, H + "light ring on a fork"),
    ("glass drop lamp", P + "steel pole 4 m", 4, None, 0, 0, H + "pointed hat, glass drop"), ("old concrete lamp", P + "concrete pole 5 m", 5, None, 0, 0, H + "wide hat, ribbed yellow glass"),
    ("ring lamp", P + "steel pole 4 m", 4, A + "ring", 0, .706, HANG + "silver dome, stepped glass"), ("large bell lamp", P + "pole for the large bell 6 m", 6, A + "crook with a ball, large", .67, .47, HANG + "bell, large"), ("small bell lamp", P + "pole for the small bell 3.5 m", 3.5, A + "crook with a ball, small", .49, .4, HANG + "bell, small"),
    ("black crook lamp", P + "pole for the black crook 4.3 m", 4.3, A + "crook, black", .55, -.34, HANG + "black hat with a white band"), ("gray crook lamp", P + "pole for the gray crook 4.8 m", 4.8, A + "crook, light gray", .7, 0, HANG + "silver dome, round glass"),
    ("park lantern on a bracket", P + "steel pole 4 m", 4, A + "curved bracket", .65, 0, HANG + "park lantern"), ("tall rod lamp", P + "pole for the tall rods 4.5 m", 4.5, A + "tall rods with cables", 1.037, .546, HANG + "white drop"),
    ("black bow lamp", P + "pole for the black bow 8 m", 8, A + "black bow", 1.25, -1.23, HANG + "bowl in a bracket, long stem"), ("black bow lamp, large", P + "pole for the large black bow 11.2 m", 11.2, A + "black bow, large", 2.39, -1.051, HANG + "bowl in a bracket, long stem"),
    ("road lamp, modern", P + "steel pole 8 m", 8, A + "plain road lamp arm", 1.5, 1, ARM + "flat modern, large"), ("road lamp, classic", P + "steel pole 8 m", 8, A + "plain road lamp arm", 1.5, 1, ARM + "long white box"), ("road lamp, old, concrete pole", P + "concrete pole 8 m", 8, A + "plain road lamp arm", 1.5, 1, ARM + "beige, large"),
    ("road lamp without an arm", P + "steel pole 6 m", 6, None, 0, 0, ARM + "flat oval, black"), ("wall lantern", None, 0, A + "wall arm, curved", .5, 0, H + "old town lantern"), ("wall basket lamp", None, 0, A + "wall arm with a cup", .564, 0, H + "glass bowl in a basket")]
for name, pole, high, arm, x, z, head in LAMPS:
    fresh(); parts = load(where[pole]) if pole else []
    if arm: parts += at(load(where[arm]), 0, high)
    parts += at(load(where[head]), x, high + z); save(parts, Path(job["out"]["street-lamps"]) / f"whole lamps/{name}.glb")
    print(f"MADE street-lamps|whole lamps/{name}.glb   <-   " + " + ".join(where[p] for p in (pole, arm, head) if p))
T = "traffic lights/"
for name, lights in {"cars": [("cars", 2.9, 0)], "cars and walkers": [("cars", 2.9, 0), ("walkers", 2.5, math.pi / 2)], "walkers": [("walkers", 2.5, 0)], "walkers and bicycles": [("walkers and bicycles", 2.5, 0)], "trams": [("trams", 2.9, 0)]}.items():
    fresh(); parts = load(where[T + "steel pole 3.5 m"])
    for l, z, turn in lights: parts += at(load(where[T + l]), 0, z, turn)
    save(parts, Path(job["out"]["traffic-lights-boards-and-bins"]) / f"traffic lights on a pole/{name}.glb"); print(f"MADE traffic-lights-boards-and-bins|traffic lights on a pole/{name}.glb   <-   Stahl_3500 + " + " + ".join(where[T + l] for l, _, _ in lights))
print("ALL DONE")

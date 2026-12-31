"""Step 2, in Blender (no scripts of the files run): gives every model without a good .glb one, with its textures inside, on its own feet, and
takes a scene that holds a whole pack apart. Run: blender -b --factory-startup --disable-autoexec -P fix_models.py -- <part> <of>"""
import contextlib, io, json, re, sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent.parent
WORK, CLEAN = ROOT / "work", ROOT / "clean"
part, of = map(int, sys.argv[sys.argv.index("--") + 1:][:2])
models = json.load(open(ROOT / "models.json", encoding="utf-8"))
SPLIT = r"wizp__|modular-graveyard/|wiring/Pipes\.|wiring/Switch\.|shacks/Concrete Ramps\.|modular-mech/.*Weapons"
OLD = ("samgrady__", "ahmedamirdev__")  # done by extras.py

def pictures(pack):
    return {p.name.lower(): p for p in (WORK / pack).rglob("*") if p.suffix.lower() in (".png", ".jpg") and "__MACOSX" not in p.parts}

def texture_for(pack, src, material, image, pics, path=""):
    """The picture that belongs on a material whose own is missing. -> path or None"""
    for name in (re.split(r"[\\/]", path)[-1].lower(), re.sub(r"\.\d{3}$", "", image or "").lower()):
        if name in pics: return pics[name]
    if pack.startswith("kkryy__forest") and (two := [p for p in src.parent.glob("*.png") if "_Alt" not in p.stem]) and len(two) == 2:
        return next((p for p in two if ("branch" in p.stem.lower()) == ("branch" in image.lower())), None)
    if pack.startswith("devilsworkshop"):
        n = src.stem.lower()
        return pics.get("dcecup_standard_color.png" if "cup" in n else "dice_red_color.png" if n == "dice_red" else f"{n}.png")
    if pack.startswith("retrovandal"): return pics["spider1_color.jpg"]
    if pack.startswith("wizp"): return next((p for p in src.parent.glob("*.png") if p.name.lower() == {"arena": "colorpalette2.png", "atlas": "colorpalette.png", "villa": "colorpalette3.png"}.get(material[:5].lower(), "")), None)
    near = sorted(p for p in src.parent.glob("*.png"))
    if len(near) == 1: return near[0]
    same = [p for p in near if p.stem.lower() == src.stem.lower()]
    return same[0] if same else None

def put(material, path, colorspace="sRGB", socket="Base Color"):
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    body = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not body: return False
    tex = nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(str(path), check_existing=True); tex.image.colorspace_settings.name = colorspace
    if socket == "Normal":
        n = nodes.new("ShaderNodeNormalMap"); links.new(tex.outputs["Color"], n.inputs["Color"]); links.new(n.outputs["Normal"], body.inputs["Normal"])
    else:
        links.new(tex.outputs["Color"], body.inputs[socket])
    return True

def bounds(objects):
    pts = [o.matrix_world @ Vector(c) for o in objects if o.type == "MESH" for c in o.bound_box]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]

def export(path, objects, clips=True):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objects: o.hide_set(False); o.select_set(True)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_animations=clips, export_extras=False, export_cameras=False, export_lights=False)

have = {(m["pack"], Path(m["to"]).with_suffix("").as_posix().lower()) for m in models if m["to"].lower().endswith(".glb")}
stems = {(m["pack"], Path(m["to"]).stem.lower()) for m in models if m["to"].lower().endswith(".glb")}
jobs, report = [], []
for m in models:
    pack, to = m["pack"], m["to"]
    glb = to.lower().endswith(".glb")
    split = re.search(SPLIT, f"{pack}/{to}", re.I)
    if pack.startswith(OLD): continue
    if glb and not split: continue  # the maker's own is good
    if not glb and (pack, Path(to).stem.lower()) in stems: continue
    jobs.append((m, bool(split)))
for m, split in jobs[part::of]:
    pack, src = m["pack"], WORK / m["from"]
    row = {"pack": pack, "to": m["to"], "made": 0}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            ext = src.suffix.lower()
            if ext == ".glb": bpy.ops.import_scene.gltf(filepath=str(src))
            elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=str(src))
            elif ext == ".blend": bpy.ops.wm.open_mainfile(filepath=str(src), use_scripts=False, load_ui=False)
            elif ext == ".dae": bpy.ops.import_scene.gltf(filepath=str(WORK / "converted" / (src.stem + ".glb")))
            if bpy.context.object and bpy.context.mode != "OBJECT": bpy.ops.object.mode_set(mode="OBJECT")
            pics = pictures(pack)
            meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.polygons]
            used = {o.material_slots[p.material_index].material for o in meshes if o.material_slots for p in o.data.polygons if p.material_index < len(o.material_slots)}
            for mat in used - {None}:
                mat.use_nodes = True
                texs = [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]
                broken = [n for n in texs if n.image and not n.image.packed_file and not n.image.has_data and not Path(bpy.path.abspath(n.image.filepath or "//")).is_file()]
                broken = [n for n in broken if n.image.source == "FILE"]
                for n in broken:
                    p = texture_for(pack, src, mat.name, n.image.name, pics, n.image.filepath)
                    if p: n.image = bpy.data.images.load(str(p), check_existing=True); row["textures"] = row.get("textures", 0) + 1
                    else: row.setdefault("lost", []).append(n.image.name)
                if pack.startswith("kkryy__forest") and texs and (body := next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)):
                    tex = next((n for n in texs if any(k.to_socket.name == "Base Color" for k in n.outputs["Color"].links)), texs[0])
                    mat.node_tree.links.new(tex.outputs["Alpha"], body.inputs["Alpha"])  # its own holes, without the half see-through the FBX adds
                if not texs and all(o.data.uv_layers for o in meshes) and pack.startswith(("devilsworkshop", "retrovandal", "wizp", "kkryy__retro")):
                    p = texture_for(pack, src, mat.name, "", pics)
                    if p and put(mat, p): row["textures"] = row.get("textures", 0) + 1
                    else: row.setdefault("lost", []).append(mat.name)
                    if pack.startswith("devils"): put(mat, pics["dcecup_standard_normal.png" if "Cup" in src.stem else "dice_normal.png"], "Non-Color", "Normal")
                    if pack.startswith("retrovandal"): put(mat, pics["spider1_nmap.jpg"], "Non-Color", "Normal")
            clean = CLEAN / pack / m["to"]
            if split:
                whole = {o for o in meshes}
                groups = {}
                for o in meshes:
                    top = o
                    while top.parent and top.parent.type == "MESH": top = top.parent
                    groups.setdefault(top, []).append(o)
                taken = set()
                for top, group in groups.items():
                    name = re.sub(r"\.\d{3}$", "", top.name).replace("/", "-").strip()
                    n, k = name, 2
                    while n.lower() in taken: n = f"{name}_{k}"; k += 1
                    taken.add(n.lower())
                    lo, hi = bounds(group)
                    world = top.matrix_world.copy(); top.parent = None
                    top.matrix_world = Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ world
                    folder = clean.parent if pack.startswith("wizp") or "Weapons" in src.stem or len(Path(m["to"]).parts) > 1 else clean.parent / clean.stem
                    export(folder / f"{n}.glb", group, False); row["made"] += 1
                for old in (clean, clean.with_suffix(".fbx")):
                    if old.exists(): old.unlink()
            else:
                keep = [o for o in bpy.context.scene.objects if o.type in ("MESH", "ARMATURE", "EMPTY") and not (o.type == "MESH" and not o.data.polygons)]
                export(clean.with_suffix(".glb"), keep); row["made"] = 1
    except Exception as e:
        row["error"] = repr(e)[:300]
    report.append(row)
json.dump(report, open(ROOT / f"models-{part}.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

"""Realistic props from Khronos' glTF sample models (github.com/KhronosGroup/glTF-Sample-Assets): only models whose own license file says CC0 or CC-BY 4.0, and none with a logo.

1. uv run --with pillow python -X utf8 scripts/github/khronos.py <folder with the repo zip>          unpacks what is needed to work/khronos
2. blender -b --factory-startup --disable-autoexec -P scripts/github/khronos.py                      real sizes, on the ground, lighter, the chess set in pieces
3. uv run --with pillow --with numpy --with soundfile python -X utf8 scripts/github/khronos.py       pictures inside at 1024 px, and pack.json
"""
import json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; WORK = ROOT / "work" / "khronos"; PAGE = "https://github.com/KhronosGroup/glTF-Sample-Assets"
# model: (pack, name, its size is multiplied by, triangles at most, parts left out)
MODELS = {"Avocado": ("props", "food/half avocado", 1.7, 0, ()), "BarramundiFish": ("props", "food/barramundi fish", 1, 0, ()), "BoomBox": ("props", "things/boombox", 15, 0, ()), "Corset": ("props", "things/corset on a stand", 12, 9000, ()),
    "DiffuseTransmissionTeacup": ("props", "things/teacup and saucer", 1, 8000, ()), "FlightHelmet": ("props", "things/old flight helmet on a stand", .75, 24000, ()), "GlassVaseFlowers": ("props", "things/glass vases with flowers", 1, 0, ()),
    "Lantern": ("props", "things/wooden lantern post", .125, 0, ()), "ScatteringSkull": ("props", "things/skull", 1, 12000, ()), "SciFiHelmet": ("props", "things/sci-fi helmet", .14, 12000, ()), "SheenChair": ("props", "furniture/mango velvet chair", 1, 14000, ("SheenChair_label",)), "ToyCar": ("props", "things/toy car", 4, 20000, ("Fabric",)),
    "AnisotropyBarnLamp": ("home", "lamps/copper barn lamp", 1, 0, ()), "IridescenceLamp": ("home", "lamps/table lamp with glass ball", 1, 0, ()), "StainedGlassLamp": ("home", "lamps/stained glass lamp", 1, 20000, ()), "ChairDamaskPurplegold": ("home", "seats/purple damask chair", 1, 0, ("oval-tufted-chair_seat-label",)),
    "GlamVelvetSofa": ("home", "seats/velvet sofa", 1, 0, ()), "SheenWoodLeatherSofa": ("home", "seats/wood and leather sofa", 1, 0, ()), "SpecularSilkPouf": ("home", "seats/silk pouf", 1, 10000, ()), "GlassBrokenWindow": ("home", "things/broken window", 1, 0, ()), "IridescentDishWithOlives": ("home", "things/dish with olives", 1, 12000, ()),
    "ABeautifulGame": ("chess", "", 1, 5000, ())}
PIECES = {"King": "king", "Queen": "queen", "Castle": "rook", "Knight": "knight", "Bishop": "bishop", "Pawn_Body": "pawn", "Chessboard": "board"}


def blender():
    import bpy
    from mathutils import Matrix, Vector
    def lighter(objects, most):
        count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons); all_ = sum(map(count, objects))
        for o in objects if most and all_ > most else ():
            if o.data.users > 1: o.data = o.data.copy()
            bpy.context.view_layer.objects.active = o; d = o.modifiers.new("lighter", "DECIMATE"); d.ratio = max(most / all_, 60 / max(count(o), 60)); d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier=d.name)
    def save(objects, to, by, most):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objects: at = o.matrix_world.copy(); o.parent = None; o.animation_data_clear(); o.matrix_world = at; o.select_set(True)
        bpy.context.view_layer.update(); lighter(objects, most); bpy.context.view_layer.update()
        c = [o.matrix_world @ v.co for o in objects for v in o.data.vertices]; lo, hi = (Vector(f(p[i] for p in c) for i in range(3)) for f in (min, max)); move = Matrix.Scale(by, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
        for o in objects: o.matrix_world = move @ o.matrix_world
        to.parent.mkdir(parents=True, exist_ok=True); bpy.ops.export_scene.gltf(filepath=str(to), export_format="GLB", use_selection=True, export_animations=False, export_apply=False, export_cameras=False, export_lights=False)
        print("SIZE", to.stem, [round(x * by, 3) for x in hi - lo], sum(len(p.vertices) - 2 for o in objects for p in o.data.polygons), flush=True)
    shutil.rmtree(WORK / "blend", ignore_errors=True)  # so that nothing of an earlier run stays
    for model, (pack, name, by, most, out) in MODELS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(next((WORK / model).glob("*.gltf")))); M = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in out and "Icosphere" not in o.name]
        if model != "ABeautifulGame": save(M, WORK / "blend" / pack / (name + ".glb"), by, most); continue
        for start, piece in PIECES.items():
            for side, color in (("B", "black"), ("W", "white")) if start != "Chessboard" else (("", ""),):
                o = next(o for o in M if o.name.startswith(f"{start}_{side}" if side else start)); save([o, *(c for c in o.children if c.type == "MESH")], WORK / "blend" / pack / f"{(color + ' ' + piece).strip()}.glb", by, most if side else 0)


def unpack(where):
    import zipfile
    z = zipfile.ZipFile(where / "KhronosGroup__glTF-Sample-Assets.zip"); R = z.namelist()[0] + "Models/"; shutil.rmtree(WORK, ignore_errors=True)
    for m in MODELS:
        (WORK / m).mkdir(parents=True); legal = json.loads(z.read(f"{R}{m}/metadata.json"))["legal"]; assert {l["license"] for l in legal} <= ({"CC0-1.0"} if MODELS[m][0] == "props" else {"CC0-1.0", "CC-BY-4.0"}), (m, legal)
        (WORK / m / "legal.json").write_text(json.dumps(legal), "utf-8")
        for n in z.namelist():
            if n.startswith(f"{R}{m}/glTF/") and not n.endswith("/"): (WORK / m / n.split("/")[-1]).write_bytes(z.read(n))


CARDS = {"props": ("khronos__realistic-props", "Realistic Props", "Khronos Group and artists", "CC0", "Twelve realistic models with detailed textures: an old flight helmet, a sci-fi helmet, a skull, a corset, a boombox, a toy car, a lantern post, a velvet chair, a teacup, vases with flowers, half an avocado and a fish.",
        ["realistic", "pbr", "prop", "helmet", "pilot", "sci-fi", "skull", "boombox", "radio", "toy car", "lantern", "street lamp", "chair", "teacup", "vase", "flowers", "avocado", "fish", "food", "corset"], None),
    "home": ("eric-chadwick__realistic-furniture", "Realistic Furniture and Lamps", "Eric Chadwick", "CC-BY 4.0", "Nine realistic models for a home: a velvet sofa, a wood and leather sofa, a damask chair, a silk pouf, a copper barn lamp, a table lamp, a stained glass lamp, a broken window and a dish with olives.",
        ["realistic", "pbr", "furniture", "sofa", "couch", "chair", "pouf", "lamp", "wall lamp", "table lamp", "stained glass", "window", "broken glass", "olives", "living room", "interior", "velvet", "leather"], "Realistic Furniture and Lamps by Eric Chadwick, for Wayfair and Darmstadt Graphics Group, " + PAGE),
    "chess": ("aswf__chess-set", "Chess Set", "MaterialX Project and Ed Mackey", "CC-BY 4.0", "A realistic stone chess set: a board, and king, queen, bishop, knight, rook and pawn in black and in white, each as its own model that stands on the ground.",
        ["chess", "board game", "king", "queen", "bishop", "knight", "rook", "pawn", "chessboard", "stone", "realistic", "pbr", "tabletop"], "A Beautiful Game by the MaterialX Project (ASWF), converted to glTF by Ed Mackey, " + PAGE)}


def plain(doc):
    """WebP pictures are an extra that many engines can't read: repack writes them as .jpg or .png. And some things let light through without being clear glass."""
    for m in doc.get("materials", []):
        if m["name"].split(".")[0] in ("stainedglass", "redgems", "amberbeads", "subsurface_material"): m.get("extensions", {}).pop("KHR_materials_transmission", None); m.pop("alphaMode", None)
        if m["name"] == "subsurface_material": m["pbrMetallicRoughness"] = {"baseColorFactor": [.75, .68, .54, 1], "metallicFactor": 0, "roughnessFactor": .6}; m.pop("extensions", None)
    for t in doc.get("textures", []):
        if x := t.get("extensions", {}).pop("EXT_texture_webp", None): t["source"] = x["source"]
        if not t.get("extensions"): t.pop("extensions", None)
    if "extensionsRequired" in doc:
        doc["extensionsRequired"] = [e for e in doc["extensionsRequired"] if e != "EXT_texture_webp"]
        if not doc["extensionsRequired"]: del doc["extensionsRequired"]


def finish():
    sys.path.insert(0, str(ROOT / "scripts" / "godot")); from clean import repack
    want = {p: sum(m[0] == p for m in MODELS.values()) for p in CARDS} | {"chess": 2 * len(PIECES) - 1}; have = {p: len(list((WORK / "blend" / p).rglob("*.glb"))) for p in CARDS}
    if want != have: sys.exit(f"Run step 2 in Blender first: {have} models are there, {want} are needed. Nothing was changed.")
    for pack, (folder, title, maker, license, about, tags, credit) in CARDS.items():
        out = ROOT / "clean" / folder; shutil.rmtree(out, ignore_errors=True); src = WORK / "blend" / pack
        for f in sorted(src.rglob("*.glb")): repack(f, out / f.relative_to(src), 1024, change=plain)
        who = "\n".join(f"{name.split('/')[-1] or 'chess set'} ({m}): " + "; ".join(f"{l['artist']} ({l['what']}), {l['license']}" for l in json.loads((WORK / m / "legal.json").read_text("utf-8"))) for m, (p, name, *_) in MODELS.items() if p == pack)
        (out / "from the maker").mkdir(exist_ok=True); (out / "from the maker" / "who made what.txt").write_text(f"From {PAGE}, as written in the repo next to each model:\n\n{who}\n", "utf-8")
        d = {"title": title, "maker": maker, "page": PAGE, "license": license, "kind": "3D models", "about": about, "tags": tags, "ai": "The maker doesn't mention AI",
            "changes": ["Each model is one .glb at a likely real size, standing on the ground, with its pictures inside at 1024 px. The repo has them larger, from 2 centimeters to 25 meters in size.", "Heavy models have fewer triangles.", "Glass is plain see-through, so that every engine shows it.", *(["The skull has the color of bone; it was glowing blue wax."] if pack == "props" else []),
                *(["The pieces are single models; in the repo the whole game is one scene of 1.5 million triangles."] if pack == "chess" else []), "Models of the repo with another license or with a logo are left out."]}
        if credit: d |= {"credit": credit + ", CC BY 4.0", "asks": "Credit is needed: the makers' names and a link to the page."}
        (out / "pack.json").write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", "utf-8")


if __name__ == "__main__":
    if "bpy" in sys.modules or Path(sys.executable).stem.lower() == "blender" or "-P" in sys.argv: blender()
    elif len(sys.argv) > 1: unpack(Path(sys.argv[1]))
    else: finish()

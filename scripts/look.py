"""Draws look.jpg, one picture with up to 24 pieces of a pack, for packs whose files are only in a release. Needs Blender for models.
uv run --with pillow,fonttools,numpy python -X utf8 scripts/look.py "C:/path/to/blender.exe" clean/<pack> ...     (-> more/<pack>/look.jpg)
--only="whole lamps/" draws only files with that in their path, for a pack with many small parts."""
import json, math, re, subprocess, sys, tempfile
from pathlib import Path


def render(out, files):
    """This part runs inside Blender."""
    import bpy
    from mathutils import Vector
    for i, f in enumerate(files):
        bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=f)
        extra = {o for c in bpy.data.collections if c.name.startswith("glTF_not_exported") for o in c.objects}; now = bpy.context.evaluated_depsgraph_get()  # the ball Blender shows for bones, and the pose as it stands
        points = [(e := o.evaluated_get(now)).matrix_world @ v.co for o in s.objects if o.type == "MESH" and o not in extra for v in o.evaluated_get(now).data.vertices]
        lo, hi = (Vector(map(f, zip(*points))) for f in (min, max)); middle, r = (lo + hi) / 2, (hi - lo).length / 2
        s.world = bpy.data.worlds.new("sky"); s.world.use_nodes = True
        sky = next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND"); sky.inputs[0].default_value = (.75, .8, .9, 1); sky.inputs[1].default_value = .8
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sun.data.energy = 3; sun.rotation_euler = (.8, .2, .6); s.collection.objects.link(sun)
        cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); cam.data.angle = math.radians(30); cam.data.clip_start, cam.data.clip_end = .001, 1000
        way = Vector((.7, -1, .45)).normalized(); cam.location = middle + way * (r / math.sin(math.radians(15)) * 1.02); cam.rotation_euler = (-way).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(cam); s.camera = cam; s.render.resolution_x = s.render.resolution_y = 240; s.eevee.taa_render_samples = 16
        s.render.filepath = f"{out}/{i:02}.png"; bpy.ops.render.render(write_still=True)


def letters(pack):
    """Fonts: a line in each, out of the letters it has."""
    from fontTools.ttLib import TTFont
    from PIL import Image, ImageDraw, ImageFont
    fonts = sorted(f for f in pack.rglob("*") if f.suffix in (".ttf", ".otf")); some = [fonts[i * len(fonts) // min(24, len(fonts))] for i in range(min(24, len(fonts)))]
    across = 1 if len(some) < 4 else 2 if len(some) < 13 else 3; im = Image.new("RGB", (across * 368, -(-len(some) // across) * 92), (38, 44, 58)); ink = ImageDraw.Draw(im)
    for i, f in enumerate(some):
        has = TTFont(f).getBestCmap(); line = "".join(c for c in "Play Again 123" if ord(c) in has).strip(); line = line if len(line) > 5 else "".join(map(chr, sorted(c for c in has if c > 32)[:10]))
        x, y = i % across * 368, i // across * 92; size = 48
        while size > 8 and ImageFont.truetype(f, size).getlength(line) > 340: size -= 1
        ink.text((x + 14, y + 36), line, font=ImageFont.truetype(f, size), fill="white", anchor="lm"); ink.text((x + 14, y + 74), f.stem[:50], fill=(160, 175, 200))
    return im


def sheet(blender, pack, only=""):
    from PIL import Image, ImageDraw
    import hdr
    to = Path(__file__).resolve().parent.parent / "more" / pack.name; to.mkdir(parents=True, exist_ok=True)
    if json.loads((pack / "pack.json").read_text("utf-8"))["kind"] == "Fonts": letters(pack).save(to / "look.jpg", quality=90); return print(pack.name)
    models, pictures = sorted(pack.rglob("*.glb")), [f for f in sorted([*pack.rglob("*.png"), *pack.rglob("*.jpg"), *(f for f in pack.rglob("*.hdr") if f.stem.endswith("_1k") or not f.with_name(re.sub(r"_\dk$", "_1k", f.stem) + ".hdr").exists())]) if "textures" not in f.parts]
    some = [f for f in models or pictures if only in f.relative_to(pack).as_posix()]; some = [some[i * len(some) // min(24, len(some))] for i in range(min(24, len(some)))]
    if not some: return print("nothing to draw", pack.name)
    with tempfile.TemporaryDirectory() as t:
        if models:
            subprocess.run([blender, "-b", "--factory-startup", "--disable-autoexec", "-P", __file__, "--", t, *map(str, some)], check=True, capture_output=True); drawn = sorted(Path(t).glob("*.png")); assert len(drawn) == len(some)
        else: drawn = some
        sky = all(f.suffix == ".hdr" for f in some); wide, high = (368, 184) if sky else (180, 180)   # a sky all around is twice as wide as high
        across = min(3 if sky else 6, len(some)); im = Image.new("RGB", (across * (wide + 4), -(-len(some) // across) * (high + 20)), (120, 140, 120) if not models else "white"); text = ImageDraw.Draw(im)
        for i, (f, d) in enumerate(zip(some, drawn)):
            a = (hdr.picture(d.read_bytes()) if d.suffix == ".hdr" else Image.open(d)).convert("RGBA")
            views = json.loads(f.with_suffix(".json").read_text("utf-8")) if f.with_suffix(".json").exists() else {}
            if isinstance(views, dict) and "frame_size" in views: a = a.crop((0, 0, *views["frame_size"]))   # a column of views: show the first
            elif isinstance(views, dict) and views.get("meta", {}).get("frameTags"):   # moves in one sheet: the middle of the first one, cut to what is drawn
                move = views["meta"]["frameTags"][0]; c = views["frames"][(move["from"] + move["to"]) // 2]["frame"]; a = a.crop((c["x"], c["y"], c["x"] + c["w"], c["y"] + c["h"])); a = a.crop(a.getbbox())
            if max(a.size) <= 90: a = a.resize([s * (180 // max(a.size)) for s in a.size], Image.NEAREST)
            a.thumbnail((wide, high)); x, y = i % across * (wide + 4), i // across * (high + 20); im.paste(a, (x + 2 + (wide - a.width) // 2, y + 2 + (high - a.height) // 2), a); text.text((x + 4, y + high + 4), (f.stem if [g.stem for g in some].count(f.stem) == 1 else f.parent.name)[:30], fill="white" if not models else "black")
    im.save(to / "look.jpg", quality=86); print(pack.name, len(some))


if __name__ == "__main__":
    if "--" in sys.argv: out, *files = sys.argv[sys.argv.index("--") + 1:]; render(out, files)
    else:
        from concurrent.futures import ThreadPoolExecutor
        only = next((a[7:] for a in sys.argv if a.startswith("--only=")), ""); packs = [a for a in sys.argv[2:] if not a.startswith("--only=")]
        with ThreadPoolExecutor(5) as pool: list(pool.map(lambda p: sheet(sys.argv[1], Path(p).resolve(), only), packs))

"""Draws look.jpg, one picture with up to 24 pieces of a pack, for packs whose files are only in a release. Needs Blender for models.
uv run --with pillow python -X utf8 scripts/look.py "C:/path/to/blender.exe" clean/<pack> ...     (-> more/<pack>/look.jpg)"""
import math, subprocess, sys, tempfile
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


def sheet(blender, pack):
    from PIL import Image, ImageDraw
    models, pictures = sorted(pack.rglob("*.glb")), [f for f in sorted(pack.rglob("*.png")) if "textures" not in f.parts]
    some = models or pictures; some = [some[i * len(some) // min(24, len(some))] for i in range(min(24, len(some)))]
    if not some: return print("nothing to draw", pack.name)
    with tempfile.TemporaryDirectory() as t:
        if models:
            subprocess.run([blender, "-b", "--factory-startup", "--disable-autoexec", "-P", __file__, "--", t, *map(str, some)], check=True, capture_output=True); drawn = sorted(Path(t).glob("*.png")); assert len(drawn) == len(some)
        else: drawn = some
        across = min(6, len(some)); im = Image.new("RGB", (across * 184, -(-len(some) // across) * 200), (120, 140, 120) if not models else "white"); text = ImageDraw.Draw(im)
        for i, (f, d) in enumerate(zip(some, drawn)):
            a = Image.open(d).convert("RGBA")
            if max(a.size) <= 90: a = a.resize([s * (180 // max(a.size)) for s in a.size], Image.NEAREST)
            a.thumbnail((180, 180)); x, y = i % across * 184, i // across * 200; im.paste(a, (x + 2 + (180 - a.width) // 2, y + 2 + (180 - a.height) // 2), a); text.text((x + 4, y + 184), f.stem[:30], fill="white" if not models else "black")
    to = Path(__file__).resolve().parent.parent / "more" / pack.name; to.mkdir(parents=True, exist_ok=True); im.save(to / "look.jpg", quality=86); print(pack.name, len(some))


if __name__ == "__main__":
    if "--" in sys.argv: out, *files = sys.argv[sys.argv.index("--") + 1:]; render(out, files)
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(5) as pool: list(pool.map(lambda p: sheet(sys.argv[1], Path(p).resolve()), sys.argv[2:]))

"""The five starter kits Kenney shares on GitHub: models, sounds and sprites, without the Godot projects around them. Puts the shared color picture inside each .glb and writes pack.json in our own words.
Run: uv run --with pillow python -X utf8 kenney.py <folder with the zips, named owner__repo.zip> [pack ...]"""
import json, struct, sys
from collect import FREE, SILENT, card, notes, start, take, zipped

LOW = "3d low-poly stylized colorful kenney".split()
INSIDE = "The colors were a picture beside the models; now it is inside each .glb."
LEFT = "Left out: the Godot project with its code, its font, the title pictures and the screenshot. They are in the maker's repo."
MODELS, SOUNDS = {r"models/([^/]+\.glb)": r"models/\1"}, {r"(?:sounds|audio)/(.+\.ogg)": r"sounds/\1"}

# pack: repo, title, kind, about, tags, {files in the repo: where they go}, what we changed besides
KITS = {
    "3d-platformer-kit": ("3D-Platformer", "3D Platformer Kit", "3D models",
        "15 small models for a 3D platformer: a little hero who stands, walks and jumps, grass platforms, one of them falling, bricks, a coin block, a coin, a flag, grass and a cloud. With six sounds, a sky and three sprites.",
        "platformer character animated platform grass coin brick flag cloud jump sounds sky".split(), {**MODELS, **SOUNDS, r"sprites/blob_shadow\.png": "sprites/shadow round.png", r"sprites/(coin|particle)\.png": r"sprites/\1.png", r"sprites/skybox\.png": "sky/sky clouds.png"}, []),
    "city-builder-kit": ("City-Builder", "City Builder Kit", "3D models",
        "15 tiles for a small city builder: four houses and a garage, roads that fit together, street lights, pavement, a fountain, grass and trees. With sounds for placing, removing and turning, and a long loop of city air.",
        "city city-builder buildings houses roads tiles trees fountain pavement sounds ambience".split(), {**MODELS, **SOUNDS, r"sprites/(coin|selector)\.png": r"sprites/\1.png"}, ["The picture with the keys of the example game was left out."]),
    "fps-kit": ("FPS", "First-Person Shooter Kit", "3D models",
        "10 models for a friendly first-person shooter: two toy-like blasters, a flying enemy, platforms, walls, grass and a cloud. With 11 sounds of shots, hits, jumps and steps, two crosshairs, a muzzle flash and a sky.",
        "fps shooter first-person weapon blaster enemy flying platform wall crosshair sounds sky".split(), {**MODELS, **SOUNDS, r"sprites/blob_shadow\.png": "sprites/shadow round.png", r"sprites/(burst|hit|crosshair|crosshair-repeater)\.png": r"sprites/\1.png", r"sprites/skybox\.png": "sky/sky clouds.png"}, []),
    "racing-kit": ("Racing", "Racing Kit", "3D models",
        "13 models for a small racing game: trucks in four colors and a motorcycle, each with its own wheels to turn, five pieces of track, and ground with forest or tents. With engine, skid and crash sounds and a puff of smoke.",
        "racing vehicle truck car motorcycle track road forest tents engine skid sounds".split(), {**MODELS, **SOUNDS, r"sprites/smoke\.png": "sprites/smoke.png"}, ["The skid sound is by Landeplage, also CC0, as the maker's readme says."]),
    "match-3-kit": ("Match-3", "Match-3 Kit", "Icons and interface",
        "Three tiles for a match-3 puzzle, a gem, grass and spikes, with a background, an open and a closed hand as cursors, a sparkle, and sounds for swapping, landing and matching.",
        None, {"!": r"tile-(godot|kenney)", r"sprites/(?:tiles|cursors|particles|backgrounds)/(.+\.png)": r"sprites/\1", **SOUNDS}, ["Two tiles were left out: they show the logos of Godot and Kenney."]),
}

def inside(f, read):
    """The .glb with the picture it names put inside."""
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); body = b[28 + n:28 + n + struct.unpack("<I", b[20 + n:24 + n])[0]]
    for i in j.get("images", []):
        data = read(i.pop("uri")); assert data[:4] == b"\x89PNG"; body += b"\0" * (-len(body) % 4); i.update(bufferView=len(j["bufferViews"]), mimeType="image/png")
        j["bufferViews"].append({"buffer": 0, "byteOffset": len(body), "byteLength": len(data)}); body += data
    body += b"\0" * (-len(body) % 4); j["buffers"] = [{"byteLength": len(body)}]; t = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
    f.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(body)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(body), b"BIN\0") + body)

for name in sys.argv[2:] or KITS:
    repo, title, kind, about, tags, rules, changes = KITS[name]; repo = "KenneyNL/Starter-Kit-" + repo; files, z = zipped(repo); out = start("kenney__" + name); take(files, z, out, rules)
    for f in out.glob("models/*.glb"): inside(f, lambda u: z.read(files["models/" + u]))
    for f in out.glob("sounds/*_*"): f.rename(f.with_name(f.name.replace("_", "-")))
    notes(files, z, out, repo, ["README.md"])
    card(out, title=title, maker="Kenney", page="https://github.com/" + repo, license="CC0", kind=kind, about=about, tags=LOW + tags if tags else "2d puzzle match-3 tiles gem cursor hand background sparkle sounds kenney".split(), asks=FREE, ai=SILENT, changes=([INSIDE] if tags else []) + changes + [LEFT])

"""3D collections their makers share on GitHub as CC0, and the rest of HoaKit. Reads the repos as zips, takes the .glb files a game loads, and writes pack.json in our own words.
Blender turns the .fbx files of Kuhleb's models into .glb (fbx_to_glb.py); this prints the folder for it.
Run: uv run --with pillow python -X utf8 models.py <folder with the zips, named owner__repo.zip> [pack ...]"""
import json, re, struct, sys, unicodedata
from collect import CLEAN, CREDIT, FREE, SILENT, card, notes, start, take, zipped
from clean import glb

HOA = "https://hoakit.itch.io/"
def hoa(what): return f"The maker says their own Python scripts make the {what}, not an AI model; the scripts were written with an AI coding assistant"
GIT = lambda repo: f"https://github.com/{repo}"
CITY = {"agro": "farming and mining", "agua": "water", "anexos": "garden extras", "beira_rio": "riverside", "comercial": "shops and offices", "energia": "energy", "industrial": "industry", "lazer": "sports and leisure",
        "mobiliario": "street furniture", "parques": "parks", "publicos": "public services", "residencial": "homes", "residuos": "waste and recycling", "ruas": "roads and rails", "terreno": "ground",
        "transporte": "stations and airport", "vegetacao": "plants", "veiculos": "vehicles"}

# pack: repo, page, title, maker, kind, AI, about, tags, {files in the repo: where they go}, what we changed, what the maker asks
PACKS = {
    "kayquer__low-poly-city-kit": ("kayquer/kit-cidade-lowpoly", None, "Low Poly City Kit", "Kayque Rotondo", "3D models",
        "The maker says the models and their scripts were made with Blender, with Claude, an AI, as an assistant",
        "207 flat-colored models for a city builder: homes from simple to rich, shops, schools, hospitals, farms, factories, water works, power plants, recycling, parks, vehicles, Brazilian trees, and road, rail, river and hill tiles that fit together.",
        "3d low-poly city city-builder buildings houses roads rails vehicles trees farm industry water energy tiles brazil".split(), None,
        ["The files have the maker's English names instead of the Portuguese ones, without accents, in folders by theme.", "Left out: the maker's scripts for Blender and the small pictures of each model."], FREE),
    "jaronkbragg7337__modkit": ("JaronKBragg7337/asset-pack-ue-threejs-blender-unity", None, "ModKit", "JaronKBragg7337", "3D models",
        "The maker says a script makes all the models. The repo holds notes for AI coding tools, so the script may have had help from one",
        "38 pieces of an industrial building that snap together on a grid of four metres: walls, a broken wall, doors, windows, roofs, stairs and beams, with crates, barrels, a pallet, pipes and rubble. Plain colors, no pictures needed.",
        "3d modular building industrial walls roof floor stairs door crates barrels pipes rubble warehouse".split(), {r"exports/GLTF/SM_(.+\.glb)": r"\1"},
        ["Left out: the same models as FBX and for Blender, and the example scene. They are in the maker's repo."], FREE),
    "luriddream__retro-shipyard-kit": ("luriddream/retro-shipyard-kit", None, "Retro Shipyard Kit", "luriddream", "3D models", SILENT,
        "Eight models for a harbor in the look of early PlayStation games: a yellow shipping container, two wooden crates, a cardboard box, a barrel, a bollard to tie ships to, a traffic cone and a warehouse.",
        "3d low-poly psx ps1 retro harbor shipyard container crate box barrel warehouse bollard cone".split(), {"!": r"container-1", r".+/([^/]+\.glb)": r"\1"},
        ["Left out: a blue container with the logo of a real shipping company, and the same models as FBX and for Blender."], "Credit isn't needed, the maker appreciates it."),
    "vuena__blocky-characters": ("Vuena/free-low-poly-characters-cc0", None, "Eight Blocky Characters", "Vuena", "Characters and items",
        "The maker says the meshes and pictures aren't AI-generated: their own code builds them in Blender, and that code was written with AI help",
        "Eight blocky people on one shared skeleton: hero, knight, wizard, pirate, astronaut, robot, zombie and princess. Each stands, walks, runs, jumps, falls, waves, punches, cheers, dances and dies.",
        "3d low-poly characters rigged animated hero knight wizard pirate astronaut robot zombie princess humanoid".split(), {r"GLB/blocky_\d+_(.+\.glb)": r"\1"},
        ["Left out: the same characters as FBX and the sample project for Godot. The numbers are gone from the names."], "Credit isn't needed. The maker sells 40 more characters for the same skeleton on itch.io."),
    "almighty__orc-cook-and-war-boar": ("founden-bot/free-rigged-game-characters", None, "Orc Cook and War Boar", "Almighty", "Characters and items",
        "Made with AI: each started as one picture, and the maker's own AI tool made the model, skeleton and animations",
        "Two fantasy creatures with skeletons: a big orc cook who walks, stands, runs, attacks and gets hurt, and a tusked war boar that walks.",
        "3d characters rigged animated orc cook boar fantasy monster animal enemy".split(), {r".+/([^/]+\.glb)": r"\1"}, ["Left out: the same two as FBX."], FREE),
    "wriks__wrad-arms": ("wwwriks/wrad-arms", None, "WRAD Arms", "wriks", "Characters and items", SILENT,
        "A pair of low poly arms for a first-person game in the look of late 1990s shooters, with a skeleton to pose and animate. A second picture gives darker skin.",
        "3d low-poly first-person fps arms hands viewmodel rigged retro psx shooter".split(), {r"arms\.glb": "first person arms.glb", r"arm_albedo_dark\.png": "skin dark.png"},
        ["Left out: the same arms as FBX, OBJ and for Blender. The .glb has the pale skin inside; put \"skin dark.png\" on it for the other. The arms were about nine times too big for a game that counts in meters, and were made as long as real ones."], FREE),
    "hoakit__psx-props-and-monsters": ("hoa-git/cc0-game-assets", HOA + "low-poly-psx-props-pack", "PSX Props and Monsters", "HoaKit", "3D models", hoa("models"),
        "142 props in the look of early PlayStation games: furniture, food, weapons, graves, trees and building parts for a fantasy village, and a run-down hospital for horror. Also two monsters that move: a hound and a patient.",
        "3d low-poly psx ps1 retro horror hospital fantasy village dungeon furniture weapons food trees monsters animated".split(),
        {r"assets/psx-props/(.+\.glb)": r"fantasy/\1", r"assets/psx-horror-props/(.+\.glb)": r"horror/\1", r"assets/psx-horror-monsters/(.+\.glb)": r"monsters/\1"},
        ["Left out: the small pictures of each model."], "Credit isn't needed. The maker sells bigger packs in the same style on itch.io."),
    "hoakit__interface-and-horror-sounds": ("hoa-git/cc0-game-assets", HOA + "ui-sound-effects-pack", "Interface, Retro and Horror Sounds", "HoaKit", "Sounds and voices", hoa("sounds"),
        "453 short sounds in three groups: clicks, coins, messages, alarms, hits and explosions; 8-bit jumps, pickups and blasts; and doors, footsteps, creatures and eerie rooms for horror games.",
        "sound sfx ui menu click retro 8-bit coin jump explosion horror ambience doors footsteps".split(),
        {r"assets/ui-sounds/(.+\.ogg)": r"interface/\1", r"assets/retro-sounds/(.+\.ogg)": r"retro 8-bit/\1", r"assets/psx-horror-sounds/(.+\.ogg)": r"horror/\1"}, [], "Credit isn't needed. The maker sells bigger packs on itch.io."),
    "hoakit__seamless-textures": ("hoa-git/cc0-game-assets", HOA + "seamless-textures-pack", "Seamless Textures in Three Styles", "HoaKit", "Textures and skies", hoa("pictures"),
        "255 textures that repeat without a seam, in three looks: painted, pixel art, and grimy ones for horror in the look of early PlayStation games.",
        "2d textures seamless tileable pixel-art psx horror wall floor ground wood stone metal".split(),
        {r"assets/seamless-textures/(.+\.png)": r"painted/\1", r"assets/pixel-textures/(.+\.png)": r"pixel art/\1", r"assets/psx-horror-textures/(.+\.png)": r"psx horror/\1"}, [], "Credit isn't needed. The maker sells bigger packs on itch.io."),
    "hoakit__icons-and-button-prompts": ("hoa-git/cc0-game-assets", HOA + "game-ui-icons-pack", "Icons, Button Prompts and Pixel Interface", "HoaKit", "Icons and interface", hoa("pictures"),
        "Icons for a whole game: 169 plain ones for menus, 76 pixel items like weapons, potions and food, pixel pictures of keyboard, mouse and the buttons of PlayStation, Xbox and Switch gamepads, and a small pixel interface in wood, stone and candy with its own font.",
        "2d icons ui hud pixel-art items weapons potions food keyboard mouse gamepad buttons font".split(),
        {r"assets/ui-icons/(.+)\.(svg|png)": r"interface/\2/\1.\2", r"assets/rpg-item-icons/(.+\.png)": r"pixel items/\1", r"assets/input-prompts/(.+\.png)": r"button prompts/\1", r"assets/pixel-ui/(.+\.(?:png|json|ttf))": r"pixel interface/\1"},
        [], "Credit isn't needed. The maker sells bigger packs on itch.io."),
    "hoakit__pixel-effects": ("hoa-git/cc0-game-assets", HOA + "pixel-vfx-pack", "Pixel Effects and Spells", "HoaKit", "Effects", hoa("pictures"),
        "138 animated pixel effects as strips: explosions, hits, slashes, smoke, water, healing and pickups, and spells of ten elements from fire and ice to shadow. A small .json beside each says how big its frames are and how fast they play.",
        "2d effects vfx pixel-art animated spells magic explosion fire smoke hit sparks".split(),
        {r"assets/pixel-vfx/(.+\.(?:png|json))": r"effects/\1", r"assets/pixel-spells/(.+\.(?:png|json))": r"spells/\1"}, ["Left out: the same effects as .gif."], "Credit isn't needed. The maker sells bigger packs on itch.io."),
    "hoakit__parallax-backgrounds": ("hoa-git/cc0-game-assets", HOA + "pixel-parallax-backgrounds", "Pixel Parallax Backgrounds", "HoaKit", "Tilesets and backgrounds", hoa("pictures"),
        "Pixel art landscapes in layers, so the far ones move slower than the near ones: a pine valley at dawn, day, sunset and night, a desert with pyramids, a crystal cave, a neon city, hills with cherry trees, and islands in the sky. Each also as one flat picture.", "2d pixel-art background parallax side-scroller landscape sky layers forest mountains desert cave city".split(),
        {r"assets/parallax-backgrounds/(.+\.png)": r"\1"}, [], "Credit isn't needed. The maker sells bigger packs on itch.io."),
}
KUHLEB = ("DJKuhleb/LowPolyModels", "House and Space Station Parts", "DJ Kuhleb", "3D models",
    "8 parts of a house, like walls, a door, a window and stairs, and 32 of a space station: wall, floor and ceiling panels, doors, railings, columns, computers, a bed, a capsule and a tube to float up in.",
    "3d low-poly modular house walls door stairs sci-fi space-station panels computer bed interior".split(),
    ["The .fbx files were turned into .glb, and glass is half see-through: the .fbx files don't say how much. Left out: the files for Unity. Two parts that were there twice are there once."])

def city(files, z, out):
    names = json.loads(z.read(files["tools/nomes_en.json"]))
    for key, english in names.items():
        folder, _ = key.split("/"); stem = re.sub(r"\s*\((?:[^()]*×[^()]*)\)", "", english).replace("/", " or ").strip().lower(); stem = unicodedata.normalize("NFKD", stem).encode("ascii", "ignore").decode()
        to = out / CITY[folder] / f"{stem}.glb"
        if to.exists(): to = to.with_name(f"{stem} {key.rsplit('_', 1)[-1]}.glb")
        to.parent.mkdir(parents=True, exist_ok=True); assert not to.exists(), to; to.write_bytes(z.read(files[f"models/{key}.glb"]))

def scale(f, by):
    """Puts everything in a .glb under one new node with that scale, so the skeleton shrinks with the rest."""
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); s = j["scenes"][j.get("scene", 0)]
    j["nodes"].append({"name": "scale", "scale": [by] * 3, "children": s["nodes"]}); s["nodes"] = [len(j["nodes"]) - 1]
    t = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); rest = b[20 + n:]
    f.write_bytes(b"glTF" + struct.pack("<II", 2, 20 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)

def pack(name):
    repo, page, title, maker, kind, ai, about, tags, rules, changes, asks = PACKS[name]; files, z = zipped(repo); out = start(name)
    if rules is None: city(files, z, out)
    else: take(files, z, out, rules)
    for f in list(out.rglob("*.gltf")): f.with_suffix(".glb").write_bytes(glb(f.read_bytes(), lambda u: z.read(files[f"addons/{u}"]))); f.unlink()
    if name == "wriks__wrad-arms": scale(out / "first person arms.glb", .12)
    notes(files, z, out, repo); card(out, title=title, maker=maker, page=page or GIT(repo), license="CC0", kind=kind, about=about, tags=tags, asks=asks, ai=ai, changes=changes)

def kuhleb():
    repo, title, maker, kind, about, tags, changes = KUHLEB; files, z = zipped(repo); out = start("dj-kuhleb__house-and-space-station")
    take(files, z, out, {"!": r"PlatformFloor 1\.fbx", r"LowPolixHouses/Objects/(.+\.fbx)": r"house/\1", r"LowPolixSciFi/Objects/(.+\.fbx)": r"space station/\1"})
    notes(files, z, out, repo); card(out, title=title, maker=maker, page=GIT(repo), license="CC0", kind=kind, about=about, tags=tags, asks="Credit isn't needed.", changes=changes,
        ai="The maker doesn't mention AI; the files are from 2021, before AI picture makers")
    print("now: blender -b --factory-startup --disable-autoexec -P fbx_to_glb.py --", out)

if __name__ == "__main__":
    asked = sys.argv[2:] or [*PACKS, "dj-kuhleb__house-and-space-station"]
    for a in asked: {"dj-kuhleb__house-and-space-station": kuhleb}.get(a, lambda: pack(a))()

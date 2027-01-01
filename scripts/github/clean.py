"""Art that its makers share on GitHub: KayKit by Kay Lousberg (github.com/KayKit-Game-Assets) and Zuujis (github.com/zuujis-cc0), both CC0.
Reads the repos as zips, packs each .gltf with its .bin and picture into one .glb, keeps art that is in several repos once, and writes pack.json in our own words.
Run: uv run --with pillow python -X utf8 clean.py <folder with the zips, named owner__repo.zip>"""
import hashlib, io, json, shutil, struct, sys, zipfile
from pathlib import Path
from PIL import Image

CLEAN = Path(__file__).resolve().parent.parent.parent / "clean"; SRC = Path(sys.argv[1])
LOW = "3d low-poly cartoon".split()
KAY = {  # repo: (itch page, title, kind, about, tags)
    "Character-Pack-Adventures-1.0": ("kaykit-adventurers", "KayKit Adventurers", "Characters and items", "A barbarian, a knight, a mage and a rogue (with and without hood) in chunky low poly style, each with a skeleton and 76 moves, plus their weapons, shields, mugs and spell books.", ["characters", "animated", "rigged", "fantasy", "rpg", "weapons", "knight", "mage"]),
    "Character-Pack-Skeletons-1.0": ("kaykit-skeletons", "KayKit Skeletons", "Characters and items", "Four undead fighters in chunky low poly style: a minion, a warrior, a mage and a rogue, each with a skeleton and 95 moves, plus their weapons and shields.", ["characters", "animated", "rigged", "fantasy", "rpg", "undead", "enemies", "halloween"]),
    "City-Builder-Bits-1.0": ("city-builder-bits", "KayKit City Builder Bits", "3D models", "Small city blocks for a toy town: buildings with and without a base, road pieces, cars, and street things like street lamps, traffic lights, benches and hydrants.", ["city", "buildings", "roads", "cars", "town", "builder"]),
    "Dungeon-Remastered-1.0": ("kaykit-dungeon-remastered", "KayKit Dungeon Remastered", "3D models", "Over 200 pieces to build a dungeon: walls, floors, stairs and pillars that snap together, with barrels, chests, tables, banners, torches, coins and food.", ["dungeon", "fantasy", "rpg", "modular", "medieval", "props"]),
    "Furniture-Bits-1.0": ("furniture-bits", "KayKit Furniture Bits", "3D models", "Cozy low poly furniture for a home: beds, sofas, chairs, tables, cabinets, shelves, lamps, rugs, books and picture frames.", ["furniture", "home", "interior", "cozy", "room"]),
    "Halloween-Bits-1.0": ("halloween-bits", "KayKit Halloween Bits", "3D models", "A spooky graveyard in parts: graves, a crypt, coffins, fences, dead trees, pumpkins, candles, bones and lanterns.", ["halloween", "graveyard", "spooky", "horror", "pumpkin"]),
    "Medieval-Hexagon-Pack-1.0": ("kaykit-medieval-hexagon", "KayKit Medieval Hexagon Pack", "3D models", "Hexagon tiles for a medieval strategy game: land, coast, rivers and roads, with buildings in four team colors, mountains, trees and small props.", ["hexagon", "tiles", "medieval", "strategy", "buildings", "board-game"]),
    "Prototype-Bits-1.0": ("prototype-bits", "KayKit Prototype Bits", "3D models", "Plain pieces to try out a level: walls, floors, slopes, stairs, doors, boxes, barrels, targets and a dummy.", ["prototype", "level-design", "blockout", "modular"]),
    "Restaurant-Bits-1.0": ("restaurant-bits", "KayKit Restaurant Bits", "3D models", "A restaurant kitchen in parts: counters, stoves, ovens, fridges, pans, plates, and ingredients from raw to cooked, with burgers, steak and stew.", ["food", "kitchen", "restaurant", "cooking", "props"]),
    "Space-Base-Bits-1.0": ("space-base-bits", "KayKit Space Base Bits", "3D models", "A little base on another planet: modules that connect, solar panels, wind turbines, landing pads, landers, trucks, cargo, tunnels, rocks and terrain.", ["space", "sci-fi", "base", "planet", "builder"]),
}
CODEX = "Made with AI: the credits say \"Created by Codex for Zuujis\""
MAYBE = "The credits of this art don't say. Other packs by Zuujis were made by Codex, an AI agent"
Z = "https://github.com/zuujis-cc0/free-game-assets-"
ZUU = {  # folder: (repo for the page, title, kind, ai, about, tags, changes, {where it is in the repos: where it goes here})
    "town-builder": ("from-the-ground-up", "Town Builder", "Tilesets and backgrounds", CODEX, "A whole painted town seen from above at an angle: homes, shops, farms and works at several levels, a tower that stacks floor by floor, trees in four seasons, vehicles, townspeople at work, 60 icons, a windmill that turns and three big town views.",
        "2d isometric city builder buildings town farm painted vehicles trees icons".split(), ["The icon called test is called flask now. The game's own logo was left out. The windmill's frames come from the maker's buildings repo."],
        {"from-the-ground-up:sprites/": "", "from-the-ground-up:sprites/icons/test.webp": "icons/flask.webp", "from-the-ground-up:menu/menu-hero.webp": "views/town day.webp", "from-the-ground-up:menu/menu-hero-night.webp": "views/town night.webp", "from-the-ground-up:menu/menu-hero-winter.webp": "views/town winter.webp", "buildings:city/animated-windmill/": "windmill/"}),
    "guild-hall": ("covenant-hall", "Guild Hall in 30 Levels", "Tilesets and backgrounds", CODEX, "One gothic guild hall that grows from a wooden hall to a dark castle in 30 painted steps, for a game where you upgrade your base.",
        "2d isometric building castle upgrade fantasy gothic painted".split(), ["Four large pictures with a green background, the sources of four steps, were left out."],
        {"covenant-hall:Sprites/": ""}),
    "aircraft": ("aircraft", "24 Aircraft", "3D models", CODEX, "Jets, airliners and small planes as light 3D models, from the Spitfire and the Concorde to the F-22, for flight games and scenery.",
        "3d low-poly aircraft plane jet airliner flight vehicles military".split(), ["The files have the name of the plane instead of a short code."], {}),
    "racing-cars": ("cars", "Six Racing Cars", "3D models", CODEX, "Six made-up racing cars. The wheels are separate, and paint, glass, lamps and rims each have their own material, so a game can steer them, repaint them and switch the lights on. A file with driving numbers comes with each car.",
        "3d cars racing vehicles wheels sports-car".split(), ["Pictures that only show the cars were left out. The painted vehicles of the same repo are in the Town Builder pack."], {"cars:models/": "", "cars:models/#/car.json": "driving numbers/"}),
    "parallax-backgrounds": ("backgrounds", "Parallax Backgrounds", "Tilesets and backgrounds", CODEX, "Six landscapes in five layers each, so the far hills move slower than the near ones: meadow, forest at dusk, desert, snowy mountains, a city at night and an alien planet. With eight loose clouds.",
        "2d background parallax side-scroller landscape clouds sky".split(), ["The layers are called layer 1 to layer 5, from far to near. The maker's town views are in the Town Builder pack."], {"backgrounds:": ""}),
    "item-icons": ("icons", "128 Item Icons", "Icons and interface", CODEX, "Icons for an inventory and menus: gems, potions, weapons, tools, food, arrows and signs, each as its own picture, and all of them as vectors in one file.",
        "2d icons inventory items interface rpg weapons potions vector".split(), ["The maker's 60 town icons are in the Town Builder pack."], {"icons:": "", "icons:source/icons.svg": "vector/"}),
    "pixel-effects": ("effects", "48 Pixel Effects", "Effects", CODEX, "Animated pixel art effects as strips: fire, ice, lightning, magic, explosions, hits, smoke, science fiction and splatters. With a sheet of tiny ones, and painted smoke and sparks. Frame sizes and counts are in index.json.",
        "2d pixel-art effects explosion magic fire lightning smoke animated".split(), ["Every strip was called spritesheet.png; now each has the name of its effect, in index.json too."], {"effects:": "", "effects:pixel/": "small/"}),
    "pixel-sheets": ("game-pieces", "Small Pixel Sheets", "Characters and items", MAYBE, "Sheets in tiny pixel art for many kinds of small games: characters, monsters, items, ground tiles, towers, ships, board and number games, bricks and paddles, mahjong tiles, menu parts and a font. A file beside each sheet names every sprite.",
        "2d pixel-art 16x16 characters monsters items tiles board-game puzzle interface".split(), ["Collected from five of the maker's repos: game-pieces, people, props, nature and buildings, plus the ships from space."],
        {f"{r}:pixel/": "" for r in ("game-pieces", "people", "props", "nature", "buildings", "space")}),
    "space-battle": ("space", "Space Battle Sprites", "Characters and items", MAYBE, "For two kinds of space games: a shooter with ships, bosses, shots, explosions, nebulas and planets, and a strategy game with three factions, machines, insects and crystals, each with buildings and units.",
        "2d space sci-fi shooter strategy rts ships planets units".split(), ["The maker's small pixel ships are in the Small Pixel Sheets pack. The pictures called crater and ground were empty and were left out."], {"space:shooter/": "shooter/", "space:strategy/": "strategy/", "space:strategy/source/strategy-sprites.svg": "strategy/vector/"}),
    "arcade-space-sounds": ("sounds", "Arcade Space Sounds", "Sounds and voices", MAYBE, "25 short sounds for an arcade space game: lasers, explosions, hits, power-ups, warnings, menu sounds, and the start and end of a game.",
        "sound effects arcade space laser explosion retro".split(), [], {"sounds:space/": ""}),
}
PLANES = dict(a10="A-10 Thunderbolt II", a320="Airbus A320", b738="Boeing 737-800", b744="Boeing 747-400", c208b="Cessna 208B Caravan", concorde="Concorde", f14="F-14 Tomcat", f15="F-15 Eagle", F16="F-16 Fighting Falcon", f22="F-22 Raptor", f35="F-35 Lightning II", f4="F-4 Phantom II",
              f86="F-86 Sabre", fa18="FA-18 Hornet", g650="Gulfstream G650", gripen="Gripen", lj45="Learjet 45", mig15="MiG-15", mig29="MiG-29", rafale="Rafale", mkvii="Spitfire", su27="Su-27", t38="T-38 Talon", typhoon="Typhoon")
NOT = (".md", ".txt", ".vectorcraft", ".gitignore", ".gitattributes", "LICENSE", "/logo.webp", "preview.png", "strategy/sprites/crater.png", "strategy/sprites/ground.png")

def start(name): out = CLEAN / name; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); return out

def card(out, **c): (out / "pack.json").write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", "utf-8"); print(out.name, sum(1 for f in out.rglob("*") if f.is_file()))

def glb(doc, read):
    """One .glb from a .gltf and the files it names."""
    body = b""; doc = json.loads(doc); views = doc.setdefault("bufferViews", [])
    at = []
    for b in doc["buffers"]: body += b"\0" * (-len(body) % 4); at.append(len(body)); body += read(b["uri"])
    for v in views: v["byteOffset"] = v.get("byteOffset", 0) + at[v["buffer"]]; v["buffer"] = 0
    for i in doc.get("images", []):
        data = read(i.pop("uri")); body += b"\0" * (-len(body) % 4); i.update(bufferView=len(views), mimeType="image/png"); assert data[:4] == b"\x89PNG"
        views.append({"buffer": 0, "byteOffset": len(body), "byteLength": len(data)}); body += data
    body += b"\0" * (-len(body) % 4); doc["buffers"] = [{"byteLength": len(body)}]
    head = json.dumps(doc, separators=(",", ":")).encode(); head += b" " * (-len(head) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(body)) + struct.pack("<I4s", len(head), b"JSON") + head + struct.pack("<I4s", len(body), b"BIN\0") + body

def kaykit(repo):
    page, title, kind, about, tags = KAY[repo]; z = zipfile.ZipFile(SRC / f"KayKit-Game-Assets__KayKit-{repo}.zip"); out = start("kay-lousberg__" + page.replace("kaykit-", "")); names = set(z.namelist())
    for n in sorted(names):
        if "/Assets/gltf/" not in n and "/Characters/gltf/" not in n or not n.endswith((".gltf", ".glb")): continue
        where = "characters/" if "/Characters/" in n else "things/" if "Character-Pack" in repo else ""
        t = out / (where + n.split("/gltf/", 1)[1].removesuffix(".glb").removesuffix(".gltf") + ".glb"); t.parent.mkdir(parents=True, exist_ok=True); assert not t.exists(), t
        t.write_bytes(z.read(n) if n.endswith(".glb") else glb(z.read(n), lambda u: z.read(f"{n.rsplit('/', 1)[0]}/{u}")))
    note = next(n for n in names if n.endswith("LICENSE.txt")); (out / "from the maker").mkdir(); (out / "from the maker" / "License.txt").write_bytes(z.read(note))
    card(out, title=title, maker="Kay Lousberg (KayKit)", page=f"https://kaylousberg.itch.io/{page}", license="CC0", kind=kind, about=about, tags=LOW + tags, asks="Credit isn't needed. Kay Lousberg likes a mention, \"Kay Lousberg, www.kaylousberg.com\", and sells bigger versions of the packs.",
         ai="No generative AI", changes=["Each model is one .glb with its picture inside. The same models as OBJ and the files for Godot were left out; they are in the maker's GitHub repo."])

def zuujis(name):
    repo, title, kind, ai, about, tags, changes, take = ZUU[name]; out = start("zuujis__" + name); seen = set()
    def put(data, to):
        if to.endswith(".webp"): b = io.BytesIO(); Image.open(io.BytesIO(data)).save(b, "PNG", optimize=True); new = b.getvalue(); to = to[:-5] + ".png"
        else: new = data
        t = out / to; t.parent.mkdir(parents=True, exist_ok=True); assert not t.exists(), t; seen.add(hashlib.md5(data).digest()); t.write_bytes(new)
    for r in dict.fromkeys(k.split(":")[0] for k in take) or [repo]:
        z = zipfile.ZipFile(SRC / f"zuujis-cc0__free-game-assets-{r}.zip")
        for i in z.infolist():
            p = i.filename.split("/", 1)[1]
            if i.is_dir() or p.endswith(NOT) or p.startswith(".github"): continue
            if name == "aircraft": put(z.read(i), PLANES[Path(p).stem] + ".glb"); continue
            if name == "racing-cars":
                if p.startswith("models/"): car = p.split("/")[1]; put(z.read(i), f"driving numbers/{car}.json" if p.endswith(".json") else f"{car}.glb")
                continue
            keys = [k.split(":", 1)[1] for k in take if k.startswith(r + ":") and p.startswith(k.split(":", 1)[1])]
            if not keys: continue
            k = max(keys, key=len); to = take[f"{r}:{k}"]; to = to if Path(to).suffix else to + (p[len(k):] if p != k else Path(p).name); data = z.read(i)
            if name == "item-icons" and p.startswith(("city/", "source/")) and not p.endswith(".svg"): continue
            if name == "space-battle" and p.startswith("strategy/source/") and not p.endswith(".svg"): continue
            if name == "pixel-effects":
                if p == "index.json": d = json.loads(data); [e.update(path=e["path"] + ".png") for e in d["effects"]]; data = (json.dumps(d, indent=1) + "\n").encode()
                to = to.replace("/spritesheet.png", ".png")
            if name == "parallax-backgrounds":
                if p.startswith("town/"): continue
                if p == "scenes.json":
                    d = json.loads(data); text = json.dumps(d, indent=1)
                    for s in d["scenes"]: text = text.replace(f'"{s}/', f'"{s}/layer ')
                    data = (text + "\n").encode()
                elif p.endswith(".png"): a, b = to.split("/"); to = f"{a}/{'cloud' if a == 'clouds' else 'layer'} {b}"
            if hashlib.md5(data).digest() in seen and not p.endswith(".json"): continue
            put(data, to)
    card(out, title=title, maker="Zuujis", page=Z + repo, license="CC0", kind=kind, about=about, tags=tags, asks="Credit isn't needed.", ai=ai, changes=changes + (["The pictures were .webp, which not every engine opens; now they are .png."] if name in ("town-builder", "pixel-effects", "space-battle") else []))

if __name__ == "__main__":
    for r in KAY: kaykit(r)
    for n in ZUU: zuujis(n)

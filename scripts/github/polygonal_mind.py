"""The open worlds of Polygonal Mind, which ToxSam turned into .glb files (github.com/ToxSam/cc0-models-Polygonal-Mind, CC0), as packs by theme.

Run: uv run --with pillow --with numpy --with soundfile python -X utf8 scripts/github/polygonal_mind.py <folder with the repo zip> [a part of a pack's name ...]
Many models there carry the box a game uses for collisions as a white block that everybody sees: it comes out here, with all that only it used.
"""
import json, re, shutil, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; WORK, OUT = ROOT / "work" / "polygonal-mind", ROOT / "clean"; sys.path.insert(0, str(ROOT / "scripts" / "godot"))
PAGE = "https://github.com/ToxSam/cc0-models-Polygonal-Mind"
LOGOS = re.compile(r"(?<!Tiger)logo|CryptoAvatar|CA_Head|Head_|BlockChain_Eth|Coin_Polygonal|Plush|Links_Frames|Poap|TheAvatarShow|Momus_collection|Sticker_0[12346]|Tetris|Gameboy|Skylight|Magazine|Sponsor|PortalThumbnail|Orion|RetroComputerBooth|Computer_S(creen|tructure)$|AvatarBust|CAIO|\.00\d$", re.I)
# pack: title, size times, {folder in the repo: (sub folder here, what goes from the front of its names)}, left out too, about, tags
PACKS = {
    "shape-monsters": ("Shape Monsters", 1, {"xyz": ("", r"\d+_")}, None, "{n} small one-eyed monsters, each an animal built around a geometric shape: bear, shark, turtle, octopus, owl, snail, giraffe, frog, scorpion, pug and many more. They have a skeleton to move them with, but no moves yet.", "monster creature animal geometric one eye low poly collectible pet enemy bear shark turtle octopus owl frog"),
    "egyptian-tomb": ("Egyptian Tomb", 1, {"tomb-chaser-1": ("", "")}, None, "{n} models for an Egyptian temple and the tomb below it: temple walls and arches, whole floors of a maze, doors, columns, obelisk, heads of Anubis, Bastet and Ra, jars, gems, coins, torches, a trap, a ghost and an oasis.", "egypt pyramid temple tomb desert maze anubis bastet ra obelisk column jar gem coin torch ghost palm oasis low poly"),
    "neon-temple": ("Neon Temple", 1, {"tomb-chaser-2": ("", "")}, r"Ad06", "{n} models for a Japanese temple in a neon city: purple walls, roofs and stairs that fit together, shrine, gate, power poles and wires, lit signs, glitching floor and roof, and a whole skyline around it.", "japan temple cyberpunk neon shrine torii roof wall stairs power pole sign city skyline glitch modular"),
    "christmas-shop": ("Christmas Toy Shop", .4, {"christmas": ("", "")}, None, "{n} models for a wooden toy shop at Christmas: walls, doors, beams, fireplace, shelves, decorated tree, presents, sacks, wreaths, lights, candy cane, stocking, snow globe and a toy tank.", "christmas winter toy shop wood tree present wreath lights candy cane stocking snow globe fireplace holiday santa tank"),
    "lunar-new-year": ("Lunar New Year", 1, {"lunar-year": ("", "")}, None, "{n} models for a Lunar New Year feast: temple building and its parts, red gates, fences and columns, paper lanterns, banners, drum, gong bell, altar, tables, cushion, stone lamp and a long golden dragon.", "lunar new year chinese temple lantern dragon gate banner drum bell altar festival asia red room low poly"),
    "vaporwave": ("Vaporwave Computer World", 1, {"chromatic-chaos": ("", "")}, None, "{n} giant things in the pink and blue look of vaporwave: old computer, keyboard, mouse, phones, floppy disk, TVs, program windows and icons, columns, wireframe statues, neon frames and potted plants. Some move.", "vaporwave retro 90s computer keyboard mouse phone floppy disk tv window icon column statue neon plant pink synthwave"),
    "beer-fair": ("Beer Fair", 1, {"medieval-fair": ("", "")}, r"^Booth_Food01$", "{n} models for a village fair with half-timbered houses: tavern, stage, food, clothes and pretzel game stands, big tent, barrels, cart, laid tables, sign post, flags, and beer, pretzel and sausage.", "fair festival medieval village beer pretzel sausage tavern stand booth tent barrel cart table stage oktoberfest flags food"),
    "crystal-ruins": ("Crystal Ruins", 1, {"crystal-crossroads": ("", "")}, None, "{n} models for a desert ruin where old stone meets machines: green crystals, sand and tile floors, columns, broken walls, stairs, vases, picture frames and hanging plants, with antenna, batteries, drone and bridge.", "ruins desert crystal sand column vase stairs wall sci-fi drone battery antenna floor tiles plant painting temple"),
    "painted-island": ("Painted Island", 1, {"avatar-garden": ("", "")}, r"R\d\d$|^Cloud|^Tree02$|^StandCylinder", "{n} models for a painted tropical island: palms and autumn trees, bushes, flowers, grass, rocks, bridge, dock, huts, portals, easels with paintings, signs, planks, and a set of carved stone stands.", "island tropical palm tree bush flower grass rock bridge dock hut portal easel painting sign stone nature painted beach"),
    "purple-park": ("Purple Park", 1, {"MomusPark": ("", "")}, None, "{n} models for a strange purple park with ink outlines: floating islands, ruins, dark statues of people, amphitheater, fountain, trees, mushrooms, flowers, paths, waterfalls, and a deer, a wild cat, an owl and a pig.", "park ruins statue fountain floating island tree mushroom flower deer wild cat owl pig waterfall purple cartoon outline"),
    "space-station": ("Hexagon Space Station", 1, {"abm": ("garden station", ""), "aero-system": ("sky station", "Aero_")}, None, "{n} models for a space station of six-sided platforms: domes, gates, teleporters, floor and info panels, holographic trees, a Japanese bridge, cherry tree and gong, and a sky station with its airship.", "space station sci-fi hexagon platform dome teleporter panel hologram bridge sakura airship gong futuristic door modular"),
    "sky-towers": ("Sky Towers", 1, {"towers": ("", ""), "transit": ("train station", r"Tower_Station_(?!01)")}, r"Tower_Station_Sign", "{n} models for tall fantastic towers: haunted house, alien colony, mine, toy factory and overgrown ruin, with the bridges, stairs, rocks, trees, rockets, mine cart and garden tiles around them, and a hanging train station.", "tower haunted house alien colony mine cart factory bridge stairs rocket ufo planet lantern train station spooky ruins fantasy"),
    "show-and-gallery": ("Show, Gallery and Kiosk", 1, {"avatar-show": ("television show", ""), "ca-world": ("gallery", ""), "trash-polka": ("black and white kiosk", "")}, r"Carpet_0[12]|^Wall_01$|^LAND$|Sign_book", "{n} models for rooms: a television studio with seats, lamps, camera and pipes; a marble gallery with walls, windows, shelves, benches and curtains; and a black and white kiosk with a robot and a tank.", "furniture chair sofa table lamp studio stage camera gallery museum marble shelf curtain window kiosk robot interior pipes"),
    "neon-street": ("Japanese Neon Street", 1, {"cryptoavatars-retro-booth": ("", "")}, None, "{n} models for a narrow Japanese street at night: 15 glowing signs, paper lanterns, shop fronts with shutters and windows, walls, roof, sidewalk, pipes, light beams and glass capsules, and three food stickers.", "japan neon sign street shop cyberpunk night alley shutter wall roof sidewalk sticker capsule restaurant"),
}
WORDS = {"Tabern": "tavern", "Cartel": "sign", "Noel": "santa", "Embelisher": "ornament", "Kiosco": "kiosk", "Outter": "outdoor", "Str": "", "Art": "", "Platea": "seat rows", "Extractor": "air vent", "Coon": "", "Lampost": "lamp post", "Mount": "hill", "Vapor": "", "Retro": "", "Armature": "", "Interactible": "", "Xmas": "christmas", "Sock": "stocking", "Robe": "rope", "Love": "", "Death": "", "Meme": "", "Eff": "effect", "Ad": "neon sign", "Arc": "arch", "Lance": "spear", "Cmd": "terminal", "Amount": "hill", "Efect": "effect", "Banner": "hanging cloth", "Booth": "stand", "Fx": "ripples"}

SAY = [("AvatarPedestal", "Pedestal"), ("NewAvatarsPlatform", "GrassPlatform"), ("Capsule_Avatar", "Capsule_Base"), ("Statue_greek", "Dark_Statue"), ("BlockChain_", "Jungle_"), ("VIPBridge", "RedBridge"), ("VIPWall", "RedWoodWall"), ("VipBarrier", "RedBarrier"), ("VIP", ""), ("TigerLogo", "TigerSign"), ("Holo(?=[A-Z])", "Hologram_"), ("AdOn", "Extra"), ("Sign_?book", "Guestbook_"), ("Pot_Vapor", "Plant_Vase"), ("Pot_Retro", "Plant_Pot"), ("Pot_01_Art.001_Vapor", "Plant_Vase_06"), ("^Ad(?=0)", "NeonSign"), ("Roof0(\\d)Corner", r"Roof_Corner_0\1"), ("David_Retro", "Statue_David"), ("Venus_", "Statue_Venus_"), ("^Japanese_Sign_11$", "Japanese_Paper_Lanterns")]
ANIMAL = {"squaresquid": "squid", "hexabear": "bear", "xenguin": "penguin", "pentachick": "chick", "starplant": "plant", "rhombolion": "lion", "rectashark": "shark", "octogecko": "gecko", "penturtlen": "turtle", "slothocto": "sloth", "raptorous": "raptor", "mewphinx": "sphinx cat", "boargram": "boar", "octozilla": "big lizard", "rhomgon": "dragon", "triplicoon": "raccoon", "titanoboo": "snake", "snakis": "snake", "tribird": "bird", "rombophant": "elephant", "hexowl": "owl", "monkeylon": "monkey", "crabylon": "crab", "snailus": "snail", "cobrangle": "cobra", "trihound": "hound", "octospider": "spider",
    "giraffaxon": "giraffe", "mousylon": "mouse", "beaveriangle": "beaver", "bigsastylon": "bigfoot", "firellama": "llama", "orclygon": "orc", "mermalygon": "mermaid", "mushroomy": "mushroom", "peacolion": "peacock", "frogaxon": "frog", "turtlelion": "turtle", "binguilon": "bird", "cacturnion": "cactus", "owltron": "owl", "penguiton": "penguin", "scorpy": "scorpion", "anteategon": "anteater", "horsely": "horse", "symbbit": "rabbit", "triangaroo": "kangaroo", "polypug": "pug", "trirectankey": "monkey", "sauris": "lizard", "circlox": "fox", "heptangle": "dinosaur"}


def called(stem, front):
    for a, b in SAY: stem = re.sub(a, b, stem)
    s = re.sub(r"(?i)_Art\b|_Art$", "", re.sub("^" + front, "", stem)); s = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", s).replace(" ", "_")
    out = []
    for w in re.split(r"[_\-.]+", s):
        m = re.fullmatch(r"([A-Za-z]*)(\d*)", w); a, n = m.groups() if m else (w, ""); a = WORDS.get(a.capitalize(), a)
        out += [x.lower() for x in a.split()] + ([str(int(n))] if n else [])
    out = re.sub(r"-1$", "", "-".join(out)) or stem.lower(); first = out.split("-")[0]
    return out + "-" + ANIMAL[first].replace(" ", "-") if first in ANIMAL else out


def fix(by, ground=True):
    import numpy as np
    def change(doc):
        N, M = doc["nodes"], doc.get("meshes", []); gone = {i for i, n in enumerate(N) if "mesh" in n and re.search("collider|collision", n.get("name", "") + M[n["mesh"]].get("name", ""), re.I)}
        for i in gone: del N[i]["mesh"]; N[i].pop("skin", None)
        for n in N:
            if "children" in n: n["children"] = [c for c in n["children"] if c not in gone or N[c].get("children")] or n.pop("children") and None
            if n.get("children", 1) is None: del n["children"]
        scene = doc["scenes"][0]; scene["nodes"] = [i for i in scene["nodes"] if i not in gone or N[i].get("children")]
        def keep(what, used, hold):  # throws away what nobody uses, and gives the rest new numbers
            used = sorted(used); new = {o: n for n, o in enumerate(used)}
            if what in doc: doc[what] = [doc[what][o] for o in used]
            if what in doc and not doc[what]: del doc[what]
            for h, k in hold: h[k] = new[h[k]]
        def spots(*lists): return [x for l in lists for x in l]
        def textures(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.endswith("Texture") and isinstance(v, dict) and "index" in v: yield v, "index"
                    else: yield from textures(v)
        def use(what, hold): keep(what, {h[k] for h, k in hold}, hold)
        use("meshes", [(n, "mesh") for n in N if "mesh" in n]); P = [p for m in doc["meshes"] for p in m["primitives"]]
        use("materials", [(p, "material") for p in P if "material" in p]); T = [x for m in doc.get("materials", []) for x in textures(m)]
        use("textures", T); use("images", [(t, "source") for t in doc.get("textures", [])])
        use("accessors", [(p["attributes"], k) for p in P for k in p["attributes"]] + [(p, "indices") for p in P if "indices" in p] + [(t, k) for p in P for t in p.get("targets", []) for k in t] + [(s, "inverseBindMatrices") for s in doc.get("skins", []) if "inverseBindMatrices" in s] + [(s, k) for a in doc.get("animations", []) for s in a["samplers"] for k in ("input", "output")])
        use("bufferViews", [(a, "bufferView") for a in doc["accessors"] if "bufferView" in a] + [(i, "bufferView") for i in doc.get("images", []) if "bufferView" in i])
        def mat(n):
            if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
            t = np.eye(4); t[:3, 3] = n.get("translation", [0] * 3); x, y, z, w = n.get("rotation", [0, 0, 0, 1]); t[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", [1] * 3)); return t
        C = []
        def walk(i, m):
            n = N[i]; m = m @ mat(n)
            if "mesh" in n: C.extend((m @ [*(x[c >> k & 1][k] for k in range(3)), 1])[:3] for p in doc["meshes"][n["mesh"]]["primitives"] for x in [(doc["accessors"][p["attributes"]["POSITION"]]["min"], doc["accessors"][p["attributes"]["POSITION"]]["max"])] for c in range(8))
            for c in n.get("children", []): walk(c, m)
        for i in scene["nodes"]: walk(i, np.eye(4))
        lo, hi = np.min(C, 0), np.max(C, 0); foot = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]); far = ground and np.abs(foot).max() > .6 * (hi - lo).max() + .02
        if far or by != 1: N.append({"name": "model", "children": scene["nodes"], "scale": [by] * 3, "translation": [float(-x * by) for x in foot] if far else [0, 0, 0]}); scene["nodes"] = [len(N) - 1]
        for m in doc.get("materials", []):  # glass that is there but that nobody would see
            c = m.get("pbrMetallicRoughness", {}).get("baseColorFactor")
            if c and c[3] == 0: c[3] = .2; m["alphaMode"] = "BLEND"
        if A := doc.get("animations"):  # one clip for each moving part, with names a mile long: together they are one move
            if len({(c["target"].get("node"), c["target"]["path"]) for a in A for c in a["channels"]}) == sum(len(a["channels"]) for a in A):
                S, H = [], []
                for a in A: H += [{**c, "sampler": c["sampler"] + len(S)} for c in a["channels"]]; S += a["samplers"]
                doc["animations"] = [{"name": "move", "channels": H, "samplers": S}]
            else:
                for i, a in enumerate(A): a["name"] = f"move {i + 1}" if i else "move"
            clips = len(doc["animations"])
        else: clips = 0
        if clips > 1: print("has", clips, "clips:", [n.get("name") for n in N][:3], flush=True)
        doc["asset"]["extras"] = {"block": len(gone), "moved": bool(far)}
    return change


def one(job):
    from clean import repack
    src, to, by = job; repack(src, to, 1024, change=fix(by)); b = to.read_bytes(); x = json.loads(b[20:20 + int.from_bytes(b[12:16], "little")])["asset"]["extras"]; return x["block"], x["moved"]


if __name__ == "__main__":
    only = sys.argv[2:]
    part = WORK.with_name("polygonal-mind-part")  # becomes WORK only when every file is out of the zip
    if not WORK.exists():
        if part.exists(): shutil.rmtree(part)
        z = zipfile.ZipFile(Path(sys.argv[1]) / "ToxSam__cc0-models-Polygonal-Mind.zip")
        for n in z.namelist():
            if n.endswith(".glb"): p = n.split("/")[2:]; t = part / p[0] / p[-1]; t.parent.mkdir(parents=True, exist_ok=True); assert not t.exists(), t; t.write_bytes(z.read(n))
        part.rename(WORK)
    for key, (title, by, folders, skip, about, tags) in PACKS.items():
        if only and not any(o in key for o in only): continue
        out = OUT / f"polygonal-mind__{key}"; shutil.rmtree(out, ignore_errors=True); jobs, left = [], 0
        for folder, (sub, front) in folders.items():
            for f in sorted((WORK / folder).glob("*.glb")):
                if LOGOS.search(f.stem.removesuffix("_Art")) or skip and re.search(skip, f.stem.removesuffix("_Art")): left += 1; continue
                to = out / sub / (called(f.stem, front) + ".glb"); had = [j[1] for j in jobs]; n = next(n for n in range(1, 9) if (to if n == 1 else to.with_stem(f"{to.stem}-{n}")) not in had); to = to if n == 1 else to.with_stem(f"{to.stem}-{n}"); jobs.append((f, to, by))
        with ProcessPoolExecutor(5) as pool: got = list(pool.map(one, jobs, chunksize=4))
        blocks, moved = sum(bool(b) for b, _ in got), sum(m for _, m in got)
        changes = ["Plain names that say what each model is.", "Pictures inside the models are 1024 pixels at most."]
        if blocks: changes.insert(0, f"{blocks} models had their collision box inside as a white block that hid the art. It is taken out.")
        if moved: changes.append(f"{moved} models that lay far away from their own middle point stand on it now.")
        if by != 1: changes.append(f"All models are {by} times their size in the repo, where the shop door is six meters high.")
        if left: changes.append(f"Left out: {left} models with logos or other brands, copies, and broken ones.")
        (out / "pack.json").write_text(json.dumps({"title": title, "maker": "Polygonal Mind", "page": PAGE, "license": "CC0", "kind": "Characters and items" if key == "shape-monsters" else "3D models", "about": about.format(n=len(jobs)), "tags": re.sub("(low poly|one eye|power pole|snow globe|candy cane|wild cat|floating island|toy shop|picture frame|mine cart|haunted house|alien colony|train station|toy factory|palm tree|space station|sci-fi|new year|floppy disk|neon sign)", lambda m: m[0].replace(" ", "~"), tags).split(), "ai": "The maker doesn't mention AI; the models are from 2018 to 2023",
            "changes": changes, "asks": "Credit isn't needed. ToxSam turned the models into .glb files."}, indent=2, ensure_ascii=False).replace("~", " ") + "\n", "utf-8")
        print(key, len(jobs), "models,", blocks, "blocks out,", moved, "moved,", left, "left out,", flush=True)

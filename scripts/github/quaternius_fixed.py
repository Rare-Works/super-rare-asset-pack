"""14 older packs of Quaternius, CC0 on their own pages, whose copies elsewhere had lost their colors, pictures or animations. The .glb files were made again from Quaternius' own .blend and .gltf files, which others keep on GitHub.
animated-men, modular-men and modular-women take the place of the older copies with the same name.
uv run --with numpy python -X utf8 scripts/github/quaternius_fixed.py <folder with the new .glb files, one folder per pack>"""
import collections, json, shutil, struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "huggingface"))
from kenney import ROOT, clean

PEOPLE, MODEL = "Characters and items", "3D models"; BEEP, OSMAN, TURKEY = "beep2bleep/FreeAssetsByKenneyNLandQuaternius", "osman-1002/3D-3rd-Person-Godot-Game-With-GenAI-Integration", "mertgurgenyatagi/TurkeyWars"
MOVES = "Each has 24 clips, like walk, run, roll, punch, kick, wave, shoot and strike with a sword."
# folder: page, title, kind, how many models, repo, about, tags, what else was changed
PACKS = {
    "animated-guns": ("animatedguns", "Animated Guns", MODEL, 6, BEEP, "Six guns with clips to fire and reload: a P90, a pistol, a revolver, a rifle, a shotgun and a sniper rifle.", "gun weapon pistol revolver rifle shotgun sniper shooter fps reload animated", ["The guns have real sizes in meters now.", "In the clip Fire, the revolver's spare bullets wait far below the gun, as Quaternius made it."]),
    "animated-man": ("animatedman", "Animated Man", PEOPLE, 2, BEEP, "A man in a T-shirt, in two versions, with 7 clips: walk, run, jump, idle, punch, work and die. Four more pictures change his skin and clothes.", "character man person humanoid rigged animated npc villager", ["Two clips without a name were left out: one was empty, the other the same as Run.", "The file of ClothedMan asked for a picture that belongs to the woman. It has the man's own picture now."]),
    "animated-men": ("animatedmen", "Animated Men", PEOPLE, 8, BEEP, "Four men in everyday clothes and a suit, each with hard and with smooth edges, with 12 clips like walk, run, jump, roll, punch, sit and clap.", "characters people men humanoid rigged animated npc suit casual", ["The man in the suit has his dark tie back. In the copy we had before, it was white.", 'The clips are called after their move, like "Walk" in place of "Man_Walk".']),
    "animated-woman": ("animatedwoman", "Animated Woman", PEOPLE, 2, BEEP, "A woman in a T-shirt and jeans, with hard and with smooth edges, with 10 clips like walk, run, jump, punch, pick up and sit. Five more pictures change her skin and clothes.", "character woman person humanoid rigged animated npc villager", ["The files asked for a picture that isn't in Quaternius' download. They have LightSkin.png from the same download."]),
    "animated-zombie": ("animatedzombie", "Animated Zombie", PEOPLE, 2, BEEP, "A zombie in torn clothes, with hard and with smooth edges, with 6 clips: walk, run, crawl, bite, attack and idle.", "zombie undead monster enemy horror halloween character rigged animated", ["The clips are called after their move, without the word Zombie in front."]),
    "furniture": ("furniture", "Furniture Pack", MODEL, 23, BEEP, "23 pieces of furniture in red and dark wood: beds, sofas, chairs, tables, bookcases with and without books, closets, lamps, vases and a plant.", "furniture home house interior room bed sofa chair table bookcase lamp closet", []),
    "junk-food": ("junkfood", "Junk Food", MODEL, 16, BEEP, "16 snacks: a burger, a hot dog, pizza, donuts, cupcakes, a cake, a cookie, ice cream, a milkshake and soda.", "food snack burger pizza donut cake ice-cream soda hot-dog restaurant", ["The pink donut stood on its edge and was 2.5 times too big. It lies flat now, as big as the other donut."]),
    "modular-medieval-buildings": ("modularmedievalbuildings", "Modular Medieval Buildings", MODEL, 30, BEEP, "30 parts of a castle: walls, towers, entrances, a drawbridge, a door, windows and watchtowers, with a well, a flag, a training dummy and targets.", "castle medieval fantasy building modular wall tower gate bridge fortress kingdom", ["Banner.glb is called Flag.glb."]),
    "modular-men": ("ultimatemodularcharacters", "Modular Men", PEOPLE, 11, OSMAN, "Eleven men in parts that can be swapped: adventurer, farmer, king, punk, worker, astronaut, soldier, suit, beach and two in everyday clothes. " + MOVES, "characters people men humanoid rigged animated modular king farmer worker astronaut soldier", ["The copies we had before had no animations. These have all 24."]),
    "modular-women": ("ultimatemodularwomen", "Modular Women", PEOPLE, 10, OSMAN, "Ten women in parts that can be swapped: adventurer, medieval, witch, punk, soldier, worker, sci-fi, suit, formal and everyday clothes. " + MOVES, "characters people women humanoid rigged animated modular witch soldier worker adventurer", ["The copies we had before had no animations. These have all 24."]),
    "public-transport": ("publictransport", "Public Transport", MODEL, 12, BEEP, "Two buses, a taxi, an ambulance, a train and two bicycles, with a traffic light, three traffic signs and a cone.", "vehicle bus taxi ambulance train bicycle traffic-light road-sign cone city street", ["The sizes didn't fit together: one sign was 6 centimeters tall and a bicycle 69 meters long. All have real sizes in meters now."]),
    "rpg-characters": ("rpgcharacters", "RPG Characters", PEOPLE, 6, TURKEY, "Six heroes with their weapons: cleric, monk, ranger, rogue, warrior and wizard, with 11 to 15 clips each, like walk, run, attack, get hit, pick up and die.", "rpg fantasy hero character cleric monk ranger rogue warrior wizard rigged animated", ["The heroes were fully bright, also at night, because the files said to ignore the light. They take the light of your game now."]),
    "rpg-essentials": ("rpg", "RPG Essentials", MODEL, 13, BEEP, "13 things for a role-playing game: a sword, a dagger, a shield, three staffs, a knight's helmet, a barrel, a book, scrolls, gems and a chest that opens.", "rpg fantasy medieval sword shield staff chest gem scroll book helmet loot", []),
    "textured-fantasy-nature": ("texturedfantasynature", "Textured Fantasy Nature", MODEL, 11, BEEP, "11 plants of a fairy-tale forest in bright colors: trees and bushes with round, rolled tops, three flowers and a mushroom.", "nature fantasy tree bush flower mushroom forest fairy-tale plant colorful", []),
}
LONG = {"P90": .5, "Pistol": .22, "Revolver": .3, "Rifle": 1.1, "Shotgun": 1.1, "SniperRifle": 1.2, "Ambulance": 6, "Bicycle": 1.75, "SquareFrameBicycle": 1.75, "Bus": 8, "SchoolBus": 7.5, "Taxi": 4.8, "Train": 12, "TrafficCone": .75, "TrafficLight": 4, "TrafficSign1": 2.5, "TrafficSign2": 2.5, "TrafficSign3": 2.5}  # the longest side in meters


def split(b): n = struct.unpack("<I", b[12:16])[0]; return json.loads(b[20:20 + n]), b[20 + n:]


def place(n):
    if "matrix" in n: return np.array(n["matrix"], "f8").reshape(4, 4).T
    x, y, z, w = n.get("rotation", (0, 0, 0, 1)); m = np.eye(4); s = n.get("scale", (1, 1, 1)); m[:3, 3] = n.get("translation", (0, 0, 0))
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * s
    return m


def box(d, blob):
    """The smallest box around everything, as the model stands in the scene. A skinned mesh is taken as it is."""
    P = []
    def walk(i, M):
        n = d["nodes"][i]; M = M @ place(n)
        for q in d["meshes"][n["mesh"]]["primitives"] if "mesh" in n else []:
            a = d["accessors"][q["attributes"]["POSITION"]]; v = d["bufferViews"][a["bufferView"]]; c = np.ndarray((a["count"], 3), "<f4", blob, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", 12), 4)); M_ = np.eye(4) if "skin" in n else M; P.append(c @ M_[:3, :3].T + M_[:3, 3])
        for c in n.get("children", []): walk(c, M)
    for i in d["scenes"][d.get("scene", 0)]["nodes"]: walk(i, np.eye(4))
    P = np.concatenate(P); return P.min(0), P.max(0)


def sized(b, long):
    """A node around everything brings the model to its real size; what doesn't move also stands on the ground."""
    d, rest = split(b); lo, hi = box(d, rest[8:]); s = long / float(max(hi - lo)); top = {"name": "place", "scale": [s] * 3, "children": d["scenes"][d.get("scene", 0)]["nodes"]}
    if not d.get("skins"): top["translation"] = [round(float(-v * s), 6) for v in ((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)]
    if long == LONG["Revolver"]: d["animations"].reverse()  # previews show the start of the first clip, and in Fire the spare bullets are far away then
    d["nodes"].append(top); d["scenes"][d.get("scene", 0)]["nodes"] = [len(d["nodes"]) - 1]; t = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, 20 + len(t) + len(rest), len(t), b"JSON") + t + rest


if __name__ == "__main__":
    for name, (page, title, kind, count, repo, about, tags, more) in PACKS.items():
        src = Path(sys.argv[1]) / ("quaternius__" + name.replace("textured", "texture")); out = ROOT / "clean" / f"quaternius__{name}"; did = collections.Counter(); models = len(list(src.rglob("*.glb")))
        assert models == count, (src, models)  # before the old folder goes
        shutil.rmtree(out, ignore_errors=True)
        for f in sorted(src.rglob("*")):
            if f.suffix not in (".glb", ".png") or f.name in ("ClothedLightSkin2.png", "ClothedDarkSkin1.png", "LightSkin.png"): continue  # these are inside the models
            to = out / f.relative_to(src).with_name("Flag.glb" if f.name == "Banner.glb" else f.name); to.parent.mkdir(parents=True, exist_ok=True)
            if f.suffix == ".png": shutil.copyfile(f, to); continue
            b = clean(f.read_bytes(), did); to.write_bytes(sized(b, LONG[f.stem]) if f.stem in LONG else b)
        url = f"https://quaternius.com/packs/{page}.html"; kept = "glTF" if repo != BEEP else ".blend"
        changes = [f"The .glb files were made new from Quaternius' own {kept} files, as kept on GitHub ({repo}), with colors, pictures and clips inside.", *more]
        if not {"animated-guns", "public-transport"} & {name}: changes.append("The models have the sizes Quaternius gave them, which are not always meters. catalog.json has the size of each.")
        card = {"title": title, "maker": "Quaternius", "page": url, "license": "CC0", "kind": kind, "about": about, "tags": ["3d", "low-poly", *tags.split()], "ai": "The maker doesn't mention AI", "asks": "Credit isn't needed. Quaternius lives from people's support: https://www.patreon.com/quaternius", "changes": changes}
        (out / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (out / "LICENSE.txt").write_text(f"{title} by Quaternius, CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{url}\n", "utf-8"); print(name, models, len(about), dict(did))

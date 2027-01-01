"""Pirate Nation's open 3D art as six packs: our names, one size (16 of the maker's voxels are 1 meter, people are about 1.5 meters tall) and everything facing forward (+Z).
Run after fetch.py and convert.mjs: python -X utf8 build.py <folder with the zips> <work folder>"""
import json, re, struct, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from collect import FREE, SILENT, card, notes, start, zipped

REPO = "proofofplay/piratenation-art"; files, z = zipped(REPO); GLB = Path(sys.argv[2]) / "glb"; LIST = [l.split("|") for l in Path(__file__).with_name("files.txt").read_text("utf-8").splitlines()]
LEFT, BACK, SAME = (0, -.5 ** .5, 0, .5 ** .5), (0, 1, 0, 0), (0, 0, 0, 1)   # quarter turn from +X, half turn, none
TURN = {"people": LEFT, "parts": LEFT, "ships": BACK, "monsters": BACK}

def read(p): b = p.read_bytes(); n, = struct.unpack("<I", b[12:16]); return json.loads(b[20:20 + n]), b[20 + n:]
def write(p, j, rest):
    t = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(t) + len(rest)) + struct.pack("<I4s", len(t), b"JSON") + t + rest)

def clip(n):
    n = re.sub(r"[_-]+", " ", re.sub(r"^(\d+_|animation\.)", "", n or "move")).lower().replace("suprised", "surprised").replace("lightoff", "light off").replace("attackslap", "attack slap").replace("tpose", "arms out")
    return re.sub(r"(?<=[a-z]) ?\(?0?(\d)\)?$", r" \1", n).replace("000", "move").strip()

def spot(q, p):   # a point of a node, seen from its parent
    if "matrix" in q: m = q["matrix"]; return [m[i] * p[0] + m[4 + i] * p[1] + m[8 + i] * p[2] + m[12 + i] for i in range(3)]
    x, y, z, w = q.get("rotation", SAME); a, b, c = (v * k for v, k in zip(p, q.get("scale", (1, 1, 1)))); t = (2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a))
    return [v + w * u + k + d for v, u, k, d in zip((a, b, c), t, (y * t[2] - z * t[1], z * t[0] - x * t[2], x * t[1] - y * t[0]), q.get("translation", (0, 0, 0)))]

def longest(j):   # the longest side of a model, in its own units
    def points(i):
        q = j["nodes"][i]; out = [p for c in q.get("children", ()) for p in points(c)]
        for f in j["meshes"][q["mesh"]]["primitives"] if "mesh" in q else ():
            a = j["accessors"][f["attributes"]["POSITION"]]; out += [(x, y, z) for x in (a["min"][0], a["max"][0]) for y in (a["min"][1], a["max"][1]) for z in (a["min"][2], a["max"][2])]
        return [spot(q, p) for p in out]
    pts = [p for i in j["scenes"][j.get("scene", 0)]["nodes"] for p in points(i)]; return max(max(v) - min(v) for v in zip(*pts))

def meters(pack, name, j):
    last = name.split("/")[-1]; long = longest(j)
    if pack == "parts": return .02 if long > 5 else 2   # eight of them were made in centimeters
    if name in SIZE: return SIZE[name]
    if pack == "people": return 2
    if pack == "treasure" and not name.startswith("chests/"):
        for words, m in HAND:
            if re.search(rf"\b(?:{words})\b", last): return m / long
    return 1 / 16

def model(out, pack, name, sha):
    j, rest = read(GLB / f"{sha}.glb"); s = j["scenes"][j.get("scene", 0)]; size = meters(pack, name, j)
    j["nodes"].append({"name": name.split("/")[-1], "children": s["nodes"], "rotation": TURNS.get(name, TURN.get(pack, SAME)), "scale": [size] * 3}); s["nodes"] = [len(j["nodes"]) - 1]
    seen = Counter()
    for a in j.get("animations", []): n = clip(a.get("name")); seen[n] += 1; a["name"] = n if seen[n] == 1 else f"{n} {seen[n]}"
    write(out / f"{name}.glb", j, rest); return [a["name"] for a in j.get("animations", [])]

SIZE = {"captains and people/banana bill": .32,   # he is six times as big as everyone else; the next ones were built on other grids, and the pets were as big as horses
        **{f"buildings/foundry/foundry{n}": .043 / 16 for n in ("", " 2", " 3", " 4", " 5")}, "decorations/lava pool moving a": .0805 / 16, "decorations/lava pool moving b": .0805 / 16, "decorations/sea geyser": 1 / 25.6 / 16, "trader barge/trader barge": 1 / 25.6 / 16,
        "animals/cat": .3 / 16, "animals/dog": .5 / 16, "animals/monkey": .35 / 16, "animals/parrot": .16 / 16}
# What a hand can hold was made as a big picture of itself: a musket of 8 meters. Words of the name, longest side in meters; the first line that fits counts
HAND = [("banana bunch small", .3), ("banana bunch medium", .45), ("banana bunch large", .6), ("crate of bananas", .8), ("banana|gem|eye of \\w+", .15), ("stack of crackers|gems handful|cannonball|silk worm|compass", .15), ("cracker|pearl|pendant|medallion|scale|needle|rivets|bolts|tears|coin", .1),
        ("stockpile|gems mountain", 1.3), ("bags? of (booty|gems)|mystery bag|gold bags|gems sack|gems pile|cloth bag|monster food bag|keg|barrel", .6), ("gems cache|idol|frond|monster food bowl|jug|trophy|xp star|shackles|sights|dagger|tome|medkit|spyglass", .35), ("key|flask|fish food|ingot|maelstrom stone", .2),
        ("page|trade paper|trade paper small|voucher|gear|gear \\w|wiring|fuse|bandanna|skullcap|sextant|essence|energy|divine spark|ore", .3), ("map|blueprint|pattern|rope|tool \\w+|rose|spirit|giftbox", .5), ("armor|fabric|linen|flax|billy club|grappling hook", .6),
        ("axe|pickaxe|cutlass|helm|cargo winch|rudder trap", 1), ("shovel|harpoon broken|musket|harpoon launcher|binding anchor", 1.3), ("sail|oar|log|hull boards|wooden beam|crows nest", 1.8), ("column", 2.5)]
TURNS = {"captains and people/banana bill": SAME}   # faces forward already
PAGE = f"https://github.com/{REPO}"
MADE = "Out went repeats, older versions that the maker had set aside, and everything with the logo of the game, of its tokens or of another brand."
NAMES = "The files had names such as deco_4x6x4_magebuoy or just model; now each says what it is, and moves are called idle, attack, walk and so on."
SIZED = "All of it has one size now: 16 of the maker's blocks are 1 meter and people are about 1.5 meters tall, so that people, ships and houses fit together. What had been built at another size was brought in line."
LIGHT = "Each model is one small .glb file; the maker's .gltf files were about four times as big."
CARDS = {
    "people": ("Pirate Nation People", "46 blocky pirates and people in costumes, such as a navy captain, a ghost, a ninja, a knight, an astronaut, a skeleton and a hot dog. Nearly all have the same 31 moves: walking, running, jumping, fighting, chopping, waving, swimming and five dances.",
        "characters people pirate captain costume skeleton ghost ninja knight samurai animated rigged walk dance", ["They faced sideways; now they face forward, like everything else.", "The move called arms out is the pose they were built in."]),
    "parts": ("Pirate Nation Dress-Up Parts", "Parts to put your own blocky pirate together: 66 hats, 78 tops, 29 heads of hair, 23 pairs of glasses, 20 faces, 18 beards, 22 bottoms, 16 pairs of shoes, wings and 11 bodies, with 11 finished pirates that move to start from.",
        "characters customization avatar hats hair beard clothes glasses shoes faces pirate modular", ["They faced sideways; now they face forward, like everything else.", "Each part stands at the middle of the ground, as the maker had it: a game puts the hat on the head itself.", "The maker had only numbers for the parts, so they still have numbers; the folders say what they are."]),
    "monsters": ("Pirate Nation Sea Monsters and Animals", "25 kinds of sea monsters, such as an anglerfish, a harpy, a giant squid, a wyvern and a living wave, most in six or seven colors for the elements, and nearly all idle, attack and get hit. With seven giant bosses, among them a kraken, and 12 animals.",
        "monsters creatures enemies boss animals sea fish shark whale kraken dragon cat dog animated elements fantasy", ["They looked backward; now they face forward.", "The cat, the dog, the monkey and the parrot were as big as a horse; they are as big as real ones now.", "Height zero is the surface of the water for what swims."]),
    "ships": ("Pirate Nation Ships", "244 sailing ships in up to five sizes, from a rowing boat with a cannon to a three-masted warship, in more than 50 looks: pirate, royal navy, viking, ghostly, golden, steampunk, riverboat, disco and many more. Most rock on the waves and wave their flags.",
        "ships boat pirate sailing galleon frigate sloop rowboat navy viking steampunk vehicles sea animated", ["They looked backward; now the bow points forward.", "Height zero is the surface of the water."]),
    "island": ("Pirate Nation Island", "340 things to build a pirate island: shops, docks, a shipyard and a workshop that grow in steps, each in looks such as haunted, winter and lunar new year, with trees, rocks, wrecks, ruins, totems, graves, fields and ores that are full or empty, and effects.",
        "environment buildings village island pirate dock shop ruins shipwreck trees palm rocks crops ore halloween winter", []),
    "treasure": ("Pirate Nation Treasure and Things", "289 things to find, carry and make: 64 treasure chests, gems, keys, maps, trophies, sea tools such as a compass, a spyglass and a sextant, weapons, cannons, rum, blueprints, and wood, ore, cloth and ropes for crafting.",
        "items props loot chest treasure gems keys map weapons tools cannon crafting resources icons pirate", ["Tools, weapons, keys, gems and other things for the hand were built as big as a house; they have the size of a thing to hold now, and that size is our guess.", "Some of them float around the middle in place of standing on the ground, ready to spin as a pickup."]),
}

if __name__ == "__main__":
    for pack in sys.argv[3:] or CARDS:
        title, about, tags, changes = CARDS[pack]; out = start(f"proof-of-play__{title.lower().replace(' ', '-')}"); moves = Counter(); n = k = 0
        for p, name, sha, _ in LIST:
            if p == pack: m = model(out, p, name, sha); moves.update(m); n += 1; k += bool(m)
        notes(files, z, out, REPO, ["README.md"])
        card(out, title=title, maker="Proof of Play", page=PAGE, license="CC0", kind="3D models", about=about, tags="3d low-poly voxel stylized".split() + tags.split(), asks=FREE, ai=SILENT, changes=[*changes, SIZED, NAMES, MADE, LIGHT])
        print(pack, n, "models", k, "move", dict(moves.most_common(8)))

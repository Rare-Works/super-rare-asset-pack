"""13 more of Quaternius' older packs, CC0 on their own pages, from CodePawl's copy (huggingface.co/datasets/codepawl/quaternius-glb, the "engine" files). scripts/github/quaternius.py has the others.
Left out, because their copies there are gray or white: animatedguns, animatedman, animatedwoman, animatedzombie, furniture, junkfood, modularmedievalbuildings, publictransport, rpg, rpgcharacters, texturedfantasynature.
uv run --with numpy --with pyarrow python -X utf8 scripts/huggingface/quaternius.py <data/train-00000-of-00001.parquet>"""
import collections, json, re, shutil, struct, sys
from kenney import ROOT, clean

CHARACTER, MODEL = "Characters and items", "3D models"
PACKS = {  # page: title, kind, how many, about, tags
    "animatedalien": ("Animated Alien", CHARACTER, 2, "An alien with and without a helmet, with 15 clips: walk, run, jump, swim, roll, punch, strike with a sword, sit, clap, die and more.", "alien sci-fi space character rigged animated enemy"),
    "animatedmen": ("Animated Men", CHARACTER, 8, "Four men in everyday clothes and a suit, each with hard and with smooth edges, with 12 clips like walk, run, jump, roll, punch, sit and clap.", "characters people men humanoid rigged animated npc suit casual"),
    "animatedwomen": ("Animated Women", CHARACTER, 8, "Four women in everyday clothes and a dress, each with hard and with smooth edges, with 12 clips like walk, run, jump, roll, punch, sit and clap.", "characters people women humanoid rigged animated npc dress casual"),
    "animatedmonster": ("Animated Monsters", CHARACTER, 4, "Four monsters with clips to move, attack and die: a bat, a dragon, a skeleton and a slime.", "monster enemy bat dragon skeleton slime fantasy rpg rigged animated"),
    "animatedrobot": ("Animated Robot", CHARACTER, 1, "A friendly robot with 14 clips: idle, walk, run, jump, dance, wave, punch, sit, nod, shake its head, thumbs up and die.", "robot sci-fi character rigged animated dance wave"),
    "cars": ("Cars Pack", MODEL, 7, "Seven cars: a police car, a taxi, an SUV, two everyday cars and two sports cars.", "car vehicle police taxi suv sports-car city traffic racing"),
    "cutemonsters": ("Cute Animated Monsters", CHARACTER, 21, "21 small round creatures with clips to move, bite, get hit and die: ghost, demon, dragon, yeti, cactus, mushroom, bee, panda, penguin, pig and others.", "monster enemy cute animal ghost dragon demon rigged animated"),
    "farmanimal": ("Farm Animals", CHARACTER, 7, "Seven animals with clips to walk, run, jump and die: cow, horse, llama, pig, pug, sheep and zebra.", "animal farm cow horse pig sheep dog zebra llama rigged animated"),
    "farmbuildings": ("Farm Buildings", MODEL, 13, "13 buildings and parts of a farm: barns, a chicken coop, silos, two windmills, a water tower, a well and fences.", "farm barn silo windmill fence well chicken-coop building country"),
    "modulartrain": ("Modular Trains", MODEL, 15, "A steam train, a cargo train and a high-speed train in parts to line up, with wagons, containers, coal, and straight and curved track.", "train railway locomotive wagon track cargo vehicle transport modular"),
    "scifigun": ("Sci-Fi Guns", MODEL, 7, "Seven made-up guns: a lightning gun, a ray gun, a rifle, a sniper rifle and three pistols.", "gun weapon sci-fi pistol rifle sniper ray-gun shooter fps"),
    "spaceships": ("Spaceships Pack", MODEL, 5, "Five small spaceships in white, with black or orange.", "spaceship space sci-fi vehicle shooter fighter"),
    "turretpack": ("Steampunk Turrets", MODEL, 37, "37 models for a tower defense game: cannons, guns, lasers, bombers, long and upward barrels, teleporters, and a base to put them on.", "turret tower-defense steampunk cannon gun laser weapon teleporter defense"),
}


def clips(b, did):
    """"Alien_Walk" is "Walk" after this, when all clips of the file begin alike."""
    n = struct.unpack("<I", b[12:16])[0]; d = json.loads(b[20:20 + n]); A = d.get("animations", []); first = {a["name"].split("_")[0] for a in A}
    if len(A) > 1 and len(first) == 1 and all("_" in a["name"] for a in A):
        for a in A: a["name"] = a["name"].split("_", 1)[1]
        did["clips"] += 1
    for a in A: a["name"] = a["name"].replace("Recieve", "Receive")
    assert len({a["name"] for a in A}) == len(A); t = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); rest = b[20 + n:]
    return struct.pack("<4sIII4s", b"glTF", 2, 20 + len(t) + len(rest), len(t), b"JSON") + t + rest


if __name__ == "__main__":
    import pyarrow.parquet
    did, seen = collections.defaultdict(collections.Counter), collections.Counter(); out = {k: ROOT / "clean" / ("quaternius__" + v[0].lower().replace(" ", "-")) for k, v in PACKS.items()}
    for d in out.values(): shutil.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
    for part in pyarrow.parquet.ParquetFile(sys.argv[1]).iter_batches(100, columns=["mesh", "kit_slug", "asset_id", "license"]):
        for r in part.to_pylist():
            if (k := r["kit_slug"]) not in PACKS: continue
            assert r["license"] == "CC0-1.0"; to = out[k] / (re.sub(r"[ _]+", "_", r["asset_id"].split("/", 1)[1]).strip("_").replace("Doble", "Double") + ".glb"); assert not to.exists(), to
            to.write_bytes(clips(clean(r["mesh"]["bytes"], did[k]), did[k])); seen[k] += 1
    for k, (title, kind, n, about, tags) in PACKS.items():
        assert seen[k] == n, (k, seen[k]); c = did[k]; page = f"https://quaternius.com/packs/{k}.html"
        changes = ["The files are the plain .glb models from CodePawl's copy on Hugging Face (codepawl/quaternius-glb). Quaternius' own page has other formats.", "The models have the sizes Quaternius gave them, which are not always meters. catalog.json has the size of each."]
        if c["clips"]: changes.append('Each animation is called after its move now, like "Walk" in place of "Alien_Walk".')
        if c["no light"]: changes.append("The models lay there fully bright, also at night, because the files said to ignore the light and had no normals. They have normals now, and take the light of your game.")
        if k == "animatedmen": changes.append("The tie of the man in the suit is plain white: its pattern is not in this copy.")
        card = {"title": title, "maker": "Quaternius", "page": page, "license": "CC0", "kind": kind, "about": about, "tags": ["3d", "low-poly", *tags.split()], "ai": "The maker doesn't mention AI", "asks": "Credit isn't needed. Quaternius lives from people's support: https://www.patreon.com/quaternius", "changes": changes}
        (out[k] / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (out[k] / "LICENSE.txt").write_text(f"{title} by Quaternius, CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{page}\n", "utf-8"); print(out[k].name, n, dict(c))

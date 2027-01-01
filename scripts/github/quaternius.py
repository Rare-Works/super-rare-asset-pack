"""32 older packs by Quaternius, all CC0 on their own pages. Reads the .glb copies in Rico Trebeljahr's showcase (GitHub, trebeljahr/quaternius-showcase) as a zip and writes them to clean/<pack> with pack.json.
Quaternius' newer packs have a license that doesn't allow copies: never add those. Left out: the Modular Medieval Building Pack, whose copies have no colors. The files of the Ultimate Space Kit are compressed; undraco.py in Blender unpacks them afterwards.
uv run --with pillow python -X utf8 scripts/github/quaternius.py <folder with the repos as zips> [pack ...]"""
import json, re, struct, sys
from collect import SILENT, card, notes, start, zipped

REPO = "trebeljahr/quaternius-showcase"
STILL = "These copies don't have the animations that are in the files on Quaternius' page."
# folder in the repo: page, title, kind, what is in it, words to find it by, what else was changed
PACKS = {
    "animals_pack": ("ultimateanimatedanimals", "Ultimate Animated Animals", "Characters and items", "Twelve animals with animations: alpaca, bull, cow, deer, stag, donkey, two horses, fox, husky, shiba inu and wolf.", "animals farm forest horse cow dog fox wolf deer rigged animated"),
    "buildings_pack_2": ("buildings", "Buildings Pack", "3D models", "Nine buildings: seven old city blocks, large and small, and two houses.", "buildings city houses town street skyscraper"),
    "buildings_pack_3": ("ultimatetexturedbuildings", "Ultimate Buildings", "3D models", "26 city buildings from one to six floors, with flat, gable and round roofs, some with balconies, columns, shop signs or stairs.", "buildings city houses town street apartment shop"),
    "crops_pack": ("ultimatecrops", "Ultimate Crops", "3D models", "102 models for a farm: fruit, vegetables, mushrooms, flowers, palms, cacti, rice and wheat, most of them in several steps from seedling to harvested plant, and the picked crop.", "farm crops plants vegetables fruit garden harvest growth-stages food nature"),
    "cute_fish_pack": ("cutefish", "Animated Cute Fish", "Characters and items", "35 colorful fish that swim, from goldfish, koi and clownfish to sharks and a blobfish, plus a boat, dock parts, fishing rods, lures and worms.", "fish fishing sea ocean water aquarium shark goldfish boat dock animated cute"),
    "cyberpunk_pack": ("cyberpunkgamekit", "Cyberpunk Game Kit", "3D models", "71 models for a cyberpunk platformer: a hero, enemies and turrets with animations, platforms, signs, pipes, rails, cables, doors and things to pick up.", "cyberpunk sci-fi platformer city neon signs robot enemy turret platform animated"),
    "dinosaurs_pack": ("animateddinosaurs", "Animated Dinosaurs", "Characters and items", "Six dinosaurs with animations: apatosaurus, parasaurolophus, stegosaurus, triceratops, T. rex and velociraptor.", "dinosaurs animals prehistoric jurassic trex triceratops raptor rigged animated"),
    "easy_enemies_pack": ("easyenemy", "Easy Enemies", "Characters and items", "Six small enemies with animations: frog, rat, spider, wasp, and a snake, calm and angry.", "enemies monsters animals dungeon frog rat snake spider wasp rigged animated"),
    "fish_pack": ("animatedfish", "Animated Fish", "Characters and items", "Seven sea animals that swim: three fish, a shark, a dolphin, a whale and a manta ray.", "fish sea ocean water animals shark whale dolphin ray animated"),
    "house_interior_pack": ("ultimatehomeinterior", "Ultimate House Interior", "3D models", "123 pieces of furniture for a home: kitchen, bathroom, bedroom and living room, with lamps, shelves, carpets, curtains, doors, windows, columns and cutlery.", "furniture interior house home kitchen bathroom bedroom living-room lamp chair table couch bed"),
    "mech_pack": ("animatedmech", "Animated Mechs", "Characters and items", "Four mechs on two legs with animations: George, Leela, Mike and Stan.", "mech robot sci-fi enemy walker rigged animated"),
    "medieval_village_pack": ("medievalvillage", "Medieval Village", "3D models", "44 models for a village: houses, inn, blacksmith, mill, sawmill, stable and bell tower, with market stands, carts, barrels, fences, paths and a well.", "medieval fantasy village town houses inn blacksmith mill market barrel rts"),
    "medieval_weapons_pack": ("medievalweapons", "Medieval Weapons", "3D models", "24 weapons and shields: swords, a claymore, daggers, axes, hammers, a spear, a scythe, bows and arrows.", "medieval fantasy weapons sword axe bow shield hammer spear dagger rpg"),
    "modular_dungeon_1": ("modulardungeon", "Modular Dungeons", "3D models", "48 parts for a dungeon: walls, floors, stairs, arches with doors and bars, columns and fences that fit together, with traps, chests, coins, torches, banners and furniture.", "dungeon modular fantasy medieval walls floor stairs trap chest torch rpg"),
    "modular_dungeon_pack": ("medievaldungeon", "Medieval Dungeon", "3D models", "41 parts for a dungeon: stone walls, floor, columns, stairs and an entrance that fit together, with torches, candles, books, potions, bones, chests and rocks.", "dungeon modular fantasy medieval walls floor stairs candle potion chest torch"),
    "modular_men": ("ultimatemodularcharacters", "Modular Men", "Characters and items", "Eleven men in parts that can be swapped: adventurer, farmer, king, punk, worker, astronaut, soldier, suit, beach and two in everyday clothes.", "characters people men humanoid rigged modular king farmer worker astronaut soldier", STILL),
    "modular_sci_fi": ("ultimatemodularscifi", "Ultimate Modular Sci-Fi", "3D models", "91 parts for the inside of a space station: walls with doors and windows, floor tiles, columns, pipes and wall details, with computers, crates, shelves and teleporters.", "sci-fi space station modular interior walls floor door corridor computer crate"),
    "modular_sci_fi_guns_pack": ("scifimodularguns", "Sci-Fi Modular Guns", "3D models", "78 models of made-up guns: rifles, pistols, submachine guns, sniper rifles and crossbows, whole and as parts to mix, such as barrels, grips, scopes and stocks.", "sci-fi guns weapons modular rifle pistol sniper crossbow grenade scope shooter"),
    "modular_women": ("ultimatemodularwomen", "Modular Women", "Characters and items", "Ten women in parts that can be swapped: adventurer, medieval, witch, punk, soldier, worker, sci-fi, suit, formal and everyday clothes.", "characters people women humanoid rigged modular witch soldier worker adventurer", STILL),
    "nature_pack": ("ultimatenature", "Ultimate Nature", "3D models", "150 plants and rocks: birches, pines, willows, palms and other trees, many also in autumn, dead and with snow, and bushes, cacti, grass, flowers, logs and stumps.", "nature trees forest rocks bushes grass snow autumn winter palm cactus plants"),
    "platformer_game_pack": ("ultimateplatformer", "Platformer Game Kit", "3D models", "100 models for a 3D platformer: a hero, a bee, a crab and another enemy with animations, grass and dirt blocks, platforms, bridges, pipes, traps, a cannon, gems, hearts, keys, coins and numbers.", "platformer 3d-platformer blocks platform hero enemy coins gems traps cute animated"),
    "platformer_pack": ("modularplatformer", "Modular Platformer", "3D models", "53 parts for a side-on platformer: ground and grass pieces that fit together, moving platforms, ladders, ropes, signs, spikes, bear traps, trees, clouds, coins, keys and hearts.", "platformer modular side-scroller platform ladder spikes coins trap sign"),
    "real_time_strategy_pack": ("ultimatefantasyrts", "Ultimate Fantasy RTS", "3D models", "128 models for a strategy game: town centers, houses, barracks, farms, markets, ports, temples and walls in two ages and up to three levels, with mountains, mines, gold, rocks and woods.", "rts strategy fantasy medieval buildings town barracks farm market tower wall resources"),
    "rpg_items_pack": ("ultimaterpg", "Ultimate RPG Items", "3D models", "106 things to find in a role-playing game: weapons in iron and gold, armor, potions, books, scrolls, chests, rings, necklaces, keys, crystals, coins and food.", "rpg items fantasy loot weapons armor potion book chest ring coin key inventory"),
    "ships_pack": ("ships", "Ships Pack", "3D models", "Six boats: a rowing boat, a small sailing boat, a big sailing ship, a viking boat, a cruise ship and a lifeboat.", "ships boats sea water sailing viking cruise vehicles"),
    "simple_nature_pack": ("simplenature", "Simple Nature", "3D models", "13 very light plants and rocks: trees, bushes, grass and rocks.", "nature trees rocks bushes grass forest lightweight"),
    "single_knight_pack": ("knightcharacter", "Animated Knight", "Characters and items", "A knight with animations, and three helmets, shoulder pads and four weapons to put on.", "knight medieval fantasy character hero armor sword helmet rigged animated"),
    "spaceships_pack": ("ultimatespaceships", "Ultimate Spaceships", "3D models", "Eleven space fighters and cruisers, each in its own shape.", "spaceships sci-fi space vehicles shooter fighter"),
    "street_pack": ("modularstreets", "Modular Streets", "3D models", "24 parts for a road: straight pieces, curves, crossings, dead ends, raised roads and bridges, with street lights, traffic lights and signs.", "streets road city modular bridge traffic-light street-light sign town"),
    "survival_pack": ("survival", "Survival Pack", "3D models", "53 things to stay alive with: tools, weapons, a tent, campfire, raft, cans, bandages, batteries, radio, phone, compass, matches and pots.", "survival camping tools weapons tent campfire raft food first-aid radio apocalypse"),
    "tank_pack": ("animatedtanks", "Animated Tanks", "3D models", "Four tanks with animations.", "tank vehicles military war army animated"),
    "ultimate_space_pack": ("ultimatespacekit", "Ultimate Space Kit", "3D models", "92 models for a cute space game: four animal astronauts, each with a mech and a spaceship, enemies, houses and a base, rovers, solar panels, planets, strange trees and things to pick up.", "space sci-fi planets astronaut mech spaceship base rover enemies alien trees cute animated", "The copies were compressed (Draco); they are plain .glb files now, which any engine can read."),
}

def name(f): return {"Banner": "Hanging_Banner"}.get(f, re.sub(r"-transformed$|_Mat$", "", f).replace("_Leve3", "_Level3"))

def clips(b, stem):
    """Each clip gets the name of its move: "FrogArmature|Frog_Jump" is "Jump". The same clip under two names stays once."""
    n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); moves = {}
    if not j.get("animations"): return b
    for a in j["animations"]:
        what = re.sub(rf"^({re.escape(stem)}|Tank|Snake|SpikeTrap|Stegosaurus)_", "", a["name"].rsplit("|", 1)[-1], flags=re.I); what = re.sub(r"\.0*(\d+)$", lambda m: f"_{int(m[1]) + 1}", what).replace("Recieve", "Receive")
        key = lambda a: [(c["target"], j["accessors"][a["samplers"][c["sampler"]]["input"]]["count"]) for c in a["channels"]]
        assert what not in moves or key(moves[what]) == key(a), (stem, what); moves[what] = a | {"name": what}
    j["animations"] = [*moves.values()]; t = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); rest = b[20 + n:]
    return b"glTF" + struct.pack("<II", 2, 20 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest

if __name__ == "__main__":
    files, z = zipped(REPO)
    for d in sys.argv[2:] or PACKS:
        page, title, kind, about, tags, *more = PACKS[d]; out = start("quaternius__" + re.sub(r"[^a-z0-9]+", "-", title.lower())); renamed = False
        for p, i in files.items():
            if p.startswith(f"public/glb/{d}/") and not p.endswith("/Streets_all.glb"): to = out / (name(p.rsplit("/", 1)[1].removesuffix(".glb")) + ".glb"); assert not to.exists(), to; b = z.read(i); c = clips(b, to.stem); renamed |= c != b; to.write_bytes(c)
        card(out, title=title, maker="Quaternius", page=f"https://quaternius.com/packs/{page}.html", license="CC0", kind=kind, about=about, tags=["3d", "low-poly", *tags.split()], asks="Credit isn't needed. Quaternius lives from people's support: https://www.patreon.com/quaternius", ai=SILENT,
             changes=["The .glb files are a copy from December 2022, by Rico Trebeljahr on GitHub (trebeljahr/quaternius-showcase). Quaternius' own page may have more or newer files, and other formats.", "The models have the sizes Quaternius gave them, which are not always meters. catalog.json has the size of each.", *(["Each animation is called after its move now, like \"Walk\" in place of \"AnimalArmature|Walk\"."] if renamed else []), *more])

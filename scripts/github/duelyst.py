"""Clean OpenDuelyst, a whole released game that Counterplay Games gave away under CC0 (github.com/open-duelyst/duelyst).

Run: uv run --with numpy --with pillow python -X utf8 scripts/github/duelyst.py <folder with the repo zip> [fighters icons effects]
Every animated piece becomes one sheet with cells of one size, a row for each move, and the frame list with the game's own timing beside it.
Left out: guests from other companies, and the fonts, which are not the studio's.
"""
import collections, hashlib, io, json, plistlib, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "clean"; PAGE = "https://github.com/open-duelyst/duelyst"; ZIP = "open-duelyst__duelyst.zip"
GUESTS = re.compile("skinroguelegacy|skindogehai|pennyarcade|bandainamco|mystictwitch")
GROUPS = {"boss": "bosses", "critter": "small creatures", "f1": "sun knights", "f2": "red ninjas", "f3": "desert mages", "f4": "shadow demons", "f5": "dinosaurs and beasts", "f6": "ice warriors", "neutral": "others", "prop": "small creatures"}
SAME = [("breath(e|ing)?", "breathing"), ("idle|inactive", "idle"), ("run|crawl|move|movement", "run"), ("attack", "attack"), ("hit|hurt|damage", "hit"), ("death|die", "death"), ("castend ?sample", "cast end 2"), ("caststart", "cast start"), ("castloop", "cast loop"), ("castend", "cast end"), ("casting", "cast")]
ORDER = ["breathing", "idle", "run", "attack", "hit", "death", "cast start", "cast", "cast loop", "cast end"]
# what each of the 696 shows, in the order of the file names
LOOKS = """flame sorceress, insect with staff, spiked ice beast, panda with sack, black knight, festive monster, fire sorceress, floating obelisk, ice lizard with spear, small robot, purple mech, green mech, black mech, blue mech with sword, red flying mech, monk with purple orb, dark red mech, knight in blue cloak, black spider demon, monk with yellow orb, green blade warrior
swordsman with long blade, hammer warrior, purple flame ghost, robed sorcerer, horned sorcerer, crystal guardian, stone idol, gold cannon warrior, blue rock golem, spotted hound, serpent beast, black swordsman, purple ninja, beast with red blades, winged dragon, lava brute, teal ghost, ring mage, tentacle sorceress, green demon, butterfly phoenix
samurai with club, grey hound, flame vampire, rock golem with gold shield, vampire, ice brute, ghost girl, red and gold warrior, small pig, small crab, knight with shield, knight with red sword, knight with red sword, priest with spears, armored lioness, blue lion, blade dancer, gold archer, gold brute, mage with ring shield, gold totem
round gold robot, knight with round shield, swordsman, white swordsman, swordswoman, small fox dog, knight with hammer, knight with big sword, -, knight with halberd, golden titan, gryphon, gold crab brute, gold golem, golem monument, gladiator, lancer, robed exorcist, polearm warrior, sword runner, winged armor
axe warrior, lancer, archer, white-haired warrior, mage with rings, smith with hammer, knight with big shield, gold brawler, armored rider, warrior with robot, small gold creature, sun priestess, gold king, serpent lancer, swordswoman, red-haired fighter, lion, lancer, winged blade warrior, winged demon, templar with staff
gold crystal, winged healer, knight behind shield, knight with axe, swordsman, two blades, sword runner, ninja with green blades, red robot, green flame dancer, snake arm dancer, ninja, dark monkey, red totem, ghost mage, archer, white-haired brawler, skeleton demon, oni swordsman, green-haired brute, painter with brush
small fire dragon, cannoneer, curved blades woman, -, brute with yellow fists, tiger man, swordsman with straw hat, red scarf dancer, ox samurai, dual dagger fighter, fan blade dancer, red mask demon, fire monk, black fox, red mage, winged demon woman, red oni with claws, ninja with long blade, monk, red blade dancer, black jaguar
crane bird, panda, panda, small panda with sack, umbrella ghost, crescent bow archer, swordsman, sumo brute, red fire mage, twin blade ninja, cannon turtle rider, golden flame spirit, fire kicker, boar, horned thief, gold mage, green blades fighter, viper fighter, double sword ninja, red horned beast, green scythe dancer
fox, black panther, general with curved blade, mage with stone door, lancer, lancer, anubis mage, healer in white, lemur with fire tail, mage with blue orbs, winged staff bearer, desert totem, desert mage, ghost dervish, blue obelisk, scorpion wraith, spiked beast, crescent dancer, robed sorcerer, robed sorcerer with ring, dark obelisk
small wind spirit, warrior with blue sword, general with spear, white horse beast, lightning spear warrior, fire woman, mage with orbs, bronze golem, hunter with staff, blue flame spirit, lava obelisk, robot with gold shield, small scarab, white mage, grey obelisk, flame obelisk, red obelisk, panther warrior, robot lancer, mechanic with cannon, cat robot
red totem, fire fist mage, small white-haired creature, lion queen, mummy with rings, white horned beast, white scarab beast, desert archer, desert blade warrior, gold cannon rider, armored beetle, desert general, black diamond, orb rider, white bird wraith, gold winged warrior, dark brute, blue fire dancer, festive spearman, gold statue guardian, gold statue guardian
winged demon, abomination, shadow spirit, demoness with lantern, demoness with lantern, clawed demoness, small devourer with blue flame, horned lord, scythe woman, priestess with red ring, demon with red claws, demon gate, dark totem, winged spider, mage with red claws, demon with tail, insect demon, spiked demon with sword, ape demon, rock beast, necromancer
horned demon lord, clawed demon, blue flame shadow, lanky demon, sorceress with straw hat, demoness, snake spirit, small blue beast, demon with many arms, bull demon, scorpion with eye, flame hound, rock turtle, white-haired siren, demon with horn, demoness with whip, dark lancer, orange horned demon, winged lizard, ghost lady, clawed rider
blue demon, white-haired assassin, dark priest with orbs, spiked snail, knight with fire fist, scythe centaur, plague doctor, reaper with red swords, furry brute, blade dancer, winged demon with lantern, floating demoness, girl with hammer, robed skull prophet, sorceress with staff, demon brute, reptile with blades, lizard with axes, lizard with axes, ankylosaur, raptor
stag beast, stone golem, green totem, quill beast, fire spiked beast, lizard man, ape with fire mane, green egg, scorpion tail beast, horned dinosaur, lizard brute, ape with red wings, raptor, dragon man with fire fists, rock arm beast, small crocodile, giant ape, bear with fire, horned bull, furry beast, round golem
plant warrior, rhino, beast mech, brontosaurus, hound, huntress with staff, lava beast, serpent beast, beast hunter, crocodile, troll, pterosaur, fire warrior, blade warrior, shaman with straw hat, tyrannosaurus rex, winged lizard, winged lizard, lizard, reptile warrior, girl with cannon
quill beast, horned tail beast, cannon robot, spiked raptor, lizard with axe, raptor, volcano turtle, long neck dinosaur, green spirit mage, blade beast, raptor, flame spirit
ice general, ice axe lord, ice axe lord, white rhino, white spirit tower, crystal spikes, serpent horse, ice pillar, ice ninja, ice troll king, ice totem, small ice golem, blue warrior, ice snail, big blue bear, ice ogre, red tiger, moose, egg wisp, pink orb, festive lancer
viking with claws, viking with ice claws, lancer, winged warrior, white dragon, swordswoman, snow archer woman, white swordswoman, swordswoman with cape, snow orb, winged ice spirit, ice fairy, centaur lancer, hornet, small ice thrower, ice mage with staff, robed sister, swordsman, white mech, blue tree creature, ice woman with torch
ice hound, cold flame woman, lady in blue robe, fox hound, ice rock golem, ice boar beast, dark dinosaur, ice swordsman, ice archer, white hedgehog beast, blue imp, blue imp, rock snowman, antler beast, ice lizard, white wolf, ice general, blue tree giant, shaman, ice spirit, white stag
polar bear, ice mermaid, white wyvern, raven warrior, tracker in white coat, yeti, ice sorcerer, blue cloak mage, white dog, monk with halo, gun mech, small hooded caster, lantern fish dragon, fire archer, golden crossbow, white tentacle wraith, ash tree creature, red and white knight, purple spirit, blue mage, stone owl statue
lizard, hound, warrior, blue beast, black hound, dark beast, saber tooth tiger, swamp hound, fire locust, snake woman, armored warrior, alchemist in red robe, blue conjurer, bone mage, gold beetle warrior, rock head thrower, winged robot, robot with orbs, grey totem, jackal mage, warrior with red claws
gunner, blue dancer, disc thrower, red rock elemental, prophet, minotaur with cleaver, fire mage, small white creature, small blue creature, robed scholar, horned swordsman, shell fish, ogre mage, priest with staff, scorpion beast, robot, blue crocodile, diamond golem, gravedigger, spirit dragon, brown dragon
black dragon, black mech, blue bear with fire, blue lion, beast with fire hands, fire kicker, ring spirit, gunslinger, warrior with ice fist, blue alien, blue lynx, ghost, crab, purple brute, gold knight with lantern, gold knight with shield, golden frog, skull golem, red crystal golem, bone golem, ice golem
moss golem, sandstone golem, iron golem with shield, stone golem, storm golem, black hole, bandit mage, imp with gold sword, fire hedgehog, red mech, mystic with rings, -, -, red and gold mage, green ogre, black swordsman, gold hydra, spiked fire mage, dark hammer warrior, energy golem, iron cannon golem
blue runner, warrior with blue cape, white steed, black steed, armadillo beast, three rabbits, white dragon, lizard, gold pirate robot, cat huntress, dark wildcat, peacock priest, blue crescent mage, horned bandit, lady with pink souls, piranha, green mech with cannon, blue mech, yellow mech, teal mech, red mech with sword
purple winged mech, blue beast, martial mage, red and gold mage, blue shaman, masked villager, blade dancer, fire warlock, naga, card girl, fire bow archer, bandit, bandit, bandit, bandit with shield, white-haired lady, thorn hunter, owl mage, pirate, green mantis, bandit archer
wind mage, monk with orbs, mage with blue harp, gold monk, warrior with two blades, knight with gold shield, hooded mage, twin blade warrior, red raptor mech, small portal, mirror mage, infinity ring, monk with gun, lava golem, red spiked beast, fire brute, sand worm, green crawler, blue crystal, dancing blades, ogre
bat dragon, blue spiked beast, red spiked beast, fire dragon, dark beetle, toothed eye worm, scorpion, tentacle monster, red winged ninja, mantis, blue beast with sword, sorcerer on pillar, golden dwarf, blue flame swordsman, dark throne spirit, fox with cape, blue oni, owl scholar, red insect warrior, mage with orbs, green wolf spirit
blue wolf spirit, red wolf spirit, purple wolf spirit, orange wolf spirit, party elf, -, -, -, -, knight with blue shield, prism mage, white shape, antelope, prophet monk, fire and ice phoenix, turtle brute, quartermaster, white tiger, spider golem, green knight, robot
white rock beast, cannon soldier, jester, ice tiger, imp with blade, water spirit, gold winged spirit, bird knight, white serpent, shadow wraith, big shadow wraith, giant shadow wraith, hooded servant, snake spirit, long dragon dog, blue mage, shadow swordsman, winged bird warrior, silver robot, wanderer with staff, horned shadow
warrior with cannon, white dragon, forest brute, ring fairy, flame dancer, ice dancer, fireball spirit, scribe with fire ring, pink flame spirit, golden unicorn, golden golem, pink bird beast, bird knight in ice armor, warrior with giant sword, axe exile, bull warrior, red-haired mage, winged robot, ogre with blue shield, scientist in cloak, blue bull
timekeeper with crystals, tombstone, villager with skull, villager with sword, villager with axe, villager, villager with shield, villager archer, villager archer, winged dragon warrior, winged fairy, warrior with pink blades, fire dragon, small green crocodile, scythe hunter, blue fire raptor, white lady with spider, goat, white centaur, armadillo, pink bird
blue wolf, runner with sword, runner with sword, runner with sword, boar, small robot, plant witch, monkey with staff, fire bird, red imp, festive imp, crane bird""".split("\n")

# what the effects show, by the last part of the file name
EFFECTS = dict(x.strip().split(" ", 1) for x in """abyssalscar small dark ring;
afterglow healing shield ring;
amplification green roots;
ancestralpact golden light burst;
animalslash animal slash;
aperionssurge growing tree;
arcaneheart red portal from the side;
artifactbreak ice breaking;
artifacthit crack;
attackplus two swords up;
aurorastears blue energy burst;
aurynnexus golden crest;
backstab red dagger flash;
beamfire white fire beam;
beamlaser white laser beam;
beamtesla white lightning beam;
bigfirehitspark big fire hit;
bladebreaker purple sword breaking;
bladestorm blade storm;
blast fire blast beam;
blaststarfire blue fire blast beam;
blindscorch blue comet;
blink blink slash;
blood-explosion blood explosion;
bloodground blood on the ground;
blueplasma-vertical blue plasma upright;
bluewatersplash blue water splash;
boneswarm swarm of bones;
bouldersphere boulder;
boundedlife green binding;
buff yellow buff;
carddraw card draw;
casterprojectile yellow projectile;
cataclysmicfault falling sand;
chainlightning chain lightning;
chromaticcold ice crystals;
circlelife golden dragon ring;
circleofdessication dark obelisk;
clawslash claw slash;
cleanse blue water rays;
collision sparks yellow;
collisionsparkgreen sparks green;
collisionsparkpurple sparks purple;
collisionsparkred sparks red;
consumingrebirth dark smoke ball;
cosmicflesh body of circuits;
crossslash-x cross slash large;
crossslash cross slash;
cryogenesis ice pillar;
curseofagony dark pool;
daemoniclure purple noose;
damagedecal yellow damage burst;
darkfiresacrifice dark fire face;
darkfiretransformation dark fire ball;
darkseed dark star explosion;
deathfire-crescendo purple skull;
deathplagueicon small purple skull;
deathstrikeseal red cobra seal;
decimate golden whirl;
defense defense;
disintegrate yellow disintegration;
distortion-hex-shield bubble of hexagons;
distortion-water-bubble water bubble;
divinebond golden tree;
dominatewill atom rings;
doom-2 purple mirror;
doom small doom sign;
drainmorale heart of circuits;
earthsphere-blue planet blue;
earthsphere-orange planet orange;
earthsphere planet green;
egg egg hatching;
eightgates-bluelotus fire pillar on blue lotus;
eightgates-purpleflame purple fire pillar;
eightgates-teallotus fire pillar on teal lotus;
electrical electric explosion;
electricsphere electric ball;
energyhaloground energy ring on the ground;
entropicdecay planet with clouds;
evolutionaryapex fireworks;
explosionblue blue explosion;
explosionblueelectrical electric explosion blue;
explosiongreenelectrical electric explosion green;
explosionorangesmoke orange smoke explosion;
explosionpurplesmoke purple smoke explosion;
explosionredelectrical electric explosion red;
explosionyellowelectrical electric explosion yellow;
f2 purple cross slash;
fairiefire-old fairy fire old;
fairiefire fairy fire;
firefallground burning ground;
fireimpact fire impact;
fireslash fire slash;
firetornado fire tornado;
flamesphere flame ball white;
flamingstampede flaming stampede;
flashfreeze flash freeze ice spikes;
flashreincarnation light disc;
fluid-card-shape-puff soft smoke puff large;
fluid-puff soft smoke puff;
fountainofyouth water fountain;
fractalreplication dark green egg;
frozen frozen in ice;
hailstoneprison ice dome;
hallowedground rune ring on the ground;
heal heal;
heavenlystrike heavenly light beam;
heavenseclipse eclipse;
hex hex lightning;
husk purple skull spirit;
impact-verticalring impact ring from the side;
impact impact;
impact2 impact with ring;
impactblue impact blue;
impactgreen impact green;
impactred impact red;
inmolation golden sphere;
innerfocus dark meditation;
ironshroud iron shroud;
killingedge burning blade;
kinectequilibrium green helix;
kinectsurge green sparkles;
kingsguard blue crystal crest;
koanofhorns red armor spirit;
lasting-judgment angel with wings;
lightninghitgreen lightning hit green;
lionheartblessing golden castle blessing;
manaburn green mana whirl;
manavortex golden flowers;
markofsolitude blue rune stone;
martyrdom-2 light beam fading;
martyrdom kneeling soldier;
mesmerize blue beam;
mindsteal green demon;
mistdragonseal blue dragon seal;
multislash-full many slashes;
multislash-intro many slashes start;
multislash-outro many slashes end;
naturalselection dna helix;
nethersummoning dark summoning;
neutral-riddle fiery banner;
obliterate dark particles ring;
onyxbearseal red bear seal;
overload horned mask;
perfectreflection breaking mirror hand;
phoenixfire phoenix fire;
plasma plasma blue;
primalmojo roots with green light;
psyonicstrike blue light ring;
radial-bluenoise blue glow;
rashascurse blue fire spirit;
redlightning red lightning;
redplasma-vertical red plasma upright;
ringswirl ring swirl;
riteundervault purple gate;
roar lion roar;
roots green roots spreading;
saberspineseal fire tiger seal;
sandportal-2 sand portal slow;
sandportal sand portal;
scionsfirstwish circuits one;
scionssecondwish circuits two;
scionsthirdwish circuits three;
searingchasm burning chasm;
seekingeye green ripple;
shadowcreep shadow spikes;
shadownova shadow nova;
shadowreflection shadow hand;
shadowspawn shadow spawn ring;
skyphalanx golden shields;
slashfrenzy green slash frenzy;
smoke smoke;
smoke2 smoke ring;
soulshatterpact purple jaws;
spellsword two golden swords;
spiraltechnique02 red whirlwind;
spiritofthewild flock of ice birds;
starsfury falling star;
stun snowflake;
summonlegendary summoning sign orange;
summonmythron summoning sign teal;
sunbloom sun flower;
swirl blue swirl;
teleport red teleport cloud;
teleportblueorb teleport ball blue;
teleportorangeorb teleport ball orange;
teleportpurpleorb teleport ball purple;
teleportrecall teleport beam yellow;
teleportrecall2 teleport beam wide blue;
teleportrecallblue teleport beam blue;
teleportrecallgreen teleport beam green;
teleportrecallred teleport beam red;
teleportrecallwhite teleport beam white;
teleportyelloworb teleport ball yellow;
tornadoswirl tornado;
tremor green tremor;
truestrike golden lance;
twilightreiki burning lanterns;
twinstrike-part2 red dragon slash left;
twinstrike red dragon slash right;
voidpulse void pulse;
vortexswirl vortex;
warbird ice war bird;
warsurge crossed swords;
whiteexplosion bright explosion;
winner winged star;
winterswake falling snow;
wraithlingfury dark winged spirit""".split(";"))


def words(s): return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("'", "")).strip("-")


def sheet(job):
    """One sheet with a row for each move, and its frame list."""
    at, name, out, speeds, moves = job; z = zipfile.ZipFile(at); flat = Image.open(io.BytesIO(z.read(name))).convert("RGBA"); listed = plistlib.loads(z.read(name[:-3] + "plist"))["frames"]
    rows, size = collections.defaultdict(list), [0, 0]
    for key in sorted(listed):
        f = listed[key]; n = lambda k: [int(float(v)) for v in re.findall(r"-?[\d.]+", f[k])]
        x, y, w, h = n("frame"); full = n("sourceSize"); off = n("offset"); turned = f["rotated"]
        cut = flat.crop((x, y, x + (h if turned else w), y + (w if turned else h)))
        if turned: cut = cut.transpose(Image.Transpose.ROTATE_90)
        cell = Image.new("RGBA", full); cell.paste(cut, ((full[0] - w) // 2 + off[0], (full[1] - h) // 2 - off[1])); size = [max(a, b) for a, b in zip(size, full)]
        start = re.sub(r"\d+\.png$", "", key); move = moves(start); rows[move].append((cell, speeds.get(start, .08)))
    rows = {m: r for m, r in rows.items() if any(c.getbbox() for c, _ in r)}
    if not rows: return 0, 0
    order = sorted(rows, key=lambda m: (ORDER.index(m) if m in ORDER else 99, m)); wide = max(map(len, rows.values())); w, h = size
    wide = min(wide, 8192 // w); tall = sum(-(-len(r) // wide) for r in rows.values()); picture = Image.new("RGBA", (wide * w, tall * h)); frames, tags, top = [], [], 0
    for move in order:
        tags.append({"name": move, "from": len(frames), "to": len(frames) + len(rows[move]) - 1, "direction": "forward"})
        for i, (cell, speed) in enumerate(rows[move]):
            r, c = top + i // wide, i % wide  # a move too long for one row goes on in the next
            picture.paste(cell, (c * w + (w - cell.width) // 2, r * h + (h - cell.height) // 2)); frames.append({"filename": f"{move} {i}", "frame": {"x": c * w, "y": r * h, "w": w, "h": h}, "duration": round(speed * 1000)})
        top += -(-len(rows[move]) // wide)
    out.parent.mkdir(parents=True, exist_ok=True); picture.save(out, optimize=True)
    out.with_suffix(".json").write_text(json.dumps({"frames": frames, "meta": {"image": out.name, "size": {"w": picture.width, "h": picture.height}, "frameTags": tags}}, separators=(",", ":")), "utf-8")
    return 1, len(frames)


class Moves:
    def __init__(self, stem, known): self.stem, self.known = stem, known
    def __call__(self, start):
        last = re.sub(r"[^a-z]+", " ", start.lower().removeprefix(self.stem.lower())).strip()
        for end, move in SAME:
            if re.search(f"(^| ){end}$", last): return move
        return re.sub(r"^fx (f )?", "", last) or self.known


def pack(folder, title, kind, about, tags, jobs):
    to = OUT / folder; to.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(6) as x: made = list(x.map(sheet, [(a, n, to / o, s, m) for a, n, o, s, m in jobs], chunksize=8))
    seen = set()
    for m, j in zip(made, jobs):
        if m[0] and ((same := hashlib.sha256((to / j[2]).read_bytes()).digest()) in seen or seen.add(same)): (to / j[2]).unlink(); (to / j[2]).with_suffix(".json").unlink(); made[jobs.index(j)] = (0, 0)
    n, f = sum(m[0] for m in made), sum(m[1] for m in made)
    (to / "pack.json").write_text(json.dumps({"title": title, "maker": "Counterplay Games", "page": PAGE, "license": "CC0", "kind": kind, "about": about.format(n=n, f=f), "tags": tags, "ai": "no", "changes": CHANGES}, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(folder, n, "sheets", f, "frames", len({str(j[2]) for j in jobs}) == len(jobs))


CHANGES = ["Every piece is one sheet with cells of one size and a row for each move, with a frame list that holds the game's own timing.", "Names that say what it shows."]

if __name__ == "__main__":
    at = Path(sys.argv[1]) / ZIP; which = sys.argv[2:] or ["fighters", "icons", "effects"]; z = zipfile.ZipFile(at); names = z.namelist(); R = names[0] + "app/resources/"
    code = z.read(names[0] + "app/data/resources.js").decode(); cards = json.loads(z.read(names[0] + "app/localization/locales/en/cards.json"))
    speeds = {p: float(d) for p, d in re.findall(r"framePrefix: '([^']+)', frameDelay: ([\d.]+)", code)}; file_of = dict(re.findall(r"(\w+): \{\s*name: '[^']+', img: 'resources/([^']+)'", code)); called = {}
    for f in names:
        if "/sdk/cards/factory/" in f and f.endswith(".coffee"):
            for block in re.split(r"\n\s*if \(?identifier (?:==|is)", z.read(f).decode())[1:]:
                n = re.search(r'card\.name = (?:i18next\.t\("cards\.(\w+)"\)|"([^"]+)")', block)
                for r in re.findall(r"RSX\.(\w+)\.name", block) if n else ():
                    if r in file_of: called.setdefault(file_of[r], cards.get(n[1]) if n[1] else n[2])
    def files(d): return [n for n in sorted(names) if n.startswith(R + d + "/") and n.endswith(".png") and "@" not in n and n[:-3] + "plist" in set_]
    set_ = set(names); used = collections.Counter()
    def once(path): used[path] += 1; return path + (f"-{used[path]}" if used[path] > 1 else "")
    if "fighters" in which:
        looks = [x.strip() for row in LOOKS for x in row.split(",")]; units = files("units"); assert len(units) == len(looks), (len(units), len(looks)); jobs = []
        for n, look in zip(units, looks):
            stem = n.split("/")[-1][:-4]; assert (look == "-") == bool(GUESTS.search(stem)), (stem, look)
            if look == "-": continue
            own = called.get("units/" + stem + ".png"); own = "" if not own or own == "Building" else words(own); look = words(look); look = "-".join(w for w in look.split("-") if w not in own.split("-")) if own else look
            look = re.sub(r"^(with|in|and|on)-|-(with|in|and|on)$", "", look); jobs.append((at, n, once(f"{GROUPS[stem.split('_')[0]]}/{'-'.join(filter(None, (own, look)))}") + ".png", speeds, Moves(stem, "idle")))
        pack("counterplay-games__duelyst-fighters", "Duelyst Fighters", "Characters and items", "{n} animated pixel fighters and creatures from the strategy game Duelyst, seen from the side: knights, ninjas, demons, dinosaurs, golems, dragons and mechs that idle, run, attack, get hit and die, {f} frames in all.",
             ["pixel art", "animated", "character", "side view", "fantasy", "monster", "knight", "ninja", "demon", "dragon", "dinosaur", "golem", "robot", "mage", "warrior", "strategy", "card game", "enemy", "boss", "sprite sheet"], jobs)
    if "icons" in which:
        jobs = []
        for n in files("icons"):
            stem = n.split("/")[-1][:-4]; own = called.get("icons/" + stem + ".png"); group = "relics" if stem.startswith("artifact") else "hero spells" if stem.startswith(("generalspell", "bossspell")) else "spells"
            jobs.append((at, n, once(f"{group}/{words(own or re.sub(r'^(icon|artifact|generalspell|bossspell|boss)_|(f[1-6]|neutral)_', '', stem))}") + ".png", speeds, Moves(stem, "idle")))
        pack("counterplay-games__duelyst-spell-icons", "Duelyst Spell Icons", "Icons and interface", "{n} animated pixel icons for spells and magic items from the strategy game Duelyst: fire, ice, light, shadow, nature, weapons and armor, most with a calm loop and a livelier one for when it is picked.",
             ["pixel art", "icon", "spell", "skill", "ability", "magic", "animated", "fantasy", "rpg", "card game", "artifact", "item", "weapon", "armor", "fire", "ice", "sprite sheet"], jobs)
    if "effects" in which:
        jobs = []
        for n in files("fx"):
            stem = n.split("/")[-1][:-4]; own = once(words(re.sub(r"^(f\d_)?(fx_)?(f\d_)?(bbs_)?", "", stem)) or stem); jobs.append((at, n, words(EFFECTS[own]) + ".png", speeds, Moves(stem, "play")))
        pack("counterplay-games__duelyst-effects", "Duelyst Effects", "Effects", "{n} animated pixel effects from the strategy game Duelyst: explosions, slashes, beams, lightning, fire, ice, portals, shields, smoke and big summoning signs.",
             ["pixel art", "effect", "vfx", "animated", "explosion", "slash", "magic", "spell", "lightning", "fire", "ice", "portal", "smoke", "impact", "beam", "sprite sheet"], jobs)

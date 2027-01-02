"""Makes the packs of game-icons.net from its GitHub repo (game-icons/icons): the black square behind each icon goes, a .png is drawn, and names that borrow from a game, film or brand become plain ones.
Run: uv run --with pillow,resvg-py python -X utf8 scripts/github/game_icons.py <folder of the repo>"""
import io, json, re, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
PAGE, LAW = "https://game-icons.net", "https://creativecommons.org/licenses/by/3.0/"
# They show the character, thing or logo itself, so another name doesn't help.
OUT = set("""lorc/sheikah-eye lorc/dragon-balls delapouite/bat-leth delapouite/bat-mask delapouite/bullet-bill delapouite/companion-cube delapouite/death-star delapouite/fire-flower delapouite/jason-mask
delapouite/king-ju-mask delapouite/klingon delapouite/koholint-egg delapouite/magnet-man delapouite/metroid delapouite/mighty-boosh delapouite/millenium-key delapouite/morph-ball delapouite/otamatone delapouite/overlord-helm
delapouite/pick-of-destiny delapouite/quick-man delapouite/saiyan-suit delapouite/samus-helmet delapouite/snitch-quidditch-ball delapouite/spider-mask delapouite/star-gate delapouite/thwomp delapouite/triforce
delapouite/walking-scout delapouite/zat-gun badges/blank""".split())
NAMES = dict(x.split("=") for x in """lorc/bird-twitter=chirping-bird lorc/dig-dug=pickaxe-and-shovel lorc/pokecog=ball-cog lorc/staryu=faceted-star lorc/super-mushroom=dotted-mushroom lorc/tron-arrow=zigzag-ribbon-arrow
lorc/ubisoft-sun=spiral-sun lorc/harry-potter-skull=skull-with-lightning-scar lorc/james-bond-aperture=swirl-aperture lorc/rapidshare-arrow=swoosh-arrow lorc/diablo-skull=demon-skull lorc/death-note=skull-over-book
lorc/deathcab=skull-mushroom lorc/wolverine-claws=hand-with-long-claws lorc/bolter-gun=heavy-bolt-gun lorc/double-dragon=two-dragon-heads lorc/spoutnik=sputnik-satellite lorc/aubergine=eggplant-aubergine lorc/saphir=sapphire
lorc/miracle-medecine=miracle-medicine lorc/spoted-flower=spotted-flower lorc/stalagtite=stalactite lorc/octogonal-eye=octagonal-eye lorc/parmecia=paramecium
delapouite/wolverine-claws=crossed-claw-marks delapouite/boulder-dash=boulder-chase delapouite/deku-tree=tree-with-a-face delapouite/hobbit-door=round-door delapouite/hobbit-dwelling=round-door-hill-house
delapouite/light-sabers=crossed-energy-swords delapouite/rupee=long-hexagon-gem delapouite/sonic-shoes=speed-shoes delapouite/spock-hand=split-finger-salute delapouite/van-damme-split=splits-between-tables
delapouite/warp-pipe=wide-pipe delapouite/moncler-jacket=puffer-jacket delapouite/converse-shoe=high-top-shoe delapouite/cadillac-helm=wide-brim-helmet delapouite/kenku-head=hooded-bird-head
delapouite/cigale=cicada delapouite/coliseum=colosseum delapouite/raddish=radish delapouite/sushis=sushi delapouite/rolling-dices=rolling-dice pierre-leducq/shooner-sailboat=schooner-sailboat""".split())
# The site only numbers them; named here after what each one looks like.
ABSTRACT = """butterfly-wings half-sun-disc rocket-totem three-towers folded-gem two-orbs-over-waves star-of-stars horned-sun three-prongs sun-wheel corner-flowers
circuit-key spiked-rings swirling-pair ray-cross cog-with-gem two-combs three-capsules sun-mask four-loop-knot round-hatch twin-towers
lotus-eye swirl-in-square eye-in-stone diamond-of-dots split-crescent beast-maw three-dots-and-bars quartered-disc four-fans barrel-on-wheels beetle-shell
heart-knot stone-face crossed-ring two-eyes-in-shell framed-diamond target-ring six-pin-knot flame-lotus square-maze drum-hourglass gear-lantern
slotted-disc angry-mask star-mandala crystal-visor triangle-grid nine-squares s-of-two-rods ribbed-spine eight-hook-star arch-with-target three-seeds
bell-with-eye broken-face battlement-maze z-with-ring split-ring thorn-flower split-shield chained-blocks tilted-pill crossed-horns calendar-wheel
four-notch-nut two-bowls-and-bar dotted-ring flowing-waves plug-with-rings column-and-accordion round-door four-arm-cross three-pods flower-wheel four-moons
star-wheel fan-shell square-in-frame mushroom-with-dots striped-planet ray-gate dish-antenna cicada eight-petal-flower framed-hourglass crystal-gate
laced-rings gear-block double-gear-disc s-maze-with-dots pipe-crossroads shell-of-rays cog-with-drop scallop-on-star peacock-feather woven-knot smiling-cog
flask-in-pentagon eye-under-arch woven-square four-slot-wheel key-in-ring three-slits circuit-lock sunrise-star lens-in-square quartered-target two-hourglass-halves
ring-of-orbs tile-with-flower six-cells four-books moon-temple moon-in-shell tram gauge-ring four-leaf-web person-at-table eye-in-capsule""".split()
NAMES |= {f"viscious-speed/abstract-{i:03}": x for i, x in enumerate(ABSTRACT, 1)}
WHO = {"lorc": "Lorc", "delapouite": "Delapouite", "skoll": "Skoll", "sbed": "Sbed", "caro-asercion": "Caro Asercion", "andymeneely": "Andy Meneely", "aussiesim": "Aussiesim", "carl-olsen": "Carl Olsen", "cathelineau": "Cathelineau", "catsu": "Catsu",
       "darkzaitzev": "DarkZaitzev", "faithtoken": "Faithtoken", "felbrigg": "Felbrigg", "generalace135": "GeneralAce135", "guard13007": "Guard13007", "heavenly-dog": "HeavenlyDog", "irongamer": "Irongamer", "john-colburn": "John Colburn",
       "john-redman": "John Redman", "kier-heyl": "Kier Heyl", "lord-berandas": "Lord Berandas", "lucasms": "Lucas", "pepijn-poolman": "Pepijn Poolman", "pierre-leducq": "Pierre Leducq", "priorblue": "PriorBlue", "quoting": "Quoting",
       "rihlsul": "Rihlsul", "seregacthtuf": "SeregaCthtuf", "sparker": "Sparker", "spencerdub": "SpencerDub", "starseeker": "Starseeker", "willdabeast": "Willdabeast", "zajkonur": "Zajkonur"}
ONE = {  # pack: (folders, title, about, tags)
    "lorc__game-icons": (["lorc"], "Game Icons by Lorc", "{n} white icons for skills, spells, items and monsters: swords, axes, arrows, shields, fire, ice, lightning, potions, skulls, dragons, claws, wounds, auras, gems, tools, plants and animals. Drawn for role-playing games, and good at any size.",
                         "icon icons spell skill ability item weapon sword shield potion skull magic fantasy rpg monster inventory hud ui vector 2d"),
    "delapouite__game-icons": (["delapouite", "badges"], "Game Icons by Delapouite", "{n} white icons for nearly everything: weapons, armor, food, animals, people, buildings, vehicles, sports, dice, cards, board games, countries, landmarks, nature, tools and menu signs. 58 of them are round badges.",
                               "icon icons item food animal building vehicle sport dice board-game map country armor weapon menu inventory hud ui vector 2d"),
    "skoll__game-icons": (["skoll"], "Game Icons by Skoll", "{n} white icons, many of them about war and survival: pistols, rifles, grenades, knives, helmets, tanks and planes of the world wars, and also chess pieces, dice, card suits, zombies, animals and gems.",
                          "icon icons gun pistol rifle weapon grenade ww2 war military tank helmet chess dice survival inventory hud ui vector 2d"),
    "sbed__game-icons": (["sbed"], "Game Icons by Sbed", "{n} white icons for a science fiction shooter: blaster, chaingun, flamer, laser gun, grenade, medical pack, ammo box, jet pack, turret, reactor, acid, lava, hive, egg pod, health up and down, and ways to die.",
                         "icon icons shooter sci-fi weapon blaster ammo medkit health turret alien hive pickup hud ui vector 2d"),
    "caro-asercion__game-icons": (["caro-asercion"], "Game Icons by Caro Asercion", "{n} white icons: all 22 big tarot cards, animals such as axolotl, pangolin and capybara, instruments from accordion to tuba, food, kitchen and workshop things, paper bags and folded paper, a clock tower and a water mill.",
                                  "icon icons tarot card animal instrument music food kitchen cozy household item inventory hud ui vector 2d")}
WHITE = "The black square behind each icon is gone, so it is white on see-through: an engine can tint it in any color."
DRAWN = "Each icon is there twice: as .svg, and as a .png of 256 pixels that we drew from it."
BACK = '<path d="M0 0h512v512H0z"/>'

def draw(job):
    import resvg_py
    from PIL import Image
    src, folder, rel = job; s = src.read_text("utf-8")
    if "<circle" in s:  # a badge: a black disc with a white ring. The disc goes, the ring and the sign stay
        new = s.replace('<circle cx="128" cy="128" r="128"/>', "", 1).replace('<circle stroke="#fff"', '<circle fill="none" stroke="#fff"', 1)
    else: new = s.replace(BACK, "", 1)
    assert new != s and 'fill="#fff"' in new, src
    svg, png = folder / "svg" / f"{rel}.svg", folder / "png" / f"{rel}.png"
    for f in (svg, png): f.parent.mkdir(parents=True, exist_ok=True)
    svg.write_text(new.strip() + "\n", "utf-8", newline="\n")
    im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=new, width=256)))).convert("RGBA"); a = im.getchannel("A")
    white = Image.new("L", im.size, 255); im = Image.merge("LA", (white, a)); im.save(png, optimize=True)  # white to the very edge, so a tint leaves no dark rim
    return rel, sum(a.histogram()[128:]) / 65536

def pack(ex, repo, name, folders, title, maker, license, about, tags, credit, asks, more=(), nest=False, named_by=""):
    out = ROOT / "clean" / name; shutil.rmtree(out, ignore_errors=True); jobs, gone, named = [], 0, 0
    for d in folders:
        for f in sorted((repo / d).glob("*.svg")):
            key = f"{d}/{f.stem}"
            if key in OUT: gone += key != "badges/blank"; continue
            new = NAMES.get(key, f.stem); named += new != f.stem
            jobs.append((f, out, ("round badges/" if d == "badges" else f"{d}/" if nest else "") + new))
    assert len({r for *_, r in jobs}) == len(jobs)
    done = list(ex.map(draw, jobs, chunksize=40)); thin = [r for r, x in done if x < .03 or x > .9]
    changes = [WHITE, DRAWN, *more]
    if gone: changes.append(f"Left out: {gone} icons that show a character, a thing or a sign from a known game, film or brand.")
    if named: changes.append(named_by or f"{named} icons have a plainer name than on the site: they borrowed one from a game, film or brand, or had a slip in it.")
    card = {"title": title, "maker": maker, "page": PAGE, "license": license} | ({"credit": credit} if credit else {}) | {"kind": "Icons and interface", "about": about.format(n=len(jobs)), "tags": tags.split(), "asks": asks, "ai": "The maker doesn't mention AI", "changes": changes}
    (out / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n"); (out / "from the maker").mkdir()
    (out / "from the maker" / "license of game-icons.txt").write_bytes((repo / "license.txt").read_bytes())
    print(name, len(jobs), "icons,", gone, "left out,", named, "renamed; nearly empty or full:", thin)

if __name__ == "__main__":
    repo = Path(sys.argv[1]).resolve(); every = {f"{f.parent.name}/{f.stem}" for f in repo.glob("*/*.svg")}; assert not (OUT | set(NAMES)) - every, (OUT | set(NAMES)) - every
    line = "Icons made by {} from https://game-icons.net, changed by Rare Works"; need = "Credit is needed: use the line above."
    with ProcessPoolExecutor(6) as ex:
        for name, (folders, title, about, tags) in ONE.items(): pack(ex, repo, name, folders, title, WHO[folders[0]], "CC-BY 3.0", about, tags, line.format(WHO[folders[0]]), need)
        rest = sorted((d for d in WHO if not any(d in x[0] for x in ONE.values())), key=str.lower); names = [WHO[d] for d in rest]
        pack(ex, repo, "game-icons__more-artists", [*rest, "various-artists"], f"Game Icons by {len(rest)} More Artists", "Artists of game-icons.net", "CC-BY 3.0",
             "{n} white icons, a folder for each artist: a deck of 52 playing cards, ninja and shuriken, helmets, battleships, sailboats, biplane, bunker and field gun, battery levels, clothes, rock, paper and scissors, dwarf and elf heads, and melee moves.",
             "icon icons playing-cards ninja ship helmet battery clothes weapon armor fantasy item inventory hud ui vector 2d", line.format(", ".join(names[:-1]) + " and " + names[-1]),
             "Credit is needed: use the line above. Do you use icons of only a few of them? Then name just those; the folder says whose it is.", ["Each artist has a folder. The two in various-artists are in the public domain."], True)
        pack(ex, repo, "viscious-speed__abstract-symbols", ["viscious-speed", "zeromancer"], "Abstract Symbols and Two Hearts", "Viscious Speed and Zeromancer", "CC0",
             "{n} white icons: 121 abstract symbols by Viscious Speed, such as suns, flowers, eyes, wheels, mazes, masks and knots, for runes, spells, factions or buttons, and two hearts with a plus and a minus by Zeromancer.",
             "icon icons abstract symbol rune emblem faction spell sigil ornament heart health hud ui vector 2d", "", "Credit isn't needed.",
             named_by="The 121 symbols had only numbers. Each has a name now that says what it looks like.")

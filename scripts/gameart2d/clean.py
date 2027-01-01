"""GameArt2D's free art (https://www.gameart2d.com/freebies.html, CC0), one pack for each download. Copies the PNG and SVG files, gives numbered tiles a name,
cuts the sheets of buttons and windows into single pictures with a name, and writes pack.json in our own words.
Run: uv run --with pillow,numpy,scipy python -X utf8 clean.py <folder with the unpacked downloads, each in its own folder named as in PACKS>"""
import json, re, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
CLEAN = Path(__file__).resolve().parent.parent.parent / "clean"
SIDE = "2d cartoon side-scroller platformer character animated frames".split()
TILES = "2d cartoon platformer side-scroller tileset background props".split()
UI = "2d ui interface buttons icons cartoon".split()
MENU = "play back up down menu trophy pause right left arrow-up arrow-down gamepad upload download question exit save music sound like podium"
REST = "home info user users trash shop levels plus minus refresh settings close check award restart horizontal vertical"
# the colors a button comes in, and the icons of each column on the sheet, from top to bottom; "-" is a company's logo and isn't cut out. FOOT: a last row below the columns
BUTTONS = {
    "bubblebuttons": ("normal hover click locked", ["play back down menu trophy pause right left arrow-up arrow-down", "upload download question exit save music sound like podium share", "info user users trash shop levels plus minus refresh settings", "home close check award restart horizontal vertical - - -"]),
    "button": ("red yellow", ["play back up down menu trophy pause", "home info user users trash shop levels", "right left arrow-up arrow-down gamepad upload download", "plus minus refresh settings close check award", "exit save music sound like podium question", "- - - share horizontal vertical restart"]),
    "freegamebutton": ("normal hover click locked", [MENU, REST + " keyboard - - -"]),
    "medievalbutton": ("normal click locked", [MENU, REST + " share - - -"]),
    "freefantasygui": ("normal hover click locked", [MENU + " settings", "home info user users trash shop levels plus minus refresh close check award restart horizontal vertical list columns share - - -"]),
    "freegui": ("normal hover click locked", ["play back up down menu trophy pause right left", "home info user users trash shop levels plus minus", "arrow-up arrow-down gamepad upload download question exit save music sound like podium mail", "refresh settings close check award restart - - - share horizontal vertical"]),
}
FOOT = {"bubblebuttons": ["gamepad normal", "gamepad hover", "gamepad click", "gamepad locked"], "freegamebutton": ["lock"]}
# the other pieces, by their number from top to bottom and left to right
WINDOWS = {
    "freefantasygui": ("png/Windows.png", {0: "banner large", 1: "sample level select", 2: "window wide with banner", 3: "window wide", 4: "button bar large", 5: "banner small", 6: "banner medium", 7: "sample pause menu", 8: "window tall with banner", 9: "window tall",
        10: "sample warning", 11: "message with banner", 12: "message", 13: "rays", 14: "crown large", 15: "banner level complete", 16: "sample level complete", 17: "level complete with title", 18: "level complete", 19: "window square", 20: "star slot left", 21: "star slot middle",
        22: "star slot right", 23: "text slot", 24: "icon health", 25: "icon shield", 26: "icon energy", 27: "icon crown", 29: "button bar small", 30: "icon coin", 31: "icon gem", 32: "icon star", 33: "banner upgrades", 34: "sample coins", 35: "sample gems",
        36: "counter icon left", 37: "counter icon right", 38: "health bar full", 39: "shield bar full", 40: "sample upgrades", 41: "upgrades with banner", 42: "window upgrades", 43: "list slot", 44: "energy bar full", 45: "health bar empty", 46: "shield bar empty", 47: "bar fill pink", 48: "bar fill white",
        49: "bar fill blue", 50: "energy bar empty", 51: "bar icon left", 52: "bar icon right", 53: "counter coins", 54: "counter gems"}),
    "freegui": ("png/Window.png", {2: "ribbon large", 3: "sample level select", 4: "window wide with ribbon", 5: "window wide", 6: "panel wide", 8: "ribbon small", 9: "slot wide", 10: "sample pause menu", 11: "window tall with ribbon", 12: "window tall", 13: "panel tall", 14: "slot tall", 15: "slot message",
        17: "ribbon message", 18: "sample message", 19: "message with ribbon", 20: "message", 21: "panel message", 23: "ribbon upgrades", 25: "sample upgrades", 26: "upgrades with ribbon", 27: "window upgrades", 28: "panel upgrades", 29: "slot upgrades", 33: "sample money", 34: "counter money small",
        35: "sample stars", 36: "ribbon level complete", 41: "counter money", 42: "counter stars", 43: "slot money", 44: "counter", 45: "slot stars", 46: "sample level complete", 47: "level complete with ribbon", 48: "level complete", 49: "panel level complete", 50: "slot small", 51: "health bar full", 52: "bar empty", 53: "shield bar full",
        54: "bar panel", 55: "bar slot", 56: "health bar empty", 57: "star left", 58: "star middle", 59: "star right", 60: "icon health", 61: "icon shield", 62: "icon star", 63: "icon money", 64: "bar fill pink", 65: "shield bar empty", 66: "bar fill white"}),
}
PACKS = {  # download: (folder, title, page, kind, about, tags)
    "adventure_girl": ("adventurer-girl", "Adventurer Girl", "adventurer-girl---free-sprites", "Characters and items", "A tomb-raiding girl in a brown hat, seen from the side: stands, runs, jumps, slides, strikes, shoots and falls down.", SIDE + ["girl", "adventure"]),
    "templerun": ("temple-run", "Temple Run", "temple-run---free-sprites", "Characters and items", "An explorer in a brown hat and jacket, seen from the side: stands, runs, jumps, slides and falls down.", SIDE + ["adventure", "runner"]),
    "catndog": ("cat-and-dog", "Cat and Dog", "cat-and-dog-free-sprites", "Characters and items", "A gray cat and an orange dog on two legs, seen from the side: each stands, walks, runs, jumps, falls, slides, gets hurt and faints.", SIDE + ["cat", "dog", "animals", "cute"]),
    "cutegirlfiles": ("cute-girl", "Cute Girl", "cute-girl-free-sprites", "Characters and items", "A girl with long red hair in soft flat colors, seen from the side: stands, walks, runs, jumps and falls down.", SIDE + ["girl", "cute", "flat"]),
    "flatboy": ("the-boy", "The Boy", "the-boy---free-sprites", "Characters and items", "A boy in a blue cap and shirt in soft flat colors, seen from the side: stands, walks, runs, jumps and falls down.", SIDE + ["boy", "cute", "flat"]),
    "freedinosprite": ("cute-dinosaur", "Cute Dinosaur", "free-dino-sprites", "Characters and items", "A little green dinosaur, seen from the side: stands, walks, runs, jumps and falls down.", SIDE + ["dinosaur", "cute", "animals"]),
    "jackfree": ("jack-o-lantern", "Jack o' Lantern", "jack-o-lantern-free-sprites", "Characters and items", "A boy with a big pumpkin for a head, seen from the side: stands, walks, runs, jumps, slides and falls down.", SIDE + ["halloween", "pumpkin", "cute"]),
    "freeknight": ("the-knight", "The Knight", "the-knight-free-sprites", "Characters and items", "A small knight with a big plumed helmet, sword and shield, seen from the side: stands, walks, runs, jumps, attacks, attacks in the air and falls down.", SIDE + ["knight", "fantasy", "medieval"]),
    "ninjaadventurenew": ("ninja-boy", "Ninja Adventure: Ninja Boy", "ninja-adventure---free-sprites", "Characters and items", "A ninja in dark purple, seen from the side: runs, jumps, slides, climbs, glides, strikes and throws his kunai, also in the air, and falls down. The kunai is a picture too.", SIDE + ["ninja", "japan"]),
    "ninjagirlnew": ("ninja-girl", "Ninja Girl", "ninja-girl---free-sprites", "Characters and items", "A ninja girl in red and brown, seen from the side: runs, jumps, slides, climbs, glides, strikes and throws her kunai, also in the air, and falls down. The kunai is a picture too.", SIDE + ["ninja", "japan", "girl"]),
    "redhatboy": ("red-hat-boy", "Red Hat Boy", "red-hat-boy-free-sprites", "Characters and items", "A boy in a big red cap and blue overalls, seen from the side: stands, runs, jumps, slides, gets hurt and falls down.", SIDE + ["boy", "cute"]),
    "santasprites": ("santa-claus", "Santa Claus", "santa-claus-free-sprites", "Characters and items", "Santa Claus with a long white beard, seen from the side: stands, walks, runs, jumps, slides and falls down.", SIDE + ["christmas", "santa", "winter"]),
    "robotfree": ("the-robot", "The Robot", "the-robot---free-sprites", "Characters and items", "A yellow robot with a blade and a gun, seen from the side: runs, jumps, slides, strikes and shoots, also on the move, and falls down. With its bullet and muzzle flash.", SIDE + ["robot", "sci-fi"]),
    "zombiefiles": ("the-zombies", "The Zombies", "the-zombies-free-sprites", "Characters and items", "A zombie boy and a zombie girl, seen from the side: each stands, walks, attacks and falls down.", SIDE + ["zombie", "halloween", "horror", "monsters"]),
    "free_plane_sprite": ("plane", "Plane", "free-plane-sprite", "Characters and items", "A chubby green plane with a pilot that flies, shoots and crashes, with its bullets and a sky to fly in.", "2d cartoon plane shooter side-scroller animated frames sky".split()),
    "hillclimb": ("hill-climb-cars", "Hill Climb Cars", "hill-climb-racing---free-car-sprites", "Characters and items", "Three cars in parts, for a game with real physics: a red car with a girl, a wooden orc wagon and a blue monster truck. Body, wheels and the driver's head are separate.", "2d cartoon cars vehicles racing physics hill-climb orc truck".split()),
    "jelly": ("jelly-squash", "Jelly Squash", "jelly-squash-free-sprites", "Characters and items", "Jellies in six colors and six faces to put on them, for a match-three or puzzle game, with a plain background.", "2d cartoon match-three puzzle jelly cute faces".split()),
    "freetileset": ("platformer-tileset", "Free Platformer Tileset", "free-platformer-game-tileset", "Tilesets and backgrounds", "Grass and earth tiles of 128 pixels with water, bushes, trees, mushrooms, signs, a crate and a background of green hills.", TILES + ["grass", "forest", "nature"]),
    "wintertileset": ("winter-tileset", "Free Winter Platformer Tileset", "winter-platformer-game-tileset", "Tilesets and backgrounds", "Snowy tiles of 128 pixels with icy water, trees, an igloo, a snowman, crystals, signs and a winter background.", TILES + ["winter", "snow", "christmas"]),
    "deserttileset": ("desert-tileset", "Free Desert Platformer Tileset", "free-desert-platformer-tileset", "Tilesets and backgrounds", "Sandy tiles of 128 pixels with cacti, dry grass, stones, a skeleton, signs, a crate and a desert background.", TILES + ["desert", "sand", "western"]),
    "freescifiplatform": ("sci-fi-tileset", "Free Sci-fi Platformer Tileset", "free-sci-fi-platformer-tileset", "Tilesets and backgrounds", "Metal tiles of 128 pixels with acid, spikes, fences, wall panels, a saw, switches, barrels and doors that are open, closed and locked.", TILES + ["sci-fi", "metal", "factory"]),
    "graveyardtilesetnew": ("graveyard-tileset", "Free Graveyard Platformer Tileset", "free-graveyard-platformer-tileset", "Tilesets and backgrounds", "Dark earth tiles of 128 pixels with bones, tombstones, dead bushes, a bare tree, signs, a crate and a night background.", TILES + ["graveyard", "halloween", "horror"]),
    "freefantasygui": ("fantasy-gui", "Free Fantasy Game GUI", "free-fantasy-game-gui", "Icons and interface", "An interface in wood, leather and parchment: windows, banners, bars for health and energy, coins and gems, and green buttons with over 35 icons, each normal, hovered, clicked and locked.", UI + ["fantasy", "medieval", "windows", "rpg"]),
    "freegui": ("casual-gui", "Free Casual Game GUI", "free-game-gui", "Icons and interface", "A cheerful interface in cream and red: windows with ribbons, slots, bars and stars, a pink background, and glossy square buttons with 40 icons, each normal, hovered, clicked and locked.", UI + ["casual", "cute", "windows", "puzzle"]),
    "bubblebuttons": ("bubble-buttons", "Free Bubble Game Button Pack", "free-bubble-game-button-pack", "Icons and interface", "Round glossy buttons like bubbles with 38 icons, each normal (red), hovered (green), clicked (yellow) and locked (gray), and long ones to write on.", UI + ["casual", "glossy", "round"]),
    "freegamebutton": ("soft-round-buttons", "Free Casual Game Button Pack", "free-casual-game-button-pack", "Icons and interface", "Round soft buttons with 39 icons, each normal (light blue), hovered (green), clicked (yellow) and locked (gray), and long ones to write on.", UI + ["casual", "round", "soft"]),
    "medievalbutton": ("medieval-buttons", "Free Medieval Game Button Pack", "free-medieval-game-button-pack", "Icons and interface", "Round buttons of dark wood with metal rims and 39 icons, each normal, clicked (glowing) and locked, and long ones to write on.", UI + ["fantasy", "medieval", "wood"]),
    "button": ("striped-buttons", "Free Game Button Pack", "free-button-pack", "Icons and interface", "Round striped buttons with 39 icons, each in red and in yellow.", UI + ["casual", "round", "striped"]),
    "freecandybuttons": ("candy-buttons", "Free Candy Buttons", "free-candy-buttons", "Icons and interface", "Square buttons like shiny candy in four colors, with over 40 icons, and blank ones to write on.", UI + ["casual", "candy", "cute", "glossy"]),
}

def boxes(image, small):
    """Every loose piece on a sheet, from top to bottom and left to right."""
    a = np.asarray(image)[..., 3] > 8; found = []
    for s in ndimage.find_objects(ndimage.label(ndimage.binary_dilation(a[::4, ::4]), np.ones((3, 3)))[0]):
        y, x = s[0].start * 4, s[1].start * 4; ys, xs = np.nonzero(a[y:s[0].stop * 4, x:s[1].stop * 4])
        if len(ys) and min(np.ptp(ys), np.ptp(xs)) + 1 >= small: found.append(tuple(int(n) for n in (x + xs.min(), y + ys.min(), x + xs.max() + 1, y + ys.max() + 1)))
    rows = []
    for b in sorted(found, key=lambda b: (b[1] + b[3]) / 2):
        if rows and abs((b[1] + b[3]) / 2 - np.mean([(r[1] + r[3]) / 2 for r in rows[-1]])) < (b[3] - b[1]) * .35: rows[-1].append(b)
        else: rows.append([b])
    return [b for r in rows for b in sorted(r)]

def buttons(sheet, name, out):
    states, columns = BUTTONS[name]; states = states.split(); image = Image.open(sheet).convert("RGBA"); every = boxes(image, 60)
    long = [b for b in every if b[2] - b[0] > 1.7 * (b[3] - b[1])]; square = [b for b in every if b not in long]
    foot = sorted(sorted(square, key=lambda b: b[1])[len(square) - len(FOOT.get(name, [])):]); square = [b for b in square if b not in foot]
    groups = []  # buttons above each other
    for b in sorted(square, key=lambda b: b[0] + b[2]):
        if groups and (b[0] + b[2]) / 2 - np.mean([(g[0] + g[2]) / 2 for g in groups[-1]]) < (b[2] - b[0]) * .3: groups[-1].append(b)
        else: groups.append([b])
    def save(box, what): out.mkdir(parents=True, exist_ok=True); f = out / f"{what}.png"; assert not f.exists(), f; image.crop(box).save(f, optimize=True)
    want = [c.split() for c in columns]; grid = [g for g in groups if len(g) > 2]; pick = {}
    for c in want:
        for s in states:  # the next column of the sheet; what stands higher than it belongs to the blanks
            g = sorted(grid.pop(0), key=lambda b: b[1]); pick |= {b: (icon, s) for b, icon in zip(g[-len(c):], c)}
    left = sorted([b for b in square if b not in pick], key=lambda b: (round(b[1] / 150), b[0]))
    for b, what in zip(foot, FOOT.get(name, [])): save(b, what)
    for b, (icon, s) in pick.items():
        if icon != "-": save(b, f"{icon} {s}")
    for i, b in enumerate(sorted(long, key=lambda b: (round(b[1] / 100), b[0]))): save(b, ("text " if i < len(states) else "long blank ") + states[i % len(states)])
    for b, s in zip(left, [*states, "lock"]): save(b, f"blank {s}" if s != "lock" else "lock")
    return len(pick), len(long), len(left)

def one(job):
    name, src = job; folder, title, page, kind, about, tags = PACKS[name]; out = CLEAN / f"gameart2d__{folder}"; shutil.rmtree(out, ignore_errors=True); did = ""
    for f in sorted((src / name).rglob("*")):
        if f.suffix.lower() not in (".png", ".svg") or "dragonbones" in f.as_posix().lower() or {"db", "spriter"} & set(f.relative_to(src / name).parts) or "__MACOSX" in f.as_posix(): continue
        rel = [p for p in f.relative_to(src / name).parts if p.lower() not in ("png", "svg", "templerun")]
        if re.fullmatch(r"\d+", f.stem): rel[-1] = f"Tile {f.name}"
        if f.suffix == ".svg": rel = ["vector", rel[-1]]
        t = out / Path(*rel); t.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, t)
        if name in BUTTONS and f.name == "Button.png": did = buttons(f, name, out / "buttons")
    changes = ["Only the PNG and SVG files are here. The files for CorelDRAW, Illustrator, Spriter and DragonBones are on the maker's page."]
    if name in BUTTONS: changes.append("The buttons were on one big sheet. Each is its own picture now, too, named after its icon; the sheet is still there. The logos of Facebook, Twitter and Google+ weren't cut out.")
    if name in WINDOWS:
        sheet, pieces = WINDOWS[name]; image = Image.open(src / name / sheet).convert("RGBA"); every = boxes(image, 24); (out / "windows").mkdir()
        for i, what in pieces.items(): image.crop(every[i]).save(out / "windows" / f"{what}.png", optimize=True)
        changes.append("The windows and their parts were cut out of their sheet the same way.")
    if name in ("freetileset", "wintertileset", "deserttileset"): changes.append("The tiles had only a number for a name; now they are called Tile 1, Tile 2 and so on.")
    card = {"title": title, "maker": "Zuhria Alfitra (pzUH), GameArt2D", "page": f"https://www.gameart2d.com/{page}.html", "license": "CC0", "kind": kind, "about": about, "tags": tags,
            "asks": "Credit isn't needed, but a link to GameArt2D.com is welcome. The maker sells more art in the same style there.", "ai": "No generative AI" if name not in ("hillclimb", "redhatboy") else "The maker's page doesn't mention AI", "changes": changes}
    (out / "pack.json").write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", "utf-8")
    return out.name, sum(1 for f in out.rglob("*") if f.is_file()), did

if __name__ == "__main__":
    with ProcessPoolExecutor(6) as pool:
        for r in pool.map(one, [(n, Path(sys.argv[1]).resolve()) for n in PACKS if (Path(sys.argv[1]) / n).exists()]): print(*r)

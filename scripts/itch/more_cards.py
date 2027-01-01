"""Last step of the second round: a pack.json for each pack, in our own words. "ai" is what the pack's page says. Run: python more_cards.py"""
import json
from pathlib import Path

CLEAN = Path(__file__).resolve().parent.parent.parent / "clean"
GLB = "Each model came as a loose FBX or OBJ file with separate pictures. Now it is one glb with its pictures inside, standing on the ground, in metres."
PBR = [GLB, "The normal maps were drawn for DirectX; they were turned for OpenGL, which glb uses.", "Roughness and metal went into one picture, as glb wants it. Height maps are left out."]
NOTE = "These models were on 3DModelsCC0, a site that has closed. The maker put them on itch.io."
PACKS = {
    "0x72__16x16-dungeon-tileset": ("16x16 Dungeon Tileset", "0x72", "CC0", "Tilesets and backgrounds", "A dark purple dungeon in 16x16 pixel art: floors, walls, doors, traps and torches, with heroes, townsfolk, monsters, swords, potions and chests. Every piece is there on its own and on one sheet.",
        "2d pixel-art dungeon fantasy roguelike tileset 16x16 monsters characters weapons items retro", "Show 0x72 what you make with it, in a comment on the pack's page.", []),
    "0x72__dungeontileset-ii": ("16x16 DungeonTileset II", "0x72", "CC0", "Tilesets and backgrounds", "Dungeon floors, walls and doors in 16x16 pixel art with a full cast that stands, runs and gets hit: knights, elves, wizards, lizards, goblins, orcs, undead, demons and big bosses. Weapons, potions, coins and chests too.",
        "2d pixel-art dungeon fantasy roguelike tileset 16x16 monsters characters animated weapons items", "Show 0x72 what you make with it, in a comment on the pack's page.", []),
    "luizmelo__evil-wizard": ("Evil Wizard", "LuizMelo", "CC0", "Characters and items", "A bent wizard with a burning staff, seen from the side, in pixel art. Strips for idle, move, attack, take hit and death.",
        "2d pixel-art wizard enemy boss fantasy side-scroller platformer animated sprites", "Credit isn't needed, but LuizMelo would appreciate it.", []),
    "luizmelo__martial-hero": ("Martial Hero", "LuizMelo", "CC0", "Characters and items", "A sword fighter in a robe, seen from the side, in pixel art. Strips for idle, run, jump, fall, two attacks, take hit and death.",
        "2d pixel-art hero samurai sword fighter side-scroller platformer animated sprites", "Credit isn't needed, but LuizMelo would appreciate it.", []),
    "luizmelo__monsters-creatures-fantasy": ("Monsters Creatures Fantasy", "LuizMelo", "CC0", "Characters and items", "Four side-view monsters in pixel art: a skeleton with shield and sword, a goblin with a knife, a walking mushroom and a flying eye. Strips to stand or fly, move, attack, take a hit and die.",
        "2d pixel-art monsters enemy skeleton goblin mushroom fantasy side-scroller platformer animated sprites", None, ["The maker's three downloads are one pack here.", "The picture that shows all four together is left out."]),
    "paleto__paleto-vol01": ("Paleto Vol.01: The Classics", "Paleto", "CC0", "Textures and skies", "Four color palettes of 16 colors for pixel art: Fantasy RPG, Horror Dark, Deep Sea and Retro 8-bit. Each is a strip with one pixel for each color and a sheet of big swatches.",
        "palette colors pixel-art fantasy horror sea retro", None, ["The Aseprite files, the web previews and the color guide (PDF) are left out."]),
    "vurmux__urizen-onebit-tileset": ("Urizen 1Bit Tileset", "vurmux", "CC0", "Tilesets and backgrounds", "Over 5,500 tiles of 12x12 pixels, each in one color on black: terrain, buildings, people, creatures, weapons, food, tools, signs and letters, for roguelikes and other tile games. A small sample sheet in two colors is in it too.",
        "2d pixel-art 1-bit roguelike tileset 12x12 characters monsters items icons retro", None, []),
    "ggbot__psx-style-cars": ("PSX Style Cars", "GGBotNet", "CC0", "3D models", "Cars in the look of the first PlayStation: station wagons (also under snow), a saloon, a hatchback, minivans, police cars, a taxi, a burnt-out wreck, an old-timer and delivery vans, with engine, horn and door sounds.",
        "3d low-poly psx ps1 retro cars vehicles police taxi van city sounds", None, [GLB, "Each color of a car is its own model.", "The cars were about 1.4 times as big as real ones; they are 4 to 5.3 metres long now.", "The Blender files are left out."]),
    "ggbot__ggbotnet-fonts-cc0": ("GGBotNet Fonts (CC0)", "GGBotNet", "CC0", "Fonts", "Dozens of fonts by one maker: pixel and screen letters, handwriting and brushes, plain text faces, and wild ones for titles and logos.",
        "fonts pixel handwriting display retro text titles", None, ["Only the TTF files are here: the OTF and web versions hold the same letters.", "Preview pictures are left out."]),
    "barnabe-wild__low-poly-rigged-character": ("Low Poly Rigged Characters", "Barnabe Wild", "CC0", "3D models", "A man and a woman in the chunky low-poly look of the first PlayStation, with a skeleton and clips to stand idle and to walk.",
        "3d low-poly psx ps1 characters people rigged animated", None, ["They came as one Blender file; now each is a glb with both clips.", "They are 1.75 metres tall now."]),
    "playpug__simple-vector-ui-pack": ("Simple Vector UI Pack (free version)", "PlayPug", "CC0", "Icons and interface", "Rounded buttons, checkboxes, radio buttons, switches, sliders and progress bars in white and light blue, easy to tint, in three sizes, with a picture for each state.",
        "2d ui interface buttons slider checkbox vector clean cute", "Credit isn't needed, but PlayPug appreciates it.", ["This is the free version; the full pack with more styles is for sale on the maker's page."]),
    "bigshadex__pulselite-ui-sfx-free": ("PulseLite UI SFX (free version)", "Bigshadex", "CC-BY 4.0", "Sounds and voices", "20 short sounds for menus and rewards: clicks, hovers, switches, confirming, going back, errors, panels that open and close, coins and a level-up.",
        "sounds ui menu click interface sfx", None, ["Only the 20 sounds are here; the scripts for Godot are left out, as the license covers just the sounds."]),
    "ansimuz__sunny-land-pixel-game-art": ("Sunny Land", "ansimuz", "CC0", "Tilesets and backgrounds", "A bright platformer in pixel art: a fox hero with all of his moves, a frog, an eagle and an opossum to jump on, gems and cherries, tiles, sky and forest backgrounds, and houses, trees, crates and rocks.",
        "2d pixel-art platformer side-scroller fox animals tileset background characters animated bright", "Credit isn't needed, but ansimuz appreciates it.", ["The Photoshop and Aseprite files, the GIFs and the previews are left out.", "Its music is a pack of its own: Sunny Land Music."]),
    "ansimuz__sunny-land-music": ("Sunny Land Music", "ansimuz", "CC0", "Music", "17 cheerful songs in a retro game style, made for the platformer pack Sunny Land.",
        "music retro platformer adventure cheerful", "Credit isn't needed, but ansimuz appreciates it.", ["Taken out of the Sunny Land download, so you can get the songs without the art."]),
    "pixel-boy__ninja-adventure-asset-pack": ("Ninja Adventure", "Pixel-Boy and AAA", "CC0", "Characters and items", "Nearly everything for a top-down ninja adventure in 16x16 pixel art: over 50 people with portraits, monsters, animals, big bosses, villages, dungeons and a world map, items, effects, interface, songs and sounds.",
        "2d pixel-art top-down 16x16 ninja japan rpg characters monsters tileset items ui effects music sounds", "If you use it, the makers would like a link to their itch.io or Patreon page.", ["The GIFs, the previews and the sample pictures of the interface are left out."]),
    "3dmodelscc0__city-environment-pack": ("City Environment Pack", "3DModelsCC0", "CC0", "3D models", "11 realistic city props: a mailbox, payphone, cash machine, dumpster, bench, street lamp, security camera, traffic cone, concrete barrier, air conditioner and rooftop water tower.",
        "3d realistic pbr city street props urban", None, [NOTE, *PBR, "The camera and the street lamp were far too big; they have real sizes now.", "The water tower is 6 metres high, as the maker made it."]),
    "3dmodelscc0__free-cc0-guns-explosives-pack": ("Guns and Explosives Pack", "3DModelsCC0", "CC0", "3D models", "19 realistic weapons for shooters: rifles, pistols, a shotgun, old submachine guns, a flare gun, grenades, mines and bombs.",
        "3d realistic pbr weapons guns grenades explosives shooter military", None, [NOTE, *PBR]),
    "3dmodelscc0__free-cc0-melee-weapons-pack": ("Melee Weapons Pack", "3DModelsCC0", "CC0", "3D models", "21 realistic things to swing, stab or throw: knives, axes, tomahawks, hammers, a katana, mace, spear, crowbar, baton, pipe and a bat with nails.",
        "3d realistic pbr weapons melee knife axe hammer sword tools", None, [NOTE, *PBR]),
}
AI = {"paleto__paleto-vol01": "The maker's page says: AI assisted, graphics", "bigshadex__pulselite-ui-sfx-free": 'The maker says: "The audio is procedural DSP synthesis, not generative AI." The script and texts of the download were made with help from AI; they are not in here'}
for name, (title, maker, license, kind, about, tags, asks, changes) in PACKS.items():
    who, page = name.split("__")
    card = {"title": title, "maker": maker, "page": f"https://{who}.itch.io/{'sunny-land-pixel-game-art' if page == 'sunny-land-music' else page}", "license": license, "kind": kind, "about": about, "tags": tags.split()}
    if asks: card["asks"] = asks
    if license != "CC0": card["credit"] = f"{title.removesuffix(' (free version)')} by {maker} ({card['page']}), {license.replace('CC-BY', 'CC BY')}"
    card |= {"ai": AI.get(name, "No generative AI"), "changes": changes}
    (CLEAN / name / "pack.json").write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", "utf-8")
print(len(PACKS), "cards")

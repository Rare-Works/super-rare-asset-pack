"""Sprites, icons, textures, effects, sounds and fonts that their makers share on GitHub, as CC0 or for credit (CREDIT). Reads the repos as zips, takes the files a game loads,
draws a .png of each icon that comes only as .svg, and writes pack.json in our own words.
Run: uv run --with pillow,resvg-py python -X utf8 collect.py <folder with the zips, named owner__repo.zip> [pack ...]"""
import io, json, re, shutil, sys, zipfile
from pathlib import Path
from PIL import Image

CLEAN = Path(__file__).resolve().parent.parent.parent / "clean"; SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else None
SILENT = "The maker doesn't mention AI"
def before(year): return f"The maker doesn't mention AI; the files are from {year} or earlier, before AI picture makers"
DRAWN = "Each icon is there twice: as .svg, and as a .png of 256 pixels that we drew from it."
FREE = "Credit isn't needed."

CREDIT = {"heyhappy-studio__kids-game-ui": "3D assets: HeyHappy Studio, CC BY 4.0"}   # the packs that are CC-BY 4.0; all others are CC0

# pack: repo, title, maker, kind, AI, about, tags, {files in the repo: where they go}, what we changed, what the maker asks. "!" = leave out.
PACKS = {
    "nieobie__game-icon-pack": ("Nieobie/game-icon-pack", "Game Icon Pack", "Nieobie", "Icons and interface", SILENT,
        "815 solid black icons with fully round corners, in 12 groups: games, items, gear, nature, food, buildings, vehicles, menus, media, editing, symbols with letters and digits, and loading bars and rings.",
        "2d icons ui vector menu hud items weapons food vehicles letters loading".split(), {r"svg/no-padding/\d+-(.+\.svg)": r"svg/\1"}, [DRAWN], FREE),
    "icosahunter__balmy-icons": ("Icosahunter/balmy-icon-set", "Balmy Icons", "Icosahunter", "Icons and interface", SILENT,
        "169 simple icons in soft pastel colors, made for a desktop: actions, apps, devices, files, folders, battery, sound and wifi levels, and two faces.",
        "2d icons ui vector pastel flat folders files devices".split(), {r"src/(.+/.+\.svg)": r"svg/\1"}, [DRAWN], FREE),
    "foxs-sake-studio__plenticons": ("foxssake/plenticons", "Plenticons", "Fox's Sake Studio", "Icons and interface", SILENT,
        "88 rounded icons in one flat red, first made to mark things in the Godot editor: shapes, arrows, dice faces, 3D shapes, hearts, eyes, doors, chests, tools, swords, ammo and number signs.",
        "2d icons ui vector flat red godot editor weapons dice".split(), {"!": r"foxs-sake/", r"icons/(.+\.svg)": r"svg/\1"}, [DRAWN, "The logos of the studio and its projects were left out."], FREE),
    "gusvex__256icons": ("gusvex/256ICONS", "256ICONS", "gusvex", "Icons and interface", SILENT,
        "318 thin line icons in dark gray for menus and apps: navigation, arrows and shapes, messages, files, media buttons, devices, shopping, weather, and tools for editing.",
        "2d icons ui vector outline line menu app arrows weather".split(), {r"icons/(.+?)/\d+-(.+\.svg)": r"svg/\1/\2"}, [DRAWN, "The number in front of each name was taken off."], FREE),
    "linea__linea-iconset": ("linea-io/Linea-Iconset", "Linea Iconset", "Dario Ferrando and Benjamin Sigidi", "Icons and interface", before(2019),
        "715 thin line icons: arrows, everyday things, cards, files and folders with small signs, money and shopping, music, software tools, weather, moon phases and zodiac signs.",
        "2d icons ui vector outline line arrows weather music shopping zodiac".split(), {r"_(\w+?)/_SVG/\1_(.+?) ?\.svg": r"svg/\1/\2.svg", r"_(\w+?)/_PNG ?64/\1_(.+?) ?\.png": r"png/\1/\2.png"}, ["Each icon is there twice: as .svg, and as the maker's .png of 64 pixels."], FREE),
    "paomedia__small-n-flat": ("paomedia/small-n-flat", "Small-n-flat", "Paomedia", "Icons and interface", before(2019),
        "Flat, colorful icons for menus: address book, bag, bell, books, calendar, cat, cloud, folders, gamepad, gift, heart, keys, map, money, shields, skull, sun, tools, people and round signs.",
        "2d icons ui vector flat colorful menu signs".split(), {"!": r"/(social-|file-(excel|illustrator|indesign|pdf|photoshop|powerpoint|premiere|word))", r"svg/(.+\.svg)": r"svg/\1", r"png/96/(.+\.png)": r"png/\1"},
        ["Each icon is there twice: as .svg, and as the maker's .png of 96 pixels.", "The logos of social networks, and the file icons with the marks of Adobe and Microsoft programs, were left out."], FREE),
    "stebrech__mini-flat-flags": ("stebrech/MiniFlatFlags", "Mini Flat Flags", "stebrech (Pixelstrolch)", "Icons and interface", before(2015),
        "54 small, simplified flags in flat colors: the countries of Europe and some from elsewhere, like Australia, Indonesia and the United States.",
        "2d icons flags countries europe flat vector world".split(), {r"SVG/MiniFlatFlags_(.+\.svg)": r"svg/\1", r"PNG/MiniFlatFlags_(.+\.png)": r"png/\1"}, ["Each flag is there twice: as .svg and as .png."], "Credit isn't needed, but the maker is happy with it."),
    "avreference__terrabandiere": ("avreference/terrabandiere", "Terrabandiere", "avreference", "Icons and interface", before(2021),
        "Tiny pixel flags of the world: countries by continent, the states of the USA, territories, and pride flags. Countries also come without an outline, and once more named by their three-letter code.",
        "2d pixel-art icons flags countries world usa pride tiny".split(), {r"(africa|ania|arch|europe|no-outline|special|usa)/(.+\.png)": r"\1/\2", r"iso/png/(.+\.png)": r"by country code/\1"}, ["ania is Asia and Oceania, arch is islands and territories, as the maker named them."], FREE),
    "tomasz-stamborski__pixel-art-icons": ("tstamborski/pixelart-icons", "Pixel-Art Icons", "Tomasz Stamborski", "Icons and interface", "The maker calls the icons hand-drawn and doesn't mention AI",
        "About 280 hand-drawn pixel icons of 16 and 32 pixels: files, arrows, tools, weather, food, potions, flags, card suits, faces, batteries, lamps, cursors, weapons, and old computers and game gear.",
        "2d pixel-art icons ui cursors potions weather food retro menu".split(), {"!": r"png/(amiga|android|apple|arduino|beos|bsd|coke|commodore|facebook|github|haiku|hulk|java|macos|mswindows|nasa|raspberrypi|rolling-stones|tiktok|twitter|youtube)", r"png/(.+\.png)": r"\1"},
        ["Logos of companies and one comic hero were left out.", "The number at the end of a name is its size in pixels."], FREE),
    "meritite-union__input-prompts": ("meritite-union/input-prompts", "Input Prompts", "The Meritite Union (hergergy)", "Icons and interface", SILENT,
        "Pictures of the buttons and keys a player has to press, for mouse and keyboard, PlayStation, Xbox, Nintendo Switch, Wii and a generic controller. Light and dark, plain and in color, with a border, flat, solid or bare.",
        "2d icons ui input prompts buttons keys keyboard mouse controller gamepad xbox playstation switch".split(), {r"svg/(.+\.svg)": r"svg/\1", r"png_256/(.+\.png)": r"png/\1"},
        ["Each prompt is there twice: as .svg, and as the maker's .png of 256 pixels.", "The maker's guide to the folders is in the folder from the maker. Folders that the guide calls _ were taken out of the path, and the digit 0 is called key 0."], "Credit isn't needed, but always appreciated.", ["DOCUMENTATION.md"]),
    "hugo-locurcio__simple-arena-items": ("Calinou/quakeworld-simple-items", "Simple Arena Items", "Hugo Locurcio", "Icons and interface", before(2020),
        "23 clean signs for the pickups of an arena shooter: health, armor, rockets, nails, batteries, weapons and power-ups, in bright colors with a dark outline.",
        "2d icons vector items pickups shooter arena health ammo armor".split(), {"!": "quaddama", r"src/textures/\w+/simple_(?:b_)?(.+?)(?:_0)?\.svg": r"svg/\1.svg"}, [DRAWN, "The short names are the maker's, from the game QuakeWorld. One sign was left out: it looks like the logo of Quake."], FREE),
    "nolram__dev-textures": ("Nolram12345/DevTextures", "Dev Textures", "Nolram", "Textures and skies", SILENT,
        "Plain grid textures for the first version of a level, 4096 pixels wide: gray and orange, each also inverted, with their normal, roughness, specular and shadow maps. Plus five roughness maps of stains and splatter.",
        "textures grid prototype placeholder level-design pbr roughness".split(), {r"(Grid|Surface Imperfections)/(?:.+/)?(.+\.png)": r"\1/\2"}, [], FREE),
    "purpbatboi__n64-styled-textures": ("PurpBatBoi/N64-Styled-Texture-Repository", "N64-Styled Textures", "PurpBatBoi", "Textures and skies", SILENT,
        "Small, soft textures in the style of Nintendo 64 games, mostly 32 and 64 pixels: grass, sand, snow, concrete, checkers, wood walls and fences, and a torch flame of 30 frames in two color kinds.",
        "textures retro n64 low-poly grass wood fence fire flame animated".split(), {r"(.+/.+\.png)": r"\1"}, [], FREE),
    "amini-allight__backrooms-textures": ("amini-allight/backrooms-textures", "Backrooms Textures", "Amini Allight", "Textures and skies", SILENT,
        "The yellow wallpaper, ceiling tiles and ceiling light of the Backrooms, with normal maps, and a glow map for the light.",
        "textures horror backrooms wallpaper ceiling office liminal".split(), {"!": "carpet", r"img/backrooms-(.+\.png)": r"\1"}, ["The carpet was left out: it was made from a picture by someone else, and we found no clear license for that picture."], FREE),
    "ace-dent__8x8-patterns": ("ace-dent/8x8.me", "8x8 Patterns", "Andrew C.E. Dent", "Textures and skies", SILENT,
        "Hundreds of black and white patterns of 8 by 8 pixels that repeat without a seam: dither, dots, lines, waves, grids, checks, bricks, weaves, plants and small symbols.",
        "2d pixel-art 1-bit patterns tiles dither seamless black-and-white textures".split(), {"!": r"Fylfot|Amongi", r"\d+-(.+?)/png/(.+\.png)": r"\1/\2"}, ["Two patterns were left out: one that can be read as a swastika, and a figure from another game."], FREE),
    "dphfox__accessible-textures": ("dphfox/Accessible-Textures", "Accessible Textures", "dphfox", "Textures and skies", "The maker calls the textures handcrafted and doesn't mention AI",
        "Ten colors, each with its own pattern, so that players who can't tell colors apart can still see which door or button is meant. Each pattern comes in color and as a see-through layer to lay over your own.",
        "textures patterns accessibility color-blind colors flat".split(), {r"textures/(.+\.png)": r"\1"}, [], FREE),
    "raffaele-picca__particle-textures": ("RPicster/Godot-particle-and-vfx-textures", "Particle and VFX Textures", "Raffaele Picca", "Effects", before(2020),
        "Soft lights for glows, lens flares, spotlights and particles, 1024 pixels wide, white on black and see-through. With five sheets of small particles.",
        "2d effects particles vfx light glow flare spotlight".split(), {r"textures/1024/alpha/(.+\.png)": r"see-through/\1", r"textures/1024/([^/]+\.png)": r"on black/\1", r"textures/particle_examples/([^/]+\.png)": r"particle sheets/\1"}, ["The same pictures in 256 and 64 pixels were left out."], FREE),
    "bitsycore__lightmask-2d": ("bitsycore/lightmask-2d", "Lightmask 2D", "bitsycore", "Effects", before(2020),
        "21 soft white shapes on black to use as lights in a 2D game: round lights, flares, spotlights, a laser and a ray.",
        "2d effects light glow flare spotlight laser mask".split(), {r"(flare|light|spot|misc)/(.+\.png)": r"\1/\2"}, [], FREE),
    "simone-piervergili__recorded-sound-effects": ("NeoSoundFonts/SimonePiervergili-SoundEffects", "Recorded Sound Effects", "Simone Piervergili", "Sounds and voices", SILENT,
        "98 recorded sounds: rain, thunder, a stream, the sea, a dog and roosters, doors, cars starting, a helicopter, finger snaps, alarms, whooshes, guitar frets, laughs, breaths, and a voice that counts and shouts.",
        "sound effects recorded nature rain doors cars voice whoosh guitar".split(), {r"(.+/.+\.wav)": r"\1"}, [], FREE),
    "still-north-media__weapon-sounds": ("PanderMusubi/sound-effects-library-weapons", "Weapon Sounds", "Still North Media", "Sounds and voices", before(2015),
        "Two samples from the recordings of Still North Media: an axe hitting a sword, blade on blade, and shots from a submachine gun of the Second World War.",
        "sound effects weapons sword axe gun recorded".split(), {r"samples/(.+\.ogg)": r"\1"}, ["PanderMusubi put the two sounds on GitHub."], FREE),
    "yale-omi__sample-pack-vol-1": ("Yale-OMI/sample-pack-vol-1", "OMI Sample Pack Vol. 1", "Yale Open Music Initiative", "Sounds and voices", SILENT,
        "71 sounds from a workshop at Yale, recorded from synthesizers and small drum machines: drum hits and loops, bass, synth hits and loops, lasers, risers and odd robot noises.",
        "sound effects music samples loops synth drums bass sci-fi".split(), {r"(OMI_.+?)/(?:OMI_.+/)?(.+\.wav)": r"\1/\2"}, [], FREE),
    "adafruit__sound-samples": ("adafruit/Adafruit-Sound-Samples", "Adafruit Sound Samples", "Adafruit, and makers on freesound.org", "Sounds and voices", before(2018),
        "199 sounds in two sets: drums, bass, guitar, loops, tabla and ambient tones picked for the music program Sonic Pi, and noises from the Adafruit factory, like machines, a door, an elevator, a radiator and a subway.",
        "sound effects music samples drums loops ambient factory machine".split(), {r"(sonic-pi|sounds of adafruit|misc)/(.+\.wav)": r"\1/\2"}, ["The list of who made which Sonic Pi sound is in the folder from the maker."], FREE, ["sonic-pi/README.md"]),
    "subsoap__chip-sounds": ("subsoap/chip-sounds", "Chip Sounds", "subsoap", "Sounds and voices", before(2017),
        "148 short retro game sounds that are gentle on the ears: lasers, bullets, jumps, splashes, waves, aliens, fly-bys, deaths and more, most in several versions.",
        "sound effects retro chiptune 8-bit arcade laser jump".split(), {r"chip-sounds/(.+\.wav)": r"\1"}, [], FREE),
    "mshark1__retro-ui-sounds": ("mshark1/audio-mcp-assets", "UI and Retro Game Sounds", "mshark1", "Sounds and voices", "Made with AI: an AI agent built each sound from tones and noise with the maker's own sound tool. No recordings or samples were used",
        "24 short sounds for menus and retro games: clicks, taps, confirm, notification, coin, hit, footstep, power-up, teleport and level complete.",
        "sound effects ui menu retro 8-bit coin arcade".split(), {r"sfx-retro-ui/(.+\.wav)": r"\1"}, ["The maker's test sounds for audio programs were left out."], FREE),
    "wyzowl__sfx-kit": ("wyzowl/sfx-kit", "SFX Kit", "Wyzowl", "Sounds and voices", "Made with AI: the maker says the sounds, and the code that makes them, were created with Claude, directed by Wyzowl, and that every one was listened to before release. No recordings or samples were used",
        "320 clean sounds in 29 groups: whooshes, swipes, pops, clicks, typing, notifications, phones, money, booms, impacts, cinematic hits, celebration, paper, glass, clocks, writing, machines and logo tunes. Most come soft, medium and firm.",
        "sound effects ui whoosh click notification impact cinematic typing money".split(), {r"sounds/(.+\.wav)": r"\1", r"(sounds\.json)": r"\1"}, ["sounds.json says for each sound what it suits and how loud it is."], FREE),
    "hoanglong256__pixel-buildings": ("HoangLong256/pixel-buildings", "Pixel Buildings", "HoangLong256", "Tilesets and backgrounds", "The maker calls the buildings hand-designed and doesn't mention AI",
        "600 pixel-art buildings seen from above at an angle, from a reed fisher's hut to a tea house, a boat shed and city landmarks. Each one in summer and in winter at dusk, from eight sides.",
        "2d pixel-art buildings houses town village city isometric winter summer snow".split(), {r"buildings/[\d-]+-library/(.+\.(?:png|json))": r"buildings/town-library/\1", r"buildings/[\d-]+-(.+/(?:summer|winter)\.(?:png|json))": r"buildings/\1"},
        ["The numbers in front of the folder names were taken out.", "The falling snow was left out: at 9,216 pixels it is wider than many games can load.", "Each picture is a column of eight views. The .json beside it says where each view is, and which pixel stands on the ground."], FREE),
    "open-bundle__sprite-sheets": ("redien/The-Open-Bundle-Sprite-Sheets", "Open Bundle Sprite Sheets", "The Open Bundle makers, sheets by Jesper Oskarsson", "Characters and items", before(2014),
        "Sprite sheets from two bundles of game art that were freed for everyone: a bomb game, a tower defense with its enemies, towers and maps, a night soldier, blood, sparks and explosions, a turn-based game's monsters, and hand-drawn characters.",
        "2d sprites characters enemies monsters tower-defense explosions effects platformer".split(), {"!": "Platformer Pack", r"output/(?:Sprite/)?(.+?)/(?:PixelTD Assets/|Spritesheets/)?(.+\.png)": r"\1/\2", r"output/(?:Sprite/)?(.+?)/(?:PixelTD Assets/|Spritesheets/)?(.+?)\.(?:png\.)?json": r"\1/\2.json"},
        ["Left out: the Platformer Pack, which is by Kenney and can be had from Kenney's own site.", "The .json beside a sheet says where each frame is."], FREE),
    "andrea-abellera__farmony": ("andreaabellera/CC-Assets-and-Sprite-Packs", "Farmony", "Andrea Abellera", "Characters and items", SILENT,
        "Art for a cozy farm game in big, outlined pixels: a boy and his mom with walking frames, a dad, a cowboy, a lumberjack and a pirate, a horse, flowers and other plants with their seeds, fences, a well, a tent, a ship, ground tiles and dialog boxes.",
        "2d pixel-art farm farming characters cowboy pirate horse plants flowers seeds tiles ui".split(), {r"Farmony-Asset-Pack/((?:boyHB|characters|dialogbox|items|plants|seeds|textures)/.+\.png)": r"\1"}, [], FREE, ("Farmony-Asset-Pack/README.md",)),
    "andrea-abellera__recollection-day": ("andreaabellera/CC-Assets-and-Sprite-Packs", "Recollection Day", "Andrea Abellera", "Tilesets and backgrounds", SILENT,
        "Painted scenery for a sad, quiet adventure: a poor mining town with huts, ruins, a well, stalls and a train, a cave with its walls and doors, rooms with a stove and bed, bare trees, and the gray people who live there.",
        "2d painted adventure town village cave mine ruins trees furniture characters dark".split(), {"!": "plan|recollectionbox", r"Recollection-Day-Asset-Pack/(.+\.(?:png|jpg))": r"\1"}, [], FREE, ("Recollection-Day-Asset-Pack/README.md",)),
    "kaplay__crew": ("kaplayjs/crew", "KAPLAY Crew", "The KAPLAY team", "Characters and items", SILENT,
        "The cheerful sprites of the KAPLAY game library: a bean, ghosts, a dino, a cat, a skull and other small creatures, food, coins, a sword, a portal, spikes and steel, plus a set of matching interface icons and a pixel font.",
        "2d pixel-art characters creatures animals food items icons ui font cute".split(), {"!": "discord|github|assetbrew|marks_legend", r"packs/KAWorld/Sprites/\w+/(.+\.png)": r"world/\1", r"packs/Icons/Sprites/\w+/(.+\.png)": r"icons/\1", r"packs/KAWorld/Fonts/happy/(.+\.(?:ttf|png))": r"font/\1"},
        ["The signs of Discord, GitHub and Asset Brew were left out."], FREE),
    "project-cordon__sprites": ("doficia/project-cordon-sprites", "Project Cordon Sprites", "doficia and the Project Cordon helpers", "Characters and items", before(2019),
        "Pixel items for a game after the end of the world: real-world guns, knives, swords, axes and polearms, bows and grenades, hats, helmets, gas masks and monster masks, medicine, food, ore, trees, ground tiles and a subway car.",
        "2d pixel-art items weapons guns swords armor post-apocalyptic survival inventory rpg".split(), {"!": "ghost-mask|frankenstein|predator|jason|bekah|biorifle|enforcer|flak-cannon|hellfire|redeemer|bfg9000|gravity-gun|portal-gun|vodka", r"sprites/(.+/)golf_club \(1\)\.png": r"\1golf-club-2.png", r"sprites/(.+\.png)": r"\1"},
        ["Left out: four masks from well-known films, nine weapons from other makers' games, and a bottle that looks like a brand's."], FREE),
    "vaarn-tilesets__tiles": ("vaarn/vaarn-tilesets", "Vaarn Tilesets", "The Vaarn Tilesets helpers", "Tilesets and backgrounds", SILENT,
        "Map tiles in deep blue: hexagons with simple signs for water, sand, mountains, badlands, toxic ground, walls and sky islands, the same signs and a city as loose stamps, ten plain hexagons, and a sheet of small squares for dungeon maps.",
        "2d tileset hexagon map overworld dungeon ascii minimal board-game".split(), {r"tilesets/hex/backgrounds/(\w+)-thin\.png": r"hex/plain/color \1.png", r"tilesets/hex/ascii (solid|stamps)/(.+\.png)": r"hex/\1/\2", r"tilesets/grid/(.+\.png)": r"grid/\1"}, [], FREE),
    "yoku7hana__pixel-scrapbook": ("yoku7hana/pixel-scrapbook", "Pixel Scrapbook", "yoku7hana", "Characters and items", SILENT,
        "A small pixel person in separate layers, to dress and animate yourself: body, head, face and arms walking in four directions, plus an egg and two birds.",
        "2d pixel-art character base body walk animated layers bird".split(), {"!": "_preview", r"modules/(.+\.png)": r"\1", r"((?:props|tiles)/.+\.png)": r"\1"}, ["The maker's preview strips were left out."], FREE),
    "gdquest__prototype-sprites": ("GDQuest/game-sprites", "Prototype Sprites", "GDQuest", "Characters and items", before(2018),
        "Clean, simple shapes to try out a game idea: fighters in three colors seen from above with a shadow, two swords and a stick, pieces for a game on a grid, and a button, panel and progress bar.",
        "2d vector prototype placeholder characters weapons grid ui button".split(), {r"(characters|grid_based|weapons)/(.+\.svg)": r"svg/\1/\2", r"godot_theme/theme/(.+\.png)": r"interface/\1"}, [DRAWN.replace("icon", "sprite")], FREE),
    "tarrend__simple-space": ("tarrend/Simple-Space-Assets", "Simple Space Assets", "tarrend", "Characters and items", SILENT,
        "Small pixel art for a space shooter: ships, flying saucers, meteors and bullets, all the planets, moons, stars, dust, a black hole and a few jokes that float past, with four sounds and a music track.",
        "2d pixel-art space shooter ships ufo planets stars sounds music".split(), {r"Assets/sprites/background_sprites/(.+\.png)": r"background/\1", r"Assets/(.+\.(?:png|wav|ogg))": r"\1"}, [], FREE),
    "austin-gabriel__playing-cards": ("AustinGabriel/Public-Domain-and-CC0-Playing-Cards", "Classic Playing Cards", "Austin Gabriel", "Characters and items", SILENT,
        "A full deck of 52 playing cards in the old English style, with sixteen extra jokers, ten fancy aces of spades, and blue and red backs. Large enough to print.",
        "2d cards playing-cards deck poker solitaire joker casino".split(), {r"png cards/card (backs|fronts)/(.+\.png)": r"\1/\2"}, ["Only the .png files are here. The maker's page has every card as .svg too."], FREE),
    "spritecook__free-game-assets": ("SpriteCook/spritecook-free-game-assets", "SpriteCook Free Game Assets", "SpriteCook", "Characters and items", "Made with AI: the maker says so, with their own tool SpriteCook.ai",
        "179 painted spell icons, buildings seen from an angle, inventory icons, detailed fantasy animals in armor, a dungeon set with chests, doors and torches, small animated animals and heroes, and four ground textures.",
        "2d icons spells skills isometric buildings inventory characters fantasy animated".split(), {"!": "logo-names|splash|preview|cover|examples/pixel-art-characters/", r"examples/([^/]+)/(.+\.png)": r"\1/\2"}, [], FREE),
    "spriteai__pixel-game-kits": ("spriteai-org/free-cc0-pixel-game-kits", "SpriteAI Pixel Game Kits", "Trey at SpriteAI.io", "Characters and items", "Made with AI: the maker says the pictures and sounds were generated from prompts. The two music loops were arranged by a program from old carols",
        "Three kits for small pixel games: a seaside farm with a farmer, a beekeeper and a corgi, a forge outpost with an adventurer and a blacksmith, and a Christmas village with an elf, a snowman boss and reindeer. Animated, with ground tiles, items and sounds.",
        "2d pixel-art characters animated farm forge christmas village tileset sounds".split(), {"!": r"/tiles/|preview", r"kits/(christmas-village/ui/.+)/banner\.png": r"\1/wide sign.png", r"kits/([^/]+)/((?:animated-props|backgrounds|characters|hero-in-other-styles|items|music|textures|tilesets|ui)/.+\.(?:png|wav|ogg|mp3|json))": r"\1/\2"}, ["The engine projects and the loose copies of each ground tile were left out: the tiles are all on the sheets."], FREE),
    "sabrina-bedjera__sticker-library": ("SabrinaBedjera/sticker-library", "Sticker Library", "Sabrina Bedjera", "Characters and items", "Made with AI: the maker says so, mostly with ChatGPT, and cut each sticker out",
        "375 stickers in fourteen themes: a cat cafe, pink party things, a pixel farm, a fantasy quest, the deep sea, a space program, cozy rooms, flowers, witchy candles, old computers, a study desk, a spa, skateboards, and cut-out letters from a to z.",
        "2d stickers items animals food furniture letters cozy cute pixel-art".split(), {r"sprites/(.+\.png)": r"\1"}, [], FREE),
    "tuki0918__clay-icons": ("tuki0918/clay-icons", "Clay Icons", "tuki0918", "Icons and interface", "Made with AI, as we read it: the maker's page gives the instructions the icons were generated with",
        "200 soft, clay-like icons on rounded color tiles, 1024 pixels wide: tools, food, vehicles, clothes, furniture, sports, science and everyday things.",
        "icons ui 3d-look clay colorful items food vehicles tools".split(), {r"icons/(.+\.png)": r"\1"}, [], FREE),
    "heyhappy-studio__kids-game-ui": ("Happyazondekon/kids-game-ui", "Kids Game UI", "HeyHappy Studio", "Icons and interface", "The maker doesn't say AI made the pictures: they were rendered in Blender. They are part of a kit for AI coding agents",
        "Shiny, rounded 3D pictures for a children's game: numbers, letters, signs for plus and minus, coins, gems, gifts, trophies, buttons for a level map, food, toys, balloons, furniture, a few scenes, an owl and a small chef.",
        "icons ui kids children cute 3d-look letters numbers rewards food furniture".split(), {r"skills/kids-game-ui/assets/((?:characters|furniture|icons|letters|map|objects|scenes)/.+\.webp)": r"\1"}, ["The .webp pictures were saved as .png."], 'Credit is needed: "3D assets: HeyHappy Studio, CC BY 4.0", in the credits or on the store page.', ("skills/kids-game-ui/assets/LICENSE.md",)),
}

# fonts: small packs of one or two, so they share one. repo: maker, AI, {file in the repo: name}
FONTS = {
    "AQtun81/Ordinary16_font": ("AQtun81", {r"(Ordinary16.*\.ttf)": r"Ordinary16/\1"}),
    "Battleroid/deflect-font": ("Battleroid", {r"dist/ttf/(.+\.ttf)": r"Deflect Stencil/\1"}),
    "froyotam/Fantasma": ("Froyo Tam", {r"fonts/(.+\.ttf)": r"Fantasma/\1"}),
    "jessechen/bubbletea": ("jessechen", {r"(bubbletea\.ttf)": r"Bubbletea/\1"}),
    "Marcogouv/Diamond-Grotesk-Typeface": ("Beatriz Lima, Marco Antunes and Mariana Braga", {r"(DiamondGrotesk-VF\.ttf)": r"Diamond Grotesk/\1"}),
    "nimaid/microfont": ("nimaid", {r"(3x5-Microfont.*\.(ttf|png))": r"3x5 Microfont/\1"}),
    "plodger/technical-ev": ("plodger", {r"(technical_ev_.+\.ttf)": r"Technical EV/\1"}),
    "ryo-a/Open-Runway-Fonts": ("Ryo Ando", {r"ttf/(.+\.ttf)": r"Open Runway/\1"}),
    "ryo-a/TRTA-Numbers-Font": ("Ryo Ando", {r"ttf/(.+\.ttf)": r"TRTA Numbers/\1"}),
    "samanpwbb/wilderplace-fonts": ("Saman Bemel Benrud", {r"(Wilderplace.+\.otf)": r"Wilderplace/\1"}),
    "sevmeyer/mno16": ("Severin Meyer", {r"fonts/(Mno16\.ttf)": r"Mno16/\1", r"bitmaps/(.+\.png)": r"Mno16/\1"}),
    "szabadkai/c64-keyboard-font": ("szabadkai", {r"fonts/(.+\.ttf)": r"C64 Keyboard/\1"}),
    "thevangelist/tie": ("thevangelist", {r"fonts/(.+\.otf)": r"Tie/\1"}),
}

def zipped(repo): z = zipfile.ZipFile(SRC / (repo.replace("/", "__") + ".zip")); return {i.filename.split("/", 1)[1]: i for i in z.infolist() if not i.is_dir()}, z

def start(name): out = CLEAN / name; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); return out

def clear(path):
    """A name that says something: folders called _ go, and a bare "0" or "copy" gets a word with it."""
    *folders, file = path.split("/"); folders = [f for f in folders if f != "_"]; stem, end = file.rsplit(".", 1)
    if stem == "_": stem = "plain"
    elif stem.isdigit(): stem = f"key {stem}"
    elif re.fullmatch(r"(copy|new|image|export|screenshot)\d*", stem): stem = {"new": "unnamed noise", "screenshot": "capture the screen"}.get(stem, re.sub(r"(\d*)$", r" icon \1", stem, count=1).strip())
    return "/".join([*folders, f"{stem}.{end}"])

def take(files, z, out, rules):
    """Copies what the rules name; gives back where each file came from."""
    came = {}; skip = rules.get("!")
    for p, i in sorted(files.items()):
        if skip and re.search(skip, p): continue
        to = next((re.sub(r, t, p) for r, t in rules.items() if r != "!" and re.fullmatch(r, p)), None)
        if not to: continue
        to = clear(to); t = out / to; t.parent.mkdir(parents=True, exist_ok=True); assert not t.exists(), f"{t} from {p}"
        if p.endswith(".webp"): to = to[:-4] + "png"; Image.open(io.BytesIO(z.read(i))).save(t.with_suffix(".png"), optimize=True)
        else: t.write_bytes(z.read(i))
        came[to] = p
    assert came, out; return came

def notes(files, z, out, repo, more=()):
    """The license, or the readme when that is where the maker says CC0."""
    (out / "from the maker").mkdir(exist_ok=True)
    for p in [next((f for f in files if re.fullmatch(r"(?i)licen[sc]e(\.\w+)?", f)), "README.md"), *more]: name = p.replace("/", " "); (out / "from the maker" / (name if "." in name else name + ".txt")).write_bytes(z.read(files[p]))

def draw(out):
    import resvg_py
    for f in (out / "svg").rglob("*.svg"):
        t = out / "png" / f.relative_to(out / "svg").with_suffix(".png"); t.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=f.read_text("utf-8"), width=256)))); im.save(t, optimize=True)

def card(out, **c): (out / "pack.json").write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", "utf-8"); print(out.name, sum(1 for f in out.rglob("*") if f.is_file()))

def pack(name):
    repo, title, maker, kind, ai, about, tags, rules, changes, asks, *more = PACKS[name]; files, z = zipped(repo); out = start(name); take(files, z, out, rules); notes(files, z, out, repo, *more)
    if (out / "svg").exists() and not (out / "png").exists(): draw(out)
    card(out, title=title, maker=maker, page=f"https://github.com/{repo}", license="CC-BY 4.0" if name in CREDIT else "CC0", **({"credit": CREDIT[name]} if name in CREDIT else {}), kind=kind, about=about, tags=tags, asks=asks, ai=ai, changes=changes)

def fonts():
    out = start("many-makers__game-fonts"); pieces = {}; (out / "from the maker").mkdir()
    for repo, (maker, rules) in FONTS.items():
        files, z = zipped(repo); came = take(files, z, out, rules); folder = next(iter(came)).split("/")[0]
        (out / "from the maker" / f"{folder} license.txt").write_bytes(z.read(next(i for f, i in files.items() if re.fullmatch(r"(?i)licen[sc]e(\.\w+)?", f))))
        for to, p in came.items(): pieces[to] = {"by": maker, "from": f"https://github.com/{repo}/blob/HEAD/{p.replace(' ', '%20')}", "via": "GitHub", "credit": f"{folder} by {maker} (CC0)"}
    card(out, title="Game Fonts", maker="Many makers", page="https://github.com/Rare-Works/super-rare-asset-pack", license="CC0", kind="Fonts",
         about="Thirteen small font families for games: tiny pixel fonts, drawn and glitchy capitals, a stencil for dials and score screens, technical lettering, runway and traffic sign letters, train numbers, and the keys of an old home computer.",
         tags="2d fonts pixel-font text ui hud stencil signs numbers retro hand-drawn".split(), asks=FREE, ai="The makers don't mention AI for the letters. The repo of Deflect Stencil holds settings for Claude Code, an AI coding tool, so its code may have had help from it",
         changes=["Fonts of 12 makers, put together here, each in its own folder with its license.", "Each font is there once, as .ttf, or as .otf where there is no .ttf."], pieces=pieces)

if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    asked = sys.argv[2:] or [*PACKS, "many-makers__game-fonts"]
    with ProcessPoolExecutor(6) as ex: list(ex.map(pack, [a for a in asked if a in PACKS]))
    if "many-makers__game-fonts" in asked: fonts()

"""62 packs by Screaming Brain Studios (CC0), from his pages on itch.io. Takes out the black, pink and teal behind the tiles, cuts chess pieces, dominoes, cards, chips and crates
out of their sheets and names them, and gives pictures that were only called "Misc" a name.
Run: uv run --with pillow,numpy,scipy python -X utf8 scripts/itch/screaming_brain.py <folder with the unpacked downloads> [slug ...]"""
import hashlib, json, re, shutil, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage

CLEAN = Path(__file__).resolve().parents[2] / "clean"
PAGE = "https://screamingbrainstudios.itch.io/"
PINK, TEAL, TEAL2, PURPLE, BLACK = (255, 0, 255), (0, 128, 128), (64, 128, 128), (64, 0, 128), (0, 0, 0)
SIZE = re.compile(r"[-_ ]*(\d+)x(\d+)")
# slug: (title, folders of the download, kind, about, tags). {n} is the number of pictures.
T, S, I, B, C, E = "Tilesets and backgrounds", "Textures and skies", "Icons and interface", "Tilesets and backgrounds", "Characters and items", "Effects"
PACKS = {
 "2d-planet-pack-2": ("2D Planet Pack 2", ["2D Planet Pack 2 - Shaded 512x512", "2D Planet Pack 2 - Unshaded 512x512"], C, "{n} planets seen from space, 512 pixels wide on a clear background: rocky, icy, lush, ocean, lava, desert and gas planets, moons and suns. The planets are there with a dark side and evenly lit, with two shading masks.", "2d planet space sci-fi moon sun star gas-giant realistic sprite space-shooter strategy background"),
 "2d-word-game-pack": ("2D Word Game Pack", ["2D Word Game Pack"], T, "Letter tiles for a word game: A to Z and a blank in stone and wood, flat and thick, with and without points, from above and in isometric view, with squares for the board (double letter, triple word). {n} sheets; the numbers in a file's name are the size of one tile.", "2d letters alphabet word-game board-game puzzle tiles isometric top-down wood stone tileset"),
 "abstract-noise-pack": ("Abstract Noise Pack", ["Abstract Noise Pack - 512x512"], S, "{n} gray patterns that tile, 512x512: waves, weaves, zigzags, mazes and folds. Useful as height maps, masks, for shaders and effects.", "2d noise abstract pattern seamless grayscale height-map mask shader vfx texture"),
 "abstract-texture-pack": ("Abstract Texture Pack", ["Abstract Texture Pack - 512x512"], S, "{n} colorful made-up patterns, 512x512: swirls, stripes, rays, ripples and blobs for backgrounds, menus and strange worlds.", "2d abstract pattern colorful psychedelic background texture menu puzzle"),
 "animated-flags-pack": ("Animated Flags Pack", ["Animated Flags Pack - Flat", "Animated Flags Pack - Shaded", "Animated Flag Pack - Individual Flags"], I, "Flags of 229 countries and territories that wave in the wind, 16 frames each, flat and with shaded folds, plus each flag as one still picture. One frame is 192x136. Some countries have changed their flag since.", "2d flags countries world animated waving language-menu strategy map icons nations sprite-sheet"),
 "animated-transitions-pack": ("Animated Transitions Pack", ["Animated Transitions Pack"], E, "70 ways to go from one picture to the next, as black and white masks of 128x128, frame by frame: wipes, circles, clocks, curtains, mosaics, blinds, melting and dissolving.", "2d transition wipe fade dissolve mask animated screen-effect black-and-white iris mosaic frames"),
 "base-material-pack": ("Base Material Texture Pack", ["Base Materials Pack 512x512"], S, "{n} plain materials that tile, 512x512: cardboard, clay, cloth, concrete, marble, metal, plaster, stone and wood. Good to build other textures on.", "2d texture seamless material cardboard clay cloth concrete marble metal plaster stone wood old-school"),
 "button-pack": ("Simple Interface Button Pack", ["Simple Interface Button Pack"], I, "Empty buttons and tabs of 128x32, in plain colors and in wood, stone and gold, each normal and pressed. {n} sheets with 18 each.", "2d ui button tab interface menu pressed wood retro blank"),
 "circular-texture-pack": ("Circular Texture Pack", ["Circular Texture Pack - 256x256"], S, "Brick, roof, floor tile and wood bent into rings, 256x256, for round floors, tower roofs, tables and arenas. {n} pictures: each one cut out as a disc and as a full square.", "2d texture round circle disc brick roof tile wood tower arena floor top-down"),
 "cloudy-skyboxes-pack": ("Cloudy Skyboxes", ["Cloudy Skyboxes - Panorama"], S, "{n} skies all around (2048x1024 panoramas): blue days, sunsets, storms, nights, and green, red and purple skies of other planets. Below the horizon the sky is mirrored, like calm water.", "sky skybox panorama clouds sunset night storm day alien 360 equirectangular background"),
 "domino-pack": ("2D Dominoes Pack", ["2D Dominoes Pack"], C, "A full double-six set of dominoes in white stone, each on its own clear background: seen from above, lying and standing, and in isometric view to the left and to the right, with the backs.", "2d domino dominoes board-game tabletop isometric top-down pieces casual puzzle"),
 "dungeon-crawler-pack": ("Old School Dungeon Crawler Pack", ["Dungeon Crawler Pack", "Cave Walls Addon"], T, "Walls, floors and ceilings for an old-school first-person dungeon, in two depths: three kinds of brick with doors and windows, and nine kinds of cave. Put left, right, center, top and bottom together to get a corridor.", "2d dungeon-crawler first-person dungeon cave brick wall door window retro rpg grid-based corridor"),
 "glass-letter-tiles": ("Glass Letter Tiles", ["Glass Letter Tiles Pack"], I, "{n} letter tiles of 64x64, A to Z and a blank, in green, yellow and wood, flat or shiny like glass, with and without points.", "2d letters alphabet tiles glass word-game puzzle ui glossy casual title"),
 "gradient-texture-pack": ("Gradient Texture Pack", ["Gradient Texture Pack - 512x512"], S, "{n} gray gradients of 512x512: straight, round, corners, ripples, rays, shapes and spheres, for light, fades, masks and height maps.", "2d gradient grayscale mask light fade height-map shader vfx texture glow"),
 "hex-tiles-realistic": ("Hex Tiles - Realistic", ["Realistic Hex Tiles"], T, "Hex tiles that fit together on all six sides: sand, grass, dirt, rock, forest floor, snow, lava and water, flat and with a thick edge, without outline or with a black, white or colored one. {n} sheets; the numbers in a file's name are the size of one tile.", "2d hex hexagon tileset terrain strategy board-game map realistic water lava sand grass top-down"),
 "hex-tiles-toon": ("Hex Tiles - Toon Style", ["Hex Tiles - Toon Style"], T, "Hex tiles in plain colors, flat and with a thick edge, without outline or with a black, white or colored one. Easy to recolor. {n} sheets; the numbers in a file's name are the size of one tile.", "2d hex hexagon tileset cartoon flat-color strategy board-game map prototype top-down"),
 "holiday-texture-pack": ("Holiday Texture Pack", ["Holiday Texture Pack - 512x512"], S, "{n} Christmas and winter textures, 512x512: gift wrap, fabric, stained glass, foil and gold, ice, snow, bark and pine needles. Falling snow and lights to lay over a picture too, some on a clear background, some on black.", "2d texture christmas holiday winter snow ice gift-wrap gold foil pine bark overlay glass"),
 "horror-texture-pack": ("Horror Texture Pack", ["Horror Texture Pack 512x512"], S, "{n} grim textures, 512x512: dirty brick, floors, walls and stone, rusty metal, grates, mold and flesh. Blood, grime, damp and black drips come on a clear background to lay over a wall.", "2d texture horror dark brick rust metal grime blood stains decal mold wall floor ps1"),
 "iso-overworld-pack": ("Isometric Tiles - Overworld Pack", ["Isometric Overworld Pack - Large"], T, "Isometric ground for a large map: forest, grass, earth, sand, rock, snow and water, flat and with a thick edge. {n} sheets with 18 tiles of 256 pixels wide.", "2d isometric tileset overworld terrain map forest grass sand rock snow water strategy realistic"),
 "iso-town-pack": ("Isometric Tiles - Town Pack", ["Isometric Town Pack"], T, "Isometric house walls with windows, doors, shops and signs, in brick, plaster and wood, for building a town piece by piece, and 11 roofs. {n} sheets; the numbers in a file's name are the size of one tile.", "2d isometric tileset town city buildings house wall window door shop roof city-builder"),
 "isometric-chess": ("2D Chess Pack", ["2D Chess Pack"], C, "Chess pieces in marble, plastic, rusty metal and wood, black and white, from above and in isometric view, each on its own clear background. With finished boards, their tops and bases, and the single squares as tiles.", "2d chess board-game pieces isometric top-down king queen knight board tabletop marble wood strategy"),
 "isometric-doorways-pack": ("Isometric Tiles - Doorways Pack", ["Isometric Doorways - Large"], T, "Isometric walls with an open doorway, square, round or pointed, in brick, stone and wood, flat and thick, for both directions. {n} sheets; the numbers in a file's name are the size of one tile. Fits the Wall Pack.", "2d isometric tileset door doorway arch wall brick stone wood house dungeon interior"),
 "isometric-floor-texture-pack": ("Isometric Floor Texture Pack", ["Isometric Textures - Floor Pack"], S, "{n} floors already tilted for isometric pictures, 256x128: brick, grass, tile and wood, each leaning left and right. They tile.", "2d isometric texture floor brick grass tile wood seamless skewed ground"),
 "isometric-grids": ("Isometric Grid Pack", ["Isometric Grid Pack"], T, "Thin white lines on a clear background that show an isometric grid of 128x64, 64x32 or 32x16, in three styles and five picture sizes, plus the single tile outlines. For planning a map or showing the grid in a game.", "2d isometric grid overlay outline template prototype guide map editor lines"),
 "isometric-object-pack": ("Isometric Tiles - Object Pack", ["Isometric Object Pack"], T, "Isometric building parts: stairs in brick, stone and wood with side walls and rails, stone edges, low walls and pillars, crates in wood and metal, and a small temple kit. {n} sheets; the numbers in a file's name are the size of one tile.", "2d isometric tileset stairs crates boxes pillars wall temple stone wood brick objects"),
 "isometric-pathways-pack": ("Isometric Tiles - Pathways Pack", ["Isometric Pathways Pack - Large"], T, "Isometric paths with crossings, bends and ends in 7 kinds of ground: dry earth, grass, plants, stones, rock, ice, and water and lava. {n} sheets of tiles 256x128 on a clear background, to lay over other isometric floors.", "2d isometric tileset path road trail river crossing dirt grass stone ice overlay map"),
 "isometric-roads-pack": ("Isometric Tiles - Roads Pack", ["Isometric Roads - Large"], T, "Isometric roads with crossings, bends, T-junctions and ends: 21 sheets of real-looking asphalt with lines and sidewalks, 14 in plain cartoon colors. One tile is 256x128, on a clear background.", "2d isometric tileset road street asphalt city city-builder crossing sidewalk cartoon map"),
 "isometric-stone-soup": ("Isometric Stone Soup", ["Isometric Stone Soup"], T, "The dungeon tiles of the open game Dungeon Crawl Stone Soup, turned into isometric floors and wall blocks: brick, marble, crystal, hive, flesh, lab, tomb, lava and water, with torches. {n} sheets; the numbers in a file's name are the size of one tile.", "2d isometric tileset dungeon roguelike pixel-art floor wall blocks torch crypt hell crystal fantasy"),
 "isometric-tiles-crates-pack": ("Isometric Tiles - Crates Pack", ["Isometric Crates Pack - 128x128", "Isometric Crate Textures - 64x64"], C, "96 crates and boxes in isometric view, 128 pixels: 48 of wood and 48 of metal, each lit from the left and from the right, one picture per crate. 47 of the textures they are made of are there too, 64x64, for boxes in 3D.", "2d isometric crate box cargo container wood metal rusty warehouse props texture"),
 "isometric-wall-texture-pack": ("Isometric Wall Texture Pack", ["Isometric Textures - Wall Pack"], S, "{n} walls already tilted for isometric pictures, 128x128: brick, grass, roofs, stone, tile and wood, leaning left and right, with the light from either side. They tile.", "2d isometric texture wall brick roof stone tile wood seamless skewed building"),
 "isotilepack": ("Isometric Tiles - Floor Pack", ["Isometric Floor Tiles - Large 256x128"], T, "504 isometric floor tiles of 256x128: brick, metal, grills, patterns, stone, tile and wood for indoors, earth, grass, plants, ice, rock, stones, water and lava for outdoors. {n} sheets with 18 tiles each.", "2d isometric tileset floor ground interior exterior brick wood tile grass ice lava water realistic"),
 "isowallpack": ("Isometric Tiles - Wall Pack", ["Isometric Wall Pack - Large"], T, "Isometric walls in brick, stone and wood, for both directions: whole, with windows, flat and thick, with columns for the corners. {n} sheets; the numbers in a file's name are the size of one tile.", "2d isometric tileset wall window column brick stone wood house building interior dungeon"),
 "mini-texture-pack-1": ("Mini Texture Pack 1: Tile Floors", ["Mini Texture Pack 1 - Floor Tiles 512x512"], S, "{n} marble and stone floors that tile, 512x512: checkers, diamonds and rectangles in black, white and tan.", "2d texture seamless floor tile marble checkerboard diamond bathroom kitchen palace interior"),
 "mini-texture-pack-2-rooftops": ("Mini Texture Pack 2: Rooftops", ["Mini Texture Pack 2 - Rooftops 512x512"], S, "{n} roofs that tile, 512x512: shingles, slate and curved clay tiles in blue, brown, gray, red, white and yellow, and thatch.", "2d texture seamless roof shingles slate clay-tiles thatch house building rooftop"),
 "mini-texture-pack-3-liquids": ("Mini Texture Pack 3: Liquids", ["Mini Texture Pack 3 - Liquids 512x512"], S, "{n} liquids that tile, 512x512, eight each in blue, brown, green, purple, red and yellow: water, mud, acid, slime, poison and blood.", "2d texture seamless liquid water slime acid blood mud poison goo"),
 "noise-texture-pack": ("Noise Texture Pack", ["Noise Texture Pack - 512x512"], S, "{n} gray noise textures of 512x512 in 18 kinds: Perlin, Voronoi, cracks, craters, marble, veins, swirls, turbulence, streaks and more. For clouds, ground heights, shaders and effects.", "2d noise perlin voronoi cracks marble clouds height-map shader vfx grayscale mask texture"),
 "photorealistic-texture-pack": ("Photorealistic Texture Pack 1", ["Photorealistic Texture Pack 1 - 512x512"], S, "{n} textures made from public domain photos, 512x512, that tile: concrete, fire, grass, ice, metal, stone, floor tile, bark and wood.", "2d texture seamless photo realistic concrete fire grass ice metal stone bark wood tile"),
 "photorealistic-texture-pack-2": ("Photorealistic Texture Pack 2", ["Photorealistic Texture Pack 2 - 512x512"], S, "{n} textures made from public domain photos, 512x512, that tile: ground, pebbles, plants, roofs, rust, walls, woven straw and cloth, and oddities like walnuts, seashells, fur, candy and snake skin.", "2d texture seamless photo realistic ground pebbles flowers roof rust wall wicker fur seashells candy scales"),
 "photorealistic-texture-pack-3": ("Photorealistic Texture Pack 3", ["Photorealistic Texture Pack 3 - 512x512"], S, "{n} textures made from public domain photos, 512x512: water, sea, fire, seashells, leaves, flowers, ground, stone, concrete, metal, carpets, tiles and rope.", "2d texture photo realistic water sea fire leaves flowers ground stone concrete metal carpet rope"),
 "planet-surface-backgrounds": ("Planet Surface Backgrounds 1", ["Planet Backgrounds - 1280x720"], B, "{n} landscapes of other planets seen from the air, 1280x720, most of them dry and with water: alpine, desert, ice, ocean, poison, red, rocky, tropical and volcanic.", "2d background planet landscape alien space sci-fi terrain desert ice ocean volcanic aerial realistic"),
 "planet-surface-backgrounds-2": ("Planet Surface Backgrounds 2", ["Planet Surface Backgrounds 2 - 1024x768"], B, "{n} landscapes on the ground of other planets, 1024x768, two of each kind: craters, desert, haze, ice, islands, lava, Mars, methane, ocean, plains, rock, snow and tropics.", "2d background planet landscape alien space sci-fi horizon sky desert lava ice ocean mars realistic"),
 "planet-surface-skyboxes": ("Planet Surface Skyboxes", ["Planet Surface Skyboxes - Panorama"], S, "{n} views all around on other planets (2048x1024 panoramas) with ground and sky: craters, desert, ice, islands, lava, Mars, methane, ocean, plains, rock, snow and tropics.", "sky skybox panorama planet alien space sci-fi landscape mars lava ocean 360 equirectangular"),
 "planet-texture-pack-1": ("Planet Surface Textures", ["Planet Texture Pack - 1024x512"], S, "{n} maps to wrap around a 3D globe, 1024x512: dry, barren, dusty, grassy, jungle, marsh, Mars-like, methane, sandy, snowy and tundra planets, and 20 gas giants.", "texture planet globe sphere map space sci-fi gas-giant equirectangular 3d-planet mars"),
 "planetpack": ("2D Planet Pack 1", ["2D Planet Pack - Large 512x512", "2D Planet Textures Addon"], C, "101 planets seen from space, 512 pixels wide on a clear background: alpine, desert, ice, ocean, poison, rocky, tropical, volcanic, moons and gas giants, some with clouds. Also 76 of their surfaces as square textures.", "2d planet space sci-fi moon gas-giant sprite space-shooter strategy texture clouds"),
 "poker-pack": ("2D Poker Pack", ["2D Poker Pack"], C, "All 52 playing cards with red and blue backs and whole decks, and poker chips in ten colors, whole and half, with and without outline. Each card and chip is a picture of its own, from above and in isometric view, lying and standing.", "2d cards playing-cards poker chips casino deck card-game isometric top-down pixel-art gambling"),
 "portrait-frame-pack": ("Portrait Frame Pack", ["Portrait Frame Pack - 256x256"], I, "{n} square picture frames of 256x256 with a clear middle, in wood, stone, marble, metal and plastic, six shapes each, for portraits, items or paintings.", "2d ui frame portrait border picture-frame wood stone marble metal inventory visual-novel rpg"),
 "sbst-pack": ("Sandbox Style - Terrain Pack", ["Sandbox Style Terrain Pack", "Sandbox Style Terrain - Brick Pack", "Sandbox Style Terrain - Texture Pack"], T, "Isometric pixel cubes for a block-building game: grass, dirt, sand, snow, stone, ores and bricks, on 11 sheets with cubes of 128x128. The textures for the sides and tops are there too, 64x64, for cubes in 3D.", "2d isometric pixel-art cubes blocks voxel sandbox survival ore grass dirt snow sand brick tileset"),
 "seamless-abstract-pack": ("Seamless Abstract Pack", ["Seamless Abstract Pack - 512x512"], S, "{n} colorful made-up patterns that tile, 512x512: silk, waves, streaks, lava-like blobs and blocks for backgrounds and menus.", "2d abstract seamless pattern colorful background texture menu waves"),
 "seamless-sky-backgrounds": ("Seamless Sky Backgrounds", ["Seamless Sky Backgrounds - 1024x512"], B, "{n} cloudy skies that tile, 1024x512, in eight kinds of cloud and many colors, from a blue day to gray, orange and purple.", "2d background sky clouds seamless parallax platformer side-scroller sunset day"),
 "seamless-space-backgrounds": ("Seamless Space Backgrounds", ["Seamless Space Backgrounds - Large 1024x1024"], B, "{n} starry backgrounds that tile, 1024x1024: blue, green and purple nebulas and plain starfields.", "2d background space stars nebula starfield seamless space-shooter sci-fi top-down parallax"),
 "simple-game-button": ("Simple Game Button Pack", ["Rectangular Game Buttons 192x48", "Rounded Game Buttons 192x48"], I, "{n} menu buttons of 192x48, square and rounded, in seven colors: 40 words such as Start, Continue, Options, Inventory, Save Game and Quit, and an empty one.", "2d ui button menu start options quit save inventory text retro interface"),
 "synthetic-texture-pack": ("Synthetic Texture Pack", ["Synthetic Texture Pack - 512x512"], S, "{n} textures of 512x512 that tile: fabric, ground, leather, metal, stone, bark and wood, and animal fur, lava, water, pebbles and a circuit board.", "2d texture seamless fabric ground leather metal stone bark wood fur lava old-school"),
 "texture-grid-pack": ("Texture Grid Pack", ["Texture Grid Pack"], S, "{n} plain grids and checkers in seven bright colors, 512x512, to put on models and levels while you build and see whether sizes are right.", "2d texture grid checkerboard prototype greybox placeholder level-design scale"),
 "tiny-buttons-pack": ("Tiny Buttons Pack", ["Tiny Buttons Pack"], I, "Tiny round and square buttons in nine colors, 16x16 and 24x24, four looks each, for lamps, switches, radio buttons and bullet points. {n} sheets.", "2d ui button tiny radio-button bullet lamp indicator round square icons"),
 "tiny-planet-pack": ("Tiny Planet Pack", ["Tiny Planet Pack"], C, "The sun, the moon and the planets of our solar system, and five made-up ones, each in six phases of light, 64 and 128 pixels wide. {n} strips.", "2d planet solar-system earth mars saturn jupiter moon sun space icon sprite-sheet phases"),
 "tiny-platformer-pack": ("Tiny Platformer Pack", ["Tiny Platformer Pack"], T, "101 small tiles for a platform game, 32x32, in 14 looks: bricks, girders, pipes, machines, ladders, doors, spikes and blocks in eight plain colors and in metal, stone and crystal colors. As single pictures and as sheets.", "2d pixel-art platformer tileset side-scroller 32x32 pipes ladder door spikes bricks sci-fi metal retro"),
 "tiny-texture-pack": ("Tiny Texture Pack 1", ["Tiny Texture Pack - 512x512"], S, "{n} textures that tile, 512x512: brick, grass, roof, floor tile and wood, 25 of each. Made for old-school and low poly games.", "2d texture seamless brick grass roof tile wood old-school low-poly ps1 retro"),
 "tiny-texture-pack-2": ("Tiny Texture Pack 2", ["Tiny Texture Pack 2 - 512x512"], S, "{n} textures that tile, 512x512: brick, dirt, metal, plaster, stone, floor tile and wood, and fire, lava, ice, snow and water. Made for old-school and low poly games.", "2d texture seamless brick dirt metal plaster stone tile wood fire lava ice water old-school low-poly"),
 "tiny-texture-pack-3": ("Tiny Texture Pack 3", ["Tiny Texture Pack 3 - Large"], S, "{n} textures that tile, 512x512: animal fur, cardboard, cloth, clouds and fire, gems, gratings, metal, stone, ground and weaves. Made for old-school and low poly games.", "2d texture seamless fur zebra cardboard cloth clouds gem crystal grating metal stone ground wicker low-poly"),
 "tiny-top-down-pack": ("Tiny Top Down Pack", ["Tiny Top Down Pack"], T, "Walls, floors and doors seen from above, 32x32, in ten kinds of stone, grass and ice, on one sheet of 100 tiles.", "2d top-down tileset dungeon wall floor door 32x32 stone grass ice roguelike puzzle"),
 "tinybreakoutpack": ("Tiny Breakout Pack", ["Tiny Breakout Pack"], C, "Everything for a brick-breaking game: {n} pictures with balls, paddles in three styles and five lengths, and bricks in plain colors, stone, wood and metal.", "2d breakout brick-breaker ball paddle bricks arcade retro casual"),
 "top-down-dungeon-pack": ("Top Down Tiles - Dungeon Pack", ["Top Down Dungeon Pack"], T, "Dungeon walls and floors seen from above, 64x64: brick, concrete, dirt, glass, grass, metal, sand, stone and wood, with edges, corners and pits that fit together. {n} sheets.", "2d top-down tileset dungeon wall floor pit 64x64 brick stone wood metal sand roguelike rpg"),
}
NAMES = {  # pictures that only had a number: what they show, in order
 "cloudy-skyboxes-pack": ("Panorama_Sky", "Gray_Dusk Golden_Haze Sunset_Gray Blue_Day Blue_Day Clear_Blue Pink_Morning Pale_Blue_Day Storm_Yellow_Horizon Gray_Green_Overcast Purple_Night Night Brown_Haze Green_Alien Dark_Night_Orange_Moon Violet_Blue_Day Purple_Sunset Dark_Blue_Evening Red_Alien White_Sun_Haze Golden_Sunset Red_Sunset Pink_Storm Pale_Yellow_Clouds Gray_Violet_Overcast"),
 "seamless-abstract-pack": ("Texture", None),
 "photorealistic-texture-pack-2": ("Misc", "- - Pumpkin_Seeds Pumpkin_Seeds Golden_Fur Golden_Fur Walnuts Walnuts Cereal_Rings Candy_Dots Candy Candy Burlap_Studs Burlap_Studs Snake_Scales Snake_Scales Brown_Fur Brown_Fur Painted_Mosaic Painted_Mosaic Seashells Seashells - -"),
 "photorealistic-texture-pack-3": ("PTP-Elements", "Water Water Dark_Water Water_Drops Water_Drops Green_Water Sea_Waves Pool_Water Fire Seashells Dark_Water Pool_Water"),
 "horror-texture-pack": ("Horror_Misc", "Dark_Mold Dark_Mold Yellow_Mold Rusty_Mesh Crumpled_Black Cracked_Rock Chain_Link_Fence Rusty_Grate Rusty_Grate Woven_Metal Woven_Metal Veined_Skin Cables Metal_Lattice Flesh"),
 "horror-texture-pack 2": ("Horror_Stain", "Blood_Stain Blood_Stain Blood_Stain Mold_Stain Mold_Stain Specks Grime Grime Smudges Black_Drips Black_Drips Black_Drips Damp_Stain Damp_Stain Black_Fog"),
 "holiday-texture-pack": ("Holiday_Overlay", "Heavy_Snow Light_Snow Snow_On_Black Snow_Burst_On_Black Gold_Lights_On_Black Gold_Lights Tree_Of_Lights_On_Black Tree_Of_Lights Snowflakes Frost"),
 "synthetic-texture-pack": ("Synth-Misc", "Green_Reptile Lava Circuit_Board Cheetah_Fur Metal_Maze Golden_Scales Pitted_Metal Ice Water Water_Waves Spotted_Skin Cobblestones Mixed_Bricks Giraffe_Fur Leopard_Fur Pebbles Snow_Leopard_Fur Wicker"),
 "tiny-texture-pack-2": ("Elements", "Fire Fire Fire Fire Lava Lava Ice Ice Melting_Ice Melting_Ice Snow Snow Green_Water Green_Water Turquoise_Water Turquoise_Water Cyan_Ice Cyan_Ice Cyan_Water Cyan_Water"),
 "tiny-texture-pack-3": ("Elements", "Blue_Sky Blue_Sky Blue_Sky Blue_Sky Pale_Clouds Pale_Clouds Storm_Clouds Storm_Clouds Fire Fire Bright_Fire Bright_Fire Green_Smoke Green_Smoke Fog Fog Purple_Clouds Purple_Clouds Purple_Haze Purple_Haze Glowing_Smoke Glowing_Smoke Night_Clouds Night_Clouds"),
 "tiny-texture-pack-3 2": ("Animal", "Zebra_Fur Zebra_Fur Tiger_Fur Tiger_Fur Purple_Spots Purple_Spots Red_Stripes Red_Stripes Blue_Fur Blue_Fur Cow_Hide Cow_Hide Tan_Fur Tan_Fur Giraffe_Fur Giraffe_Fur Leopard_Fur Leopard_Fur Dark_Brown_Fur Dark_Brown_Fur Rough_Hide Rough_Hide Reptile_Scales Reptile_Scales"),
 "tiny-texture-pack-3 3": ("Box", " ".join(["Cardboard_Box"] * 24)),
}
LEFT_OUT = {"photorealistic-texture-pack-2": (r"/Misc_(01|02|23|24)-", "4 textures with real brand names and logos on them are left out.")}
CUT = {"isometric-chess", "domino-pack", "poker-pack", "isometric-tiles-crates-pack"}
CARDS = "Ace 02 03 04 05 06 07 08 09 10 Jack Queen King".split()
BACKED = {"isometric-chess", "domino-pack", "dungeon-crawler-pack", "isometric-object-pack", "iso-overworld-pack", "sbst-pack"}  # packs where black can be the background


def clear(a, tile, black):
    """Takes the background out of an RGBA picture. The background is the one key color that sits in the corners of the tiles; other key colors belong to the art."""
    rgb, out = a[..., :3], a[..., 3] == 0
    tw, th = tile; h, w = out.shape
    corners = Counter(tuple(int(v) for v in rgb[y, x]) for y0 in range(0, h, th) for x0 in range(0, w, tw) for y in (y0, min(y0 + th, h) - 1) for x in (x0, min(x0 + tw, w) - 1) if a[y, x, 3])
    found = [(corners[k], k) for k in (PINK, TEAL, TEAL2, PURPLE) + ((BLACK,) if black else ()) if corners[k]]
    if not found and (rgb == PINK).all(-1).mean() > .005: found = [(1, PINK)]   # a hole in the middle, such as in a picture frame
    if found:
        key = max(found)[1]; m = (rgb == key).all(-1)
        if key in (PINK, TEAL): out |= m
        else:  # these colors are in the art too: only what touches the edge of a tile goes
            for y in range(0, h, th):
                for x in range(0, w, tw):
                    lab, n = ndimage.label(m[y:y + th, x:x + tw])
                    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); edge = edge[edge > 0]
                    if len(edge): out[y:y + th, x:x + tw] |= np.isin(lab, edge)
    a = a.copy(); a[out] = 0
    dots = (a[..., :3] == PINK).all(-1) & (a[..., 3] > 0)
    if not found and dots.any():  # a few stray pink dots on a full floor: take the pixel beside them
        y, x = ndimage.distance_transform_edt(dots, return_distances=False, return_indices=True); a = a[y, x]
    return a


def pieces(slug, rel, w, h, tw, th):
    """Names for the pieces on a sheet: (column, row, file name)."""
    stem, cols, rows = SIZE.sub("", Path(rel).stem).strip(), w // tw, h // th
    if slug == "isometric-chess":
        if "/Pieces/" not in rel: return None
        view = "Isometric" if rel.startswith("Isometric") else "Top Down"; side, what = re.match(r"(Black|White) - (.+)", stem).groups()
        names = [f"Bishop_{i}" for i in "1234"] + [f"Knight_{i}" for i in "1234"] + ["King_1", "King_2", "Queen", "Rook", "Pawn"]
        return [(i % 4, i // 4, f"{view}/Pieces/{what}/{side}_{n}") for i, n in enumerate(names)]
    if slug == "domino-pack":
        iso = rel.startswith("Isometric"); flat = stem.replace("Dominoes_", "")
        if "Blank" in stem: return [(i, 0, f"Isometric/{d}/Domino_0-0") for i, d in enumerate(("Left", "Right"))] if iso else [(0, 0, f"Top Down/{flat.split('_')[0]}/Domino_0-0")]
        if "Back" in stem: return [(i, 0, f"{'Isometric' if iso else 'Top Down'}/{d}/Domino_Back") for i, d in enumerate(("Left", "Right") if iso else ("Vertical", "Horizontal"))]
        if iso: return [(c, r, f"Isometric/{flat.split('_')[1]}/Domino_" + (f"0-{c + 1}" if r == 0 else f"{c + 1}-0" if r == 1 else f"{r - 1}-{c + 1}")) for r in range(8) for c in range(6)]
        return [(c, r, f"Top Down/{flat}/Domino_" + (f"{r + 1}-0" if c == 0 else f"0-{r + 1}" if c == 1 else f"{c - 1}-{r + 1}")) for r in range(6) for c in range(8)]
    if slug == "poker-pack":
        view = rel.split("/")[0].replace("Top-Down", "Top Down")
        if "/Cards/" in rel:
            suit, *how = stem.split("_")
            if suit != "Card": return [(i % 5, i // 5, f"{view}/Cards/{'_'.join(how) + '/' if how else ''}{suit}_{c}") for i, c in enumerate(CARDS)]
            kind = how[0]; lie = how[1] if len(how) > 1 else ""
            if view == "Isometric": return [(c, r, f"{view}/Cards/{lie}_{d}/{kind}_{col}") for r, col in enumerate(("Red", "Blue", "Blank")[:rows]) for c, d in enumerate(("Left", "Right"))]
            order = {"Back": ("Red", "Blue"), "DeckA": ("Blue", "Red", "Blank"), "DeckB": ("Red", "Blue", "Blank")}[kind]
            return [(c, 0, f"{view}/Cards/{kind.replace('DeckA', 'Deck_Upright').replace('DeckB', 'Deck_Sideways')}_{n}") for c, n in enumerate(order)]
        if "/Template/" in rel: return None
        what = stem.replace("_Small", "").replace("Small", "").replace("ChipsA", "Style_A").replace("ChipsB", "Style_B")
        colors = [("White Red Blue Green Black" if view == "Isometric" else "White Red Green Blue Black").split(), "Yellow Orange Purple Pink Brown".split()]
        two = cols == 10
        return [(c, r, f"{view}/Chips/{what}/Chip_{colors[r][c // 2 if two else c]}" + (("_Left", "_Right")[c % 2] if two else "")) for r in range(2) for c in range(cols)]
    if slug == "isometric-tiles-crates-pack" and cols == 6:
        what, part, side = re.match(r"Crates-(\w+)_(\d+)-(L|R)", stem).groups()
        return [(i % 6, i // 6, f"Crates/{what}_Crate_{i + 1 + 24 * (int(part) - 1):02}_Light_{'Left' if side == 'L' else 'Right'}") for i in range(24)]


def tidy(slug, rel, w, h):
    """The new path of a picture and the size of its tiles. A size stays in the name only where it is the size of a tile."""
    parts = [p for p in rel.split("/")]; stem = Path(parts.pop()).stem; m = None
    for m in SIZE.finditer(stem): pass
    tile = (w, h)
    if m and not slug.endswith(("skyboxes-pack", "-skyboxes")):
        tw, th = int(m[1]), int(m[2])
        if slug == "iso-town-pack" and tw == 143: tw = 144
        if (tw, th) != (w, h) and w % tw == 0 and h % th == 0: tile = (tw, th)
    base = re.sub(r"\s+", " ", SIZE.sub("", stem)).strip(" -_")
    base = re.sub(r"\( ?(\w+) ?\)", r"\1", base).replace("PTP-", "").replace("Synth-", "").replace("ISS_", "").replace("ISS-", "")
    if re.fullmatch(r"[A-Z]{2}_Ortho_(Flat|Shaded)", base) or slug == "animated-flags-pack" and parts and "Shading" not in base:
        base = parts.pop()
    drop = {"Large Planets", "Panorama", "Textures", "Tiles", "Tile-Sets", "Buttons", "Transitions"}
    parts = [q for q in (p if slug == "isometric-grids" else SIZE.sub("", p).strip(" -_") for p in parts) if q and not re.fullmatch(r"(Large )?(Planets|Roads|Base Materials|Planet Textures|Doorway Tiles|Wall Tiles|Frames|Exterior Large|Individual Flags)", q) and q not in drop and q != "Large"]
    if slug == "sbst-pack" and base.startswith("cube"): base = re.sub(r"(\D)_?(\d+)", r"\1_\2", base[4:]).replace("__", "_").replace("-Top", "_Top")
    return "/".join([*parts, base]), tile


def mend_dominoes(d):
    """Repairs six dominoes with pieces of their neighbours: a 2-3 that showed 2-1, specks beside the dots, and a row that sat 4 pixels low."""
    get = lambda n: np.array(Image.open(d / (n + ".png")).convert("RGBA")); put = lambda n, a: Image.fromarray(a, "RGBA").save(d / (n + ".png"), optimize=True)
    one, three, new = get("Isometric/Right/Domino_4-1"), get("Isometric/Right/Domino_4-3"), get("Isometric/Right/Domino_2-1")
    m = (one != three).any(-1); new[m] = three[m]; put("Isometric/Right/Domino_2-3", new)
    h, good = "Top Down/Horizontal/Domino_", get("Top Down/Horizontal/Domino_2-4")
    for b in "012":
        a = get(h + "2-" + b); a[:, :60] = good[:, :60]; a[:, 60:] = get(h + "1-" + b)[:, 60:]; put(h + "2-" + b, a)
    for b in "456":
        n = f"Top Down/Vertical/Domino_4-{b}"; a = get(n); top = np.argmax(a[..., 3].any(1)); want = np.argmax(get("Top Down/Vertical/Domino_4-3")[..., 3].any(1)); put(n, np.roll(a, want - top, 0))


def mend_flags(d):
    """Three flags have black behind them, and one of them is black itself. All flags wave alike, so they get their outline from Japan's."""
    for way, size in (("Still", ""), ("Waving", "-192x136")):
        shape = np.array(Image.open(d / way / f"Japan{size}.png").convert("RGBA"))[..., 3]
        for n in ("Bulgaria", "Guadelupe", "Kosovo"):
            f = d / way / f"{n}{size}.png"; a = np.array(Image.open(f).convert("RGBA")); a[shape == 0] = 0; a[..., 3] = shape; Image.fromarray(a, "RGBA").save(f, optimize=True)


def pack(args):
    slug, src = args; title, dirs, kind, about, tags = PACKS[slug]; to = CLEAN / f"screaming-brain-studios__{slug}"
    shutil.rmtree(to, ignore_errors=True); to.mkdir(parents=True)
    seen, done, notes, count = {}, set(), [], Counter()
    for d in dirs:
        root = next(x for x in src.iterdir() if x.name == "SBS - " + d)
        files = sorted(root.rglob("*.png")); sizes = Counter((f.parent, SIZE.sub("", f.stem)) for f in files)
        for f in files:
            rel = f.relative_to(root).as_posix()
            if slug in LEFT_OUT and re.search(LEFT_OUT[slug][0], "/" + rel): count["brand"] += 1; continue
            if slug == "texture-grid-pack" and "512x512" not in rel: continue
            if "Demo" in f.name: count["demo"] += 1; continue
            im = Image.open(f); a = np.array(im.convert("RGBA")); h, w = a.shape[:2]
            if slug == "animated-flags-pack" and "Single Frame" in rel and w > 192: a = a[:136, :192]; w, h = 192, 136; count["frame"] += 1
            new, tile = tidy(slug, rel, w, h); new = new.replace("Top-Down/", "Top Down/").replace("Update 1/", "Cubes/").replace("Overworld - Large/", "").replace("Tiny Buttons/", "")
            if slug == "simple-game-button" and new.endswith("/New"): new += " (button)"
            many = sizes[f.parent, SIZE.sub("", f.stem)] > 1
            if len(dirs) > 1 and slug != "isometric-tiles-crates-pack":
                new = {"2d-planet-pack-2": "Evenly Lit/" if "Unshaded" in d else "With Shadow/", "animated-flags-pack": "Still/" if "Individual" in d else "Waving Shaded/" if "Shaded" in d else "Waving/", "planetpack": "Surfaces/" if "Addon" in d else "Planets/",
                       "dungeon-crawler-pack": "", "sbst-pack": "", "simple-game-button": ""}[slug] + new.replace("Single Frame Flags/", "").replace("Waving/Flat/", "")
                new = new.replace("Waving/Flat/", "Waving/").replace("Waving Shaded/Shaded/", "Waving Shaded/").replace("Evenly Lit/Unshaded ", "Evenly Lit/")
            for key, (old, names) in NAMES.items():
                if key.split()[0] != slug: continue
                base = new.rsplit("/", 1)[-1]; old = old.replace("PTP-", "").replace("Synth-", "")
                if m := re.fullmatch(re.escape(old) + r"_(\d+)", base):
                    i = int(m[1])
                    if names is None: name = f"Seamless_Abstract_{i:02}"
                    else:
                        names = names.split(); n = names[i - 1]; name = n + (f"_{names[:i].count(n):02}" if names.count(n) > 1 else ""); count["named"] += 1
                    new = (new.rsplit("/", 1)[0] + "/" if "/" in new else "") + name
            if slug == "isometric-grids":   # white lines on black: how bright a pixel is becomes how solid it is
                v = a[..., :3].max(-1); a = np.dstack([np.full((h, w, 3), 255, np.uint8), v]); count["clear"] += 1
            elif slug not in ("texture-grid-pack",):
                black = slug in BACKED and not re.search(r"Boards/Full Boards|Top Down/Tiles|/Glass", rel) and not (slug == "sbst-pack" and "Texture Pack" in d)
                if slug == "isometric-chess" and "Full Boards" in rel and rel.startswith("Isometric"): black = True
                if kind != S or slug in ("circular-texture-pack",):
                    b = clear(a, tile, black); count["clear"] += bool((b[..., 3] != a[..., 3]).any()); a = b
            if kind == S and a[..., 3].min() > 0 and (a[..., 3] < 255).mean() < .05: count["solid"] += a[..., 3].min() < 255; a[..., 3] = 255   # a few pixels were see-through by accident
            cuts = pieces(slug, rel, w, h, *(tuple(map(int, SIZE.search(f.stem).groups())) if SIZE.search(f.stem) else (128, 128))) if slug in CUT else None
            if cuts:
                tw, th = tuple(map(int, SIZE.search(f.stem).groups())) if SIZE.search(f.stem) else (128, 128); count["cut"] += len(cuts)
                todo = [(n, a[r * th:(r + 1) * th, c * tw:(c + 1) * tw]) for c, r, n in cuts]
            else: todo = [(new + (f"-{tile[0]}x{tile[1]}" if tile != (w, h) else f"-{w}x{h}" if many else ""), a)]
            for name, px in todo:
                key = hashlib.md5(px.tobytes() + str(px.shape).encode()).hexdigest()
                if key in seen and slug not in ("animated-transitions-pack", "tiny-platformer-pack", "animated-flags-pack", "domino-pack"): count["twice"] += 1; continue
                if name.lower() in done: raise SystemExit(f"{slug}: {name} is there twice ({rel})")
                if px[..., 3].max() == 0: raise SystemExit(f"{slug}: {name} is empty")
                seen[key] = name; done.add(name.lower()); out = to / (name + ".png"); out.parent.mkdir(parents=True, exist_ok=True)
                px = Image.fromarray(px, "RGBA")
                if px.getchannel("A").getextrema()[0] == 255: px = px.convert("RGB")
                px.save(out, optimize=True); count["n"] += 1
        for t in root.rglob("*.txt"):
            to_t = to / "from the maker" / ("License.txt" if "readme" not in t.name.lower() else t.name); to_t.parent.mkdir(exist_ok=True)
            to_t.write_text(t.read_text("utf-8", "replace").split("|| A Very Special Thanks")[0].rstrip() + "\n", "utf-8", newline="\n")
    ch = []
    if slug == "animated-flags-pack": mend_flags(to)
    if slug == "domino-pack": mend_dominoes(to); ch.append("One domino showed 2-1 in the place of 2-3, three had black specks and three sat 4 pixels too low; they are mended.")
    if count["frame"]: ch.append(f"{count['frame']} of the still flags were whole sheets; they are one picture now.")
    if count["clear"]: ch.append("The plain color behind the pictures is see-through now." if slug != "isometric-grids" else "The lines were on black; now they are on a clear background.")
    if count["solid"]: ch.append(f"{count['solid']} {'textures' if count['solid'] > 1 else 'texture'} had a few half see-through pixels; {'they are' if count['solid'] > 1 else 'it is'} solid now.")
    if count["cut"]: ch.append({"isometric-chess": "Each chess piece", "domino-pack": "Each domino", "poker-pack": "Each card and chip", "isometric-tiles-crates-pack": "Each crate"}[slug] + " was cut out of its sheet and has a name.")
    if count["named"]: ch.append(f"{count['named']} pictures that only had a number are named for what they show.")
    if count["brand"]: ch.append(LEFT_OUT[slug][1])
    if count["twice"]: ch.append(f"{count['twice']} {'pictures that were there twice are' if count['twice'] > 1 else 'picture that was there twice is'} left out.")
    if count["demo"]: ch.append("A demo picture is left out.")
    ch.append("File names say the size only where it is the size of one tile, or where a picture comes in more sizes.")
    if any(re.search(r"512|256x256|1024|1280|Large", d) for d in dirs) or slug == "texture-grid-pack": ch.append("Only the largest size is here; the maker's page has smaller ones too." if slug != "circular-texture-pack" else "This is the middle size; the maker's page has 128 and 512 pixels too.")
    card = {"title": title, "maker": "Screaming Brain Studios", "page": PAGE + slug, "license": "CC0", "kind": kind, "about": about.replace("{n}", str(count["n"])), "tags": tags.split(), "asks": "Credit isn't needed.", "ai": "The maker doesn't mention AI", "changes": ch}
    assert len(card["tags"]) <= 20, slug
    (to / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")
    return slug, dict(count)


if __name__ == "__main__":
    src = Path(sys.argv[1]); todo = sys.argv[2:] or list(PACKS)
    with ProcessPoolExecutor(8) as x:
        for slug, c in x.map(pack, [(s, src) for s in todo]): print(slug, c)

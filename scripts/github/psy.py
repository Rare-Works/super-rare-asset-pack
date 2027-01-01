"""The Korean maker psy88620's pixel art from GitHub: everything in one style and 32 colors, sorted into five packs by what it is, and every character in one folder.
Run: uv run --with pillow python -X utf8 psy.py <folder with the zips, named owner__repo.zip>"""
import hashlib, re
from collect import FREE, card, notes, start, zipped

REPO = "psy88620/game-assets"; files, z = zipped(REPO); STYLE = "2d pixel-art 32x32 fantasy rpg".split()
PAINTED = "Made with AI: the maker had the pictures made by AI image generators, Higgsfield and GPT Image, and then a script fitted them to the pixel grid and to one set of 32 colors"
SETS = {"monsters_2": "monsters"}   # the maker's second sheet of monsters
WALK, FIGHT = r"(.+)_walk4", r"(.+)_combat"

def plain(s): return re.sub("^proj-", "flying-", re.sub("^telegraph-", "ground-warning-", re.sub("^banner", "flag", s.replace("_", "-"))))
def who(folder, stem):
    """knight_walk4/knight_down_1 -> knight/knight-walk-down-1"""
    for r, move in ((WALK, "walk-"), (FIGHT, "")):
        if m := re.fullmatch(r, folder): n = m[1]; return f"{plain(n)}/{plain(n)}-{move}{plain(stem.removeprefix(n + '_'))}"

def characters(p):
    if m := re.fullmatch(r"packs/(characters|bosses)/([^/]+)/([^/]+)\.png", p):
        kind, folder, stem = m.groups(); moving = who(folder, stem)
        if moving: return f"{'bosses' if kind == 'bosses' else 'characters'}/{moving}.png"
        return f"standing/{SETS.get(folder, folder)}/{plain(stem)}.png"
    if m := re.fullmatch(r"packs/portraits/([^/]+)/([^/]+)\.png", p): return f"faces for talking/{m[1]}/{plain(m[2])}.png"

def sides(stem):
    """The maker's short names for the edges of ground tiles, in words."""
    words = {"c": "middle", "n": "edge-top", "s": "edge-bottom", "e": "edge-right", "w": "edge-left", "nw": "corner-top-left", "ne": "corner-top-right", "sw": "corner-bottom-left", "se": "corner-bottom-right"}
    m = re.fullmatch(r"(cave|grass|road|shore)_(in_)?(\w\w?)", stem)
    return f"{m[1]}-{'inner-' if m[2] else ''}{words[m[3]]}" if m else plain(re.sub(r"_h$", "_across", re.sub(r"_v$", "_down", stem))).replace("-anim", "")

def world(p):
    if m := re.fullmatch(r"packs/(buildings|objects|backgrounds|tiles)/([^/]+)/([^/]+)\.png", p):
        kind, folder, stem = m.groups(); folder = folder.replace("_night", " at night").replace("_anim", "")
        if kind == "tiles": stem = sides(stem)
        return f"{kind}/{plain(folder).replace('-', ' ')}/{plain(stem)}.png"

def screen(p):
    if m := re.fullmatch(r"packs/icons/([^/]+)/([^/]+)\.png", p):
        folder, stem = m.groups(); return f"icons/{ {'extras': 'basics', 'coin_spin': 'moving', 'gem_sparkle': 'moving', 'chest_opening': 'moving', 'potion_bubble': 'moving'}.get(folder, folder)}/{plain(stem)}.png"
    if m := re.fullmatch(r"packs/ui/([^/]+)/([^/]+)\.png", p):
        folder, stem = m.groups(); names = {"font": "numbers white", "font_crit": "numbers gold", "font_heal": "numbers green", "boss_bar": "boss bar"}
        return f"interface/{names.get(folder, folder)}/{plain(stem)}.png"

def effects(p): return (m := re.fullmatch(r"packs/effects/([^/]+)/([^/]+)\.png", p)) and f"{plain(m[1]).replace('8f', '8-frames')}/{plain(m[2]).replace('8f-', '8-frames-')}.png"
def sounds(p): return (m := re.fullmatch(r"(sounds|music)/([^/]+)\.wav", p)) and f"{m[1]}/{plain(m[2])}.wav"

SAME = "All five packs of this maker share one set of 32 colors, so they fit together."
NAMES = "The maker's pages are in Korean; the names were English already. Underscores became dashes."
PACKS = {
    "pixel-fantasy-characters": (characters, "Pixel Fantasy Characters", "Characters and items", PAINTED + ".", "",
        "54 tiny heroes, villagers, animals and monsters that walk in four directions, 29 of them also attacking, getting hurt and dying, and three bigger bosses: a dragon, a lich and a slime king. With still pictures of everyone, and faces with moods for nine heroes.",
        "characters heroes villagers monsters animals boss dragon knight wizard skeleton slime top-down animated walk portraits".split(), ["Every character has one folder with all its frames. Each frame is its own picture."]),
    "pixel-fantasy-world": (world, "Pixel Fantasy World", "Tilesets and backgrounds", PAINTED + ". The ground tiles, the small breaking things and the backgrounds were drawn by the maker's code without AI.", "",
        "A small fantasy world: 18 buildings by day and by night, ground tiles of 16 pixels for grass, roads, shores, caves and dungeons, moving water and lava, trees, signs, chests, doors and market things, and backgrounds of a forest, a cave, a village and a castle.",
        "tiles 16x16 tileset top-down village town dungeon cave buildings objects trees chest water background".split(), ["The edges of the ground tiles have names in words now, such as grass-corner-top-left, in place of letters."]),
    "pixel-fantasy-icons-and-interface": (screen, "Pixel Fantasy Icons and Interface", "Icons and interface", PAINTED + ". The windows, buttons, bars and digits were drawn by the maker's code without AI.", "",
        "Everything for the screen of a small fantasy game: icons of weapons, armor, potions, food, tools, ores, keys and 16 states such as burning or asleep, with windows, buttons, bars, hearts, speech bubbles, feelings, cursors and three sets of digits.",
        "icons items ui hud inventory weapons potions food status hearts bars buttons windows cursor digits".split(), []),
    "pixel-fantasy-effects": (effects, "Pixel Fantasy Effects", "Effects", PAINTED + ".", "",
        None, "effects vfx animated explosion fireball slash lightning heal magic projectile weather rain snow hit status".split(), ["Each frame is its own picture, in a folder for each effect."]),
    "retro-fantasy-sounds": (sounds, "Retro Fantasy Sounds", "Sounds and voices", "The maker says code puts the sounds together, and doesn't mention an AI model. Their pictures are made with AI", "",
        "30 short retro sounds for a fantasy game, such as hits, arrows, spells, a boss roar, breaking pots, doors, chests, coins and a fanfare, and three loops of chiptune of 8 seconds: town, dungeon and boss.",
        "sound effects retro 8-bit chiptune music loop fantasy rpg hit sword magic door chest coin boss".split(), ["Left out: 12 sounds the maker took from Kenney."]),
}

for name, (where, title, kind, ai, _, about, tags, changes) in PACKS.items():
    out = start("psy88620__" + name); seen = {}; twice = []
    for p, i in sorted(files.items()):
        if "_preview" in p or p.endswith(".gif") or not (to := where(p)): continue
        data = z.read(i); h = hashlib.md5(data).digest()
        if h in seen: twice.append((to, seen[h]))
        seen[h] = to; t = out / to; assert not t.exists(), (to, p); t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(data)
    print(name, len(twice), "the same", twice[:12])
    notes(files, z, out, REPO)
    if about is None: n = len([d for d in out.iterdir() if d.is_dir()]) - 1; about = f"{n} small moving effects, most of them 32 pixels (bits of weather 16, warnings on the ground up to 64): slashes, explosions, fireballs, lightning, ice, healing, magic circles, arrows and bolts in flight, signs over a sleeping hero, red warnings before a boss strikes, dust, rain and fog."
    card(out, title=title, maker="psy88620", page="https://github.com/" + REPO, license="CC0", kind=kind, about=about, tags=(STYLE if kind != "Sounds and voices" else []) + tags, asks=FREE, ai=ai, changes=changes + ([SAME] if kind != "Sounds and voices" else []) + [NAMES])

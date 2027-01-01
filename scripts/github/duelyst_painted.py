"""The painted art of OpenDuelyst (github.com/open-duelyst/duelyst, CC0): places, heroes and the interface of a card game.

Run: uv run --with numpy --with pillow python -X utf8 scripts/github/duelyst_painted.py <folder with the repo zip> [places heroes interface]
Takes the large version of every picture, gives it a name that says what it shows, and puts the loot crates together from their seven parts.
Left out: sky photos that don't look like the studio's own, shadow masks, the game's name and logo, pictures with words, shop banners, and guests from other companies.
"""
import hashlib, io, json, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "clean"; PAGE = "https://github.com/open-duelyst/duelyst"; ZIP = "open-duelyst__duelyst.zip"
CHANGES = ["The large version of each picture, with a name that says what it shows.", "Full figures are cut to what is painted, and the loot crates put together from their parts."]
CODEX = dict(x.split(" ", 1) for x in """1 dark red valley;2 glowing crater;3 jungle with dragon egg;4 giant roots;5 red crystal cliffs;6 hall of colored light;7 red planets;8 twisted tree and moon;9 ruins on a cliff;10 frozen canyon;11 blue mountains;12 pink valley with lake;13 desert rock arch;14 golden cave;15 red palace city;16 white hall in battle;17 scholar with blue light;18 purple coast with rocks;19 frozen monument;20 purple ruins;21 teal cave;22 ridge with pillars at sunset;23 orange canyon;24 desert with pillars""".split(";"))
GATES = dict(x.split(" ", 1) for x in """001 gate at a great tree;002 gate in red rocks;003 round red gate in the jungle;004 gate between skull rocks;005 gate in a purple canyon;007 round gate with a tree;010 ice gate;012 gate in a rock tower;013 dark crystal gate;014 stone ring gate;015 crystal burst gate""".split(";"))
PLAY = {"arenagauntlet": "crowd of monsters", "bossbattle": "golden mech", "festive": "purple city", "rankedladder": "blue hall with sword", "rift": "fiery rift", "sandbox": "dark tree monster", "unranked": "white hall with window"}
SCENES = {"frostfire": "coast city at sunset", "load": "misty canyon", "magaari_ember_highlands": "green highlands", "obsidian_woods": "blue rock woods", "shimzar": "jungle lake", "vetruvian": "desert at night"}
BOARDS = {"battlemap0": "blue harbor", "battlemap1": "dark garden", "battlemap2": "golden sand", "battlemap3": "misty cliffs", "battlemap4": "dark cave", "battlemap5": "jungle waterfall", "battlemap6": "night lanterns", "battlemap7": "storm", "abyssian": "purple crystals", "redrock": "red rock", "shimzar": "jungle beast", "vanar": "ice"}
HEROES = {"f1": "argeon sun knight", "f1alt": "ziran sun archer", "f1third": "brome flame knight", "f2": "kaleos blade dancer", "f2alt": "reva red ninja", "f2third": "shidai green ninja", "f3": "zirix desert lancer", "f3alt": "sajj desert queen", "f3third": "ciphyron desert sorcerer", "f4": "lilithe demoness", "f4alt": "cassyva shadow sorceress", "f4third": "maehv whip demoness", "f5": "vaath lizard brute", "f5alt": "starhorn horned lizard", "f5third": "ragnora beast mother", "f6": "faie snow hunter", "f6alt": "kara ice warrior", "f6third": "ilena ice mage", "boss_1": "calibero golden mech"}
SIDES = {"abyssian": "shadow", "lyonar": "sun", "magmar": "beasts", "songhai": "ninjas", "vanar": "ice", "vetruvian": "desert", "neutral": "others"}
COLORS = {"f1": "blue", "f2": "red", "f3": "gold", "f4": "purple", "f5": "green", "f6": "ice"}
CAMPS = {"f1": "sun", "f2": "ninja", "f3": "desert", "f4": "shadow", "f5": "beast", "f6": "ice"}
NOT = re.compile(r"brand_|paypal|promo|_special|humble|_test|_expand|replace_indicator|replaced\.|ticket|noise|outline_glow|glow_map|fluid|battle_map|menu_icon|main_menu_icon|bundle|contents|snapshot|activity_anim|vs_crest|ui/icon\.|product_10_orbs|silenced|toast|product_bg|/gift/|loot_crate_(back|front|top|bottom|sphere)|phalanx|/rain\.|rift/|unknown|cube_map|shadow_map|crest_\w+_shadow|glow_outline\.jpg|vignette|blurred|/hex-bg|noise", re.I)
GROUPS = [("cards", r"^(card_backgrounds|ui/card_|ui/collection_card)"), ("crests and ranks", r"^(crests|season_rewards|ribbons|arena/key_blades|ui/ranked)"), ("orbs, keys and gems", r"^(booster_pack_opening/booster_orb|shop/product|shop/.*premium|shop/premium|loot_crates|core_gem|free_card)"), ("opening machine", r"^booster_pack_opening"),
          ("symbols", r"^(modifiers|ui/icon_|ui/mouse|ui/utility_menu|decals|runes|ui/mulligan_x)"), ("board tiles", r"^(tiles/tile_|ui/target|ui/matchmaking)"), ("particles", r"^particles|particle"), ("buttons, panels and rings", r"^(ui|arena|battlelog|tutorial|profile_icons/borders)")]


def words(s): return re.sub(r"[^a-z0-9]+", "-", s.lower().replace("'", "")).strip("-")


def save(job):
    at, parts, out, cut = job; z = zipfile.ZipFile(at); pic = None
    for n in parts:
        p = Image.open(io.BytesIO(z.read(n)))
        if pic is None and n.endswith(".jpg") and len(parts) == 1 and not cut:
            out = out.with_suffix(".jpg"); out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(z.read(n)); return out
        p = p.convert("RGBA"); pic = p if pic is None else Image.alpha_composite(pic, p)
    if pic.getextrema()[3][1] < 12: return None
    if cut: pic = pic.crop(pic.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox()); pic.thumbnail((cut, cut), Image.Resampling.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    if pic.getextrema()[3][0] == 255 and max(pic.size) > 1000: out = out.with_suffix(".jpg"); pic.convert("RGB").save(out, quality=93)
    else: pic.save(out, optimize=True)
    return out


def pack(folder, title, kind, about, tags, jobs):
    to = OUT / folder; to.mkdir(parents=True, exist_ok=True); assert len({j[1] for j in jobs}) == len(jobs), [j[1] for j in jobs if [k[1] for k in jobs].count(j[1]) > 1][:9]
    with ProcessPoolExecutor(6) as x: made = [m for m in x.map(save, [(AT, p, to / (o + ".png"), c) for p, o, c in jobs], chunksize=2) if m]
    seen = {}
    for f in made:
        if (k := hashlib.sha256(f.read_bytes()).digest()) in seen: print("same as", seen[k].name, "->", f.name); f.unlink()
        else: seen[k] = f
    (to / "pack.json").write_text(json.dumps({"title": title, "maker": "Counterplay Games", "page": PAGE, "license": "CC0", "kind": kind, "about": about.format(n=len(seen)), "tags": tags, "ai": "no", "changes": CHANGES}, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(folder, len(seen), sum(f.stat().st_size for f in seen.values()) // 10 ** 6, "MB")


if __name__ == "__main__":
    AT = Path(sys.argv[1]) / ZIP; which = sys.argv[2:] or ["places", "heroes", "interface"]; names = zipfile.ZipFile(AT).namelist(); R = names[0] + "app/resources/"
    best = {}  # a picture without "@2x" in its name: its largest version
    for n in sorted(names):
        if n.startswith(R) and n.endswith((".png", ".jpg")):
            k = re.sub(r"@\dx(?=\.)", "", n[len(R):])
            if k not in best or "@2x" in n: best[k] = n
    def pick(rule): return [(k, m) for k in best if (m := re.fullmatch(rule, k))]
    if "places" in which:
        jobs = [([best[k]], "painted scenes/" + words(CODEX[m[1]]), 0) for k, m in pick(r"codex/chapter(\d+)_background\.jpg")] + [([best[k]], "tall scenes/" + words(CODEX[m[1]]) + "-tall", 0) for k, m in pick(r"codex/chapter(\d+)_preview\.jpg")]
        jobs += [([best["codex/generic_background.jpg"]], "painted scenes/library", 0), ([best["codex/generic_preview.jpg"]], "tall scenes/library-tall", 0)]
        jobs += [([best[k]], "tall scenes/" + words(GATES[m[1]]), 0) for k, m in pick(r"challenges/gate_(\d+)\.jpg") if m[1] in GATES] + [([best[k]], "tall scenes/" + words(PLAY[m[1]]), 0) for k, m in pick(r"play/play_mode_(\w+)\.jpg") if m[1] in PLAY]
        layer = lambda own, file: words(re.sub("^(scene_load_|" + own + "_)", "", file).replace("middleground", "midground")).replace("bg", "background")
        jobs += [([best[k]], f"scenes in layers/{SCENES[m[1]]}/{layer(m[1], m[2])}", 0) for k, m in pick(r"scenes/(\w+)/(\w+)\.\w+")]
        jobs += [([best[k]], f"battle boards/{BOARDS[m[1]]}/{layer(m[1], m[2])}", 0) for k, m in pick(r"maps/(\w+)/(\w+)\.\w+")] + [([best[k]], f"battle boards/{BOARDS[m[1]]}/{layer(m[1], m[2])}", 0) for k, m in pick(r"maps/(battlemap\d)_(\w+)\.\w+")]
        pack("counterplay-games__duelyst-painted-places", "Duelyst Painted Places", "Tilesets and backgrounds", "{n} large painted pictures of fantasy places from the strategy game Duelyst: canyons, caves, ruins, deserts, ice and jungles, tall ones for phones and menus, 12 battle boards and 6 scenes in layers that can move at their own speed.",
             ["background", "painted", "fantasy", "landscape", "parallax", "layers", "battle", "board", "desert", "ice", "jungle", "cave", "canyon", "ruins", "gate", "city", "menu", "loading screen", "concept art", "strategy"], jobs)
    if "heroes" in which:
        jobs = [([best[k]], f"full figures/{words(HEROES[m[1]])}", 2048) for k, m in pick(r"generals/general_(\w+)\.png") if m[1] in HEROES]
        jobs += [([best[k]], f"portraits/{words(HEROES[m[1].replace('-', '')])}-badge", 0) for k, m in pick(r"generals/general_portrait_image_hex_([\w-]+)\.png") if m[1].replace("-", "") in HEROES]
        jobs += [([best[k]], f"portraits/{words(HEROES[m[1]])}-portrait", 0) for k, m in pick(r"generals/general_portrait_image_(f\w+)\.png") if m[1] in HEROES]
        jobs += [([best[k]], f"full figures/boss-{words(m[1])}", 2048) for k, m in pick(r"boss_battles/(?:boss_)?(\w+?)_versus_portrait\.png") if m[1] != "calibero"]
        jobs += [([best[k]], f"portraits/boss-{words(m[1])}-badge", 0) for k, m in pick(r"boss_battles/(?:boss_)?(\w+?)_portrait(?:_image)?_hex\.png")]
        for k, m in pick(r"profile_icons/([a-z]+)_(\w+)\.\w+") + pick(r"profile_icons/()(\w+)\.\w+"):
            if "tournament" not in k and (m[1] in SIDES or not m[1] and k.split("/")[1].split("_")[0] not in SIDES): jobs.append(([best[k]], f"square faces/{SIDES.get(m[1], 'others')}/{words(m[2])}", 0))
        for k, m in pick(r"emotes/([^/]+)/(\w+)\.png"):
            who = HEROES.get(m[1].replace("_", "")); jobs.append(([best[k]], f"moods/{who or words(m[1].replace('humblebundle', 'ring')).replace('-', ' ')}/{words(m[2])}", 0))
        seen = set(); jobs = [j for j in jobs if not (j[1] in seen or seen.add(j[1]))]
        pack("counterplay-games__duelyst-heroes", "Duelyst Heroes", "Characters and items", "{n} painted pictures of the heroes of the strategy game Duelyst: full figures, portraits and badges of 18 heroes, their faces in 11 moods from happy to asleep for dialogs and chat, and square faces of other fighters and monsters.",
             ["character", "portrait", "face", "emote", "expression", "dialog", "avatar", "fantasy", "hero", "knight", "ninja", "demon", "monster", "villain", "boss", "painted", "card game", "visual novel", "profile picture"], jobs)
    if "interface" in which:
        jobs = []
        for k in best:
            if NOT.search(k) or re.search(r"profile_icons/(?!borders)|tiles_(board|action)|tile_sprites|treasurechest|tile_mana\.", k): continue
            g = next((g for g, rule in GROUPS if re.search(rule, k)), None)
            if g: jobs.append(([best[k]], f"{g}/{words(re.sub(r'(^|_)(f[1-6])(?=_|$)', lambda m: m[1] + (CAMPS if re.match('crests|ribbons|runes', k) else COLORS)[m[2]], re.sub(r'^(product|collection_card|season|tile)_', '', k.split('/')[-1].rsplit('.', 1)[0]) if 'key_blades' not in k else 'winged badge ' + k.split('/')[-1][:-4]))}", 0))
        for d in sorted({m[1] for k, m in pick(r"loot_crates/((?:mystery/)?\w+)/loot_crate_top\.png")}):
            own = {"gift": "stone", "t1": "silver", "t2": "gold", "t3": "royal", "boss": "boss", "frostfire": "fire", "frostfire_premium": "ruby"}[d.split("/")[-1]]
            jobs.append(([best[f"loot_crates/{d}/loot_crate_{p}.png"] for p in ("back_left", "back_right", "bottom", "sphere", "front_left", "front_right", "top")], f"orbs, keys and gems/loot-crate-{own}", 0))
            if (k := f"loot_crates/{d}/loot_crate_key.png") in best: jobs = [j for j in jobs if j[0] != [best[k]]] + [([best[k]], f"orbs, keys and gems/key-{own}", 0)]
        count = {}
        jobs = [(p, o + (f"-{count[o]}" if count.update({o: count.get(o, 0) + 1}) or count[o] > 1 else ""), c) for p, o, c in jobs]
        pack("counterplay-games__duelyst-card-game-interface", "Duelyst Card Game Interface", "Icons and interface", "{n} pieces of the interface of the card game Duelyst: card frames and backs in many colors, glowing buttons, panels, rings, crests, ranks, loot crates with keys, orbs, gems, rune signs, cursors, board markers and soft particles.",
             ["interface", "ui", "card game", "card", "card back", "card frame", "button", "panel", "crest", "rank", "badge", "loot box", "key", "gem", "orb", "rune", "cursor", "particle", "fantasy", "sci-fi"], jobs)

"""Six packs from six repos for v1.16.0: Phi's isometric pixel art without the pieces that carry a company's logo, two drum machines, a toy organ, songs, and two sets of textures.
Run: uv run --with numpy --with pillow python -X utf8 mixed.py <folder with the zips> [phi drums organ songs wrad decay]"""
import io, re, sys
import numpy as np
from PIL import Image
from collect import FREE, SILENT, card, notes, start, zipped

Image.MAX_IMAGE_PIXELS = None
KIND = {"F": "FreeObject", "P": "PremiumObject", "Q": "QuestObject", "B": "Baseplate", "W": "Wallpaper"}
PHI = """
characters: F100001 cube with eyes; Q100142 zombie cube; P102201 sushi cube egg; P102202 sushi cube salmon; P102203 sushi cube salmon roe; P101003 blue alien; P101004 alien queen and two maids; P101005 big alien robot; P101008 astronaut; P101009 three floating astronauts; P101201 crowd; P101202 dancers; P101312 walking cassette player; P101905 green ghost sweeping coins; P101907 orange ghost sweeping coins x; P101908 orange ghost sweeping coins y; P101909 orange ghost hiding; P102104 surfer; Q100034 candle monster; Q100035 bear monster; Q100036 cable snake; Q100302 courier with motorbike; Q100303 two people with bags; Q101302 robot; Q102302 desert knight; Q102303 fire knight; Q102304 highland knight; Q102305 ice knight; Q102001 zombie workers; Q105501 burning fox; Q105801 head with cables; Q105802 head with dark glasses; Q105804 head with four pictures; Q199901 samurai cube; P101402 flying owl; P100605 robot bull; Q100340 bat blue; Q100341 bat violet; Q100342 bat pink
building site: F100201 workers 1; F100202 workers 2; F100203 workers 3; F100403 workers laying a lawn; F100513 road painter back left; F100514 road painter front right; F100515 road painter back right; F100516 road painter front left; Q100310 site office; Q101801 helmet on bricks; Q105901 excavator; P101804 traffic cone
factory: F101702 conveyor orange; F101703 conveyor yellow; F101704 conveyor teal; F101705 empty cart; Q100708 gas machine small; Q100709 gas machine large; Q100710 gas machine huge; Q100711 gas machine mega; Q100712 broken conveyor; Q100714 conveyor being mended; Q100715 traffic cone machine; Q100716 cart with barrels; Q100718 shelf with barrels
streets: F100501 plain; F100502 straight x; F100503 straight y; F100504 crossing; F100505 corner top; F100506 corner right; F100507 corner left; F100508 corner bottom; F100509 zebra crossing x; F100510 zebra crossing y; F101301 rails; P101403 street lamp green; P101404 street lamp red
dungeon: F100701 wall straight x; F100702 wall straight y; F100703 wall corner left; F100704 wall corner right; F100705 wall corner top; F100706 wall corner bottom; F100707 wall cross; P101101 stones with candles; P101102 stair with a bear; P101103 stair with a bull; P101104 stair from behind; P101105 arch; P101107 palisade; P101108 lava pit; P101109 pit with bars; P101110 pit with a hand; P101111 pit with a ghost; P101112 pit with a prisoner; P101113 wooden tower; Q100313 castle with yellow helmets
fences and nature: F100801 fence straight x; F100802 fence straight y; F100803 fence corner left; F100804 fence corner right; F100805 fence corner top; F100806 fence corner bottom; F100304 pond; F100404 blocky tree 1; F100407 blocky tree 2; P102101 palm; Q103505 tree with hearts and messages; Q105701 old tree; Q103604 mirror with mushrooms; Q103603 two mirrors; P101405 white cloud; P101406 dark cloud; P101711 dust cloud
beach and pool: P102106 beach ball; P102107 sand castle; P102108 bench; P102109 boardwalk; P102110 flamingo ring; P102111 lifeguard; Q100505 paddling pool; Q105203 small pool party; Q105204 large pool party; Q105206 birds on a flamingo ring; Q105208 disc jockey with treasure chests; Q105209 beach hut; Q100506 camper van with a dog; Q100601 sailing ship; Q100308 whale submarine
vehicles: P100121 empty trailer; P100123 speaker trailer; P100401 helicopter with parcels; P101407 neon limousine short; P101408 neon limousine; P101409 neon limousine from behind; Q100113 neon limousine long; P102206 neon motorbike; Q100041 taxi; Q100053 capsule trailer; Q100321 tanker lorry; Q100361 flying cube
space: P100501 rocket blue; Q100372 rocket pale; Q105305 rocket white; Q105308 rocket slim; Q105309 rocket with boosters; P101010 crater 1; P101011 crater 2; P101012 crater 3; P101702 supernova; P101703 moon; P101704 rainbow planet; P101705 block planet; P101706 helmet planet; P101707 planet with a small moon; P101708 yellow star; P101709 gas planet; P101710 black ringed planet; P101606 black saucer with a cow; P101607 white saucer with a cow; Q105301 red planet airlock; Q105302 red planet base; Q105303 red planet rover; Q105313 red planet pool
buildings: P100902 battery tower; P101309 game cartridge tower; P102204 neon temple; P102205 neon house; Q100309 office tower at night; Q100322 gas station; Q100509 pink windmills; Q100604 museum; Q100605 aquarium; Q100702 bridge over a hole; Q100703 neon bridge; Q105702 green windmills; Q105403 blue pool; Q110406 car workshop; Q110407 fries stand; Q110411 bar in space; Q110409 stone throne; P102208 high rail; P102209 high rail coach; P102210 high rail train; P102211 neon road works
skate park: P101501 ramp low; P101502 ramp with a box; P101503 ramp high; P101805 tires
board games: F101401 table under a parasol; F101402 go stones black; F101403 go stones white; P101602 bowl of black go stones; P101603 bowl of white go stones; P101604 go stones black with a cow; P101605 go stones white with a cow; Q103701 go board; Q103702 balanced go stones; Q103703 go players; F101801 rook blue; F101802 rook green; F101803 rook red; F101804 rook yellow; Q103605 card of clubs; Q103606 card of diamonds; Q110203 wall of falling blocks
office and music: P101302 keyboard; P101303 briefcase; P101305 printer; P101307 endless stairs; P101308 desk with old computers; Q101005 disco light; Q101504 speaker small; Q101505 speaker large; Q101701 owl statue with a key; Q101702 owl statue; P100608 key statue; Q105409 hourglass
ground, thick: B100001 teal; B100002 yellow; B100003 maple wood; B100004 white; B100005 sand; B100006 old computer; B100007 dark gray; B100106 blue; B100207 green; B100308 red; B100409 walnut wood; B100501 orange; B100901 go board; B101001 black squares; B101101 racing stripes; B101201 factory; B101301 brown grid; B101401 neon city; Q100101 dungeon; Q100111 black; Q100121 straw; Q105304 red planet; Q110201 game console
ground, flat: W100002 warm stripes; W100003 checkers blue and orange; W100004 chess board; W100005 cobbles; W100006 dirt crossing; W100007 grid; W100008 highway; W100009 road crossing; W100010 tablecloth; W100011 cool stripes; W100012 pink and green; W100013 bright stripes; W100014 four colors; W100015 lilac; W100016 teal; W100101 dance floor; W100401 dungeon temple; W100601 circuit board; W100701 dots; W101001 wood; W101101 dark stripes; W101201 finishing line; W101301 purple stripes; W101401 maze; W101501 beach; W101601 neon lights; W101701 glass; Q100062 picnic blanket; Q100102 dungeon floor; Q100112 neon race track; Q100133 paper; Q103502 confetti; Q105312 red craters; Q105405 blue grid; P101902 grid going up; P101903 grid going down; Q110202 game level; Q110410 green tiles; Q110412 violet tiles"""

def phi():
    repo = "PHI-LABS-INC/phi-objects"; files, z = zipped(repo); out = start("phi-labs__isometric-pixel-world"); n = 0; by = {}
    for p in files:
        m = re.fullmatch(r"assets/(\w+)/1x/(\d+)_.+_1x\.png", p)
        if m: by.setdefault((m[1], m[2]), []).append(p)
    for line in PHI.strip().split("\n"):
        folder, things = line.split(": ", 1)
        for t in things.split("; "):
            key, name = t.split(" ", 1); p, = by[KIND[key[0]], key[1:]]
            to = out / folder / (name.replace(" ", "-") + ".png"); assert not to.exists(), to; to.parent.mkdir(exist_ok=True); to.write_bytes(z.read(files[p])); n += 1
    notes(files, z, out, repo, ["README.md", "LICENSE"])
    card(out, title="Isometric Pixel World", maker="Phi Labs", page="https://github.com/" + repo, license="CC0", kind="Tilesets and backgrounds", asks=FREE, ai=SILENT,
         about=f"{n} isometric pixel pieces by the studio eBoy and others for Phi's online world: a dungeon, streets, a building site, a factory, a beach, space and neon city, with people, robots, vehicles, board games and two sets of ground.",
         tags="isometric pixel-art city dungeon street factory beach space cyberpunk tiles buildings characters vehicles robots aliens construction".split(),
         changes=["Most pieces that show the logo of a company or of Phi stayed out; the maker's CC0 does not cover other companies' logos.", "New plain names, in folders by theme.", "Only the original size is here; for a larger one, scale by whole numbers without smoothing."])

def sounds(out, files, z, jobs):
    for p, to in jobs: t = out / (to + ".wav"); assert not t.exists(), to; t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(z.read(files[p]))
    return len(jobs)

def drums():
    repo = "MckAudio/MckSamplePacks"; files, z = zipped(repo); out = start("mckaudio__drum-machines"); jobs = []
    folder = {"BD": "bass drums", "SD": "snares", "HATS": "hi-hats and cymbals", "TOMS": "toms", "PERC": "percussion", "CLAP": "claps"}; one = {"BD": "bass-drum", "SD": "snare", "HATS": "hi-hat-or-cymbal", "TOMS": "tom", "CLAP": "clap"}
    for p in sorted(files):
        m = re.fullmatch(r"(TR8|RD6)/(\w+)/(\d+)_?(.*)\.wav", p)
        if not m: continue
        if m[1] == "TR8":
            style, what = m[4].split("_", 1); what = re.sub("([a-z])([A-Z])", r"\1-\2", what).replace("Hi-Hat", "Hihat").replace("Dum", "Drum").replace("Attack-BD", "bass-drum-attack").replace("Attack-SD", "snare-attack").replace("AttackBD", "bass-drum-attack").replace("AttackSD", "snare-attack").lower().replace("_", "-").replace("hihat", "hi-hat").replace("drrum", "drum").replace("snare-drum", "snare")
            to = f"modern/{folder[m[2]]}/{what}-{style}"
        else: to = f"analog/{folder[m[2]]}/{one[m[2]]}-{int(m[3])}"
        if any(t == to for _, t in jobs): to += "-b"
        jobs.append((p, to))
    n = sounds(out, files, z, jobs); notes(files, z, out, repo, ["README.md", "LICENSE"])
    card(out, title="Drum Machines", maker="MckAudio", page="https://github.com/" + repo, license="CC0", kind="Sounds and voices", asks=FREE, ai=SILENT,
         about=f"{n} single drum sounds recorded from two drum machines: bass drums, snares, hi-hats, cymbals, toms, claps, bongos, cowbells and whistles in the electronic styles of the 1980s, for rhythm games and for music a game makes as it goes.",
         tags="sounds drums percussion electronic retro 80s beat rhythm music samples sampler kick snare hi-hat clap".split(),
         changes=["The numbers at the end, such as 808 and 909, are the styles the machine calls them by.", "The repo's other two machines stayed out: they play recordings of their manufacturer, and a copy of those is not the repo owner's to give away."])

def organ():
    repo = "quedayone/Bontempi-X201"; files, z = zipped(repo); out = start("11d30__toy-organ"); jobs = []
    say = {"hat_c": "hi-hat-closed", "hat_o": "hi-hat-open", "kick": "kick", "sn": "snare", "clave": "clave", "Loop": "whole-rhythm-loop"}
    for p in sorted(files):
        m = re.fullmatch(r"samples/[^/]+/(?:bontempi_X201_)(.+)\.wav", p)
        if not m: continue
        s = m[1]; note = re.fullmatch(r"(Horn|Oboe|Organ|Piano|Strings|Free_Bass_n_Chord)_([A-G]#?)_(\d)", s)
        if note: k = {"Free_Bass_n_Chord": "bass and chord"}.get(note[1], note[1].lower()); jobs.append((p, f"{k}/{k.replace(' ', '-')}-{note[2].replace('#', '-sharp').lower()}-{note[3]}")); continue
        r, what = re.fullmatch(r"(.+?)_Slow_(.+)", s).groups(); w = what
        for a, b in say.items(): w = re.sub(rf"(?<![a-z]){a}(?![a-z])", b, w)
        r = r.lower().replace("_", " "); w = w.replace("_", "-"); jobs.append((p, f"rhythms/{r}/{r.replace(' ', '-')}-{'drum-' + w if w.isdigit() else w}"))
    n = sounds(out, files, z, jobs); notes(files, z, out, repo, ["README.md", "LICENSE"])
    card(out, title="Toy Organ", maker="11d30", page="https://github.com/" + repo, license="CC0", kind="Sounds and voices", asks=FREE, ai=SILENT,
         about=f"{n} sounds of a small Italian home keyboard: its horn, oboe, organ, piano and strings, four notes in each of three octaves, bass with chords, and six rhythms such as tango, waltz and disco, whole and as single drums.",
         tags="sounds music instrument organ keyboard toy retro lo-fi notes samples sampler drums loops".split(),
         changes=["Only the plain sounds are here; the copies for music programs are in the repo.", "The notes have plain names, such as organ-d-sharp-2."])

def songs():
    repo = "effacestudios/Royalty-Free-Music-Pack"; files, z = zipped(repo); out = start("efface-studios__royalty-free-music"); n = 0
    for p in sorted(files):
        if not p.endswith(".mp3"): continue
        b = z.read(files[p])
        if b[:3] == b"ID3": b = b[10 + sum((b[6 + i] & 127) << 7 * (3 - i) for i in range(4)):]   # the tag holds the same cover picture 41 times
        assert b[0] == 255 and b[1] >> 5 == 7 or not b[:64].strip(b"\0"), p
        (out / (p[:-4].lower().replace(" ", "-") + ".mp3")).write_bytes(b); n += 1
    notes(files, z, out, repo, ["README.md", "LICENSE"])
    card(out, title="Royalty Free Music", maker="Efface Studios", page="https://github.com/" + repo, license="CC0", kind="Music", asks=FREE, ai="The maker doesn't mention AI; the songs are from 2019, before AI music makers",
         about=f"{n} instrumental pieces of one and a half to two minutes, made on a computer, from calm and mysterious to fast: electronic, cinematic, hip-hop beats and dubstep.",
         tags="music electronic beats hip-hop dubstep cinematic background instrumental menu action mystery".split(), changes=["The cover picture inside each file is gone, which saves space; the sound is the same."])

NAMES = {"tech1": None, "tech20": None, "tech21": "electric box with a warning", "sign": None, "shed": None, "tech2": "fuse box", "tech3": "electric box six-sided", "tech4": "machine green and red", "tech5": "wall socket with a plug", "tech6": "light tube", "tech7": "signal lamp yellow", "tech8": "timer dial", "tech9": "multimeter black", "tech10": "gauges with cables", "tech11": "counter with glowing digits", "tech12": "telephone tester", "tech13": "display strip", "tech14": "desk tester", "tech15": "multimeter blue", "tech16": "oscilloscope small", "tech17": "power supply", "tech18": "oscilloscope large", "tech19": "spectrum analyzer", "bosse": "gray dog lying 1", "bosse2": "gray dog lying 2", "laika": "white dog 1", "laika2": "white dog 2", "feathered_beast": "white duck", "strange1": "stone face with leaves", "symbol": "clay tile with a sign", "board": "switch board yellow", "cargo1": "containers white", "cargo2": "containers 2", "cargo3": "containers blue"}

def wrad():
    repo = "wwwriks/wrad-textures"; files, z = zipped(repo); out = start("wriks__wrad-textures"); c = {"seamless": 0, "photos": 0}
    for p in sorted(files):
        m = re.fullmatch(r"(seamless|photo)/(.+)\.(png|jpg)", p)
        if not m or m[2].startswith("graffiti") or NAMES.get(m[2], "") is None: continue
        im = Image.open(io.BytesIO(z.read(files[p]))); k = {"photo": "photos"}.get(m[1], m[1]); c[k] += 1
        name = NAMES.get(m[2]) if k == "photos" and m[2] in NAMES else re.sub(r"(\d)", r" \1", m[2].replace("_", " "), count=1)
        if m[2] in ("symbol",): name = NAMES[m[2]]
        im.thumbnail((2048, 2048), Image.LANCZOS); im = im.convert("RGBA"); to = out / k / re.sub(r"\W+", "-", name.strip()); to.parent.mkdir(exist_ok=True)
        if im.getchannel("A").getextrema()[0] > 250: im.convert("RGB").save(str(to) + ".jpg", quality=93, subsampling=0)
        else: im.save(str(to) + ".png", optimize=True)
    notes(files, z, out, repo, ["README.md", "LICENSE"])
    card(out, title="Wrad Textures", maker="wriks", page="https://github.com/" + repo, license="CC0", kind="Textures and skies", asks=FREE, ai=SILENT,
         about=f"{sum(c.values())} textures from photos for first-person shooters and horror games in the style of the 1990s: {c['seamless']} that repeat without a seam, such as brick, concrete, rust, wood and grass, and {c['photos']} photos of doors, windows, machines, rubble and animals.",
         tags="textures photo seamless retro horror fps industrial urban brick concrete rust metal wood doors windows grunge".split(),
         changes=["Photos larger than 2,048 pixels were made smaller.", "Pictures without see-through parts are .jpg files now.", "Left out: graffiti by others, a sign, two photos put together, and two with a company's name on them."])

def decay():
    repo = "darriagada/Decay-Textures"; files, z = zipped(repo); out = start("darriagada__decay-textures"); n = s = 0
    for p in sorted(files):
        m = re.fullmatch(r"textures/raster/([^/]+)/(.+)\.png", p); v = re.fullmatch(r"textures/vector/raster/light/(\d+)\.png", p)
        if m:
            im = Image.open(io.BytesIO(z.read(files[p]))).convert("RGBA"); im.thumbnail((2048, 2048), Image.LANCZOS); assert im.getchannel("A").getextrema()[0] > 250, p
            to = out / {"Organic": "walls and wood", "Synthetic": "cardboard and plastic", "Dust & Grit": "dust"}[m[1]] / (re.sub(r"\W+", "-", m[2].lower().replace("(alt", "2").replace("(alternate", "2")).strip("-") + ".png"); to.parent.mkdir(exist_ok=True); im.convert("L").save(to, optimize=True); n += 1
        elif v:
            im = Image.open(io.BytesIO(z.read(files[p]))).convert("RGBA"); a = np.asarray(im.getchannel("A"))
            if a.mean() / 255 < .002: continue
            to = out / "see-through stains" / f"stain-{v[1]}.png"; to.parent.mkdir(exist_ok=True); im.save(to, optimize=True); s += 1
    notes(files, z, out, repo, ["README.md", "LICENSE"])
    card(out, title="Decay Textures", maker="darriagada", page="https://github.com/" + repo, license="CC0", kind="Textures and skies", asks=FREE, ai=SILENT,
         about=f"{n} black and white grunge textures made from photos of dirt, dust, cracked paint, mold, scratches, cardboard and plastic, and {s} black stains on a see-through ground, to lay over walls, screens and menus.",
         tags="textures grunge dust dirt scratches cracks overlay decal masks black-and-white horror".split(),
         changes=["The pictures were up to 4,272 pixels wide and are 2,048 now.", "Stains that were all but empty stayed out. The repo also has them for Adobe Illustrator."])

if __name__ == "__main__":
    for job in sys.argv[2:] or ["phi", "drums", "organ", "songs", "wrad", "decay"]: globals()[job]()

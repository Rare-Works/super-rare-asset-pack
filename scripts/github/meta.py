"""Meta's open sounds as five packs: the Oculus Audio Pack (CC-BY 4.0) under its first file names, in folders by use, and four instruments (CC0), a file for each note.
The repo's piano is Opus in .ogg files, which Unity and Godot cannot read, so that one is made from the full recordings; the bass is only on the releases page.
Run: uv run --with soundfile --with numpy --with pillow python -X utf8 meta.py <folder with the zips, and with meta-open-sound-meta-piano-wav.zip and meta-open-sound-meta-electric-bass-ogg.zip from the releases page>"""
import io, json, re, zipfile
from collections import Counter
from collect import FREE, SILENT, SRC, card, notes, start, zipped

REPO = "facebookincubator/Meta-open-sound"; files, z = zipped(REPO); PAGE = "https://github.com/" + REPO
LINE = '"Oculus Audio Pack 01" by Oculus VR, LLC (https://developers.meta.com/vr/downloads/package/oculus-audio-pack-1/), licensed under CC BY 4.0. Files renamed.'
FOLDER = {"01": "horror", "02": "footsteps, hits and drops", "03": "places and weather", "04": "machines and switches", "05": "interface", "06": "voices and animals", "07": "doors", "08": "short tunes", "09": "car", "10": "things to handle"}
WORDS = [("^(creepy|action|ambien[tc]e?|indoor|ui|voice|sting|interaction)_", ""), ("^doors_", "door_"), ("_shoe_", "_"), ("^animal_", ""), ("^body_movement_clothing_generic", "moving_clothes"), ("^body_movement_withgear", "moving_with_gear"), ("^body_movement_", "moving_"), ("guit_", "guitar_"), ("_neg$", "_sad"), ("_pos$", "_happy"), ("orch$", "orchestra"), ("crash_cym$", "crash_cymbal"), ("_obj\\b", "_object"), ("_obj_", "_object_"), ("frontdoor", "front_door"), ("(death|hurt)s$", r"\1"), ("deathscream", "death_scream"), ("^shell_casing", "bullet_shell"), ("^casual_musical", "musical"), ("^casual_pops", "pops"), ("euro_", "european_"), ("^(female|male|giant|ogre|troll)(_\\d\\d)?_", lambda m: f"{m[1]}{m[2] or ''}/{m[1]}{m[2] or ''}_")]

def plain(n):
    for a, b in WORDS: n = re.sub(a, b, n)
    return n.replace("_", "-")

def copy(out, to, p): t = out / to; assert not t.exists(), to; t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(z.read(files[p]))

def oculus():
    base = "corpora/oculus-audio-pack/"; out = start("oculus-vr__oculus-audio-pack"); sounds = [s for p in files if re.fullmatch(base + r"index/\w+\.json", p) for s in json.loads(z.read(files[p]))["sounds"]]; taken = Counter()
    for s in sorted(sounds, key=lambda s: s["id"]):
        w = s["provenance"]; name = FOLDER[w["source_collection"][:2]] + "/" + plain(w["original_name"]); loop = "-loop" if s["classification"]["loop"] else ""
        for t in s["takes"]: taken[name] += 1; n = taken[name]; copy(out, f"{name}{'' if len(s['takes']) == 1 and n == 1 else f'-{n}'}{loop}.ogg", f"{base}ogg/{t['file'][:-4]}.ogg")
    (out / "from the maker").mkdir()
    for f in ("LICENSE", "ATTRIBUTION.md"): (out / "from the maker" / (f if "." in f else f + ".txt")).write_bytes(z.read(files[base + f]))
    card(out, title="Oculus Audio Pack", maker="Oculus VR", page=PAGE, license="CC-BY 4.0", credit=LINE, kind="Sounds and voices",
         about="508 recorded sounds from Oculus for games and VR: footsteps on six kinds of ground, punches, drops, doors, machines, weather, cities and forests, horror, seven sets for menus, short tunes for winning and losing, and the cries and laughs of people, a giant, an ogre and a troll.",
         tags="sounds sfx footsteps ui doors ambience weather horror voices monsters music-stings impact vr realistic".split(), asks="Credit, with the line above.", ai="The maker doesn't mention AI; the files are from 2015, before AI sound makers",
         changes=["The repo named them by a code for sound libraries, such as FEETHmn_ShoeSnowWalk_OS_03; they have their first names of 2015 again, a little plainer, in ten folders by use.", "These are the maker's .ogg files. The full .wav files are on the releases page of the repo.", "A name that ends in loop plays round and round without a gap."])

def vorbis(data, to):
    import soundfile
    to.parent.mkdir(parents=True, exist_ok=True); a, rate = soundfile.read(io.BytesIO(data), dtype="float32", always_2d=True)
    with soundfile.SoundFile(str(to), "w", rate, a.shape[1], format="OGG", subtype="VORBIS", compression_level=.5) as f:   # in parts: the library can crash on a long sound at once
        for i in range(0, len(a), 48000): f.write(a[i:i + 48000])

def bass():
    b = zipfile.ZipFile(SRC / "meta-open-sound-meta-electric-bass-ogg.zip"); out = start("meta__open-electric-bass")
    for p in sorted(b.namelist()):
        if not p.endswith(".ogg"): continue
        string, style, note = re.fullmatch(r"INSBassElectric_String([EADG])_(Finger|Pick|Vintage)_([A-G]s?\d)_01\.ogg", p.split("/")[-1]).groups()
        to = out / style.lower() / f"electric-bass-{note.replace('s', '-sharp-').lower() if 's' in note else note.lower()}-string-{string.lower()}.ogg"; assert not to.exists(); to.parent.mkdir(exist_ok=True); to.write_bytes(b.read(p))
    (out / "from the maker").mkdir()
    for f in ("LICENSE", "README.md"): (out / "from the maker" / (f if "." in f else f + ".txt")).write_bytes(b.read("meta-electric-bass/" + f))
    card(out, title="Open Electric Bass", maker="Meta", page=PAGE, license="CC0", kind="Sounds and voices", about="An electric bass with four strings, note by note from the open string to the 12th fret, played with the finger, with a pick and with the tone turned down for an old mellow sound: 156 long notes for a bass the player can play, or for music that a game makes as it goes.",
         tags="sounds music instrument notes samples sampler acoustic realistic bass guitar strings rock".split(), asks=FREE, ai=SILENT,
         changes=["Each file says its note now, such as c-sharp-2, and its string, in a folder for how it is played.", "These are the maker's .ogg files. The full .wav files are on the releases page of the repo.", "The maker's .sfz list for music programs stayed out, because it goes by the old names; it is on the same page."])

def instrument(key, title, word, about, tags):
    base = f"systems/instruments/meta-{key}/"; out = start(f"meta__{title.lower().replace(' ', '-')}")
    full = zipfile.ZipFile(SRC / "meta-open-sound-meta-piano-wav.zip") if key == "piano" else None
    for p in sorted(files):
        if not (p.startswith(base + "ogg/") and p.endswith(".ogg")): continue
        stem = p.split("/")[-1][:-4]; m = re.fullmatch(r"INS\w+?_(?:String(\w+)_)?Vel(\d\d)\w*?_([A-G]s?\d)_01", stem); assert m, stem
        string, vel, note = m.groups(); folder = LOUD[key][int(vel) - 1]
        to = f"{folder}/{word}-{note.replace('s', '-sharp-').lower() if 's' in note else note.lower()}" + (f"-string-{ {'LowE': 'low-e', 'HighE': 'high-e'}.get(string, string.lower())}" if string else "") + ".ogg"
        if full: vorbis(full.read(stem + ".wav"), out / to)
        else: copy(out, to, p)
    (out / "from the maker").mkdir(); (out / "from the maker" / "LICENSE.txt").write_bytes(z.read(files[base + "LICENSE"])); (out / "from the maker" / "README.md").write_bytes(z.read(files[base + "README.md"]))
    card(out, title=title, maker="Meta", page=PAGE, license="CC0", kind="Sounds and voices", about=about, tags="sounds music instrument notes samples sampler acoustic realistic".split() + tags, asks=FREE, ai=SILENT,
         changes=["Each file says its note now, such as c-sharp-4, in a folder for how hard it is played.", "The .ogg files are made from the maker's full .wav files, in stereo, because the maker's own are Opus inside, which Unity and Godot cannot read." if full else "These are the maker's .ogg files. The full .wav files are on the releases page of the repo.", "The maker's .sfz list for music programs stayed out, because it goes by the old names; it is in the repo."])

LOUD = {"piano": ("very soft", "medium soft", "medium loud", "loud"), "nylon-guitar": ("finger", "light pick", "firm pick"), "steel-guitar": ("soft", "medium", "loud")}
if __name__ == "__main__":
    oculus(); bass()
    instrument("piano", "Open Piano", "piano", "Every one of the 88 keys of a warm upright piano, recorded one note at a time and at four strengths from very soft to loud: 352 notes for a piano the player can play, or for music that a game makes as it goes.", ["piano", "keys", "keyboard"])
    instrument("nylon-guitar", "Open Nylon Guitar", "nylon-guitar", "A classical guitar with nylon strings, note by note on all six strings, played with the finger, with a light pick and with a firm pick: 348 notes for a guitar the player can play, or for music that a game makes as it goes.", ["guitar", "strings", "classical"])
    instrument("steel-guitar", "Open Steel Guitar", "steel-guitar", "A western guitar with steel strings, note by note on all six strings at three strengths from soft to loud: 375 notes for a guitar the player can play, or for music that a game makes as it goes.", ["guitar", "strings", "folk", "western"])

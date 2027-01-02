"""The Versilian Community Sample Library (CC0) as eight packs of instruments: every note and every hit as its own .ogg file, in a folder for each instrument.
Most names in the library give a note one octave too low (middle C as c3); here c4 is middle C for all of them, measured from the sounds. Each instrument is made louder as a whole.
Run: uv run --with soundfile --with numpy --with pillow python -X utf8 vcsl.py <folder with sgossner__VCSL.zip> [pack ...]"""
import io, re, sys, zipfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from collect import FREE, SILENT, card, start

ZIP = sys.argv[1] + "/sgossner__VCSL.zip" if len(sys.argv) > 1 else ""; PAGE = "https://github.com/sgossner/VCSL"
LOUD = dict(pppp="barely", ppp="softest", pp="very-soft", p="soft", mp="medium-soft", mf="medium", f="loud", ff="very-loud", fff="hardest")
STEPS = {1: [""], 2: ["soft", "loud"], 3: ["soft", "medium", "loud"], 4: ["soft", "medium", "loud", "very-loud"]}
# pack: title, about, tags, {folder in the library: (folder here, how many octaves its names are too low, changes to a name before it is read)}
PACKS = {
"bells-and-gongs": ("Bells, Gongs and Chimes", "{n} recorded sounds of things that ring: tubular bells that sound like a church, glockenspiel, hand chimes, small bells from Nepal, sleigh bells, cowbells, triangles, wind chimes, a bell tree, gongs, finger cymbals and wine glasses rubbed with a finger.", "bell bells gong chimes glockenspiel triangle cowbell sleigh-bells wind-chimes tubular-bells magic", {
    "Tubular Bells 1": ("tubular bells", 1, []), "Tubular Bells 2": ("tubular bells b", 0, []), "Glockenspiel": ("glockenspiel", 1, [("loud", "f"), ("medium", "mf"), ("soft", "p")]), "Tubular Glockenspiel": ("tube chimes", 6, []), "Hand Chimes": ("hand chimes", 1, []),
    "Hand Bells, Nepalese": ("hand bells", None, []), "Sleigh Bells": ("sleigh bells", None, [("_loud", "_ff")]), "Cowbells": ("cowbell", None, [("Cowbell1", "low"), ("Cowbell2", "high")]), "Agogo Bells": ("agogo", None, [("agogoBell_", "c_"), ("agogoBell2", "d"), ("agogoBell3", "e")]),
    "Triangles": ("triangle", None, [("^Triangle(\\d)", r"nr\1"), ("^triangle(\\d)", r"old\1"), ("HitFM|hitFM", "halfmuted"), ("HitM", "muted")]), "Mark Trees": ("wind chimes", None, [("slowAsc", "slowly_up"), ("slowDesc", "slowly_down"), ("fastAsc", "fast_up"), ("asc", "up"), ("desc", "down")]),
    "Bell Tree": ("bell tree", 1, []), "Bell Tree - Legacy": ("bell tree b", None, [("bell_tree_", ""), ("metalscrape", "metal_scrape"), ("woodscrape", "wood_scrape")]), "Gong 1": ("gong", None, [("gong_2", "b"), ("gong", "a")]), "Gong 2": ("gong b", None, [("loudest_ST", "fff"), ("full", "full_hit"), ("light", "light_hit")]), "Finger Cymbals": ("finger cymbals", None, []), "Wine Glasses": ("wine glass", 1, [("Fast", "fastrub"), ("Slow", "slowrub")])}),
"drums-and-cymbals": ("Drums and Cymbals", "{n} recorded hits and rolls: three bass drums, eight snare drums, toms, kettledrums in many tunings, cymbals crashed, struck, bowed and scraped, a hi-hat and a car's brake drum, most of them from very soft to very loud.", "drum drums drum-kit snare kick bass-drum tom timpani cymbal hi-hat drum-roll orchestra", {
    "Bass Drum 1": ("bass drum a", None, []), "Bass Drum 2": ("bass drum b", None, [("rel$", "end"), ("cresc_med", "swell"), ("cresc_short", "swell_short")]), "Bass Drum 3 - Legacy": ("bass drum c", None, [("bdrum(\\d)", r"other\1"), ("long1", "long"), ("quietest", "pp"), ("quieter", "p"), ("special_sidehit", "on_the_side")]),
    "OldSnare": ("snare a", None, []), "drum1": ("snare b", None, [("_nosnare", "_snaresoff"), ("_snare2?$", ""), ("snare1_", "")]), "drum2": ("snare c", None, [("_nosnare", "_snaresoff"), ("snare2_|sfx_", "")]), "drum3_marching": ("marching snare", None, [("snare3_", "")]),
    "Snare Drum, Modern 1": ("snare d", None, [("Snare2_", "")]), "Snare Drum, Modern 2": ("snare e", None, [("Snare3M_", "")]), "Snare Drum, Modern 3": ("snare f", None, [("Snare4_", "")]), "Snare Drum, Rope Tension": ("rope snare", None, [("_hi_sn", "_high"), ("_low_ns", "_low_snaresoff"), ("_low_sn_", "_low_"), ("_low_tsn", "_low_tight")]),
    "tenor_higher": ("tom c high", None, []), "tenor_lower": ("tom c low", None, []), "Tom 1": ("tom high", None, []), "Tom 2": ("tom low", None, []), "Timpani 1": ("kettledrum a", None, [("Timpani(\\d)", r"drum\1")]), "Timpani 2": ("kettledrum b", None, [("Timpani(\\d)([A-J])", r"drum\1\2")]),
    "Clash Cymbals 1": ("crash cymbals a", None, [("crash\\d", "")]), "Clash Cymbals 2": ("crash cymbals b", None, [("crash\\d", "")]), "Suspended Cymbal 1": ("cymbal a", None, [("cresc_([\\d.]+)s\\d?", "swell")]), "Suspended Cymbal 2": ("cymbal b", None, [("cresc_([\\d.]+)s\\d?", "swell")]), "Hi-Hat Cymbal": ("hi-hat", None, [("HitOC", "open_then_closed"), ("HitC", "closed"), ("HitO", "open"), ("HitLoose", "half_open"), ("_Close", "_foot")]),
    "Brake Drum": ("brake drum", None, [("BrakeDrum1", "first"), ("BrakeDrum2", "second"), ("YarnM", "yarn_mallet"), ("Susp", "hanging"), ("Hammer\\d", "hammer")])}),
"hand-percussion": ("Hand Percussion and Noise Makers", "{n} recorded sounds of small instruments: bongos, conga, darbuka, frame drum and cajon, tambourines, shakers, claves, woodblock, guiro, claps, and things for effects such as an anvil, a ratchet, a whip crack, a flexatone, a vibraslap and the sea in an ocean drum.", "percussion bongo conga darbuka cajon tambourine shaker claps anvil ratchet woodblock guiro whip sea latin", {
    "Bongos": ("bongo", None, [("BongoH", "high"), ("BongoL", "low"), ("HitMuted\\d", "muted"), ("Hit1", "hit")]), "Conga": ("conga", None, [("^Conga", "middle"), ("Quinto", "high"), ("Tumba", "low"), ("HitFM1?", "muted"), ("HitN", "open")]), "Darbuka": ("darbuka", None, [("Darbuka_(\\d)", r"spot\1")]), "Frame Drum": ("frame drum", None, [("HDrumL", "large"), ("HDrumS", "small"), ("HitMuted", "muted")]), "Cajon": ("cajon", None, [("hit(\\d)", r"spot\1")]),
    "Tambourine 1": ("tambourine a", None, []), "Tambourine 2": ("tambourine b", None, []), "Tambourine 3 - Legacy": ("tambourine c", None, []), "Tambourine 4 - Legacy": ("tambourine d", None, [("rollFast", "fast_roll"), ("rollSlow", "slow_roll")]), "Tambourine 5 - Legacy": ("tambourine e", None, []),
    "Shaker - Legacy": ("shaker c", None, []), "Shaker, Large": ("shaker large", None, [("Shake1D", "down"), ("Shake1U", "up")]), "Shaker, Small": ("shaker small", None, [("ShakerDouble", "double"), ("ShakerHighFaster", "high_faster"), ("ShakerLowFaster", "low_faster"), ("_Roll_Fast", "_fast_roll")]), "Cabasa": ("cabasa", None, []),
    "Claves": ("claves", None, [("Claves(\\d)", r"pair\1")]), "Woodblock": ("woodblock", None, [("click2", "second"), ("click3", "third"), ("click", "first")]), "Slit Drum": ("log drum", None, [("LogDrumHi", "high"), ("LogDrumLo", "low"), ("MedM", "")]), "Guiro": ("guiro", None, [("gurio", "guiro"), ("superlong", "verylong")]), "Claps": ("clap", None, [("^Clap", "group"), ("SoloClap", "one_person")]),
    "Anvil": ("anvil", None, [("Hit(\\d)", r"spot\1")]), "Ratchet": ("ratchet", None, [("Ratchet1", "first"), ("Ratchet2", "second")]), "Slapstick": ("whip crack", None, [("quiet", "p")]), "Flexatone": ("flexatone", None, [("extralong", "verylong")]), "Vibraslap": ("vibraslap", None, []), "Ocean Drum": ("ocean drum", None, [])}),
"marimbas-and-thumb-pianos": ("Marimbas and Thumb Pianos", "{n} recorded notes: marimba, xylophone, vibraphone (also played with a bow) and a West African balafon, with hard and soft mallets, and five thumb pianos from Kenya, Tanzania, Zimbabwe and Mozambique.", "marimba xylophone vibraphone kalimba mbira thumb-piano balafon mallet africa notes sampler", {
    "Marimba": ("marimba", 1, [("loud", "f"), ("med", "mf"), ("soft", "p")]), "Xylophone": ("xylophone", 1, [("Hard", "hardmallet"), ("Medium", "mediummallet"), ("Soft", "softmallet")]), "Vibraphone": ("vibraphone", 1, [("hard", "hardmallet"), ("soft", "softmallet")]), "Balafon": ("balafon", 1, [("hardM", "hardmallet"), ("softM", "softmallet"), ("tradM", "traditionalmallet")]),
    "Kalimba, Kenya": ("kalimba kenya", 1, []), "Kalimba, Tanzania": ("kalimba tanzania", 1, []), "Mbira Mavembe (Gandanga), Zimbabwe, Low G": ("mbira zimbabwe low g", 1, []), "Mbira dzaVadzimu Nyamaropa, Zimbabwe, Low B": ("mbira zimbabwe low b", 1, [("A#1_14", "B1_14")]), "Nyunga Nyunga, Mozambique, Low F": ("nyunga nyunga mozambique", 1, [])}),
"wind-instruments": ("Recorders, Saxophones and Harmonicas", "{n} recorded notes and calls of things you blow: four wooden recorders, two ocarinas, two saxophones, three harmonicas and a didgeridoo, most with long and short notes, and a ball whistle, a toy train whistle and a siren whistle.", "recorder flute ocarina saxophone harmonica didgeridoo whistle siren train wind notes sampler", {
    "Baroque Soprano Recorder": ("recorder soprano", 1, []), "Baroque Alto Recorder": ("recorder alto", 1, []), "Baroque Tenor Recorder": ("recorder tenor", 1, []), "Baroque Bass Recorder": ("recorder bass", 1, []), "Ocarina, Small": ("ocarina small", 1, []), "Ocarina, Typical": ("ocarina", 1, []), "Saxello": ("saxophone soprano", 1, []), "Tenor Saxophone": ("saxophone tenor", 1, []),
    "Harmonica-Hohner-Special20-C": ("harmonica in c", 1, [("_Soft", "_gentle")]), "Harmonica-Hohner-Special20-F": ("harmonica in f", 1, [("_F_|-F_", "_")]), "Harmonica-Hohner-Super64": ("harmonica chromatic", 1, []), "Didgeridoo": ("didgeridoo", None, [("BarkDown", "falling_bark")]), "Ball Whistle": ("ball whistle", None, []), "Train Whistle, Toy": ("toy train whistle", None, [("TrainLow", "low"), ("TrainMed", "middle"), ("_Med", "_halflong"), ("_Sus", "_held"), ("_Fall", "_falling")]), "Siren": ("siren whistle", None, [])}),
"harps-and-zithers": ("Harps and Plucked Strings", "{n} recorded notes: a concert harp, a folk harp, a strumstick with three strings, a psaltery plucked and bowed, and a Vietnamese dan tranh with plain, trembling and bent notes, slides across the strings and effects.", "harp zither dan-tranh psaltery strumstick strings plucked folk asian fairy-tale notes sampler", {
    "Concert Harp": ("concert harp", 0, []), "Folk Harp": ("folk harp", 1, []), "Strumstick": ("strumstick", 1, [("Str(\\d)", r"string\1"), ("Finger_", "")]), "Dan Tranh": ("dan tranh", 1, [("Trem", "tremolo"), ("Gliss_Dwn", "slide_down"), ("Gliss_Up", "slide_up"), ("Slw|Swl", "slow"), ("_Med", "_faster"), ("\\d+c?$", ""), ("FX_.*", "effect")]),
    "Psaltery, Bowed and Plucked": ("psaltery", 1, [("LongBow", "bowed"), ("Spic", "shortbow"), ("_Pluck", "_plucked")])}),
"harpsichords-and-organs": ("Harpsichords and Organs", "{n} recorded notes of old keyboards: five harpsichords, two of them in two sounds, a church organ played loud and quiet with its deep foot pedals and the hum of its blower, and a small Renaissance organ in three sounds.", "harpsichord organ church pipe-organ baroque keyboard castle horror medieval keys notes sampler", {
    "Harpsichord, English": ("harpsichord english", 1, []), "Harpsichord, Flemish": ("harpsichord flemish", 1, [("_High", "_highset"), ("_Low", "_lowset")]), "Harpsichord, French": ("harpsichord french", 1, []), "Harpsichord, Italian": ("harpsichord italian", 1, [("stop1", "")]), "Harpsichord, Unk": ("harpsichord unknown", 1, []),
    "Pipe Organ": ("church organ", 1, [("Man3Open", "ff"), ("Man3Quiet", "p"), ("PedalQuiet", "pedal_p"), ("Rode_Pedal", "pedal_ff"), ("Blower", "blower_hum")]), "Renaissance Organ": ("renaissance organ", 1, [("4foot", "high"), ("8foot", "low"), ("Full", "both")])}),
"pianos": ("Pianos and Electric Pianos", "{n} recorded notes: a concert grand piano with and without the pedal, two upright pianos, and three sounds of an 80s synthesizer, two electric pianos and a clavinet. About every second or third key at two or three strengths, for a game to fill the gaps.", "piano grand-piano upright-piano electric-piano keyboard synth 80s keys notes sampler classical", {
    "Grand Piano, Steinway B": ("grand piano", 0, [("NoSus", "nopedal"), ("_Sus", "_pedal")]), "Upright Piano, Knight": ("upright piano a", 1, [("PedOff", "pedalup"), ("PedOn", "pedaldown")]), "Upright Piano, Yamaha": ("upright piano b", 1, []),
    "FM Piano": ("electric piano a", 0, []), "Piano 1": ("electric piano b", 1, [("Piano 1", "")]), "Clavisynth": ("synth clavinet", 2, [])})}
ONLY = [a.removeprefix("versilian__") for a in sys.argv[2:] if a != "--names"]  # no pack named: all of them
if unknown := [a for a in ONLY if a not in PACKS]: sys.exit(f"no such pack: {', '.join(unknown)}. There are: {', '.join(PACKS)}")
PACKS = {k: v for k, v in PACKS.items() if not ONLY or k in ONLY}
WORD = {"sus": "", "sus nv": "", "nv": "", "susnv": "", "susvib": "vibrato", "susvb": "vibrato", "vib": "vibrato", "stac": "short", "staccato": "short", "stcts": "short", "handvib": "hand-vibrato", "hitns": "snares-off", "hitsn": "", "rollns": "roll-snares-off", "rollsn": "roll", "xstick": "cross-stick", "rimfls": "rim-flat", "rims": "rim", "rollm": "mallet-roll", "rolls": "stick-roll", "hitm": "mallet", "hits": "stick",
    "nloop": "loop", "rel": "end", "click": "sticks", "fastrub": "rubbed-fast", "slowrub": "rubbed-slowly", "halfmuted": "half-muted", "snaresoff": "snares-off", "hardmallet": "hard-mallet", "mediummallet": "medium-mallet", "softmallet": "soft-mallet", "traditionalmallet": "traditional-mallet", "verylong": "very-long", "halflong": "half-long", "shortbow": "short-bow", "highset": "high-set", "lowset": "low-set", "nopedal": "no-pedal", "pedalup": "pedal-up", "pedaldown": "pedal-down", "bow": "bowed", "med": "medium-speed", "susp": "hanging"}
DROP = set("main mid sum room far rode nt5 mainspirit close player hit normal pluck hb tb chimes glock medium1 cymbal tamb1 tamb2 tamb3 tambourine claves guiro flexatone slapstick sleighbells vibraslap wood snare tenor tenorh tomh toml bassdrum bdrum bdrumnew belltree windchimes triangle1 cajon darbuka anvil agogo conga cabasa1 lshaker shaker shake hihat marimba outrigger xylo vibes ethnicxylo oceandrum ballwhistle sirenwhistle didgeridoo1 altrecorder sopreciorder soprecorder tenrecorder bassrecorder ocarina stdocarina brettsaxello bretttenor hohner special20 super64 ksharp ewharp strumstick bowedpsaltery zuckermannkitharpsi harpsirh harpsi2 harpsichord harpsi4 renorgan jhpiano upright1 clavisynth fmpiano fing cymb gong flexatone1 flexatone2 ropesnare".split())
WRONG = re.compile("Upright1_Sus_C0_(vl1|vl2|vl3_rr1)|Upright1_Sus_G5_(vl1_rr1|vl3_rr2)|Xylo_Hard_G3_pp")  # recordings that are other notes
NOTE = re.compile(r"([A-Ga-g])(#?)(-?\d)")

def read(stem, subs, shift):
    """A name of the library as words here, its note, and how loud (a word, or a number to rank)."""
    for a, b in subs: stem = re.sub(a, b, stem)
    words, note, loud = [], "", None
    for t in re.split(r"[_\s-]+(?!\d(?:_|$))|_", stem):
        t = t.strip("-"); low = t.lower()
        if not t: continue
        if not note and shift is not None and (m := NOTE.fullmatch(t)): note = f"{m[1].lower()}{'-sharp-' if m[2] else ''}{int(m[3]) + shift}"; continue
        if m := re.fullmatch(r"vl?(\d+)", low): loud = int(m[1]); continue
        if (m := re.fullmatch(r"(p{1,4}|mp|mf|f{1,3})\d?", low)): loud = m[1]; continue
        if re.fullmatch(r"rr?\d+|\d+c?|k\d+(alt)?|var\d|pt\d|glass\d|staccato0|sustain0|suscymb\d|sleighbell\d|mbira\d", low):
            if low == "staccato0": words.append("short")
            continue
        if low in ("loud1", "medium1", "quiet1"): loud = {"l": "f", "m": "mf", "q": "p"}[low[0]]; continue
        if low in DROP: continue
        if m := re.fullmatch(r"(spot|string|drum|nr|old|other|pair)(\d\w?)", low): words.append({"nr": "", "old": "older-", "other": "other-"}.get(m[1], m[1] + "-") + m[2]); continue
        base = re.sub(r"\d+$", "", low); w = WORD.get(low, WORD.get(base, base))
        if w and base not in DROP: words.append(w)
    return "-".join(words), note, loud

def plan(names):
    """Every recording that goes in: (name in the zip, file here), and which files get louder together."""
    jobs = []
    for key, (*_, folders) in PACKS.items():
        for home, (word, shift, subs) in folders.items():
            mine = [n for n in names if f"/{home}/" in n and "eleases/" not in n and "/Rel/" not in n and n.endswith((".wav", ".mp3", ".ogg")) and not WRONG.search(n)]; assert mine, home
            got = [(n, *read(n.rsplit("/", 1)[1].rsplit(".", 1)[0], subs, shift)) for n in sorted(mine)]
            steps = sorted({g[3] for g in got if isinstance(g[3], int)}); bases = []
            for n, art, note, loud in got:
                if isinstance(loud, int): loud = STEPS[len(steps)][steps.index(loud)] if len(steps) < 5 else f"strength-{steps.index(loud) + 1}"
                else: loud = LOUD.get(loud, "")
                bases.append("-".join(x for x in (word.replace(" ", "-"), art, note, loud) if x))
            many, seen = Counter(bases), Counter()
            for (n, *_), b in zip(got, bases): seen[b] += 1; jobs.append((key, n, f"{word}/{b}{f'-{seen[b]}' if many[b] > 1 else ''}.ogg", word))
    return jobs

def peak(name):
    import numpy, soundfile
    with zipfile.ZipFile(ZIP) as z: return float(numpy.abs(soundfile.read(io.BytesIO(z.read(name)), dtype="float32")[0]).max())

def write(job):
    """Without the silence before and after, louder by the instrument's own step, as Ogg Vorbis."""
    import numpy, soundfile
    name, to, gain = job
    with zipfile.ZipFile(ZIP) as z: a, rate = soundfile.read(io.BytesIO(z.read(name)), dtype="float32", always_2d=True)
    a = a - a.mean(0); m = numpy.abs(a).max(1); top = m.max(); gain = max(gain, .05 / top)  # the softest ones stay loud enough to hear
    on = numpy.flatnonzero(m > top * .004)
    first, last = max(0, on[0] - int(.003 * rate)), min(len(a), numpy.flatnonzero(m > top * .0008)[-1] + int(.05 * rate)); a = a[first:last] * gain; n = min(len(a), int(.02 * rate)); a[-n:] *= numpy.linspace(1, 0, n)[:, None]; k = min(first, int(.002 * rate))
    if k: a[:k] *= numpy.linspace(0, 1, k)[:, None]
    to.parent.mkdir(parents=True, exist_ok=True)
    with soundfile.SoundFile(str(to), "w", rate, a.shape[1], format="OGG", subtype="VORBIS", compression_level=.5) as f:   # in parts: the library can crash on a long sound at once
        for i in range(0, len(a), 48000): f.write(a[i:i + 48000])

if __name__ == "__main__":
    jobs = plan(zipfile.ZipFile(ZIP).namelist()); assert len({j[:1] + j[2:3] for j in jobs}) == len(jobs)
    if "--names" in sys.argv:
        for j in jobs: print(j[0], "|", j[2], "|", j[1].rsplit("/", 1)[1])
        sys.exit()
    with ProcessPoolExecutor(6) as ex:
        top = defaultdict(float)
        for j, p in zip(jobs, ex.map(peak, [j[1] for j in jobs], chunksize=16)): top[j[0], j[3]] = max(top[j[0], j[3]], p)
        outs = {key: start(f"versilian__{key}") for key in PACKS}
        list(ex.map(write, [(n, outs[k] / to, .89 / top[k, w]) for k, n, to, w in jobs], chunksize=8))
    wrong = Counter(key for key, (*_, folders) in PACKS.items() for n in zipfile.ZipFile(ZIP).namelist() if WRONG.search(n) and any(f"/{h}/" in n for h in folders))
    for key, (title, about, tags, folders) in PACKS.items():
        z = zipfile.ZipFile(ZIP); out = outs[key]; (out / "from the maker").mkdir(); (out / "from the maker" / "LICENSE.txt").write_bytes(z.read("VCSL-master/LICENSE")); n = sum(j[0] == key for j in jobs)
        card(out, title=title, maker="Versilian Studios", page=PAGE, license="CC0", kind="Sounds and voices", about=about.format(n=n), tags=["sounds", "music", "instrument", "samples", "realistic"] + tags.split(), asks=FREE, ai=SILENT,
             changes=["The names say what you hear: instrument, how it is played, note and how hard. A number at the end is another take of the same.", *(["Most of the library's names give a note one octave too low. Here c4 is middle C for every instrument, checked by measuring the sounds."] if any(f[1] for f in folders.values()) else []),
                      "Each instrument is louder as a whole, because many were so quiet that you would not hear them in a game; soft notes are still softer than loud ones.", "The silence before and after each sound is gone, so it plays at once, and the big .wav files are .ogg now.", *([f"Left out: recordings that turned out to be another note than their name says ({wrong[key]})."] if wrong[key] else []), "The short sounds of a key or string being let go stayed out; they are in the repo."])
        print(key, n, "sounds,", round(sum(f.stat().st_size for f in out.rglob("*.ogg")) / 1e6), "MB, louder by", {w: round(.89 / p) for (k, w), p in top.items() if k == key and .89 / p > 8}, flush=True)

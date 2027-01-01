"""The street models of the city of Rostock (github.com/rostock/3DModels, CC0): road signs, street lamps, traffic lights, boards and bins.
Gives each model an English name, draws the lenses of the traffic lights anew, empties the posters, and puts poles, arms and lamp heads together to whole lamps. Blender does the models that aren't signs (models.py).
A picture stays only when the city clearly took or drew it itself (KEEP). Others get their plain average color: two came from a stock photo shop, and some others don't say where they are from.
Run: uv run --with pillow python -X utf8 build.py <folder the repo was unpacked to> <blender.exe>"""
import hashlib, io, json, re, struct, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent)); SRC = Path(sys.argv[1]).resolve(); BLENDER = sys.argv[2]; sys.argv[1:] = []
from collect import CLEAN, card, start

MAKER, PAGE, AI, FREE = "Hanse- und Universitätsstadt Rostock", "https://github.com/rostock/3DModels", "The maker doesn't mention AI", "Credit isn't needed."
KEEP = {"9351", "Dispera_600", "Kleine_Runde", "Lumega_IQ_70", "SR_100", "Siteco_DL_20", "Siteco_Floodlight_FL_20", "Stradasole530", "Streetlight_11_Micro", "Streetlight_11_Midi_LED", "bega8949", "riffled_glass",
        "Kontrastblende", "fahrradampel_gelb", "fahrradampel_gruen", "fahrradampel_rot",                # the city's own photos, with its camera in the file
        "Metal012_1K_Color", "Metal027_1K_Color", "Metal032_1K_Color", "Mr_Fill_texture"}              # ambientCG, CC0
POSTER = {"Urlaub_buchen", "HanseSail-2023-Plakat", "HanseSail-2023-Plakat_Saeule", "Plakat 2023", "Zoo_Rostock", "Warntag-Plakat", "Stadtplan"}
RED, YELLOW, GREEN, WHITE = (255, 42, 20), (255, 176, 24), (22, 232, 160), (255, 236, 200)
N = 512

def pictures(f):
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); return j, b[28 + n:]

def sign(f, to):
    """A sign as it was, without the names and dates in its picture file."""
    j, body = pictures(f); views = []; new = b""; image = {i["bufferView"] for i in j["images"]}
    for k, v in enumerate(j["bufferViews"]):
        d = body[v.get("byteOffset", 0):][:v["byteLength"]]
        if k in image:
            im = Image.open(io.BytesIO(d)).convert("RGB"); im.thumbnail((1024, 1024), Image.LANCZOS); o = io.BytesIO(); im.save(o, "JPEG", quality=92, subsampling=0); d = o.getvalue()
        new += b"\0" * (-len(new) % 4); views.append({**v, "byteOffset": len(new), "byteLength": len(d)}); new += d
    for i in j["images"]: i["mimeType"] = "image/jpeg"
    for i, x in enumerate(j["nodes"]): x["name"] = to.stem; assert not {"rotation", "matrix"} & set(x); x["rotation"] = [0, 1, 0, 0]   # the front was at the back
    new += b"\0" * (-len(new) % 4); j["bufferViews"] = views; j["buffers"] = [{"byteLength": len(new)}]; h = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); h += b" " * (-len(h) % 4)
    to.parent.mkdir(parents=True, exist_ok=True); assert not to.exists(), to
    to.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(h) + len(new)) + struct.pack("<I4s", len(h), b"JSON") + h + struct.pack("<I4s", len(new), b"BIN\0") + new)

def signs():
    out = start("rostock__german-road-signs"); folder = ""; names, star, said = {}, [], []
    for l in (HERE / "signs.txt").read_text("utf-8").splitlines():
        if l.startswith("== "): folder = l[3:]
        elif not l.startswith("#"): n, name, *words = l.split("|"); (star if "*" in n else names.setdefault(n, [])).append((n, folder, name, *words))
    for f in sorted((SRC / "Verkehrszeichen/glb").glob("*.glb"), key=lambda p: [int(x) if x.isdigit() else 0 for x in re.split(r"(\d+)", p.stem)]):
        got = names.get(f.stem, [None])[0]
        for n, g, name in star:
            if m := re.fullmatch(re.escape(n).replace(r"\*", r"(\d+)"), f.stem): got = (n, g, name.replace("*", m[1]))
        if not got: print("left out", f.stem); continue
        sign(f, out / got[1] / f"{got[2]}.glb"); said.append(f"{f.stem:11}{got[1]}/{got[2]}" + (f"   [{got[3]}]" if len(got) > 3 else ""))
    text(out, "sign numbers.txt", "The official German number of each sign, its name here, and the words on it.", said)
    card(out, title="German Road Signs", maker=MAKER, page=PAGE, license="CC0", kind="3D models",
         about=f"{len(said)} road signs of Germany in real size: warnings, bans, speed limits, parking, zones, motorways, detours, lanes, barrier boards and the small plates below them. English names; a list gives the official numbers and the German words.",
         tags="3d road signs traffic street city germany europe driving racing simulator speed-limit parking stop warning detour construction props".split(), asks=FREE, ai=AI,
         changes=["The files were called by their number, like 274-50; now each says what the sign means, like speed limit 50. The list sign numbers.txt has both.", "Eight signs that were there twice are there once.",
                  "A sign stands with the middle of its lower edge at 0, 0, 0, and now faces forward (+Z); before, its back did. It is only the plate; poles are in the pack Street Lamps."])

def text(out, name, head, lines): (out / "from the maker").mkdir(exist_ok=True); (out / "from the maker" / name).write_text("\n".join([head, "Model source: " + PAGE, "", *lines]) + "\n", "utf-8"); (out / "from the maker/LICENSE.txt").write_bytes((SRC / "LICENSE").read_bytes())

# the lenses of the traffic lights
def symbol(stem, box=(.12, .12, .88, .88)):
    """The black shape on one of the city's signs, as a mask."""
    j, body = pictures(SRC / f"Verkehrszeichen/glb/{stem}.glb"); v = j["bufferViews"][j["images"][0]["bufferView"]]; im = Image.open(io.BytesIO(body[v.get("byteOffset", 0):][:v["byteLength"]])).convert("L")
    w, h = im.size; im = im.crop([int(a * b) for a, b in zip(box, (w, h, w, h))]).point(lambda p: 255 if p < 110 else 0); return im.crop(im.getbbox())

def standing():
    m = Image.new("L", (400, 900)); d = ImageDraw.Draw(m); d.ellipse((140, 0, 260, 130), fill=255); d.rounded_rectangle((95, 150, 305, 520), 50, fill=255)
    for x in (50, 290): d.rounded_rectangle((x, 155, x + 60, 510), 30, fill=255)
    for x in (115, 210): d.rounded_rectangle((x, 420, x + 75, 900), 25, fill=255)
    return m.crop(m.getbbox())

def arrow(stem):
    """The white arrow on one of the city's round blue signs."""
    j, body = pictures(SRC / f"Verkehrszeichen/glb/{stem}.glb"); v = j["bufferViews"][j["images"][0]["bufferView"]]; im = Image.open(io.BytesIO(body[v.get("byteOffset", 0):][:v["byteLength"]])).convert("RGB")
    w, h = im.size; inside = Image.new("L", im.size); ImageDraw.Draw(inside).ellipse((w * .07, h * .07, w * .93, h * .93), fill=255); return ImageChops.multiply(im.getchannel("R").point(lambda p: 255 if p > 140 else 0), inside).resize((N, N), Image.LANCZOS)

def fit(*parts):
    """Shapes over each other in one mask the size of the lens."""
    m = Image.new("L", (N, N)); tall = [.66] if len(parts) == 1 else [.42, .27]; y = int(N * (.17 if len(parts) == 1 else .12))
    for p, h in zip(parts, tall):
        k = min(N * h / p.height, N * .74 / p.width); p = p.resize((int(p.width * k), int(p.height * k)), Image.LANCZOS); m.paste(p, ((N - p.width) // 2, y + int((N * h - p.height) / 2)), p); y += int(N * h) + 14
    return m

def lens(color, mask=None, dark=False):
    """A lit lens out of small squares of glass. With a mask, the shape is lit, or dark on a lit lens."""
    disc = Image.new("L", (N * 2, N * 2)); ImageDraw.Draw(disc).ellipse((16, 16, 2 * N - 16, 2 * N - 16), fill=255); disc = disc.resize((N, N), Image.LANCZOS)
    glow = Image.radial_gradient("L").resize((N, N)).point(lambda p: int(255 - p * .5)); cells = Image.new("L", (N, N), 255); d = ImageDraw.Draw(cells)
    for k in range(0, N, 12): d.line((k, 0, k, N), fill=165, width=2); d.line((0, k, N, k), fill=165, width=2)
    light = ImageChops.multiply(glow, cells.filter(ImageFilter.GaussianBlur(.8))); lit = Image.merge("RGB", [light.point(lambda p, c=c: int(p * c / 255)) for c in color])
    on = disc if mask is None else ImageChops.subtract(disc, mask) if dark else ImageChops.multiply(disc, mask); im = Image.new("RGB", (N, N), (6, 6, 7)); im.paste(tuple(c // 14 for c in color), (0, 0), disc); im.paste(lit, (0, 0), on); return im

def words(*lines):
    m = Image.new("L", (N, N)); d = ImageDraw.Draw(m); f = ImageFont.truetype("arialbd.ttf", 88)
    for k, l in enumerate(lines): d.text((N // 2, N // 2 + (k * 2 - 1) * 48), l, font=f, fill=255, anchor="mm")
    return m

def bar(w, h): m = Image.new("L", (N, N)); ImageDraw.Draw(m).rectangle(((N - w) // 2, (N - h) // 2, (N + w) // 2, (N + h) // 2), fill=255); return m
def dot(): m = Image.new("L", (N, N)); ImageDraw.Draw(m).ellipse((156, 156, 356, 356), fill=255); return m
def letter_a(): m = Image.new("L", (N, N)); d = ImageDraw.Draw(m); d.polygon([(196, 90), (316, 90), (376, 420), (306, 420), (290, 330), (222, 330), (206, 420), (136, 420)], fill=255); d.polygon([(246, 150), (266, 150), (281, 270), (231, 270)], fill=0); return m

def drawn():
    walk, bike, tram, stand = symbol("1010-53"), symbol("1010-52"), symbol("1010-56"), standing(); out = {"rot": lens(RED), "gelb": lens(YELLOW), "gruen": lens(GREEN)}
    for c, color in (("rot", RED), ("gelb", YELLOW), ("gruen", GREEN)):
        for name, way in (("", "211-10"), ("_links_geradeaus", "214-10"), ("_rechts_geradeaus", "214")): out[f"Ampelpfeil_{c}{name}"] = lens(color, arrow(way), dark=c != "gruen")
    return out | {"Ampelmann_rot": lens(RED, fit(stand)), "Ampelmann_gruen": lens(GREEN, fit(walk)), "Ampelmann_Fahrrad_rot": lens(RED, fit(stand, bike)), "Ampelmann_Fahrrad_gruen": lens(GREEN, fit(walk, bike)),
        "Schutzblinker_Fussgaenger": lens(YELLOW, fit(walk), True), "Schutzblinker_Fussgaenger_Fahrrad": lens(YELLOW, fit(walk, bike), True), "Schutzblinker_Strassenbahn": lens(YELLOW, fit(tram), True),
        "Signal_kommt": lens(WHITE, words("SIGNAL", "KOMMT")), "A3": lens(WHITE, letter_a()), "F0": lens(WHITE, bar(400, 92)), "F1": lens(WHITE, bar(92, 400)), "F4": lens(WHITE, dot())}

def board(size):
    """The front of the information board, without the real posters."""
    w, h = size; im = Image.new("RGB", size, (38, 39, 42)); d = ImageDraw.Draw(im); d.rectangle((0, 0, w, h * .135), fill=(150, 24, 34)); f = ImageFont.truetype("arialbd.ttf", int(w * .105))
    d.text((w * .55, h * .07), "INFORMATION", font=f, fill="white", anchor="mm"); d.text((w * .1, h * .07), "i", font=f, fill="white", anchor="mm"); d.rectangle((w * .1, h * .165, w * .9, h * .64), fill=(238, 238, 234)); return im

def plan(tmp):
    """What becomes of each picture: md5 of the file -> a new picture, or one color."""
    todo = {}; new = drawn()
    for f in SRC.glob("*/textures/*.*"):
        if f.parts[-3] == "Verkehrszeichen": continue
        im = Image.open(f).convert("RGB"); key = hashlib.md5(f.read_bytes()).hexdigest(); to = tmp / f"{key}.jpg"
        if f.stem in new: new[f.stem].save(to, quality=92, subsampling=0)
        elif f.stem.startswith("Werbetafel_eckig_"): b = board(im.size); b.thumbnail((1024, 1024)); b.save(to, quality=90)
        elif f.stem in KEEP: im.thumbnail((1024, 1024) if not f.stem.startswith(("Metal", "Mr_")) else (512, 512), Image.LANCZOS); im.save(to, quality=90)
        elif f.stem.startswith("Lehner_"): todo[key] = [.9, .9, .9]; continue   # a white ring before a blue sky
        elif f.stem in POSTER: todo[key] = [.93, .93, .91, "poster"]; continue
        else:
            if re.search("(?i)schrift|stroeer|jcdecaux", f.stem): im = im.crop((0, im.height // 2, 3, im.height // 2 + 3)) if "Fuss" not in f.stem else im.crop((im.width * 2 // 5, im.height * 3 // 5, im.width * 3 // 5, im.height * 4 // 5))  # beside the company's name
            todo[key] = [c / 255 for c in ImageStat.Stat(im).mean]; continue
        todo[key] = str(to)
    return todo

def metres(s): return f"{int(s) / 1000:g}"

def things():
    lists = {}; folder = ""; made = []
    for l in (HERE / "things.txt").read_text("utf-8").splitlines():
        if l.startswith("== "): folder = l[3:]; lists[folder] = []; continue
        if l.startswith("#"): continue
        src, name = l.split("|")
        found = [(src, name)] if "*" not in src else sorted((f.relative_to(SRC).as_posix(), name.replace("*", metres(f.stem.rsplit("_", 1)[1]))) for f in SRC.glob(src))
        assert found, l; lists[folder] += found
    outs = {k: start(f"rostock__{k}") for k in lists}
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); job = {"src": str(SRC), "plan": plan(t), "out": {k: str(o) for k, o in outs.items()}, "pieces": [(k, a, b) for k, v in lists.items() for a, b in v]}; (t / "job.json").write_text(json.dumps(job), "utf-8")
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "--disable-autoexec", "-P", str(HERE / "models.py"), "--", str(t / "job.json")], capture_output=True, text=True, encoding="utf-8", errors="replace")
        made = [l[5:] for l in r.stdout.splitlines() if l.startswith("MADE ")]
        if "ALL DONE" not in r.stdout: print(r.stdout[-3000:], r.stderr[-3000:]); raise SystemExit("Blender stopped")
    for k, o in outs.items(): text(o, "names.txt", "Each model's name here, and its file in the city's repo.", [f"{b}.glb   <-   {a}" for a, b in lists[k]] + [m.split("|", 1)[1] for m in made if m.startswith(k + "|")])
    lamps, rest = outs["street-lamps"], outs["traffic-lights-boards-and-bins"]; count = lambda o, d: len(list((o / d).glob("*.glb"))); heads = sum(count(lamps, d.name) for d in lamps.glob("lamp heads*"))
    plain = "Pictures whose origin the repo doesn't tell were replaced by their plain color. The city's own photos stayed."
    card(lamps, title="Street Lamps", maker=MAKER, page=PAGE, license="CC0", kind="3D models",
         about=f"{count(lamps, 'whole lamps')} whole street lamps in real size, from an old town lantern to modern LED road lamps, and the parts to build more: {heads} lamp heads, {count(lamps, 'arms')} arms for poles and walls, and {count(lamps, 'poles')} poles from 3 to 25 meters.",
         tags="3d street lamp light lantern city town park road pole lamppost streetlight europe modular props".split(), asks=FREE, ai=AI,
         changes=["The whole lamps were put together by us from the city's poles, arms and heads, at the places its file names give.", "The files were called by product names or numbers; now each says what it looks like. The list names.txt has both.", "Poles and arms were only there as .obj; now they are .glb. Arms and heads all point the same way.", plain, "The glass of the round white lamp faced inward, so a game would not draw it; now both sides are drawn.", "Models that were there twice are there once."])
    card(rest, title="Traffic Lights, Billboards and Litter Bins", maker=MAKER, page=PAGE, license="CC0", kind="3D models",
         about=f"{count(rest, 'traffic lights') - 1} traffic lights for cars, walkers, bicycles and trams with glowing lenses and a pole, {count(rest, 'traffic lights on a pole')} that stand ready on a pole, {count(rest, 'advertising')} empty billboards, advertising columns and information boards, and {count(rest, 'litter bins')} litter bins, in real size.",
         tags="3d street city traffic-light pedestrian bicycle tram billboard advertising sign-board trash-can litter bin europe props".split(), asks=FREE, ai=AI,
         changes=["We drew the lenses of the traffic lights anew, all but the bicycle light: two came from a stock photo, and for others the repo doesn't say where they are from.", "Real posters and the names of two advertising companies were taken off. The empty surface has its own material called poster: put your picture there.",
                  "The bins were only there as .obj; now they are .glb.", "We put some traffic lights on a pole.", "Lights and boards now face forward (+Z).", plain])

if __name__ == "__main__": signs(); things()

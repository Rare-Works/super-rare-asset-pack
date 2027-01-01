"""Makes the clean packs out of the unpacked Godot store downloads. Run blend.py first (in Blender), then:
uv run --with pillow --with numpy --with soundfile python -X utf8 scripts/godot/clean.py [a part of a pack's name ...]     (work/godotstore and work/blend -> clean/)"""
import io, json, re, shutil, struct, sys, unicodedata
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from PIL import Image
from names import CARDS, SAMPLES, UI, english
from scenes import Glb, Pack, read_glb

HERE = Path(__file__).resolve(); ROOT = HERE.parents[2]
SRC, BLEND, ORIGINAL, OUT = ROOT / "work" / "godotstore", ROOT / "work" / "blend", ROOT / "original" / "godotstore", ROOT / "clean"
TEXTS = {".txt", ".md", ".pdf"}


@lru_cache(None)
def shrunk(where, at, size, side, clear, quality=90):
    """A picture out of a file, no bigger than side: .png when it has to be see-through, else .jpg."""
    with open(where, "rb") as f: f.seek(at); im = Image.open(io.BytesIO(f.read(size) if size else f.read()))
    im = im.convert("RGBA" if clear else "RGB")
    if max(im.size) > side: im = im.resize([max(1, round(s * side / max(im.size))) for s in im.size], Image.LANCZOS)
    out = io.BytesIO(); clear = clear and im.getchannel("A").getextrema()[0] < 255
    if clear or max(im.size) <= 64: im.save(out, "PNG", optimize=True)
    else: im.convert("RGB").save(out, "JPEG", quality=quality, subsampling=0)
    return out.getvalue()


def repack(src, out, side=1024, find=None, change=None):
    """One .glb with one scene and its pictures inside, out of a .glb or .gltf. Everything else in the model stays as it is."""
    src = Path(src)
    if src.suffix == ".glb": doc, body = read_glb(src); start = src.stat().st_size - len(body)
    else:
        doc = json.loads(src.read_text("utf-8")); assert len(doc["buffers"]) == 1; body = src.parent / doc["buffers"][0]["uri"]
        body = (body if body.exists() else src.with_suffix(".bin")).read_bytes(); assert len(body) == doc["buffers"][0]["byteLength"], src  # one of them asks for a file of another name
    doc["scenes"] = [doc["scenes"][doc.get("scene", 0)]]; doc["scene"] = 0
    if change: change(doc)
    clear = {doc["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"] for m in doc.get("materials", []) if m.get("alphaMode") in ("BLEND", "MASK") and "baseColorTexture" in m.get("pbrMetallicRoughness", {})}
    for m in doc.get("materials", []):  # glass that is solid white, or that lets light through is solid in many engines
        x = m.get("extensions", {})
        if x.pop("KHR_materials_transmission", None) or m.get("name") == "M_Glass":
            b = m.setdefault("pbrMetallicRoughness", {}); b["baseColorFactor"] = [*b.get("baseColorFactor", [1, 1, 1, 1])[:3], .25]; m["alphaMode"] = "BLEND"
        for old in ("KHR_materials_volume",): x.pop(old, None)
        if not x: m.pop("extensions", None)
    if "extensionsUsed" in doc:
        doc["extensionsUsed"] = [e for e in doc["extensionsUsed"] if f'"{e}"' in json.dumps({k: v for k, v in doc.items() if k != "extensionsUsed"})]
        if not doc["extensionsUsed"]: del doc["extensionsUsed"]
    new, views, pics = bytearray(), [], {i["bufferView"]: n for n, i in enumerate(doc.get("images", [])) if "bufferView" in i}
    def put(data, v):
        new.extend(b"\0" * (-len(new) % 4)); views.append({**{k: x for k, x in v.items() if k not in ("byteOffset", "byteLength", "buffer")}, "buffer": 0, "byteOffset": len(new), "byteLength": len(data)}); new.extend(data); return len(views) - 1
    def image(n, data): doc["images"][n] = {"name": doc["images"][n].get("name") or Path(doc["images"][n].get("uri", "picture")).stem, "mimeType": "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"}; return data
    where = {}
    for i, v in enumerate(doc["bufferViews"]):
        at = v.get("byteOffset", 0)
        if i in pics: data = image(pics[i], shrunk(str(src), start + at, v["byteLength"], side, pics[i] in clear)); where[i] = put(data, {}); doc["images"][pics[i]]["bufferView"] = where[i]
        else: where[i] = put(body[at:at + v["byteLength"]], v)
    for a in doc["accessors"]:
        if "bufferView" in a: a["bufferView"] = where[a["bufferView"]]
        for s in (a["sparse"]["indices"], a["sparse"]["values"]) if "sparse" in a else (): s["bufferView"] = where[s["bufferView"]]
    for n, im in enumerate(doc.get("images", [])):
        if "uri" in im:
            f = src.parent / im["uri"]; f = f if f.exists() else find(f.name)
            data = image(n, shrunk(str(f), 0, 0, side, n in clear)); doc["images"][n]["bufferView"] = put(data, {})
    for m in doc.get("materials", []):  # solid things marked as see-through are drawn in the wrong order
        b = m.get("pbrMetallicRoughness", {})
        if m.get("alphaMode") == "BLEND" and b.get("baseColorFactor", [1, 1, 1, 1])[3] == 1 and "baseColorTexture" in b and doc["images"][doc["textures"][b["baseColorTexture"]["index"]]["source"]]["mimeType"] == "image/jpeg": del m["alphaMode"]
    new.extend(b"\0" * (-len(new) % 4)); doc["bufferViews"] = views; doc["buffers"] = [{"byteLength": len(new)}]
    j = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(b"glTF" + struct.pack("<II", 2, 28 + len(j) + len(new)) + struct.pack("<I", len(j)) + b"JSON" + j + struct.pack("<I", len(new)) + b"BIN\0" + new)


def copy(f, to): to.parent.mkdir(parents=True, exist_ok=True); assert not to.exists(), to; shutil.copyfile(f, to)


def sound(f, to, rate=48000):
    """A .wav as games use it: 16 bit, 48 kHz at most. to ends in .ogg: a long sound."""
    import numpy as np, soundfile as sf
    x, r = sf.read(f, always_2d=True, dtype="float64")
    if r > rate:
        n = round(len(x) * rate / r); X = np.fft.rfft(x, axis=0)[:n // 2 + 1]
        x = np.fft.irfft(X, n, axis=0) * n / len(x); r = rate
    if x.shape[1] == 2 and np.abs(x[:, 0] - x[:, 1]).max() < 1e-4: x = x[:, :1]
    x = np.clip(x, -1, 1 - 2 ** -15); to.parent.mkdir(parents=True, exist_ok=True); assert not to.exists(), to
    with sf.SoundFile(to, "w", r, x.shape[1], subtype="VORBIS" if to.suffix == ".ogg" else "PCM_16") as w:
        for i in range(0, len(x), 20000): w.write(x[i:i + 20000])  # all at once crashes the .ogg writer on long sounds


# ---- one function for each pack, or for packs that need the same

def kyle(src, out):
    p, name = Pack(src, BLEND / src.name), src.name
    folder = {"Models": "", "Helpers": "", "Prefabs": ""}
    skip = {"christmas": r"/(Helpers|Scenes)/|/present_1(_ribbon)?\.", "food": r"/(Helpers|Scenes)/", "bedroom": r"/Scenes/|/bulb_\d|/lamp_light", "mushroom": r"/Scenes/|mycelium_plane"}[next(k for k in ("christmas", "food", "bedroom", "mushroom") if k in name)]
    for f in sorted(src.rglob("*.tscn")):
        rel = f.relative_to(src / "Kyle Fuji").as_posix()
        if re.search(skip, "/" + rel): continue
        g = Glb(1024); p.scene(g, f, skip="StaticBody|CollisionShape"); parts = [x for x in rel.split("/")[:-1] if x not in folder]
        g.save(out / Path(*parts) / f"{f.stem}.glb")
    if "mushroom" in name:
        for f in sorted(src.rglob("*.png")):
            if "/Mycelium/" in f.as_posix(): copy(f, out / "textures" / re.sub(r"^T_", "", f.name))


def rocks(src, out):
    p = Pack(src); corner = ["bl", "br", "tl", "tr"]
    box = {"tl": (0, 0), "tr": (1, 0), "bl": (0, 1), "br": (1, 1)}
    for f in sorted(src.rglob("*.tscn")):
        rel = f.relative_to(src / "Kyle Fuji")
        if rel.parts[0] != "Prefabs" or f.stem.startswith("plane"): continue
        shape, c = f.stem.rsplit("_", 1); surface = rel.parts[1]
        shapes = [f"{k}_{n}" for k, m in (("boulder", 9), ("rock", 8)) for n in range(1, m + 1)]
        if c != corner[shapes.index(shape) % 4]: continue  # the same rock is there four times, once for each corner of the picture
        x, y = box[c]
        def cut(im): w, h = im.size; return im.crop((x * w // 2, y * h // 2, (x + 1) * w // 2, (y + 1) * h // 2))
        def uv(data, a):
            v = struct.unpack(f"<{len(data) // 4}f", data); lo = [min(v[i::2]) for i in (0, 1)]; hi = [max(v[i::2]) for i in (0, 1)]
            assert lo[0] >= x / 2 - .02 and hi[0] <= (x + 1) / 2 + .02 and lo[1] >= y / 2 - .02 and hi[1] <= (y + 1) / 2 + .02, (f.name, lo, hi)
            a.pop("min", None); a.pop("max", None); return struct.pack(f"<{len(v)}f", *(t * 2 - (x, y)[i % 2] for i, t in enumerate(v)))
        g = Glb(1024); p.scene(g, f, skip="_col", name=f"{shape} {surface}".lower(), change=cut, uv=uv); g.save(out / surface.lower() / f"{shape}_{surface.lower().replace(' ', '_')}.glb")
    for f in sorted((src / "Kyle Fuji" / "Textures").glob("*.png")):
        im = Image.open(f); w, h = im.size; look = re.sub(r"T_|_atlas|_diffuse_roughness|_normal", "", f.stem); what = "normal" if "_normal" in f.stem else "color"
        for n, (x, y) in enumerate(box.values(), 1):
            part = im.crop((x * w // 2, y * h // 2, (x + 1) * w // 2, (y + 1) * h // 2)); to = out / "textures"; to.mkdir(parents=True, exist_ok=True)
            part.convert("RGB").save(to / f"{look}_{n}_{what}.png", optimize=True)
            if what == "color" and "A" in part.getbands(): part.getchannel("A").save(to / f"{look}_{n}_roughness.png", optimize=True)


def quaternius(src, out):
    pics = {f.name: f for f in src.rglob("*.png") if "Normals" not in f.parent.name or "Unreal" not in f.parent.name}
    models = sorted(f for f in src.rglob("*.gltf"))
    def roof(doc):  # looks at the wrong one of its two sets of picture coordinates
        for m in doc["materials"]:
            for t in (m["normalTexture"], *(v for k, v in m["pbrMetallicRoughness"].items() if k.endswith("Texture"))): t.pop("texCoord", None)
    for f in models:
        rel = f.relative_to(next(p for p in f.parents if p.name == "glTF"))
        repack(f, out / rel.with_suffix(".glb"), find=lambda n: pics[n], change=roof if f.stem == "Roof_RoundTiles_8x14" else None)
    for n, f in sorted(pics.items()):
        if re.search(r"Preview|DetailMask|BottomWear|TopWear|Noise|WindowGradient", n): continue
        im = Image.open(f)
        if max(im.size) > 1024: copy(f, out / "textures" / n)


def moves(src, out): repack(next(src.rglob("*Godot_Standard.glb")), out / "universal animation library.glb")


def dice(src, out):
    for f in sorted(src.rglob("*.gltf")): repack(f, out / f"{f.stem}.glb")


def models(side, names=None, leave=r"$^", change=None):
    def run(src, out):
        for f in sorted(src.rglob("*.glb")):
            if not re.search(leave, f.name): repack(f, out / f"{(names or {}).get(f.stem, f.stem)}.glb", side, change=change)
    return run


def glass(src, out):
    for f in sorted(src.rglob("*_normal.png")): copy(f, out / f"{f.stem.replace('blury', 'blurry').replace('arc_', 'arcs_').replace('_normal', '_glass_normal')}.png")


def wheelchair(src, out):
    g = Glb(2048); Pack(src, BLEND / src.name).scene(g, next(src.rglob("WhellChair.tscn")), name="wheelchair"); g.save(out / "wheelchair.glb")


def blended(side, small=None):
    def run(src, out):
        for f in sorted((BLEND / src.name).rglob("*.glb")):
            rel = Path(f.relative_to(BLEND / src.name).as_posix().replace(" 1 sections", " 1 section")); repack(f, out / rel, small if small and not re.search("table", f.name) else side)
    return run


BONES = {"Plane_001": "ulna", "Plane_023": "radius", "Plane_027": "humerus", "Plane_019": "shoulder blade", "Plane_022": "collarbone", "Plane_015": "femur", "Plane_013": "tibia", "Plane_014": "fibula", "Plane_047": "wrist", "Plane_071": "ankle and heel",
         "Plane_048": "thumb bone 1", "Plane_049": "thumb bone 2", "Plane_050": "thumb bone 3", **{f"Plane_0{n + k}": f"{finger} finger bone {k + 1}" for finger, ns in {"index": (52, 51, 53, 54), "middle": (55, 56, 57, 58), "ring": (59, 60, 61, 62), "little": (63, 64, 65, 66)}.items() for k, n in ((i, v - i) for i, v in enumerate(ns))},
         **{f"Plane_0{72 + n}": f"toe {n + 1}" for n in range(5)}, "RibCage": "rib cage", "Teeth": "tooth 1", **{f"Teeth_{n:03}": f"tooth {n + 1}" for n in range(1, 16)}}


def skeleton(src, out):
    for f in sorted((BLEND / src.name).rglob("*.glb")): repack(f, out / f.parent.name / f"{BONES.get(f.stem, f.stem.lower())}.glb")


def loops(src, out):
    for f in sorted(src.rglob("*")):
        if f.suffix in (".png", ".json"): copy(f, out / f.relative_to(src / "free-pixel-loops"))


def input_icons(src, out):
    top = next(src.rglob("input_icons"))
    for f in sorted(top.rglob("*.svg")): copy(f, out / f.relative_to(top).with_name(re.sub(r"^(\d)\.", r"key_\1.", f.name)))


def playful(src, out):
    top = next(src.iterdir())
    for f in sorted(top.rglob("*")):
        if f.parent.name not in ("256px", "SVG") or f.suffix not in (".png", ".svg"): continue
        theme, kind = f.relative_to(top).parts[:2]; name = unicodedata.normalize("NFKD", re.sub(r"_(256px|vector)$", "", f.stem)); marks = {"\u0300": "-grave", "\u0301": "-acute", "\u0327": "-cedilla", "\u0302": "-circumflex", "\u0308": "-umlaut", "\u0303": "-tilde"}
        name = "".join(marks.get(c, c) for c in name); assert name.isascii(), name
        copy(f, out / theme.split()[0].lower() / kind.replace("&", "and").lower() / f.suffix[1:] / f"{name}{f.suffix}")


def cards(src, out):
    for f in sorted((src / "Card Sprites").rglob("*.png")):
        m = re.fullmatch(r"_?(.*?)(?: \((\d+)\))?", f.stem); kind, n = m[1], int(m[2] or 0); names = CARDS.get(kind)
        assert not names or n <= len(names), f
        what = f"{kind} {names[n - 1]}" if names else f"{kind} {n}" if n else kind
        what = {"cover": "neutral fire magic", "experimental": "colorful"}.get(what, what)
        copy(f, out / f.parent.name.strip("_").lower() / f"{re.sub('^experimental', 'colorful', what).lower()}.png")


def ui(src, out):
    count = {}
    files = [f for f in src.rglob("*.png") if "Big" in f.parent.name]; assert files
    for f in sorted(files, key=lambda f: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", f.as_posix())]):
        kind = f.relative_to(src).parts[0]; paid = "Paid" in f.as_posix()
        if kind == "Status": copy(f, out / "status" / f"{f.stem.removesuffix('_big')}.png"); continue
        base, n = re.fullmatch(r"(.*?) ?\((\d+)\)", f.stem).groups(); look = re.sub(r"^(icons|HUD|emojis)_", "", base).replace("_", " ")
        if paid:
            i = count[base] = count.get(base, -1) + 1; name = next(v for k, v in SAMPLES.items() if base.startswith(k))[i]
        else: name = UI[base][int(n) - 1]
        copy(f, out / kind.lower() / look / f"{name}.png")
    assert all(v == 2 for v in count.values())


def ability(src, out):
    for f in sorted(src.rglob("512x512/*.png")): copy(f, out / f"{english(f.stem)}.png")


def icons(src, out):
    better = {"kart": "cart", "interrogation": "question", "ray": "lightning", "lead": "leaf"}
    for f in sorted(src.rglob("*.png")): copy(f, out / f"{better.get(f.stem, f.stem)}.png")


def forge(src, out):
    for f in sorted(src.rglob("*")):
        if f.suffix in (".png", ".svg", ".wav", ".ogg", ".jpg") and f.stem not in ("metroidvania_logo", "Preview", "preview"):
            rel = f.relative_to(src); kind = "icons" if f.suffix == ".svg" else "sounds" if f.suffix == ".wav" else "music" if f.suffix == ".ogg" else "sprites"; copy(f, out / kind / rel.name)


def runner(src, out):
    for f in sorted(src.rglob("*.png")):
        if f.stem not in ("mockup", "player"): copy(f, out / f.name)


def prototype(src, out):
    for f in sorted(src.rglob("*.png")): copy(f, out / f.name)


def lines(src, out):
    for f in sorted(src.glob("*/*.png")): copy(f, out / f.name)


def static(src, out):
    for f in sorted(src.rglob("*.wav")): sound(f, out / f"{re.sub(r'static(.*)', lambda m: f'static {int(m[1]):02}', f.stem)}.ogg")


def sound_kit(src, out):
    import soundfile as sf
    say = {"Amb": "", "Drs": "", "Mgc": "", "Drn": "drone", "S": "footstep", "JOG": "jog", "NRM": "walk", "RUN": "run", "Mono": "", "DungeCave": "dungeon cave", "MetalDoor": "metal door", "DoubleDoor": "double door", "Blow": "", "Hitting": "", "Without": "soft"}
    for f in sorted(src.rglob("*.wav")):
        if f.name.startswith("._"): continue
        name = " ".join(w for w in (say.get(x, x) for x in f.stem.split("_")) if w).lower(); name = re.sub(r"\b0*(\d+)$", lambda m: f"{int(m[1]):02}", name)
        if f.parent.name == "Clothes": name = re.sub(r"\bwalk\b", "normal", name)
        if "Rain_Drops_Hitting" in f.name: name = "rain drops hitting roof outside 01"
        sound(f, out / f.parent.name.lower() / f"{name}{'.ogg' if sf.info(f).duration > 20 else '.wav'}")


def glitch(src, out):
    for f in sorted(src.rglob("*.wav")):
        ms, n = re.fullmatch(r"glitch_oneshot_(\d+)ms #(\d+)", f.stem).groups(); copy(f, out / f"{ms}ms" / f"glitch {ms}ms {int(n):02}.wav")


STEPS = {"kyle-fuji__kyles-rock": rocks, "kyle-fuji__": kyle, "quaternius__universal": moves, "quaternius__": quaternius, "gary__": dice, "arishdev": models(2048, {"fire_extinguiser": "fire extinguisher"}), "openmesh": models(1024), "devsbutpersian1__acoustic": models(2048, {"acustic_guitar": "acoustic guitar"}),
         "devsbutpersian1__modern": models(1024, {"cyling_lamp": "ceiling_lamp", "curve_chair": "curved_chair"}), "devsbutpersian1__textured": glass, "shimon": models(2048, leave=r"^Rocks\.glb"), "vairek": models(2048, {"arming_sword": "arming sword"}), "ak-studio": wheelchair, "salt-lake": skeleton,
         "vvaytoyek__chinese-chess": blended(2048, 512), "vvaytoyek__ability": ability, "vvaytoyek__": blended(1024), "cs5475": loops, "david4chirino": input_icons, "head-quarters": playful, "dumivid__mechanized-magic-2d": cards, "dumivid": ui, "othesenhista": icons, "michael-games": forge, "nextindie": runner,
         "snoblin": prototype, "vexed": lines, "bret": static, "natalia": sound_kit, "vitamirae": glitch}


def run(src):
    out = OUT / src.name; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    next(f for k, f in STEPS.items() if src.name.startswith(k))(src, out)
    texts = {}
    for f in sorted(src.rglob("*")):
        if f.is_file() and "__MACOSX" not in f.as_posix() and not f.name.startswith("._") and (f.suffix.lower() in TEXTS or re.fullmatch(r"(?i)license(\..*)?", f.name)) and f.stat().st_size: texts.setdefault(f.read_bytes(), f)
    for f in texts.values():
        to = out / "from the maker" / (f.name if f.suffix.lower() in TEXTS else f"{f.name}.txt")
        if to.exists(): to = to.with_name(f"{f.parent.name} {to.name}")
        copy(f, to)
    d = json.loads((ORIGINAL / f"{src.name}.json").read_text("utf-8"))["store"]; mine = json.loads((HERE.parent / "packs.json").read_text("utf-8"))[src.name]
    ai = mine.get("ai", "Made without AI, says the maker"); assert d["uses_ai"] == (not ai.startswith("Made without")), src.name
    pack = {"title": mine.get("title") or re.sub(r" ?(- Free|\(FREE\))$", "", d["name"].strip()), "maker": d["publisher"]["name"], "page": d["store_url"], "license": "CC0", **{k: mine[k] for k in ("kind", "about", "tags", "asks") if k in mine}, "ai": ai, "changes": mine["changes"]}
    (out / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")
    files = [f for f in out.rglob("*") if f.is_file()]
    return f"{src.name}: {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB, biggest {max(f.stat().st_size for f in files) / 1e6:.1f}"


if __name__ == "__main__":
    ready = json.loads((HERE.parent / "packs.json").read_text("utf-8")); names = [n for n in ready if not sys.argv[1:] or any(a in n for a in sys.argv[1:])]
    with ProcessPoolExecutor(6) as pool:
        for n, r in [(n, pool.submit(run, SRC / n)) for n in names]:
            try: print(r.result(), flush=True)
            except Exception as e: print("FAILED", n, type(e).__name__, e, flush=True)

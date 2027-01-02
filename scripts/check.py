"""Checks packs against the rules in CONTRIBUTING.md. Needs Python 3.10 or newer and Pillow.
Run: python scripts/check.py                      every pack
     python scripts/check.py packs/you__your-pack  one or more packs
Lines that start with FIX have to be solved. Lines that start with LOOK are for a person to judge."""
import hashlib, io, json, re, struct, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
NOTES = "from the maker"  # the folder for the maker's own texts
LICENSES = ("CC0", "CC-BY 4.0", "CC-BY 3.0")
KINDS = ("3D models", "Characters and items", "Tilesets and backgrounds", "Icons and interface", "Textures and skies", "Effects", "Music", "Sounds and voices", "Fonts")
ART = {".glb", ".png", ".jpg", ".webp", ".svg", ".hdr", ".wav", ".ogg", ".mp3", ".ttf", ".otf", ".json"}
TEXT = {".txt", ".md", ".pdf"}
WHY_NOT = {  # what people send most, and what to do about it
    **dict.fromkeys((".blend", ".max", ".ma", ".mb", ".c4d", ".ztl", ".blend1", ".psd", ".psb", ".kra", ".xcf", ".ase", ".aseprite", ".pdn", ".ai", ".afdesign", ".spp", ".sbs", ".flp", ".als", ".aup3"), "a working file: export what a game loads"),
    **dict.fromkeys((".fbx", ".obj", ".mtl", ".dae", ".stl", ".gltf", ".bin", ".3ds", ".ply", ".usdz"), "export the model as one .glb with its pictures inside"),
    **dict.fromkeys((".meta", ".unity", ".unitypackage", ".prefab", ".mat", ".asset", ".controller", ".import", ".tres", ".tscn", ".godot", ".uasset", ".umap", ".tmx", ".tsx"), "a leftover of a game engine or map editor"),
    **dict.fromkeys((".zip", ".rar", ".7z", ".tar", ".gz"), "unpack it: the files have to be there one by one"),
    **dict.fromkeys((".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".js", ".html", ".py", ".lnk", ".url", ".msi", ".jar"), "programs, scripts and web links don't belong in a pack"),
    ".gif": "send the frames, or a sheet with all frames, as .png", ".flac": "send .wav or .ogg", ".aif": "send .wav or .ogg", ".aiff": "send .wav or .ogg", ".m4a": "send .wav or .ogg",
    ".tga": "send .png", ".bmp": "send .png", ".tif": "send .png", ".tiff": "send .png", ".jpeg": "name it .jpg", ".exr": "send .png, or .hdr for the light of a sky", ".mp4": "videos don't belong in a pack", ".woff": "send .ttf or .otf", ".woff2": "send .ttf or .otf",
}
JUNK = re.compile(r"^(__MACOSX|\.DS_Store|\._.*|thumbs\.db|desktop\.ini|\.git.*|\.vscode|\.idea|node_modules|Library|Temp)$", re.I)
SHOWS_OFF = re.compile(r"^_?(previews?|thumbnails?|banner|cover([ _-]?art)?|mock-?ups?|promo.*|screenshots?.*|socials?([ _-]?\d+|[ _-]?(media|previews?|cards?|images?|banners?|posts?)([ _\d-].*)?)?|adverts?|itch.*)$", re.I)
NO_NAME = re.compile(r"^(untitled|new|image|copy|test|asdf|final|export|new project|\d+)[ _\-()\d]*$", re.I)
NOT_FREE = re.compile(r"(?<!and )(?<!or )non-?commercial|\bBY-(NC|SA|ND)|share-?alike|no derivatives|personal use only|(may|must|can|do) ?no?'?t (be )?(re-?distribut|re-?s(ell|old)|re-?upload|shared?\b)|not allowed to (share|re)", re.I)
MB = 1_000_000


def glb(data):
    """What is wrong with a model."""
    if data[:4] != b"glTF" or len(data) < 20 or struct.unpack("<I", data[8:12])[0] != len(data):
        return ["is not a whole .glb file"]
    n = struct.unpack("<I", data[12:16])[0]
    doc, body, bad = json.loads(data[20:20 + n]), data[28 + n:], []
    nodes, scenes = doc.get("nodes", []), doc.get("scenes", [])
    if len(scenes) != 1:
        bad.append(f"holds {len(scenes)} scenes; export only the one with the model, or an engine may load the others along")
    seen, todo = set(), list(scenes[doc.get("scene", 0)].get("nodes", [])) if scenes else []
    while todo:
        i = todo.pop(); seen.add(i); todo += nodes[i].get("children", [])
    if not any("mesh" in nodes[i] for i in seen):
        bad.append("shows nothing: there is no model in its scene")
    if any("uri" in x and not x["uri"].startswith("data:") for x in doc.get("buffers", []) + doc.get("images", [])):
        bad.append("needs other files; put its pictures inside")
    for m in doc.get("materials", []):
        if m.get("pbrMetallicRoughness", {}).get("baseColorFactor", [1, 1, 1, 1])[3] == 0:
            bad.append(f"material \"{m.get('name', '')}\" is wholly see-through, so the model is invisible in a game")
    if any("mixamo.com" in a.get("name", "").lower() for a in doc.get("animations", [])):
        bad.append("has clips from Mixamo, and Adobe doesn't allow sharing those as files")
    if odd := [a.get("name", "") for a in doc.get("animations", []) if re.search(r"\||^Take 0|^$|Action$", a.get("name", "")) and "mixamo" not in a.get("name", "").lower()]:
        bad.append(f"has a clip called \"{odd[0]}\"; give each clip the name of its move, like walk or attack")
    if unknown := set(doc.get("extensionsRequired", [])) - {"KHR_texture_transform", "KHR_materials_unlit", "KHR_mesh_quantization"}:
        bad.append(f"needs {', '.join(sorted(unknown))}, which many engines can't read; export without compression")
    for i, image in enumerate(doc.get("images", [])):
        if "bufferView" in image:
            view = doc["bufferViews"][image["bufferView"]]; at = view.get("byteOffset", 0)
            if body[at:at + 4] not in (b"\x89PNG", b"RIFF") and body[at:at + 2] != b"\xff\xd8":
                bad.append(f"picture {i + 1} inside it is broken")
    return bad


def picture(path):
    with Image.open(path) as im:
        im.load()
        bad = ["is empty: every pixel is see-through"] if im.convert("RGBA").getchannel("A").getextrema()[1] == 0 else []
        return bad + ([f"is {im.width}x{im.height}; 8192 is the most a game can load"] if max(im.size) > 8192 else [])


def sky(data):
    """What is wrong with an .hdr."""
    import hdr
    try:
        w, h = hdr.size(data)   # first the size, which costs nothing: a huge one would fill the memory
        if w != 2 * h: return [f"is {w}x{h}; a sky all around is twice as wide as high"]
        if w > 8192: return [f"is {w}x{h}; 8192 is the most a game can load"]
        hdr.light(data); return []
    except (ValueError, IndexError) as e: return [str(e) if isinstance(e, ValueError) else "is cut off"]


def sound(data, ext):
    if ext == ".wav" and (data[:4] != b"RIFF" or data[8:12] != b"WAVE" or b"data" not in data):
        return ["is not a real .wav"]
    if ext == ".ogg" and data[:4] != b"OggS":
        return ["is not a real .ogg"]
    if ext == ".mp3" and data[:3] != b"ID3" and data[:1] != b"\xff":
        return ["is not a real .mp3"]
    return []


def pixels(data):
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGBA"); return im.size, hashlib.md5(im.tobytes()).digest()


def inside(models):
    """The pictures these models carry, so that a loose copy of one can be told."""
    raw, found = set(), set()
    for f in models:
        data = f.read_bytes()
        n = struct.unpack("<I", data[12:16])[0]; doc, body = json.loads(data[20:20 + n]), data[28 + n:]
        for i in doc.get("images", []):
            if "bufferView" not in i: continue
            view = doc["bufferViews"][i["bufferView"]]; at = view.get("byteOffset", 0); part = body[at:at + view["byteLength"]]
            if (h := hashlib.md5(part).digest()) not in raw: raw.add(h); found.add(pixels(part))
    return found


def about(pack):
    """What is wrong with pack.json."""
    file = pack / "pack.json"
    if not file.exists():
        return ["pack.json is missing"]
    try:
        d = json.loads(file.read_text("utf-8"))
    except ValueError as e:
        return [f"pack.json can't be read: {e}"]
    bad = [f"pack.json: {k} is missing" for k in ("title", "maker", "page", "license", "kind", "about", "tags", "ai") if not d.get(k)]
    if d.get("license") and d["license"] not in LICENSES: bad.append(f"pack.json: license has to be one of {', '.join(LICENSES)}")
    if d.get("kind") and d["kind"] not in KINDS: bad.append(f"pack.json: kind has to be one of {', '.join(KINDS)}")
    if d.get("page") and not re.match(r"https://[^\s/]+\.\S+$", d["page"]): bad.append("pack.json: page has to be a https address")
    if d.get("about") and not 15 <= len(d["about"]) <= 300: bad.append("pack.json: about has to be 15 to 300 characters: what is in the pack")
    if not isinstance(c := d.get("changes") or [], list) or not all(isinstance(x, str) for x in c): bad.append("pack.json: changes has to be a list, one sentence or two in each")
    tags = d.get("tags") or []
    if not isinstance(tags, list) or not all(isinstance(t, str) and re.fullmatch(r"[a-z0-9][a-z0-9 -]*", t) for t in tags): bad.append("pack.json: tags has to be a list of words in small letters")
    elif tags and len(tags) > 20: bad.append("pack.json: 20 tags at most")
    return bad


def check(pack):
    fix, look = about(pack), []
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*__[a-z0-9][a-z0-9-]*", pack.name): fix.append("the folder has to be called maker__pack, in small letters, digits and dashes")
    files = [f for f in sorted(pack.rglob("*")) if f.is_file()]
    art = {}
    for f in files:
        rel = f.relative_to(pack); name, ext, parts = rel.as_posix(), f.suffix.lower(), rel.parts
        if name in ("pack.json", "LICENSE.txt"): continue
        if any(JUNK.match(p) for p in parts): fix.append(f"{name}: left behind by a computer or program"); continue
        if parts[0] == NOTES:
            if ext not in TEXT and ext: fix.append(f"{name}: only texts go in \"{NOTES}\"")
            elif ext != ".pdf" and (m := NOT_FREE.search(f.read_text("utf-8", "replace"))): look.append(f"{name} says \"{m[0]}\": does it go with the license?")
            continue
        if ext in TEXT: fix.append(f"{name}: put texts in a folder called \"{NOTES}\""); continue
        if ext not in ART: fix.append(f"{name}: {WHY_NOT.get(ext, 'this kind of file has no use in a game')}"); continue
        if any(SHOWS_OFF.match(p) for p in (*parts[:-1], f.stem)): fix.append(f"{name}: previews, banners and screenshots stay on your own page")
        if NO_NAME.match(f.stem): fix.append(f"{name}: give it a name that says what it is")
        data = f.read_bytes()
        if not data: fix.append(f"{name}: is empty"); continue
        if len(data) > 50 * MB: fix.append(f"{name}: is {len(data) // MB} MB; 50 is the most")
        try:
            bad = glb(data) if ext == ".glb" else picture(f) if ext in (".png", ".jpg", ".webp") else sky(data) if ext == ".hdr" else sound(data, ext) if ext in (".wav", ".ogg", ".mp3") else []
        except Exception as e:  # a broken file can fail in any way
            bad = [f"can't be opened ({type(e).__name__}: {e})"]
        fix += [f"{name}: {b}" for b in bad]
        art[name] = (ext, hashlib.sha256(data).digest())
    if not art: fix.append("there is no art in it")
    sounds = {}
    for n, (e, _) in art.items():
        if e in (".wav", ".ogg", ".mp3"): sounds.setdefault(Path(n).stem.lower(), {})[e] = n
    fix += [f"{' and '.join(s.values())}: the same sound in two formats; keep the .wav, or for whole songs the .ogg" for s in sounds.values() if len(s) > 1]
    pictures = {n.rsplit(".", 1)[0] for n, (e, _) in art.items() if e in (".png", ".webp", ".svg")}
    if stray := [n for n, (e, _) in art.items() if e == ".json" and n.rsplit(".", 1)[0] not in pictures and not re.search(r"font|gram", n, re.I)]: look.append(f"{len(stray)} .json files have no picture of the same name ({stray[0]})")
    if not fix and (models := [pack / n for n, (e, _) in art.items() if e == ".glb"]):
        there = inside(models)
        fix += [f"{n}: is inside a model of this pack already" for n, (e, _) in art.items() if e in (".png", ".jpg", ".webp") and pixels((pack / n).read_bytes()) in there]
    same = {}
    for n, (_, h) in art.items(): same.setdefault((h, Path(n).suffix), []).append(n)
    if twice := [v for v in same.values() if len(v) > 1]: look.append(f"{sum(len(v) - 1 for v in twice)} files are there twice ({twice[0][0]} and {twice[0][1]}); fine for frames that repeat")
    if (total := sum(f.stat().st_size for f in files)) > 200 * MB: look.append(f"the pack is {total // MB} MB")
    return fix, look


if __name__ == "__main__":
    packs = [Path(a) for a in sys.argv[1:]] or sorted(p for p in (ROOT / "packs").iterdir() if p.is_dir())
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(check, [p.resolve() for p in packs]))
    for p, (fix, look) in zip(packs, results):
        if fix or look: print(f"\n{p.name}")
        for line in fix[:60]: print(f"  FIX   {line}")
        if len(fix) > 60: print(f"  FIX   and {len(fix) - 60} more")
        for line in look: print(f"  LOOK  {line}")
    broken = sum(bool(fix) for fix, _ in results)
    print(f"\n{len(packs)} packs checked, {broken} to fix." if broken else f"\n{len(packs)} packs checked, all fine.")
    sys.exit(bool(broken))

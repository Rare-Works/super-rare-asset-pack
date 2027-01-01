"""The kitchens of RoboCasa365: fridges, stoves, small machines, food and tools, in five packs, from CodePawl's copy (huggingface.co/datasets/codepawl/robocasa365-glb, the "engine" files).
uv run --with numpy --with pillow python -X utf8 scripts/huggingface/robocasa.py <folder with glb/ and meta.jsonl>

They were made to teach robots. Here each door, drawer, lid, knob and button is one node that turns around its own hinge, with its own clip, and the boxes that only robots need are gone."""
import collections, concurrent.futures, io, json, re, shutil, struct, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFile

from robocasa_cards import ABOUT, KINDS, NAMES, PACKS

ImageFile.MAXBLOCK = 1 << 24  # room for noisy pictures as .jpg
ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/codepawl/robocasa365-glb"; HOME = "https://robocasa.ai/"; BY = "the RoboCasa team (UT Austin) and Lightwheel"
BRANDS = {"mustard004", "mustard006", "mustard007", "mustard008", "mustard005", "cinnamon010", "mayonnaise011", "flourbag011"}  # labels that are, or look like, those of a real company, or carry an official seal
SIZE = {"tomatoslice004": .08, "electrickettle024": .3, "electrickettle025": .3, "white_wide_switch": .114, "simple_white": .114, "toaster020": .42, "toaster035": .32, "rangehood005": .95, "icecube001": .05, "turmeric001": .19,
    "coffeemachine060": .55, "coffeemachine063": .55, "coffeemachine077": .55, "coffeemachine083": .55, "utensilset006": .33, "utensilset007": .33, "utensilset017": .33}  # the longest side in meters: a slice of tomato was 5 meters wide
PAINT = {"coffeemachine064": [((44, 462, 134, 500), (8, 500))], "refrigerator087": [((388, 220, 531, 272), (330, 215)), ((12, 236, 180, 274), (330, 215))], "mayonnaise005": [((198, 378, 318, 395), (194, 384))], "mayonnaise009": [((200, 378, 316, 396), (196, 390))],
    "paprika007": [((4, 350, 130, 508), (140, 360))], "knifeblock012": [((120, 830, 400, 1010), (420, 700))], "aluminumfoil005": [((0, 0, 1024, 404), (20, 700))], "aluminumfoil006": [((0, 0, 1024, 404), (20, 700))]}  # names of real companies in a picture: (the box, where its new color is)
KIND = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}; BOTTLES = "honeybottle|juice|oilbottle|vinegarbottle|syrupbottle|spray|pitcher|paprika|cinnamon|turmeric|jar|mayonnaise|mustard"; OWN = {"pitcher": "jug", "bowl": "bowl"}  # parts you can lift off, without a hinge


def turned(q):
    x, y, z, w = np.array(q, "f8") / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def place(n):
    assert "matrix" not in n and n.get("scale", [1, 1, 1]) == [1, 1, 1]; m = np.eye(4); m[:3, 3] = n.get("translation", (0, 0, 0)); m[:3, :3] = turned(n.get("rotation", (0, 0, 0, 1))); return m


def words(child, slides=False):
    """The maker's name of a part, as people say it, and what it does."""
    side = {"sideL_": "left ", "sideR_": "right "}.get(child[:6], ""); c = re.sub(r"_Clear$", "", child[6:] if side else child); c = re.sub(r"\d+$", "", c).strip("_").lower().replace("_", " ")
    c = {"disc": "turntable", "blender": "beater", "button power": "power button", "button lock": "lock button", "button cancel": "cancel button", "button lid": "lid button", "button head lock": "head lock button", "spout": "spout"}.get(c, c)
    c = re.sub(r"^knob (.+)", lambda m: {"temp": "temperature", "doneness": "browning"}.get(m[1], m[1]) + " knob", c); c = side + c
    verb = "press" if "button" in c else "spin" if c in ("turntable", "beater") else "turn" if "knob" in c or c == "spout" else "move" if c in ("handle", "lever", "switch") or "lever" in c else "pull out" if re.search("rack|tray|shelf|container|drawer", c) or slides and "freezer" in c else "open"
    return c, verb


def read(data):
    n = struct.unpack("<I", data[12:16])[0]; return json.loads(data[20:20 + n]), data[28 + n:]


def parts(data):
    """Each part that moves or lifts off: its name, which part it hangs on, where its hinge is, and its triangles by material."""
    d, blob = read(data); found = [{"name": None, "on": None, "at": np.zeros(3), "tris": collections.defaultdict(list)}]; gone = 0
    def get(i):
        a = d["accessors"][i]; v = d["bufferViews"][a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDE[a["type"]]; assert not a.get("normalized") and "sparse" not in a
        return np.ndarray((a["count"], w), t, blob, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", t.itemsize * w), t.itemsize)).copy()
    def walk(i, m, mine):
        nonlocal gone
        n = d["nodes"][i]; m = m @ place(n); joint = n.get("extras", {}).get("robocasa_joint")
        if joint: found.append({"name": joint["child"], "on": mine, "at": m[:3, 3].copy(), "axis": m[:3, :3] @ joint["axis"], "joint": joint, "tris": collections.defaultdict(list)}); mine = len(found) - 1
        elif n["name"] in OWN: found.append({"name": OWN[n["name"]], "on": mine, "at": None, "tris": collections.defaultdict(list)}); mine = len(found) - 1
        for q in d["meshes"][n["mesh"]]["primitives"] if "mesh" in n else ():
            look = d["materials"][q["material"]]
            if look["name"] in ("rgba_00_00_ff_80", "rgba_00_ff_00_80"): gone += 1; continue  # where water goes, where the beater reaches: boxes for robots
            a = q["attributes"]; P = get(a["POSITION"]) @ m[:3, :3].T + m[:3, 3]; N = get(a["NORMAL"]) @ m[:3, :3].T; uv = get(a["TEXCOORD_0"]) if "TEXCOORD_0" in a else None
            if "baseColorTexture" not in look["pbrMetallicRoughness"]: uv = None
            else: assert uv is not None
            found[mine]["tris"][q["material"]].append((P, N, uv, get(q["indices"]).reshape(-1, 3).astype("<u4")))
        for c in n.get("children", ()): walk(c, m, mine)
    for i in d["scenes"][0]["nodes"]: walk(i, np.eye(4), 0)
    return d, blob, found, gone


def picture(png, name, other):
    """The picture as .jpg when that is smaller, without the names of real companies."""
    if name == "aluminumfoil004": png = other  # the same picture, without the name of a shop
    im = Image.open(io.BytesIO(png)).convert("RGB")
    for box, at in PAINT.get(name, ()): im.paste(im.getpixel(at), box)
    a, b = io.BytesIO(), io.BytesIO(); im.save(a, "PNG", optimize=True); im.save(b, "JPEG", quality=92, subsampling=0, optimize=True)
    return (b.getvalue(), "image/jpeg") if len(b.getvalue()) < len(a.getvalue()) else (a.getvalue(), "image/png")


def write(name, title, d, blob, found, did, other=None):
    every = np.concatenate([t[0] for f in found for g in f["tris"].values() for t in g]); low, high = every.min(0), every.max(0); big = SIZE[name] / (high - low).max() if name in SIZE else 1.0; foot = np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
    out, views, acc, meshes, nodes, clips = bytearray(), [], [], [], [], []; used = sorted({m for f in found for m in f["tris"]}); new = {m: k for k, m in enumerate(used)}
    def view(b, **more): out.extend(b"\0" * (-len(out) % 4)); views.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(b), **more}); out.extend(b); return len(views) - 1
    def add(a, kind, target=None, **more):
        acc.append({"bufferView": view(a.tobytes(), **({"target": target} if target else {})), "componentType": {"f": 5126, "H": 5123, "I": 5125}[a.dtype.char if a.dtype.char != "L" else "I"], "count": len(a) if kind != "SCALAR" else a.size, "type": kind, **more}); return len(acc) - 1
    keep = [i for i, f in enumerate(found) if i == 0 or f["tris"] or any(g["on"] == i for g in found)]; seen = collections.Counter(words(found[i]["name"])[0] for i in keep[1:]); count = collections.Counter(); where = {}; at = {}; liquid = set()
    for i in keep:
        f = found[i]; own = [t[0] for g in f["tris"].values() for t in g]
        at[i] = (foot if i == 0 else f["at"] if f["at"] is not None else np.array([(np.concatenate(own).min(0) + np.concatenate(own).max(0))[k] / 2 if k != 1 else np.concatenate(own).min(0)[1] for k in range(3)]))
        if i: part, verb = words(f["name"], f.get("joint", {}).get("type") == "slide"); count[part] += 1; label = part + (f" {count[part]}" if seen[part] > 1 else "")
        else: label = title
        node = {"name": label}; where[i] = len(nodes); nodes.append(node)
        if i: node["translation"] = [round(float(x), 6) for x in (at[i] - at[f["on"]]) * big]; nodes[where[f["on"]]].setdefault("children", []).append(where[i])
        prims = []
        see = sorted((m for m in f["tris"] if d["materials"][m].get("alphaMode") == "BLEND"), key=lambda m: np.ptp(np.concatenate([t[0] for t in f["tris"][m]]), axis=0).prod()); liquid.update(see[:-1])  # two see-through parts are always a bottle and its juice
        for m, g in sorted(f["tris"].items()):
            P = ((np.concatenate([t[0] for t in g]) - at[i]) * big).astype("<f4"); N = np.concatenate([t[1] for t in g]); size = np.linalg.norm(N, axis=1); bad = size < 1e-6; N[bad] = (0, 1, 0); N = (N / np.linalg.norm(N, axis=1)[:, None]).astype("<f4"); start = np.cumsum([0, *(len(t[0]) for t in g)]); T = np.concatenate([t[3] + s for t, s in zip(g, start)])
            T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; T = T.astype("<u2" if len(P) < 65535 else "<u4"); a = {"POSITION": add(P, "VEC3", 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), "NORMAL": add(N, "VEC3", 34962)}
            if g[0][2] is not None: a["TEXCOORD_0"] = add(np.concatenate([t[2] for t in g]).astype("<f4"), "VEC2", 34962)
            prims.append({"attributes": a, "indices": add(T.reshape(-1), "SCALAR", 34963), "material": new[m]})
        if prims: node["mesh"] = len(meshes); meshes.append({"name": label, "primitives": prims})
        if "joint" not in f: continue
        j = f["joint"]; low_, up = j["lower"], j["upper"]; far = up if up >= -low_ else low_; axis = f["axis"] / np.linalg.norm(f["axis"]); did["moving parts"] += 1
        if verb == "spin": time, way = 2.0 if part == "turntable" else .5, np.linspace(0, 2 * np.pi, 9)
        elif verb == "press": time, way = .3, np.array([0, .5, 1, 1, .5, 0]) * far
        else: s = np.linspace(0, 1, 13); time, way = {"open": 1.0, "pull out": .8}.get(verb, .6), s * s * (3 - 2 * s) * far
        if verb == "spin" and part == "turntable": time = 6.0
        K = np.linspace(0, time, len(way)).astype("<f4"); slide = j["type"] == "slide"
        V = np.array([np.array(node["translation"]) + axis * w * big for w in way], "<f4") if slide else np.array([[*(axis * np.sin(w / 2)), np.cos(w / 2)] for w in way], "<f4")
        clips.append({"name": f"{verb} {label}", "samplers": [{"input": add(K, "SCALAR", min=[0.0], max=[float(K[-1])]), "output": add(V, "VEC3" if slide else "VEC4"), "interpolation": "LINEAR"}], "channels": [{"sampler": 0, "target": {"node": where[i], "path": "translation" if slide else "rotation"}}]})
    looks = []; did["liquids"] += len(liquid)
    for m in used:
        k = json.loads(json.dumps(d["materials"][m])); p = k["pbrMetallicRoughness"]; k["name"] = re.sub(r"_?(material)?$", "", k["name"]) or "color"
        if name.startswith("icecube0") and p["metallicFactor"] > .5: p["metallicFactor"] = 0; did["ice"] += 1
        if m in liquid: del k["alphaMode"]; p["baseColorFactor"] = [*p.get("baseColorFactor", [1] * 4)[:3], 1]  # solid, so that the glass is always drawn in front of it
        elif k.get("alphaMode") == "BLEND" and re.match(BOTTLES, name): k["doubleSided"] = False; did["glass"] += 1  # four layers of glass hid what is in it
        looks.append(k)
    doc = {"asset": {"version": "2.0", "generator": "super-rare-asset-pack", "copyright": "RoboCasa team (UT Austin) and Lightwheel, CC-BY 4.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": nodes, "meshes": meshes, "materials": looks}
    tex = sorted({k["pbrMetallicRoughness"]["baseColorTexture"]["index"] for k in looks if "baseColorTexture" in k["pbrMetallicRoughness"]})
    if tex:
        doc["images"], doc["textures"] = [], []; doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
        for t in tex:
            v = d["bufferViews"][d["images"][d["textures"][t]["source"]]["bufferView"]]; b, kind = picture(blob[v.get("byteOffset", 0):][:v["byteLength"]], name, other); doc["images"].append({"bufferView": view(b), "mimeType": kind, "name": title}); doc["textures"].append({"sampler": 0, "source": len(doc["images"]) - 1})
        for k in looks:
            if "baseColorTexture" in (p := k["pbrMetallicRoughness"]): p["baseColorTexture"] = {"index": tex.index(p["baseColorTexture"]["index"])}
    if clips: doc["animations"] = clips
    out.extend(b"\0" * (-len(out) % 4)); doc |= {"accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(out)}]}; text = json.dumps(doc, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4)
    return struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(out), len(text), 0x4E4F534A) + text + struct.pack("<II", len(out), 0x004E4942) + bytes(out), [c["name"] for c in clips]


def jug(where, name):
    """One jug came without its glass: this is the one that stands on the blender of the same set."""
    d, blob, found, gone = parts((where / "glb" / f"{name}.glb").read_bytes()); i = next(i for i, f in enumerate(found) if f["name"] == "jug"); assert not any(f["on"] == i for f in found)
    return d, blob, [found[i] | {"name": None, "on": None}], gone


def job(a):
    where, name, title, f, other = a; did = collections.Counter(); d, blob, found, gone = jug(where, "blender015") if name == "blenderjug015" else parts((where / "glb" / f"{name}.glb").read_bytes())
    data, clips = write(name, title, d, blob, found, did, other); f.write_bytes(data); did["boxes"] += gone; did["move"] += bool(clips); did["bytes"] += len(data); return did, clips


if __name__ == "__main__":
    where = Path(sys.argv[1]); items = [json.loads(l) for l in (where / "meta.jsonl").read_text("utf-8").splitlines()]; assert {i["kind"] for i in items} == set(KINDS), {i["kind"] for i in items} ^ set(KINDS)
    first = (where / "glb/aluminumfoil003.glb").read_bytes(); e, eb = read(first); v = e["bufferViews"][e["images"][0]["bufferView"]]; other = eb[v.get("byteOffset", 0):][:v["byteLength"]]
    did = collections.defaultdict(collections.Counter); files, jobs = collections.defaultdict(set), []; every = collections.Counter(); moves = collections.Counter()
    for p in PACKS: shutil.rmtree(ROOT / "clean" / f"robocasa__{p}", ignore_errors=True)
    for i in sorted(items, key=lambda i: i["id"]):
        if i["id"] in BRANDS: continue
        pack, folder, word = KINDS[i["kind"]]; word = NAMES.get(i["id"], word); word = word[i["id"].rstrip("0123456789")] if isinstance(word, dict) else word; every[word] += 1; i["word"] = word
    count = collections.Counter()
    for i in sorted(items, key=lambda i: i["id"]):
        if i["id"] in BRANDS: continue
        pack, folder, _ = KINDS[i["kind"]]; word = i["word"]; count[word] += 1; title = word + (f" {count[word]:02}" if every[word] > 1 else ""); f = ROOT / "clean" / f"robocasa__{pack}" / folder / f"{title}.glb"; assert title not in files[pack]; files[pack].add(title); f.parent.mkdir(parents=True, exist_ok=True)
        jobs.append((where, i["id"], title, f, other if i["id"] == "aluminumfoil004" else None))
    with concurrent.futures.ProcessPoolExecutor() as pool:
        for a, (c, clips) in zip(jobs, pool.map(job, jobs, chunksize=8)): did[a[3].parts[-3].split("__")[1]].update(c); moves.update(re.sub(r" \d+$", "", x) for x in clips)
    for p, (title, tags) in PACKS.items():
        to = ROOT / "clean" / f"robocasa__{p}"; c = did[p]; n = len(files[p]); changes = ["Each model is one mesh with one part for each material, instead of a tree of up to 60 nodes for robots. The pictures are .jpg, so the files are about 40% smaller."]
        if c["move"]: changes += [f"{c['move']} models move. There was one clip that turned all doors, knobs and buttons at the same time. Now every part has its own clip, such as \"open door\" or \"press button 1\": play it backwards to close. Each part is a node at its own hinge, so you can also turn it in code."]
        if c["boxes"]: changes += ["Blue and green see-through boxes are gone. They showed robots where the water goes and where the beater reaches."]
        if p in ABOUT["changes"]: changes += ABOUT["changes"][p]
        card = {"title": title, "maker": "RoboCasa", "page": PAGE, "home": HOME, "license": "CC-BY 4.0", "kind": "3D models", "about": ABOUT[p].format(n=n, move=c["move"]), "tags": tags, "ai": "The maker doesn't mention AI",
            "credit": f"{title} (part of RoboCasa365) by {BY}, CC-BY 4.0, https://github.com/robocasa/robocasa, .glb by CodePawl", "asks": "Credit is needed: use the line above.", "changes": changes}
        (to / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (to / "LICENSE.txt").write_text(f"{title}, part of RoboCasa365, by {BY}, CC-BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\nhttps://github.com/robocasa/robocasa (\"Assets and Datasets: CC BY 4.0\")\n.glb files by CodePawl: {PAGE}\nChanged for games by Rare Works: see \"changes\" in pack.json.\n", "utf-8")
        print(p, n, f"{c["bytes"] / 1e6:.0f} MB", len(card["about"]), len(tags), dict(c), flush=True)
    print(moves.most_common())

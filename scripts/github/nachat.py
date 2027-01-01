"""Fish that swim in any engine, from Nachat's Aquarium (cda-social.github.io/aquarium, CC0).
uv run --with numpy --with pillow python -X utf8 scripts/github/nachat.py <folder with fish-kit/, species.json>  [names of fish to try]

The maker's fish have no skeleton and no clips: a program for the web page bends them, and many engines refuse the files.
Here each fish gets nine bones along its back and one in each side fin, and the maker's own formula and numbers become three clips that loop."""
import io, json, re, shutil, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://cda-social.github.io/aquarium/models-gallery.html"; BONES = 9
REEF = "gamingchinanago nishikianago chinanago hakofugu utsubo tsubameuo mandarin harisenbon minokasago tsunodashi akanehanagoi royalgramma honsomewake somewake napoleon mongara hatatate debasuzume fueyakko togecho rurisuzume tatejima kiirohagi nanyouhagi kakurekumanomi".split()
TROPICAL = "glasscat hatchet apisto pearlgourami polypterus asianarowana bristlenose swordtail congotetra silverarowana angelfish betta guppy neonrainbow discus_pigeon otocinclus cherrybarb akahire penguintetra abeny electricyellow germanram oscar clownloach sterbai sumatra zebradanio espei dwarfgourami blackmolly glowlight piranha cardinal discus_blue discus_red discus_turq neontetra ramynose platy pandacory".split()
FRESH = "azumanishiki shubunkin miyuki gar garra baratanago herabuna oranda bluegill itou magoi unagi comet demekin ranchu ryukin kamuruchi shimadojou kamatsuka donko kawamutsu ugui amago youkihi koi_ogon koi_showa wakasagi oyanirami iwana koi_kohaku nijimasu oikawa_male oikawa_male2 oikawa_female ayu nishikigoi medaka motsugo yaritanago yoshinobori ginbuna wakin yamame blackbass namazu dojou".split()
NAMES = {"gamingchinanago": "rainbow garden eel", "nanyouhagi": "blue tang", "kakurekumanomi": "clownfish", "shiira": "mahi-mahi", "tatsunootoshigo": "seahorse", "isaki_young": "young grunt", "koi_showa": "koi showa", "koi_kohaku": "koi kohaku", "koi_ogon": "golden koi", "nishikigoi": "koi sanke", "oikawa_male": "pale chub male",
    "oikawa_male2": "pale chub male blue-green", "oikawa_female": "pale chub female", "plush_turq": "plush discus turquoise", "plush_tetra": "plush cardinal tetra", "plush_blue": "plush discus blue", "garra": "doctor fish", "asianarowana": "red arowana", "chibidai": "round baby sea bream", "medaka": "orange medaka", "angelfish": "freshwater angelfish", "sterbai": "sterbai cory"}
OUT = {"jinmengyo"}  # a carp with a human face


FISH = "{n} fish in real sizes that swim: each has a skeleton and the clips swim, swim fast and idle. "
AI = 'Made with AI: the maker had Codex, an AI agent, generate the pictures, and scripts build the models from them in Blender. The maker says "biological accuracy is not guaranteed"'
CARDS = {
    "sea": ("Swimming Sea Fish", FISH + "Tuna, mackerel, sardines, cod, salmon, sea bream, groupers, puffers, a flounder, a barracuda, a seahorse and many more, most of them from the seas of Japan.", ["fish", "sea", "ocean", "underwater", "animals", "animated", "rigged", "tuna", "fishing", "realistic", "swimming", "seahorse", "salmon", "japan"]),
    "reef": ("Swimming Reef Fish", FISH + "Clownfish, blue tang, yellow tang, lionfish, angelfish, a big humphead wrasse, a porcupinefish, a moray eel, and garden eels that stand in the sand.", ["fish", "coral reef", "sea", "underwater", "tropical", "animals", "animated", "rigged", "clownfish", "lionfish", "eel", "aquarium", "realistic", "swimming"]),
    "freshwater": ("Swimming River and Pond Fish", FISH + "Koi in four colors, seven kinds of goldfish, three medaka, trout, carp, bass, bluegill, an eel, a gar, a snakehead and the small fish of Japanese rivers.", ["fish", "river", "pond", "freshwater", "koi", "goldfish", "trout", "fishing", "animals", "animated", "rigged", "underwater", "realistic", "swimming"]),
    "aquarium": ("Swimming Aquarium Fish", FISH + "Neon tetras, guppies, discus, angelfish, gouramis, arowanas, cichlids, a piranha and small catfish, and three plush toy fish in a folder of their own.", ["fish", "aquarium", "tropical", "freshwater", "pets", "animals", "animated", "rigged", "underwater", "piranha", "plush", "toy", "realistic", "swimming"]),
    "tank": ("Aquarium Plants, Stones and Driftwood", "{n} models for an aquarium or a river bed, in real sizes: 9 stones, 3 pieces of driftwood, 13 water plants from tall grass to carpets, and 2 sand tiles that fit side by side.", ["aquarium", "underwater", "plants", "water plants", "rocks", "stones", "driftwood", "sand", "river", "moss", "fern", "nature", "realistic"])}
CHANGES = {"fish": ["A skeleton and three clips that loop: swim, swim fast and idle. The maker's fish have neither, because a program on the web page bends them. The clips use the formula and the numbers of that program.", "The fish look along +Z and have the middle size of their kind, in meters. The flatfish lie flat, and the garden eels stand with the tail at height 0.", "PNG pictures, because many engines can't read WebP inside a model. Clear edges on the fins in place of half see-through ones, so nothing is drawn in the wrong order. Only the glass catfish stays see-through.",
    "Left out: a carp with a human face, the lighter copies for a distance, and the pictures for open mouths and gills, which only the maker's program can show."],
    "tank": ["PNG and JPG pictures, because many engines can't read WebP inside a model.", "The ground is at height 0: stones and driftwood go a little deeper, that part is meant to be under the sand."]}


def name(s): return NAMES.get(s["id"]) or re.sub(r"\s+", " ", re.sub(r"[(),']", " ", s["en"].lower())).strip()


def group(i): return "aquarium/plush" if i.startswith("plush") else "reef" if i in REEF else "aquarium" if i in TROPICAL else "freshwater" if i in FRESH else "sea"


def read(file):
    b = file.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; doc, body = json.loads(b[20:20 + n]), b[28 + n:]
    def get(i):
        a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; kind = {5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]; wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]] * kind().itemsize
        raw = np.frombuffer(body, np.uint8, offset=v.get("byteOffset", 0) + a.get("byteOffset", 0)); return np.lib.stride_tricks.as_strided(raw, (a["count"], wide), (v.get("byteStride", wide), 1)).copy().view(kind)
    p = doc["meshes"][0]["primitives"]; assert len(doc["meshes"]) == len(p) == 1; v = doc["bufferViews"][doc["images"][0]["bufferView"]]
    return {k: get(i) for k, i in p[0]["attributes"].items()}, get(p[0]["indices"]).reshape(-1), Image.open(io.BytesIO(body[v.get("byteOffset", 0):][:v["byteLength"]])), doc["nodes"][0]["extras"]["swim"]


def lighter(A, tri, goal):
    """Fewer triangles with the points and the picture where they are. Needs the package meshoptimizer."""
    import ctypes, meshoptimizer as m
    P = A["POSITION"].astype(np.float32); more = np.concatenate([A["NORMAL"], A["TEXCOORD_0"]], 1).astype(np.float32); out = np.zeros(len(tri), np.uint32)
    n = m.simplify_with_attributes(out, tri.astype(np.uint32), P, more, np.array([.4, .4, .4, 1.5, 1.5], np.float32), target_index_count=goal * 3, target_error=ctypes.c_float(.02)); n = n[0] if isinstance(n, tuple) else n
    keep, new = np.unique(out[:n], return_inverse=True); return {k: v[keep] for k, v in A.items()}, new.reshape(-1)


def quat(axis, angle):
    axis = np.asarray(axis, float) / np.linalg.norm(axis); return np.concatenate([np.outer(np.sin(angle / 2), axis), np.cos(angle / 2)[:, None]], 1)


def times(a, b):
    (ax, ay, az, aw), (bx, by, bz, bw) = a.T, b.T
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], 1)


def turn(q, v):
    u, w = q[:, :3], q[:, 3:]; return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def one(job):
    """One fish: the maker's file in, a .glb with a skeleton and clips out."""
    file, out, s, title = job; A, tri, image, swim = read(file)
    if s.get("triangles"): A, tri = lighter(A, tri, s["triangles"])
    L = swim["length"]; size = sum(s["lengthCm"]) / 200 if "lengthCm" in s else L; by = size / L; e0, e1, e2 = swim["env"]; lam, amp = swim["lambda"], swim["amp"]
    P, N, F, V = A["POSITION"], A["NORMAL"], A["_FIN"], A["_PIV"]; pivot = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); at = (swim["snout"] - P[:, 0]) / L
    spine = np.linspace(0, 1, BONES); rest = np.stack([swim["snout"] - spine * L, 0 * spine, 0 * spine], 1)
    def wave(t, much, fast):  # fishH of the kit: how far each place of the back is to the side
        h = lambda x: L * amp * much * ((e0 + e1 * x + e2 * x * x) * (1 - fast) + (e0 + e1 + e2) * (.25 + .75 * np.maximum(x, 0) ** 1.6) * fast) * np.sin(2 * np.pi * (x / lam - t[:, None]))
        return h
    # which bones move a point
    x = np.clip(at, 0, 1) * (BONES - 1); low = np.minimum(x.astype(int), BONES - 2); part = np.round(F[:, 0]).astype(int); fin = (part == 4) * F[:, 1].clip(0, 1) * (not s.get("still fins")); joint = np.stack([low, low + 1, np.where(pivot[:, 2] > 0, BONES, BONES + 1), 0 * low], 1); weight = np.stack([(1 - x + low) * (1 - fin), (x - low) * (1 - fin), fin, 0 * fin], 1)
    if s.get("wings"):  # a ray: the two extra bones are its wings
        wide = np.abs(P[:, 1]).max(); fin = np.clip((np.abs(P[:, 1]) / wide - .12) / .88, 0, 1); joint[:, 2] = np.where(P[:, 1] > 0, BONES, BONES + 1); weight = np.stack([(1 - x + low) * (1 - fin), (x - low) * (1 - fin), fin, 0 * fin], 1)
    joint[weight == 0] = 0; roots = [pivot[(part == 4) & (np.sign(pivot[:, 2]) == d)] for d in (1, -1)]; fins = [r.mean(0) if len(r) else np.zeros(3) for r in roots]; fins = [np.array([P[np.abs(P[:, 1]).argmax(), 0], d * .12 * wide, 0]) for d in (1, -1)] if s.get("wings") else fins
    rest = np.concatenate([rest, fins])
    # the fish looks along +Z; flatfish lie on the ground side; garden eels stand up with the tail at 0
    face = quat((0, 1, 0), np.array([-np.pi / 2]))
    if swim.get("flat") or s.get("flat"): face = times(face, quat((1, 0, 0), np.array([-np.pi / 2])))
    if s.get("stands"): face = times(face, quat((0, 0, 1), np.array([np.radians(s.get("tilt", 90))])))
    turned = lambda v: turn(np.repeat(face, len(v), 0), np.asarray(v, float)); middle = (turned(P).min(0) + turned(P).max(0)) / 2; middle[1] = turned(P)[:, 1].min() if s.get("stands") == "on the ground" else middle[1]; put = lambda v: ((turned(v) - middle) * by).astype(np.float32); back = face * (-1, -1, -1, 1)
    clips = []
    for clip, much, fast, speed, beats, shut, beat in (("swim", 1, 0, 1, 1, .3, .22), ("swim fast", 1.15, 1, 1.9, 1, .06, .05), ("idle", .22, 0, .5, 2, .4, .5)):
        n = 16 * beats; u = np.linspace(0, 1, n + 1); seconds = 1 / (swim["freq"] * speed) * u; h = wave(u, much, fast); d = .002; slope = np.arctan((h(spine + d) - h(spine - d)) / (2 * d) / L); side = h(spine); moves = []
        for i in range(BONES + 2):
            if i < BONES: p, q = np.stack([0 * u + rest[i, 0], 0 * u, side[:, i]], 1), quat((0, 1, 0), slope[:, i])
            else:
                sd = 1 if i == BONES else -1; r = rest[i]; f = np.array([(swim["snout"] - r[0]) / L]); hz = h(f)[:, 0]; yaw = np.arctan((h(f + d) - h(f - d))[:, 0] / (2 * d) / L); open_ = shut + beat * (.5 - .5 * np.cos(2 * np.pi * (u * beats + (.0 if sd > 0 or clip == "swim" else .12))))
                body = quat((0, 1, 0), yaw); flap = quat((1, 0, 0), sd * {"swim": .42, "swim fast": .6, "idle": .16}[clip] * np.sin(2 * np.pi * u)) if s.get("wings") else quat((.2, 1, 0), sd * open_); p = np.stack([0 * u + r[0], 0 * u, hz], 1) + turn(body, np.tile((0, r[1], r[2]), (len(u), 1))); q = times(body, flap)
            moves.append((put(p), times(times(np.repeat(face, len(q), 0), q), np.repeat(back, len(q), 0)).astype(np.float32)))
        clips.append((clip, seconds.astype(np.float32), moves))
    image = image.convert("RGBA"); uv = np.mod(A["TEXCOORD_0"], 1) * (np.array(image.size) - 1); glass = float(np.mean(np.array(image)[uv[:, 1].astype(int), uv[:, 0].astype(int), 3][part == 0] < 128)); image.thumbnail((1024, 1024)); png = io.BytesIO(); image.save(png, "PNG", optimize=True)
    blob, views, acc = b"", [], []
    def add(a, kind=None, target=None, box=False):
        nonlocal blob
        blob += b"\0" * (-len(blob) % 4); data = a if isinstance(a, bytes) else a.tobytes(); views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data), **({"target": target} if target else {})}); blob += data
        if kind: acc.append({"bufferView": len(views) - 1, "componentType": {"uint8": 5121, "uint16": 5123, "float32": 5126}[a.dtype.name], "count": len(a), "type": kind, **({"min": np.atleast_1d(a.min(0)).tolist(), "max": np.atleast_1d(a.max(0)).tolist()} if box else {})}); return len(acc) - 1
        return len(views) - 1
    where = put(P); start = put(rest); bind = np.tile(np.eye(4, dtype=np.float32), (BONES + 2, 1, 1)); bind[:, 3, :3] = -start
    prim = {"attributes": {"POSITION": add(where, "VEC3", 34962, True), "NORMAL": add(turned(N).astype(np.float32), "VEC3", 34962), "TEXCOORD_0": add(A["TEXCOORD_0"], "VEC2", 34962), "JOINTS_0": add(joint.astype(np.uint8), "VEC4", 34962), "WEIGHTS_0": add(weight.astype(np.float32), "VEC4", 34962)}, "indices": add(tri.astype(np.uint16), "SCALAR", 34963), "material": 0}
    names = [f"spine {i + 1}" for i in range(BONES)] + (["wing left", "wing right"] if s.get("wings") else ["fin left", "fin right"]); skin = {"name": "skeleton", "joints": list(range(2, BONES + 4)), "skeleton": 1, "inverseBindMatrices": add(bind.reshape(-1, 16), "MAT4")}; anim = []
    for clip, seconds, moves in clips:
        t = add(seconds, "SCALAR", box=True); samplers, channels = [], []
        for i, (p, q) in enumerate(moves):
            for path, a, kind in (("translation", p, "VEC3"), ("rotation", q, "VEC4")): samplers.append({"input": t, "output": add(a, kind), "interpolation": "LINEAR"}); channels.append({"sampler": len(samplers) - 1, "target": {"node": i + 2, "path": path}})
        anim.append({"name": clip, "samplers": samplers, "channels": channels})
    pic = add(png.getvalue()); blob += b"\0" * (-len(blob) % 4)
    doc = {"asset": {"version": "2.0", "generator": "super-rare-asset-pack"}, "scene": 0, "scenes": [{"nodes": [0, 1]}], "nodes": [{"name": title, "mesh": 0, "skin": 0}, {"name": "body", "children": list(range(2, BONES + 4))}, *({"name": n, "translation": p.tolist()} for n, p in zip(names, start))],
        "meshes": [{"name": title, "primitives": [prim]}], "skins": [skin], "animations": anim, "materials": [{"name": title, "doubleSided": True, **({"alphaMode": "BLEND"} if glass > .3 else {"alphaMode": "MASK", "alphaCutoff": .5}), "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": .5}}],
        "textures": [{"source": 0, "sampler": 0}], "images": [{"name": title, "mimeType": "image/png", "bufferView": pic}], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}], "accessors": acc, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    text = json.dumps(doc, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4); out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(blob), len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)
    return title, round(glass, 2), len(tri) // 3, [round(float(v), 3) for v in where.max(0) - where.min(0)], out.stat().st_size


def still(file, out, title):
    """A stone, a plant or sand: the same model, with pictures every engine reads."""
    b = file.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; doc, body = json.loads(b[20:20 + n]), b[28 + n:]; clear = {doc["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["extensions"]["EXT_texture_webp"]["source"] for m in doc["materials"] if m.get("alphaMode") and "baseColorTexture" in m["pbrMetallicRoughness"]}
    blob = b""; pictures = {i["bufferView"]: (k, i) for k, i in enumerate(doc.get("images", []))}
    for k, v in enumerate(doc["bufferViews"]):
        data = body[v.get("byteOffset", 0):][:v["byteLength"]]
        if k in pictures:
            i, im = pictures[k]; p = Image.open(io.BytesIO(data)); p = p.convert("RGBA" if i in clear else "RGB"); p.info.clear(); p.thumbnail((1024, 1024)); f = io.BytesIO(); p.save(f, "PNG", optimize=True) if i in clear else p.save(f, "JPEG", quality=93, subsampling=0); data = f.getvalue(); im["mimeType"] = "image/png" if i in clear else "image/jpeg"; im["name"] = f"{title} {i + 1}"
        blob += b"\0" * (-len(blob) % 4); v["byteOffset"], v["byteLength"] = len(blob), len(data); blob += data
    blob += b"\0" * (-len(blob) % 4); doc["buffers"] = [{"byteLength": len(blob)}]
    for t in doc.get("textures", []): t["source"] = t.pop("extensions")["EXT_texture_webp"]["source"]
    for k in ("extensionsUsed", "extensionsRequired"):
        if k in doc: doc[k] = [e for e in doc[k] if e != "EXT_texture_webp"]; doc.pop(k) if not doc[k] else None
    for k, m in enumerate(doc["materials"]): m["name"] = f"{title} {k + 1}"
    text = json.dumps(doc, separators=(",", ":")).encode(); text += b" " * (-len(text) % 4); out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(text) + len(blob), len(text), 0x4E4F534A) + text + struct.pack("<II", len(blob), 0x004E4942) + blob)


KINDS = {"r": "stones", "k": "stones", "w": "driftwood"}

if __name__ == "__main__":
    K = Path(sys.argv[1]); M = json.loads((K / "manifest.json").read_text("utf-8"))["items"]; S = {s["id"]: s for s in json.loads((K / "species.json").read_text("utf-8"))}; FILES = {i: next(f["path"] for f in v["files"] if f["path"].endswith(".glb") and not f["path"].endswith("_lo.glb")) for i, v in M.items() if v["kit"] == "fish"}
    for i in FILES: S.setdefault(i, {"id": i, "en": M[i]["name"]["en"]}).update({"stands": "on the ground"} if i.endswith("chinanago") or i == "nishikianago" else {})
    only = sys.argv[2:]; to = ROOT / ("work/fish-try" if only else "clean"); jobs = [(K / "fish-kit" / f, to / f"nachat__{group(i)}" / f"{name(S[i])}.glb", S[i], name(S[i])) for i, f in FILES.items() if i not in OUT and (not only or i in only)]
    assert len({j[1] for j in jobs}) == len(jobs), sorted(j[3] for j in jobs if [k[1] for k in jobs].count(j[1]) > 1)
    if not only: [shutil.rmtree(to / f"nachat__{g}", ignore_errors=True) for g in CARDS]  # a fish with a new name must not stay under the old one too
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(one, jobs))
    if not only:
        for i, v in M.items():
            if v["kit"] != "objects": continue
            t = re.sub(r"[, ]+", " ", v["name"]["en"].lower()); still(K / "objects-kit" / v["files"][0]["path"], to / "nachat__tank" / (KINDS.get(i[0]) if i[1:].isdigit() else "sand" if "sand" in i else "plants") / f"{t}.glb", t)
        for g, (title, about, tags) in CARDS.items():
            d = to / f"nachat__{g}"; fish = g != "tank"
            card = {"title": title, "maker": "Nachat", "page": PAGE, "license": "CC0", "kind": "3D models", "about": about.format(n=len(list(d.rglob("*.glb")))), "tags": tags, "ai": AI if fish else "The maker doesn't say for these models. The pictures of the same maker's fish were generated with AI", "changes": CHANGES["fish" if fish else "tank"]}
            (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{title} by Nachat, CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{PAGE}\n", "utf-8"); print(g, len(list(d.rglob("*.glb"))), len(card["about"]), len(tags))
    print(len(R), sum(r[4] for r in R) >> 20, "MB", max(r[2] for r in R)); print("see-through body, share:", sorted(((r[1], r[0]) for r in R), reverse=True)[:8]); [print(*r) for r in (R if only else ())]

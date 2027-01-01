"""Makes complete .glb models out of the text files Godot keeps them in: a scene (.tscn) says which parts go where, a material (.tres) what they are painted with.
Godot isn't needed, and no script of a pack is run. Used by clean.py."""
import io, json, math, re, struct
from pathlib import Path
from PIL import Image, ImageChops

Image.MAX_IMAGE_PIXELS = None
HERE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]


def read_glb(path):
    b = Path(path).read_bytes(); n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def linear(c): return [round(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4, 5) for x in c[:3]]


class Glb:
    """A model that is being put together."""
    def __init__(self, side=1024):
        self.doc = {"asset": {"version": "2.0", "generator": "super-rare-asset-pack"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "buffers": [], "materials": [], "textures": [], "images": [], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]}
        self.body, self.done, self.side = bytearray(), {}, side

    def view(self, data, **more):
        self.body += b"\0" * (-len(self.body) % 4)
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": len(self.body), "byteLength": len(data), **more}); self.body += data
        return len(self.doc["bufferViews"]) - 1

    def accessor(self, doc, body, i, change=None):
        a = dict(doc["accessors"][i]); v = doc["bufferViews"][a["bufferView"]]
        size = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[a["componentType"]] * {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        at, step = v.get("byteOffset", 0) + a.pop("byteOffset", 0), v.get("byteStride", size)
        data = b"".join(body[at + k * step:at + k * step + size] for k in range(a["count"])) if step != size else body[at:at + size * a["count"]]
        if change: data = change(data, a)
        a["bufferView"] = self.view(data, **({"target": v["target"]} if "target" in v else {})); self.doc["accessors"].append(a)
        return len(self.doc["accessors"]) - 1

    def mesh(self, doc, body, i, paint, uv=None):
        """Copies mesh i. paint(slot, the material's name) -> the number of a material here, or None."""
        prims = []
        for slot, p in enumerate(doc["meshes"][i]["primitives"]):
            q = {"attributes": {k: self.accessor(doc, body, v, uv if k == "TEXCOORD_0" else None) for k, v in p["attributes"].items() if k in ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0")}}
            if "indices" in p: q["indices"] = self.accessor(doc, body, p["indices"])
            m = paint(slot, doc["materials"][p["material"]].get("name", "") if "material" in p else "")
            if m is not None: q["material"] = m
            prims.append(q)
        self.doc["meshes"].append({"name": doc["meshes"][i].get("name", ""), "primitives": prims})
        return len(self.doc["meshes"]) - 1

    def picture(self, im, key=None):
        """A texture of a Pillow picture: .jpg inside when nothing in it is see-through."""
        if key and key in self.done: return self.done[key]
        if max(im.size) > self.side: im = im.resize([max(1, round(s * self.side / max(im.size))) for s in im.size], Image.LANCZOS)
        out = io.BytesIO(); clear = im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 255
        if clear or max(im.size) <= 64: im.save(out, "PNG", optimize=True)
        else: im.convert("RGB").save(out, "JPEG", quality=93, subsampling=0)
        self.doc["images"].append({"bufferView": self.view(out.getvalue()), "mimeType": "image/png" if clear or max(im.size) <= 64 else "image/jpeg"})
        self.doc["textures"].append({"sampler": 0, "source": len(self.doc["images"]) - 1})
        self.done[key or id(out)] = len(self.doc["textures"]) - 1
        return self.done[key or id(out)]

    def material(self, m, key=None):
        if key and key in self.done: return self.done[key]
        self.doc["materials"].append(m); self.done[key or id(m)] = len(self.doc["materials"]) - 1
        return len(self.doc["materials"]) - 1

    def node(self, name, matrix=None, parent=None, mesh=None):
        d = {"name": name}
        if matrix and matrix != HERE: d["matrix"] = matrix
        if mesh is not None: d["mesh"] = mesh
        self.doc["nodes"].append(d); i = len(self.doc["nodes"]) - 1
        (self.doc["scenes"][0]["nodes"] if parent is None else self.doc["nodes"][parent].setdefault("children", [])).append(i)
        return i

    def save(self, path):
        doc = {k: v for k, v in self.doc.items() if v or k == "scene"}
        if "textures" not in doc: doc.pop("samplers", None)
        self.body += b"\0" * (-len(self.body) % 4); doc["buffers"] = [{"byteLength": len(self.body)}]
        j = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"glTF" + struct.pack("<II", 2, 28 + len(j) + len(self.body)) + struct.pack("<I", len(j)) + b"JSON" + j + struct.pack("<I", len(self.body)) + b"BIN\0" + self.body)


def value(s):
    s = s.strip()
    if m := re.fullmatch(r"(Ext|Sub)Resource\(\"(.*?)\"\)", s): return m[1], m[2]
    if m := re.fullmatch(r"(?:Color|Vector[23]|Transform3D)\((.*)\)", s): return [float(x) for x in m[1].split(",")]
    if s in ("true", "false"): return s == "true"
    try: return float(s)
    except ValueError: return s.strip('"')


def parse(path):
    """[(what, its head, its settings)] of a .tscn or .tres."""
    out = []
    for line in Path(path).read_text("utf-8").splitlines():
        if m := re.match(r"\[(gd_scene|gd_resource|ext_resource|sub_resource|node|resource)\b(.*)\]\s*$", line):
            head = {k: a or b for k, a, b in re.findall(r"(\w+)=(?:\"([^\"]*)\"|(\w+\(\"[^\"]*\"\)|[^\s\]]+))", m[2])}; out.append((m[1], head, {}))
        elif out and (m := re.match(r"([\w/]+) = (.*)$", line)) and len(line) < 2000: out[-1][2][m[1]] = value(m[2])
    return out


class Pack:
    """The files of one pack, found by name: Godot's own paths start at a folder that isn't in the download."""
    def __init__(self, *roots):
        self.files, self.meshes, self.loaded = {}, {}, {}
        for f in (f for r in roots for f in Path(r).rglob("*")):
            if f.is_file(): self.files.setdefault(f.name, []).append(f)
        for f in (f for fs in list(self.files.values()) for f in fs if f.suffix == ".glb"):
            for i, m in enumerate(self.glb(f)[0].get("meshes", [])): self.meshes[re.sub(r"\W", "_", f"{f.stem}_{m.get('name', '')}")] = (f, i)

    def glb(self, f):
        if f not in self.loaded: self.loaded[f] = read_glb(f)
        return self.loaded[f]

    def find(self, res):
        there = self.files.get(re.sub(r"\.(fbx|obj)$", ".glb", res.split("/")[-1])) or self.files.get(res.split("/")[-1]) or []  # blend.py makes the .glb
        if not there: raise FileNotFoundError(res)
        return max(there, key=lambda f: len([1 for a, b in zip(reversed(f.parts), reversed(res.split("/"))) if a == b]))

    def paint(self, g, file, change=None):
        """A material here for a .tres. change(picture) is done to each of its pictures."""
        key = (str(file), id(change))
        if key in g.done: return g.done[key]
        parts = parse(file); kind = parts[0][1]["type"]; ext = {h["id"]: h["path"] for w, h, _ in parts if w == "ext_resource"}; p = parts[-1][2]
        def pic(name):
            v = p.get(name)
            if not isinstance(v, tuple): return None
            im = Image.open(self.find(ext[v[1]])); im.load()
            im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P", "PA") else "RGB")
            return change(im) if change else im
        m = {"name": re.sub(r"^MI?_", "", file.stem), "pbrMetallicRoughness": {}}; b = m["pbrMetallicRoughness"]
        put = lambda im: {"index": g.picture(im)}
        if kind == "ShaderMaterial": self.shader(p, pic, m, put)
        else:
            c = p.get("albedo_color", [1, 1, 1, 1]); see = p.get("transparency", 0) >= 1
            if c != [1, 1, 1, 1]: b["baseColorFactor"] = linear(c) + [round(c[3], 4) if see else 1]
            skin = pic("albedo_texture")
            if skin: b["baseColorTexture"] = put(skin if see else skin.convert("RGB"))
            if see: m["alphaMode"] = "BLEND" if p["transparency"] == 1 else "MASK"
            if p.get("cull_mode") == 2: m["doubleSided"] = True
            rough, metal = p.get("roughness", 1), p.get("metallic", 0); r, t = pic("roughness_texture"), pic("metallic_texture") if metal else None
            if orm := pic("orm_texture"): b["metallicRoughnessTexture"] = put(orm.convert("RGB")); rough = metal = 1; m["occlusionTexture"] = dict(b["metallicRoughnessTexture"])
            elif r or t:
                one = lambda im, n: None if im is None else im.convert("L") if n == 4 else im.convert("RGBA").getchannel(int(n))
                r, t = one(r, p.get("roughness_texture_channel", 0)), one(t, p.get("metallic_texture_channel", 0)); size = (r or t).size; full = Image.new("L", size, 255)
                b["metallicRoughnessTexture"] = put(Image.merge("RGB", [full, r or full, t or full]))
            b["metallicFactor"], b["roughnessFactor"] = metal, round(rough, 4)
            if p.get("normal_enabled") and (n := pic("normal_texture")): m["normalTexture"] = put(n.convert("RGB"))
            if p.get("emission_enabled"):
                e = p.get("emission", [0, 0, 0, 1]); m["emissiveFactor"] = linear(e)
                if n := pic("emission_texture"):  # Godot's "multiply" is what glTF does
                    m["emissiveTexture"] = put(n.convert("RGB"))
        return g.material(m, key)

    def shader(self, p, pic, m, put):
        """The two shaders in these packs mix colors by a map; the mix is drawn into a picture here."""
        q = {k.split("/")[-1]: v for k, v in p.items()}; b = m["pbrMetallicRoughness"]
        flat = lambda size, c: Image.new("RGB", size, tuple(round(255 * x) for x in c[:3]))
        srgb = lambda v: v  # the picks are colors as a person sees them
        if "color_map" in q:
            f = pic("shader_parameter/color_map").convert("RGB"); on = f.convert("L")
            b["baseColorTexture"] = put(Image.composite(flat(f.size, srgb(q.get("color1", [1, 1, 1]))), flat(f.size, srgb(q.get("color2", [0, 0, 0]))), on))
            level = lambda name: Image.composite(Image.new("L", f.size, round(255 * q.get(name + "1", .5 if name[0] == "r" else 0))), Image.new("L", f.size, round(255 * q.get(name + "2", .5 if name[0] == "r" else 0))), on)
        else:
            f = pic("shader_parameter/rgb_texture_map").convert("RGB"); hard = [c.point(lambda x: 255 if x >= 51 else 0) for c in f.split()]
            frame = flat(f.size, q.get("bed_frame_color", [0, 0, 0]))
            if q.get("wood_bed_frame"): frame = ImageChops.multiply(frame, pic("shader_parameter/wood_texture").convert("RGB").resize(f.size))
            sheet = [frame, flat(f.size, q.get("blanket_color", [.4] * 3)), flat(f.size, q.get("sheet_color", [.9] * 3))]
            mix = Image.new("RGB", f.size)
            for c, on in zip(sheet, hard): mix = Image.composite(c, mix, on)
            b["baseColorTexture"] = put(mix)
            def level(name):
                out = Image.new("L", f.size)
                for part, on, usual in zip(("bed_frame", "blanket", "sheet"), hard, (.5, 1, 1) if name == "roughness" else (1, 0, 0)): out = Image.composite(Image.new("L", f.size, round(255 * q.get(f"{part}_{name}", usual))), out, on)
                return out
            m["normalTexture"] = put(pic("shader_parameter/normal_map").convert("RGB")); m["occlusionTexture"] = put(pic("shader_parameter/ao_map").convert("RGB"))
        b["metallicRoughnessTexture"] = put(Image.merge("RGB", [Image.new("L", f.size, 255), level("roughness"), level("metallic")])); b["metallicFactor"] = b["roughnessFactor"] = 1

    def scene(self, g, file, parent=None, name=None, matrix=None, over=None, skip=r"$^", change=None, uv=None):
        """Puts a .tscn, or a model it points at, into g. over: what a scene above it says about the nodes inside."""
        over = over or {}
        if file.suffix == ".glb":
            doc, body = self.glb(file)
            def copy(i, parent, top):
                n = doc["nodes"][i]; said = over.get("." if top else re.sub(r"[.:@/\"%]", "_", n.get("name", "")), {})
                here = matrix if top and matrix else said.get("transform") or n.get("matrix") or trs(n); mesh = None
                if "mesh" in n: mesh = g.mesh(doc, body, n["mesh"], lambda slot, old: self.told(g, said, slot, change), uv)
                k = g.node(name if top and name else n.get("name", ""), here, parent, mesh)
                for c in n.get("children", []): copy(c, k, False)
            tops = doc["scenes"][doc.get("scene", 0)]["nodes"]
            root = g.node(name or file.stem, matrix, parent); matrix = None
            for i in tops:
                said = re.sub(r"[.:@/\"%]", "_", doc["nodes"][i].get("name", ""))
                over.setdefault(said, {k: v for k, v in over.get(".", {}).items() if k != "transform"}); copy(i, root, False)
            return root
        parts = parse(file); ext = {h["id"]: h["path"] for w, h, _ in parts if w == "ext_resource"}; sub = {h["id"]: (h["type"], s) for w, h, s in parts if w == "sub_resource"}
        nodes, kids = [(h, s) for w, h, s in parts if w == "node"], {}
        for h, s in nodes:
            s = {k: ("File", self.find(ext[v[1]])) if isinstance(v, tuple) and v[0] == "Ext" else v for k, v in s.items()}
            path = "." if "parent" not in h else h["name"] if h["parent"] == "." else f"{h['parent']}/{h['name']}"
            if "transform" in s: s["transform"] = whole(s["transform"])
            if round(s.get("transform", HERE)[0]) == 100: del s["transform"]  # from centimeters to meters, which Blender did already
            kids[path] = (h, {**s, **over.get(path, {})})
        made = {}
        for path, (h, s) in kids.items():
            up = None if path == "." else made.get(h["parent"], "gone")
            if up == "gone" or re.search(skip, h["name"]) or s.get("visible") is False: continue
            at, called = (matrix, name or h["name"]) if path == "." else (s.get("transform"), h["name"])
            if "instance" in h:
                inner = {("." if path == "." else "") or q[len(path) + 1:]: v[1] for q, v in kids.items() if path != "." and q.startswith(path + "/")} if path != "." else {q: v[1] for q, v in kids.items() if q != "."}
                src = self.find(ext[re.search(r"\"(.*?)\"", h["instance"])[1]])
                made[path] = self.scene(g, src, parent if path == "." else up, called, at, {**{q.split("/")[-1]: v for q, v in inner.items()}, ".": s}, skip, change, uv)
            elif h.get("type") == "MeshInstance3D":
                v, mesh = s.get("mesh"), None
                if isinstance(v, tuple) and v[0] == "Sub" and (label := sub[v[1]][1].get("resource_name", "")) in self.meshes:
                    f, i = self.meshes[label]; mesh = g.mesh(*self.glb(f), i, lambda slot, old, s=s: self.told(g, s, slot, change), uv)
                elif isinstance(v, tuple) and v[0] == "File" and v[1].suffix == ".glb": mesh = g.mesh(*self.glb(v[1]), 0, lambda slot, old, s=s: self.told(g, s, slot, change), uv)
                elif v: raise ValueError(f"{file.name}: no mesh for {h['name']} ({sub.get(v[1], v) if isinstance(v, tuple) else v})")
                made[path] = g.node(called, at, parent if path == "." else up, mesh)
            elif h.get("type") in ("Node3D", "StaticBody3D", "RigidBody3D", "AnimatableBody3D"): made[path] = g.node(called, at, parent if path == "." else up)
        return made.get(".")

    def told(self, g, said, slot, change):
        v = said.get("material_override") or said.get(f"surface_material_override/{slot}")
        return self.paint(g, v[1], change) if isinstance(v, tuple) and v[0] == "File" else None


def whole(t): return [t[0], t[3], t[6], 0, t[1], t[4], t[7], 0, t[2], t[5], t[8], 0, t[9], t[10], t[11], 1]


def trs(n):
    x, y, z, w = n.get("rotation", (0, 0, 0, 1)); s = n.get("scale", (1, 1, 1)); t = n.get("translation", (0, 0, 0))
    r = [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w), 2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w), 2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)]
    return [*(v * s[0] for v in r[:3]), 0, *(v * s[1] for v in r[3:6]), 0, *(v * s[2] for v in r[6:]), 0, *t, 1]

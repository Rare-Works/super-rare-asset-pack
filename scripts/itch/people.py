"""Step 3 too: the modular character without its clips (they are Mixamo's, which may not be shared as files), as the whole kit and as seven people
dressed in the parts that belong together. The burger pack without the spare bun each of its files hides in a second scene. The mech, whose FBX files are too old for Blender, comes from Godot (work/converted)."""
import json, shutil, struct
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
CLEAN, WORK = ROOT / "clean", ROOT / "work"

def place(n):
    m = np.eye(4); x, y, z, w = n.get("rotation", [0, 0, 0, 1])
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) @ np.diag(n.get("scale", [1, 1, 1]))
    m[:3, 3] = n.get("translation", [0, 0, 0]); return m

def tie(j, body):
    """Hats, hair and tools hang loose on a bone, which some programs (Blender) misplace. Here they are tied to it with a weight, like the body parts."""
    nodes, [skin] = j["nodes"], j["skins"]; parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    def world(i): return (world(parent[i]) if i in parent else np.eye(4)) @ place(nodes[i])
    def read(a): a = j["accessors"][a]; v = j["bufferViews"][a["bufferView"]]; assert "byteStride" not in v; return np.frombuffer(body, "<f4", a["count"] * {"VEC3": 3, "MAT4": 16}[a["type"]], v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(a["count"], -1)
    def add(data, kind, code):
        nonlocal body
        j["bufferViews"].append({"buffer": 0, "byteOffset": len(body), "byteLength": data.nbytes}); body += data.tobytes()
        j["accessors"].append({"bufferView": len(j["bufferViews"]) - 1, "componentType": code, "count": len(data), "type": kind} | ({"min": data.min(0).tolist(), "max": data.max(0).tolist()} if kind == "VEC3" else {}))
        return len(j["accessors"]) - 1
    rest = read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1); rig = next(parent[i] for i, n in enumerate(nodes) if "skin" in n)
    for i, n in enumerate(nodes):
        if "mesh" not in n or "skin" in n: continue
        bone = parent[i]; k = skin["joints"].index(bone); m = np.linalg.inv(world(bone) @ rest[k]) @ world(i); turn = np.linalg.inv(m[:3, :3])
        for p in j["meshes"][n["mesh"]]["primitives"]:
            at = p["attributes"]; pos = read(at["POSITION"]) @ m[:3, :3].T + m[:3, 3]; nor = read(at["NORMAL"]) @ turn; nor /= np.linalg.norm(nor, axis=1, keepdims=True)
            at["POSITION"], at["NORMAL"] = add(pos.astype("<f4"), "VEC3", 5126), add(nor.astype("<f4"), "VEC3", 5126); at.pop("TANGENT", None)
            at["JOINTS_0"], at["WEIGHTS_0"] = add(np.tile(np.array([k, 0, 0, 0], "u1"), (len(pos), 1)), "VEC4", 5121), add(np.tile(np.array([1, 0, 0, 0], "<f4"), (len(pos), 1)), "VEC4", 5126)
        nodes[bone]["children"].remove(i); nodes[rig]["children"].append(i); n["skin"] = 0
        if not nodes[bone]["children"]: del nodes[bone]["children"]
        for key in ("translation", "rotation", "scale"): n.pop(key, None)
        n["name"] = n["name"].removesuffix(".col")
    return j, body

def cut(j, body, meshes=None):
    """The same file without animations and with only these mesh nodes (None: all). What nothing uses any more goes too."""
    j = json.loads(json.dumps(j)); j.pop("animations", None); nodes = j["nodes"]
    if meshes is not None:
        out = {i for i, n in enumerate(nodes) if "mesh" in n and n["name"] not in meshes}
        assert not any(nodes[i].get("children") for i in out)
        new = {old: k for k, old in enumerate(i for i in range(len(nodes)) if i not in out)}
        j["nodes"] = nodes = [n for i, n in enumerate(nodes) if i not in out]
        for n in nodes:
            if kids := [new[c] for c in n.pop("children", []) if c in new]: n["children"] = kids
        for s in j["scenes"]: s["nodes"] = [new[i] for i in s["nodes"] if i in new]
        for s in j.get("skins", []):
            s["joints"] = [new[i] for i in s["joints"]]
            if "skeleton" in s: s["skeleton"] = new[s["skeleton"]]
    used = sorted({n["mesh"] for n in nodes if "mesh" in n}); at = {m: k for k, m in enumerate(used)}
    j["meshes"] = [j["meshes"][m] for m in used]
    for n in nodes:
        if "mesh" in n: n["mesh"] = at[n["mesh"]]
    slots = [(d, k) for m in j["meshes"] for p in m["primitives"] for d in (p["attributes"], *p.get("targets", [])) for k in d] + [(p, "indices") for m in j["meshes"] for p in m["primitives"] if "indices" in p] + [(s, "inverseBindMatrices") for s in j.get("skins", [])]
    used = sorted({d[k] for d, k in slots}); at = {a: k for k, a in enumerate(used)}
    for d, k in slots: d[k] = at[d[k]]
    j["accessors"] = [j["accessors"][a] for a in used]
    owners = [*j["accessors"], *j.get("images", [])]
    used = sorted({o["bufferView"] for o in owners}); at = {v: k for k, v in enumerate(used)}
    data, views = b"", []
    for v in used:
        view = j["bufferViews"][v]; start = view.get("byteOffset", 0)
        views.append(view | {"byteOffset": len(data)}); data += body[start:start + view["byteLength"]]; data += b"\0" * (-len(data) % 4)
    for o in owners: o["bufferView"] = at[o["bufferView"]]
    j["bufferViews"], j["buffers"] = views, [{"byteLength": len(data)}]
    t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
    return b"glTF" + struct.pack("<II", 2, 28 + len(t) + len(data)) + struct.pack("<I", len(t)) + b"JSON" + t + struct.pack("<I", len(data)) + b"BIN\0" + data

def read_glb(f): b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]

for f in CLEAN.glob("hauntedgato__lo-fi-burger*/*.glb"):
    j, body = read_glb(f)
    if len(j["scenes"]) == 1: continue
    j["scenes"] = [j["scenes"][j.pop("scene")]]
    f.write_bytes(cut(j, body, {n["name"] for n in j["nodes"] if "mesh" in n} - {"bun_top.001"}))
j, body = tie(*read_glb(next(WORK.glob("ahmed*/*/*.glb"))))
folder = CLEAN / "ahmedamirdev__amir-low-poly-modular-characters"
for f in folder.glob("*"): f.unlink()
(folder / "Modular Character Kit.glb").write_bytes(cut(j, body))
names = {n["name"] for n in j["nodes"] if "mesh" in n}
for k, number in enumerate(("00", "01", "02", "51", "52", "101", "102"), 1):
    on = {f"{p}-{number}" for p in ("arms", "feet", "hands", "head", "legs", "torso", "glasses", "mask")} & names
    if f"hands-{number}" not in names: on.add("hands-00")  # the maker drew none for this one
    on |= {next((x for x in (f"hair-{number}", f"hat-{number}") if x in names), "")} & names
    (folder / f"Character {k}.glb").write_bytes(cut(j, body, on))
folder = CLEAN / "samgrady__mech-low-poly-model-in-pixel-art"
for f in [*folder.glob("*.FBX"), *folder.glob("*.glb")]: f.unlink()
for f in sorted((WORK / "converted").glob("*.glb")):
    if f.stem not in ("medieval_village_pack", "mesh_full"): shutil.copyfile(f, folder / f"mech {f.stem.strip('_')}.glb")

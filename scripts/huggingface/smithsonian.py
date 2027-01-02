"""Scans of the Smithsonian's museums (3d.si.edu, CC0), from the set CodePawl collected (huggingface.co/datasets/codepawl/smithsonian-3d-glb): lighter, in real size, standing on the ground.
The museum's open catalog (registry.opendata.aws/smithsonian-open-access) marks each of these scans CC0. docs.json holds the document.json of each scan from 3d-api.si.edu, with its unit. Scan 3252ae85 is the museum's own file.
uv run --with numpy --with pillow --with meshoptimizer python -X utf8 scripts/huggingface/smithsonian.py <folder with glb/, docs.json>  [ids to try]"""
import ctypes, io, json, shutil, struct, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(Path(__file__).resolve().parent)); import smithsonian_cards as cards  # noqa: E402
UNIT = {"m": 1, "mm": .001, "cm": .01, "in": .0254, "ft": .3048}
KIND = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def matrix(n):
    if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
    x, y, z, w = n.get("rotation", [0, 0, 0, 1]); m = np.eye(4)
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", [1, 1, 1])); m[:3, 3] = n.get("translation", [0, 0, 0]); return m


def read(file):
    """All parts in one space, one list entry for each material."""
    b = file.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; doc, body = json.loads(b[20:20 + n]), b[28 + n:]; parts = {}
    def get(i):
        a = doc["accessors"][i]; v = doc["bufferViews"][a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDE[a["type"]]; step = v.get("byteStride", w * t.itemsize)
        raw = np.frombuffer(body, np.uint8, offset=v.get("byteOffset", 0) + a.get("byteOffset", 0)); out = np.lib.stride_tricks.as_strided(raw, (a["count"], w * t.itemsize), (step, 1)).copy().view(t); return out / np.iinfo(t).max if a.get("normalized") else out
    def walk(i, up):
        node = doc["nodes"][i]; m = up @ matrix(node)
        for p in doc["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            A = p["attributes"]; P = get(A["POSITION"]).astype(float) @ m[:3, :3].T + m[:3, 3]; tri = get(p["indices"]).reshape(-1).astype(np.int64) if "indices" in p else np.arange(len(P))
            if np.linalg.det(m[:3, :3]) < 0: tri = tri.reshape(-1, 3)[:, ::-1].reshape(-1)
            N = get(A["NORMAL"]).astype(float) @ np.linalg.inv(m[:3, :3]) if "NORMAL" in A else flat(P, tri); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
            parts.setdefault(p.get("material"), []).append((P, N, get(A["TEXCOORD_0"]).astype(float) if "TEXCOORD_0" in A else np.zeros((len(P), 2)), tri, "TEXCOORD_0" in A))
        for c in node.get("children", []): walk(c, m)
    for r in doc["scenes"][doc.get("scene", 0)]["nodes"]: walk(r, np.eye(4))
    def picture(i):
        v = doc["bufferViews"][doc["images"][doc["textures"][i]["source"]]["bufferView"]]; return Image.open(io.BytesIO(body[v.get("byteOffset", 0):][:v["byteLength"]]))
    out = []
    for m, L in parts.items():
        at = np.cumsum([0] + [len(p[0]) for p in L]); out.append(([np.concatenate([p[k] for p in L]) for k in range(3)], np.concatenate([p[3] + a for p, a in zip(L, at)]), doc["materials"][m] if m is not None else {}, all(p[4] for p in L) and "baseColorTexture" in json.dumps(doc["materials"][m] if m is not None else {})))
    return out, picture


def flat(P, tri):
    T = tri.reshape(-1, 3); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P); [np.add.at(N, T[:, k], f) for k in range(3)]; return N


def joined(A, tri):
    """The maker's points are split at every hard edge, which keeps a model heavy. Points with the same place and picture become one."""
    size = np.ptp(A[0], 0).max(); _, first, new = np.unique(np.round(np.concatenate([A[0] / size * 1e5, A[2] * 1e5], 1)).astype(np.int64), axis=0, return_index=True, return_inverse=True); new = new.reshape(-1)
    N = np.zeros((len(first), 3)); np.add.at(N, new, A[1]); tri = new[tri].reshape(-1, 3); tri = tri[(tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 2] != tri[:, 0])]
    return [A[0][first], N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9), A[2][first]], tri.reshape(-1)


def off_the_block(A, tri, low):
    """Takes away the block of the museum a piece is glued on: everything under the plane of its top, which lies in the lowest part of the height."""
    P = A[0]; T = tri.reshape(-1, 3); f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); size = np.linalg.norm(f, axis=1); mid = P[T].mean(1); high = np.ptp(P[:, 1]); top = (f[:, 1] > .95 * size) & (mid[:, 1] < P[:, 1].min() + low * high)
    M = np.stack([mid[:, 0], mid[:, 2], np.ones(len(mid))], 1); w = size * top
    for _ in range(20): plane = np.linalg.lstsq(M * w[:, None] ** .5, mid[:, 1] * w ** .5, rcond=None)[0]; w = size * top / (1 + ((mid[:, 1] - M @ plane) / (.005 * high)) ** 2)
    tri = T[(P[T][..., 1] > P[T][..., 0] * plane[0] + P[T][..., 2] * plane[1] + plane[2] + .008 * high).any(1)].reshape(-1); keep, new = np.unique(tri, return_inverse=True); return [a[keep] for a in A], new.reshape(-1)


def lighter(A, tri, goal):
    """Fewer triangles; points, picture and normals stay where they are."""
    import meshoptimizer as m
    if len(tri) <= goal * 3: return A, tri
    P, more = A[0].astype(np.float32), np.concatenate([A[1], A[2]], 1).astype(np.float32); out = np.zeros(len(tri), np.uint32)
    for error in (.03, .1, .3):   # a strict one first; broken surfaces need more room
        n = m.simplify_with_attributes(out, tri.astype(np.uint32), P, more, np.array([.3, .3, .3, 1, 1], np.float32), target_index_count=goal * 3, target_error=ctypes.c_float(error), options=m.SIMPLIFY_PRUNE); n = n[0] if isinstance(n, tuple) else n
        if n < goal * 3.9: break
    keep, new = np.unique(out[:n], return_inverse=True); return [a[keep] for a in A], new.reshape(-1)


def write(out, parts, picture, name, px, color=None):
    doc = {"asset": {"version": "2.0", "generator": "Rare Works, super-rare-asset-pack"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}], "meshes": [{"name": name, "primitives": []}], "materials": [], "accessors": [], "bufferViews": [], "buffers": []}
    body = bytearray(); done = {}
    def view(raw, target=None):
        body.extend(b"\0" * (-len(body) % 4)); doc["bufferViews"].append({"buffer": 0, "byteOffset": len(body), "byteLength": len(raw), **({"target": target} if target else {})}); body.extend(raw); return len(doc["bufferViews"]) - 1
    def put(a, kind, target):
        t = {np.dtype(np.float32): 5126, np.dtype(np.uint16): 5123, np.dtype(np.uint32): 5125}[a.dtype]; doc["accessors"].append({"bufferView": view(a.tobytes(), target), "componentType": t, "count": len(a), "type": kind, **({"min": a.min(0).tolist(), "max": a.max(0).tolist()} if kind == "VEC3" and target == 34962 else {})}); return len(doc["accessors"]) - 1
    def tex(i, most):
        if (i, most) not in done:
            im = picture(i).convert("RGB"); im.thumbnail((most, most), Image.LANCZOS); f = io.BytesIO(); im.save(f, "JPEG", quality=90, subsampling=0)
            doc.setdefault("images", []).append({"bufferView": view(f.getvalue()), "mimeType": "image/jpeg"}); doc.setdefault("samplers", [{"magFilter": 9729, "minFilter": 9987}]); doc.setdefault("textures", []).append({"source": len(doc["images"]) - 1, "sampler": 0}); done[i, most] = len(doc["textures"]) - 1
        return {"index": done[i, most]}
    for (P, N, U), tri, m, uv in parts:
        N = np.where(np.linalg.norm(N, axis=1, keepdims=True) < 1e-6, [0, 1, 0], N); A = {"POSITION": put(P.astype(np.float32), "VEC3", 34962), "NORMAL": put((N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)).astype(np.float32), "VEC3", 34962)}
        if uv: A["TEXCOORD_0"] = put(U.astype(np.float32), "VEC2", 34962)
        b = m.get("pbrMetallicRoughness", {}); new = {"name": name + (f" {len(doc['materials']) + 1}" if len(parts) > 1 else ""), "pbrMetallicRoughness": {"metallicFactor": b.get("metallicFactor", 1) if b.get("metallicFactor", 1) > .11 else 0, "roughnessFactor": b.get("roughnessFactor", 1), **({"baseColorFactor": b["baseColorFactor"]} if "baseColorFactor" in b else {}), **({"baseColorFactor": color} if color else {})}}
        if uv and "baseColorTexture" in b: new["pbrMetallicRoughness"]["baseColorTexture"] = tex(b["baseColorTexture"]["index"], px)
        if uv and "metallicRoughnessTexture" in b: new["pbrMetallicRoughness"]["metallicRoughnessTexture"] = tex(b["metallicRoughnessTexture"]["index"], px // 2)
        for k in ("normalTexture", "occlusionTexture", "emissiveTexture"):
            if uv and k in m: new[k] = {**{a: v for a, v in m[k].items() if a in ("scale", "strength")}, **tex(m[k]["index"], px if k[0] == "n" else px // 2)}
        for k in ("doubleSided", "emissiveFactor", "alphaMode", "alphaCutoff"):
            if k in m: new[k] = m[k]
        doc["materials"].append(new); i = tri.astype(np.uint16 if len(P) < 65535 else np.uint32); doc["meshes"][0]["primitives"].append({"attributes": A, "indices": put(i, "SCALAR", 34963), "material": len(doc["materials"]) - 1})
    body.extend(b"\0" * (-len(body) % 4)); doc["buffers"] = [{"byteLength": len(body)}]; j = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(b"glTF" + struct.pack("<II", 2, 28 + len(j) + len(body)) + struct.pack("<I", len(j)) + b"JSON" + j + struct.pack("<I", len(body)) + b"BIN\0" + body)


def one(job):
    """One scan in, one light model out. more: size (longest side, m), triangles, px, turn (degrees around x, y, z)."""
    file, out, name, model, more = job; parts, picture = read(file); parts = [(*off_the_block(p[0], p[1], more["block"]), *p[2:]) for p in parts] if "block" in more else parts; P = np.concatenate([p[0][0] for p in parts]); was = sum(len(p[1]) for p in parts) // 3
    box = model["boundingBox"]; real = np.linalg.norm(np.subtract(box["max"], box["min"])) * UNIT[model["units"]]; by = real / np.linalg.norm(np.ptp(P, 0))
    by = min((1, *UNIT.values(), *(1 / v for v in UNIT.values())), key=lambda u: abs(np.log(by / u)))   # the box of the list is that of the model before it was set upright, so only the unit is taken from it
    if "size" in more: by = more["size"] / np.ptp(P, 0).max()
    T = np.eye(3)
    for axis, a in enumerate(more.get("turn", (0, 0, 0))):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); r = np.eye(3); i, j = [(1, 2), (2, 0), (0, 1)][axis]; r[i, i] = r[j, j] = c; r[i, j], r[j, i] = -s, s; T = r @ T
    P = P @ T.T * by; lo, hi = P.min(0), P.max(0); move = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]); goal = more.get("triangles", 10000); new = []
    for (p, n, u), tri, m, uv in parts:
        A, t = lighter(*joined([p @ T.T * by - move, n @ T.T, u if uv else u * 0], tri), max(int(goal * len(tri) / 3 / was), 60)); new.append((A, t, m, uv))
    write(out, new, picture, name, more.get("px", 2048), more.get("color")); return name, was, sum(len(p[1]) for p in new) // 3, [round(float(x), 4) for x in hi - lo], out.stat().st_size


if __name__ == "__main__":
    K = Path(sys.argv[1]); only = sys.argv[2:]; to = ROOT / ("work/smithsonian-try" if only else "clean"); docs = {i[-8:]: (i, d["doc"]["models"][0]) for i, d in json.loads((K / "docs.json").read_text("utf-8")).items()}; jobs = []
    for g, lines in cards.NAMES.items():
        them = [x.split(" ", 1) for x in lines.replace("\n", "|").split("|")]; seen = {}
        for i, n in them:
            twins = sum(m == n for _, m in them); seen[n] = seen.get(n, 0) + 1; n += f" {seen[n]}" if twins > 1 else ""; more = {"triangles": cards.TRIANGLES.get(i, cards.TRIANGLES.get(g, 10000)), **cards.FIX.get(i, {})}
            if not only or i in only: jobs.append((K / "glb" / f"{docs[i][0]}.glb", to / f"smithsonian__{g}" / f"{n}.glb", n.split("/")[-1], docs[i][1], more))
        if not only: shutil.rmtree(to / f"smithsonian__{g}", ignore_errors=True)
    with ProcessPoolExecutor(6) as ex: done = list(ex.map(one, jobs))
    for d in done:
        if only or d[2] > 41000: print(*d)
    print(len(done), "models", sum(d[4] for d in done) >> 20, "MB"); assert only or len(done) == 284 == len({j[1] for j in jobs})
    for g, (title, about, tags, changes) in ({} if only else cards.CARDS).items():
        d = to / f"smithsonian__{g}"; n = len(list(d.rglob("*.glb")))
        card = {"title": title, "maker": "Smithsonian Institution", "page": cards.PAGE, "license": "CC0", "kind": "3D models", "about": about.format(n=n), "tags": tags, "ai": "The maker doesn't mention AI", "changes": (cards.CHANGES[1:] if g in cards.TRIANGLES and cards.TRIANGLES[g] > 15000 else cards.CHANGES) + changes}
        (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{title}, CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{cards.PAGE}\nScans by the museums of the Smithsonian Institution, which has no part in this pack and doesn't endorse it. The originals: {cards.MUSEUM}. Collected by CodePawl.\n", "utf-8"); print(g, n, len(card["about"]))

"""The 2,000 models of Lowpoly World by daftAI, CC-BY 4.0 (huggingface.co/datasets/daftAI2026/lowpoly-world-assets), as 13 packs.
Each model that stands still is one mesh with one part for each material here; in the maker's files it is about 70 loose pieces, and each piece costs a game a draw.
uv run --with numpy --with pillow python -X utf8 scripts/huggingface/lowpolyworld.py <folder with the .glb files by id> <the maker's list of assets as json>"""
import collections, io, json, re, shutil, struct, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/daftAI2026/lowpoly-world-assets"
KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
# These vehicles are 10 to 20 times too big in the maker's files; this is how long they are in meters. Other vehicles above 50 m are a tenth.
LONG = {"Sedan": 4.7, "Coupe": 4.4, "Pickup truck": 5.4, "Dune buggy": 3.4, "All-terrain quad bike": 2.1, "Dirt bike": 2.1, "Standing electric scooter": 1.15, "Food truck": 7, "Aircraft pushback tug": 7.4}


def matrix(n):
    if "matrix" in n: return np.array(n["matrix"], "f8").reshape(4, 4).T
    x, y, z, w = n.get("rotation", (0, 0, 0, 1)); t = np.eye(4)
    t[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)))
    t[:3, 3] = n.get("translation", (0, 0, 0)); return t


def material(m, did):
    """Without the extensions that few engines read: glass becomes see-through the plain way."""
    m = json.loads(json.dumps(m)); e = m.pop("extensions", {}); b = m.setdefault("pbrMetallicRoughness", {}); glass = e.get("KHR_materials_transmission", {}).get("transmissionFactor", 0)
    if glass > .05 and m.get("alphaMode", "OPAQUE") == "OPAQUE":
        c = b.get("baseColorFactor", [1, 1, 1, 1]); b["baseColorFactor"] = [*c[:3], round(1 - .7 * glass, 3)]; m["alphaMode"] = "BLEND"; did["glass"] += 1
    m.pop("extras", None); return m


def merge(data, name, size, did):
    n = struct.unpack("<I", data[12:16])[0]; d = json.loads(data[20:20 + n]); blob = data[28 + n:]; N = d["nodes"]; B = d["bufferViews"]
    def raw(v): return blob[B[v].get("byteOffset", 0):][:B[v]["byteLength"]]
    def get(i):
        a = d["accessors"][i]; assert "sparse" not in a; v = B[a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDE[a["type"]]
        x = np.ndarray((a["count"], w), t, blob, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", t.itemsize * w), t.itemsize)).copy()
        return x / np.iinfo(t).max if a.get("normalized") else x
    parts, names, order = collections.defaultdict(list), {}, []
    def walk(i, P):
        T = P @ matrix(N[i])
        if "mesh" in N[i]:
            for q in d["meshes"][N[i]["mesh"]]["primitives"]:
                A = q["attributes"]; assert q.get("mode", 4) == 4; did["pieces"] += 1; at = get(q["indices"])[:, 0].astype("u4"); p = (get(A["POSITION"]).astype("f8") @ T[:3, :3].T + T[:3, 3]); L = T[:3, :3]
                if np.linalg.det(L) < 0: at = at.reshape(-1, 3)[:, ::-1].reshape(-1)
                m = material(d["materials"][q["material"]], did) if "material" in q else {"pbrMetallicRoughness": {"metallicFactor": 0}}; label = m.pop("name", name)
                extra = {k: get(A[k]).astype("f4") for k in ("COLOR_0",) if k in A}; textured = any("Texture" in k for k in (*m, *m["pbrMetallicRoughness"]))
                if textured:
                    for k in ("TEXCOORD_0", "TEXCOORD_1"):
                        if k in A: extra[k] = get(A[k]).astype("f4")
                if "COLOR_0" in extra:
                    c = extra["COLOR_0"]; c = c if c.shape[1] == 4 else np.c_[c, np.ones(len(c), "f4")]; extra["COLOR_0"] = c
                    if (c == 1).all(): del extra["COLOR_0"]
                if "NORMAL" in A: nn = get(A["NORMAL"]).astype("f8") @ np.linalg.inv(L); ln = np.linalg.norm(nn, axis=1, keepdims=True); bad = ln[:, 0] < 1e-9; nn = np.where(bad[:, None], (0, 1, 0), nn / np.where(ln < 1e-9, 1, ln))
                else:
                    p, extra = p[at], {k: v[at] for k, v in extra.items()}; f = np.cross(p[1::3] - p[::3], p[2::3] - p[::3]); ln = np.linalg.norm(f, axis=1); keep = np.repeat(ln > 1e-14, 3); nn = np.repeat(f / np.where(ln < 1e-14, 1, ln)[:, None], 3, 0)[keep]; p = p[keep]; extra = {k: v[keep] for k, v in extra.items()}; at = np.arange(len(p), dtype="u4"); did["no normals"] += 1
                if not len(p): continue
                key = (json.dumps(m, sort_keys=True), tuple(sorted(extra))); names.setdefault(key, label); parts[key].append((p, nn, extra, at))
        for c in N[i].get("children", []): walk(c, T)
    for i in d["scenes"][d.get("scene", 0)]["nodes"]: walk(i, np.eye(4))
    P = np.concatenate([x[0] for v in parts.values() for x in v]); lo, hi = P.min(0), P.max(0); s = size(hi - lo); move = -np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
    # only what stands beside its own middle, or above or below the ground, is moved
    off = np.abs(move) > .02 * (hi - lo).max(); move = np.where(off, move, 0); did["moved"] += bool(off.any()); did["resized"] += s != 1
    out, V, AC, prims, mats, pics, tex = bytearray(), [], [], [], [], {}, []
    def put(b, **k): out.extend(b"\0" * (-len(out) % 4)); V.append({"buffer": 0, "byteOffset": len(out), "byteLength": len(b), **k}); out.extend(b); return len(V) - 1
    def acc(a, kind, target, **k): AC.append({"bufferView": put(a.tobytes(), target=target), "componentType": {4: 5126 if a.dtype.kind == "f" else 5125, 2: 5123}[a.dtype.itemsize], "count": len(a), "type": kind, **k}); return len(AC) - 1
    def texture(t):
        if t not in pics:
            s0 = d["textures"][t]; g = d["images"][s0["source"]]; b = raw(g["bufferView"]); mime = g["mimeType"]
            from PIL import Image
            im = Image.open(io.BytesIO(b))
            if max(im.size) > 2048: f = 2048 / max(im.size); im = im.resize([max(1, round(x * f)) for x in im.size], Image.LANCZOS); o = io.BytesIO(); im.save(o, "PNG", optimize=True); b = o.getvalue(); mime = "image/png"; did["big pictures"] += 1
            pics[t] = len(tex); tex.append((put(b), mime, d["samplers"][s0["sampler"]] if "sampler" in s0 else {}))
        return pics[t]
    for (m, have), L in parts.items():
        M = json.loads(m); label = names[m, have]
        for h in (M, M["pbrMetallicRoughness"]):
            for k in h:
                if k.endswith("Texture"): h[k]["index"] = texture(h[k]["index"]); h[k].pop("extensions", None)
        mats.append({"name": re.sub(r"^LPW[-_]?\d+[-_ ]*", "", label) or name, **M}); base = np.cumsum([0, *(len(x[0]) for x in L)]); at = np.concatenate([x[3] + b for x, b in zip(L, base)])
        pos = ((np.concatenate([x[0] for x in L]) + move) * s).astype("<f4"); nor = np.concatenate([x[1] for x in L]).astype("<f4"); cols = {k: np.concatenate([x[2][k] for x in L]).astype("<f4") for k in have}
        # equal corners once
        full = np.concatenate([pos, nor, *cols.values()], 1); _, first, back = np.unique(full.view([("", full.dtype)] * full.shape[1])[:, 0], return_index=True, return_inverse=True); at = back.reshape(-1)[at]; rank = np.argsort(first); new = np.empty_like(rank); new[rank] = np.arange(len(rank)); at = new[at]; first = first[rank]
        t = at.reshape(-1, 3); t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; at = t.reshape(-1).astype("<u2" if len(first) < 65535 else "<u4"); pos = pos[first]
        prims.append({"attributes": {"POSITION": acc(pos, "VEC3", 34962, min=pos.min(0).tolist(), max=pos.max(0).tolist()), "NORMAL": acc(nor[first], "VEC3", 34962), **{k: acc(v[first], f"VEC{v.shape[1]}", 34962) for k, v in cols.items()}}, "indices": acc(at, "SCALAR", 34963), "material": len(mats) - 1}); did["triangles"] += len(at) // 3
    did["parts"] += len(prims); j = {"asset": {"version": "2.0", "generator": "super-rare-asset-pack"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}], "meshes": [{"name": name, "primitives": prims}], "materials": mats, "accessors": AC, "bufferViews": V}
    if tex: j |= {"textures": [{"source": i, "sampler": i} for i in range(len(tex))], "images": [{"bufferView": v, "mimeType": m} for v, m, _ in tex], "samplers": [x for *_, x in tex]}
    out += b"\0" * (-len(out) % 4); j["buffers"] = [{"byteLength": len(out)}]; t = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, 28 + len(t) + len(out), len(t), b"JSON") + t + struct.pack("<I4s", len(out), b"BIN\0") + bytes(out)


def plain(data, did):
    """The few that move stay as they are built, only without the maker's own numbers for each corner, and with glass the plain way."""
    n = struct.unpack("<I", data[12:16])[0]; d = json.loads(data[20:20 + n]); d["materials"] = [material(m, did) for m in d.get("materials", [])]
    for k in ("extensionsUsed", "extensionsRequired"): d.pop(k, None)
    for m in d["meshes"]:
        for q in m["primitives"]: q["attributes"] = {k: v for k, v in q["attributes"].items() if not k.startswith("_")}
    for a in d["animations"]: a["name"] = "Open" if "Door" in a["name"] or "COVER" in a["name"] else "Turn" if "ROTOR" in a["name"] else "Fold" if "old" in a["name"].lower() else "Ride"
    scene, P = d["scenes"][d.get("scene", 0)], []
    def walk(i, T):
        T = T @ matrix(d["nodes"][i])
        for q in d["meshes"][d["nodes"][i]["mesh"]]["primitives"] if "mesh" in d["nodes"][i] else []:
            a = d["accessors"][q["attributes"]["POSITION"]]; P.extend((T @ [*(a[("min", "max")[k >> x & 1]][x] for x in range(3)), 1])[:3] for k in range(8))
        for c in d["nodes"][i].get("children", []): walk(c, T)
    for i in scene["nodes"]: walk(i, np.eye(4))
    lo, hi = np.min(P, 0), np.max(P, 0); move = -np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]); move = np.where(np.abs(move) > .02 * (hi - lo).max(), move, 0)
    if move.any() and "skins" not in d: d["nodes"].append({"name": "place", "translation": move.tolist(), "children": scene["nodes"]}); scene["nodes"] = [len(d["nodes"]) - 1]; did["moved"] += 1
    t = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4); rest = data[20 + n:]; did["moving"] += 1
    return struct.pack("<4sIII4s", b"glTF", 2, 20 + len(t) + len(rest), len(t), b"JSON") + t + rest


if __name__ == "__main__":
    from lowpolyworld_cards import CARDS, GROUPS
    files, A = Path(sys.argv[1]), json.load(open(sys.argv[2], encoding="utf-8")); did, count = collections.defaultdict(collections.Counter), collections.Counter(); where = {c: k for k, v in GROUPS.items() for c in v}
    for k in CARDS: shutil.rmtree(ROOT / "clean" / f"daftai__{k}", ignore_errors=True); (ROOT / "clean" / f"daftai__{k}").mkdir(parents=True)
    for a in A:
        assert a["license"] == "cc-by-4.0"; k = where[a["category"]]; name = re.sub(r"[^a-z0-9]+", "-", a["name_en"].lower().replace("'", "")).strip("-"); to = ROOT / "clean" / f"daftai__{k}" / f"{name}.glb"; assert not to.exists(), to; c = did[k]; count[k] += 1
        size = lambda box: LONG[a["name_en"]] / max(box) if a["name_en"] in LONG else .1 if k == "vehicles" and max(box) > 50 else 1
        data = (files / f"{a['id']}.glb").read_bytes(); moves = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]]).get("animations"); to.write_bytes(plain(data, c) if moves else merge(data, name, size, c))
    for k, (title, about, tags) in CARDS.items():
        d = ROOT / "clean" / f"daftai__{k}"; c = did[k]; n = count[k]; credit = f'"{title}" by daftAI / Lowpoly World ({PAGE}), CC-BY 4.0, changed by Rare Works'
        still = f"{n - c['moving']} of the {n} models are" if c["moving"] else "Each model is"; changes = [f"{still} one mesh now, with one part for each material: {c['parts']:,} parts in place of {c['pieces']:,} loose pieces, so a game draws them much faster. The shapes are the same.", "Names are the maker's English names."]
        if c["resized"]: changes.append(f"{c['resized']} vehicles were 10 to 20 times too big, such as a sedan of 89 meters. They have real sizes now.")
        if c["glass"]: changes.append("Glass is half see-through the plain way, which every engine can show.")
        if c["no normals"]: changes.append("Parts without normals have them now.")
        if c["moved"]: changes.append(f"{c['moved']} models stood beside their own middle, or not on the ground. They stand in the middle and on the ground now.")
        if c["big pictures"]: changes.append("Pictures larger than 2,048 pixels were made smaller.")
        if c["moving"]: changes.append("The models that move keep their loose pieces, so that they can move, and their clip has a short name.")
        card = {"title": title, "maker": "daftAI", "page": PAGE, "license": "CC-BY 4.0", "credit": credit, "kind": "3D models", "about": about.format(n=n), "tags": ["low-poly", *tags], "ai": "The maker doesn't mention AI", "asks": "Credit is needed: copy the credit line.", "changes": changes}
        (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{credit}\nhttps://creativecommons.org/licenses/by/4.0/\n", "utf-8"); print(k, n, len(card["about"]), dict(c))

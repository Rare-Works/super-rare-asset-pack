"""6,193 items, each as a 16x16 picture and as a block model: the sprites of Angais' Pixel Art Atlas (huggingface.co/datasets/Angais/pixel-art-atlas-1.4m, CC0) that CodePawl picked, one per subject, for codepawl/pixel-atlas-glb. CodePawl's own models are lumpy, so the models here are made new, from the sprites.
uv run --with numpy --with pillow --with mapbox-earcut python -X utf8 scripts/huggingface/pixelitems.py <pixel-art-16x16-1.4m.zip of Angais> <metadata.jsonl of CodePawl>"""
import io, json, shutil, struct, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import mapbox_earcut, numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/Angais/pixel-art-atlas-1.4m"; DEEP = 1 / 16  # half of how thick an item is: two pixels
UNCLEAR = {"blizzard symbol"}  # nobody can tell what it shows
RENAME = {"banner": "cloth banner"}  # a file named banner looks like an advertisement to our own check


def outlines(solid):
    """The corners of every shape in a 16x16 picture, holes too: [(loops, pixels)] for each group of pixels that touch by a side. x to the right, y down."""
    left, out = {(x, y) for y, x in zip(*np.nonzero(solid))}, []
    while left:
        todo = [left.pop()]; part = set(todo)
        while todo:
            x, y = todo.pop()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in left: left.remove(n); part.add(n); todo.append(n)
        edges = {}  # the solid side is on the right hand
        for x, y in part:
            for n, a, b in (((x, y - 1), (x, y), (x + 1, y)), ((x + 1, y), (x + 1, y), (x + 1, y + 1)), ((x, y + 1), (x + 1, y + 1), (x, y + 1)), ((x - 1, y), (x, y + 1), (x, y))):
                if n not in part: edges.setdefault(a, []).append(b)
        loops = []
        while edges:
            at = start = min(edges); way = None; loop = []
            while True:
                ends = edges[at]; to = ends[0] if len(ends) == 1 or not way else next(e for e in ends if (e[0] - at[0], e[1] - at[1]) == (-way[1], way[0]))  # where two corners touch: stay on the same pixel
                ends.remove(to)
                if not ends: del edges[at]
                new = (to[0] - at[0], to[1] - at[1])
                if new != way: loop.append(at)
                way, at = new, to
                if at == start and (start not in edges or len(loop) > 2): break
            first = (loop[1][0] - loop[0][0], loop[1][1] - loop[0][1])
            if first[0] * way[1] == first[1] * way[0] and first[0] * way[0] + first[1] * way[1] > 0: loop = loop[1:]  # it began in the middle of a side
            loops.append(loop)
        out.append((loops, len(part)))
    return out


def turn(loop): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1]))


def model(name, picture):
    """A .glb: front, back and sides, 1/16 unit per pixel, standing on the ground in the middle."""
    solid = np.array(picture)[..., 3] > 0; ys, xs = np.nonzero(solid); low = ys.max() + 1; mid = (xs.min() + xs.max() + 1) / 2; P, N, T, I = [], [], [], []; area = 0
    def put(points, normal, uv): at = len(P); P.extend(points); N.extend([normal] * len(points)); T.extend(uv); return at
    at3 = lambda p, z: ((p[0] - mid) / 16, (low - p[1]) / 16, z)
    for loops, pixels in outlines(solid):
        loops.sort(key=turn, reverse=True); assert turn(loops[0]) > 0 and all(turn(h) < 0 for h in loops[1:]), name
        flat = [p for l in loops for p in l]; tri = mapbox_earcut.triangulate_float32(np.array(flat, "f4"), np.cumsum([len(l) for l in loops]).astype("u4")).reshape(-1, 3)
        big = 0
        for z, way in ((DEEP, 1), (-DEEP, -1)):
            at = put([at3(p, z) for p in flat], (0, 0, way), [(p[0] / 16, p[1] / 16) for p in flat])
            for a, b, c in tri:
                s = (flat[b][0] - flat[a][0]) * (flat[c][1] - flat[a][1]) - (flat[c][0] - flat[a][0]) * (flat[b][1] - flat[a][1])
                if s: I.extend((at + a, at + b, at + c) if (s < 0) == (way > 0) else (at + a, at + c, at + b)); big += abs(s) / 4
        assert big == pixels, (name, big, pixels)
        for l in loops:
            for a, b in zip(l, l[1:] + l[:1]):
                d = (np.sign(b[0] - a[0]), np.sign(b[1] - a[1])); inside = (-d[1] / 2, d[0] / 2)  # the middle of the pixels this side belongs to
                uv = [((p[0] + inside[0]) / 16, (p[1] + inside[1]) / 16) for p in (a, b)]
                at = put([at3(a, DEEP), at3(b, DEEP), at3(b, -DEEP), at3(a, -DEEP)], (float(d[1]), float(d[0]), 0), [uv[0], uv[1], uv[1], uv[0]]); I.extend((at, at + 1, at + 2, at, at + 2, at + 3))
    skin = np.array(picture.convert("RGB")); full = solid.copy()
    while not full.all():  # the color goes on past the edge, for engines that blur
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            s, f = np.roll(skin, (dy, dx), (0, 1)), np.roll(full, (dy, dx), (0, 1)); new = f & ~full; skin[new] = s[new]; full |= new
    png = io.BytesIO(); Image.fromarray(skin).save(png, "PNG", optimize=True); P, N, T, I = np.array(P, "<f4"), np.array(N, "<f4") + 0, np.round(np.array(T) * 65535).astype("<u2"), np.array(I, "<u2"); blob = b""; views = []
    for b, target in ((P, 34962), (N, 34962), (T, 34962), (I, 34963), (png.getvalue(), None)):
        b = b if target is None else b.tobytes(); views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(b)} | ({"target": target} if target else {})); blob += b + b"\0" * (-len(b) % 4)
    a = lambda v, kind, count, type, **more: {"bufferView": v, "componentType": kind, "count": count, "type": type, **more}
    d = {"asset": {"version": "2.0", "generator": "super-rare-asset-pack"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}], "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
        "materials": [{"name": name, "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 1}}], "textures": [{"source": 0, "sampler": 0}], "samplers": [{"magFilter": 9728, "minFilter": 9728, "wrapS": 33071, "wrapT": 33071}], "images": [{"bufferView": 4, "mimeType": "image/png", "name": name}],
        "accessors": [a(0, 5126, len(P), "VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), a(1, 5126, len(N), "VEC3"), a(2, 5123, len(T), "VEC2", normalized=True), a(3, 5123, len(I), "SCALAR")], "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    j = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, 28 + len(j) + len(blob), len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob, len(I) // 3


def one(job):
    name, to, pixels = job; picture = Image.fromarray(pixels, "RGBA"); picture.save(to / "sprites" / f"{name}.png", optimize=True); glb, triangles = model(name, picture); (to / "models" / f"{name}.glb").write_bytes(glb); return triangles


if __name__ == "__main__":
    from pixelitems_cards import CARDS, LOOK, CHANGES
    z = zipfile.ZipFile(sys.argv[1]); subject, caption = (json.loads(z.read(f"{k}.json")) for k in ("objects", "captions")); colors, tokens = (np.load(io.BytesIO(z.read(f"{k}.npy"))) for k in ("palette", "tokens"))
    groups = json.loads((ROOT / "scripts/huggingface/pixelitems.json").read_text("utf-8")); where = {t: g for g, L in groups.items() for t in L}; jobs = []; assert set(groups) == set(CARDS)
    for g in CARDS:
        to = ROOT / "clean" / f"angais__pixel-{g}"; shutil.rmtree(to, ignore_errors=True); (to / "sprites").mkdir(parents=True); (to / "models").mkdir()
    for r in map(json.loads, Path(sys.argv[2]).read_text("utf-8").splitlines()):
        if r["title"] in UNCLEAR: continue
        i = r["row_id"]; t = tokens[i].reshape(16, 16); assert r["license"] == "CC0-1.0" and (subject[i], caption[i]) == (r["subject"], r["caption"]) and (t != 0).sum() == r["pixels"], r["title"]
        jobs.append((RENAME.get(r["title"], r["title"]), ROOT / "clean" / f"angais__pixel-{where.pop(r['title'])}", np.dstack((colors[t], (t != 0) * 255)).astype("u1")))
    assert not where, list(where)[:5]
    with ProcessPoolExecutor(6) as ex: n = list(ex.map(one, jobs, chunksize=50))
    print(len(n), "items, triangles:", min(n), sorted(n)[len(n) // 2], max(n))
    for g, (title, about, tags) in CARDS.items():
        d = ROOT / "clean" / f"angais__pixel-{g}"; n = len(list(d.glob("models/*.glb")))
        card = {"title": title, "maker": "Angais", "page": PAGE, "license": "CC0", "kind": "Characters and items", "about": about.format(n=n) + LOOK, "tags": ["pixel art", "16x16", "voxel", "item", *tags], "ai": "Made with AI: the sprites were generated with Krea 2 Turbo and an addition for pixel art. The models are made from them by a script, without AI", "asks": "Credit isn't needed.", "changes": CHANGES}
        (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{title} by Angais, CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{PAGE}\n", "utf-8"); print(g, n, len(card["about"]), len(card["tags"]), sum(f.stat().st_size for f in d.rglob("*.*")) >> 10, "kB")

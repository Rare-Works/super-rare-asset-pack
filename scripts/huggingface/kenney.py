"""Kenney's 46 3D kits, CC0, as .glb: from CodePawl's copy (huggingface.co/datasets/codepawl/kenney-glb, the "engine" files), because kenney.nl doesn't want programs.
uv run --with numpy --with pyarrow python -X utf8 scripts/huggingface/kenney.py <data/train-00000-of-00001.parquet>"""
import collections, json, re, shutil, struct, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/codepawl/kenney-glb"; KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


PALE = {"nature-kit", "furniture-kit", "space-kit", "racing-track-kit"}  # their colors are written as you see them (the tires are #444444), but glTF reads them as light: everything looked washed out


def clean(data, did, pale=False):
    """A .glb that looks right in every engine. What was wrong is counted in did."""
    n = struct.unpack("<I", data[12:16])[0]; d = json.loads(data[20:20 + n]); blob = data[28 + n:]
    def get(i):
        a = d["accessors"][i]; v = d["bufferViews"][a["bufferView"]]; t = np.dtype(KIND[a["componentType"]]); w = WIDE[a["type"]]
        return np.ndarray((a["count"], w), t, blob, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", t.itemsize * w), t.itemsize)).copy()
    for t in (x for m in d.get("materials", []) for x in [m.get("pbrMetallicRoughness", {}).get("baseColorTexture")] if x and "extensions" in x):
        assert t.pop("extensions") == {"KHR_texture_transform": {"texCoord": 0}}; did["empty extension"] += 1
    for m in d.get("materials", []):
        p = m.setdefault("pbrMetallicRoughness", {})
        if pale and "baseColorFactor" in p: p["baseColorFactor"] = [round(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4, 5) for x in p["baseColorFactor"][:3]] + p["baseColorFactor"][3:]; did["pale"] += 1
        if p.get("metallicFactor", 1) == 1: p["metallicFactor"] = 0; did["metal"] += 1
        if m.get("extensions", {}).pop("KHR_materials_unlit", None) is not None: p["roughnessFactor"] = 1; m["doubleSided"] = True; did["no light"] += 1
        if not m.get("extensions", 1): del m["extensions"]
    new = []  # arrays to add: (array, type)
    for m in d["meshes"]:
        for q in m["primitives"]:
            if "NORMAL" in q["attributes"]: continue
            assert q.get("mode", 4) == 4 and not q.get("targets"); at = get(q["indices"])[:, 0] if "indices" in q else np.arange(d["accessors"][q["attributes"]["POSITION"]]["count"]); P = get(q["attributes"]["POSITION"])[at].astype("f8"); T = P.reshape(-1, 3, 3)
            N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); size = np.linalg.norm(N, axis=1); keep = size > 1e-12; N = np.repeat((N[keep] / size[keep, None]).astype("<f4"), 3, 0); pick = at.reshape(-1, 3)[keep].reshape(-1)
            for k, i in list(q["attributes"].items()): new.append((get(i)[pick], d["accessors"][i])); q["attributes"][k] = -len(new)
            new.append((N, {"componentType": 5126, "type": "VEC3"})); q["attributes"]["NORMAL"] = -len(new); q.pop("indices", None); did["no normals"] += 1
    where = {}
    for i, (a, like) in enumerate(new, 1):
        b = a.tobytes(); blob += b"\0" * (-len(blob) % 4); d["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(b), "target": 34962}); blob += b; where[-i] = len(d["accessors"])
        d["accessors"].append({"bufferView": len(d["bufferViews"]) - 1, "componentType": like["componentType"], "count": len(a), "type": like["type"]} | ({"normalized": True} if like.get("normalized") else {}) | {"min": a.min(0).tolist(), "max": a.max(0).tolist()})
    for m in d["meshes"]:
        for q in m["primitives"]: q["attributes"] = {k: where.get(i, i) for k, i in q["attributes"].items()}
    if new: d, blob = tidy(d, blob)
    for k in ("extensionsUsed", "extensionsRequired"):
        if k in d: d[k] = [x for x in d[k] if x not in ("KHR_texture_transform", "KHR_materials_unlit")]
        if not d.get(k, 1): del d[k]
    blob += b"\0" * (-len(blob) % 4); d["buffers"] = [{"byteLength": len(blob)}]; j = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    return struct.pack("<4sIII4s", b"glTF", 2, 28 + len(j) + len(blob), len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + blob


def tidy(d, blob):
    """Leaves out the arrays nobody uses any more."""
    used = {i for m in d["meshes"] for q in m["primitives"] for i in [*q["attributes"].values(), *([q["indices"]] if "indices" in q else [])]} | {s[k] for a in d.get("animations", []) for s in a["samplers"] for k in ("input", "output")} | {s["inverseBindMatrices"] for s in d.get("skins", []) if "inverseBindMatrices" in s}
    acc = {i: n for n, i in enumerate(sorted(used))}; views = {i: n for n, i in enumerate(sorted({d["accessors"][i]["bufferView"] for i in used} | {i["bufferView"] for i in d.get("images", [])}))}; out, V = b"", []
    for i in views: v = d["bufferViews"][i]; out += b"\0" * (-len(out) % 4); V.append(v | {"byteOffset": len(out)}); out += blob[v.get("byteOffset", 0):][:v["byteLength"]]
    d["accessors"] = [d["accessors"][i] | {"bufferView": views[d["accessors"][i]["bufferView"]]} for i in sorted(used)]; d["bufferViews"] = V
    for i in d.get("images", []): i["bufferView"] = views[i["bufferView"]]
    for m in d["meshes"]:
        for q in m["primitives"]:
            q["attributes"] = {k: acc[i] for k, i in q["attributes"].items()}
            if "indices" in q: q["indices"] = acc[q["indices"]]
    for a in d.get("animations", []):
        for s in a["samplers"]: s["input"], s["output"] = acc[s["input"]], acc[s["output"]]
    for s in d.get("skins", []):
        if "inverseBindMatrices" in s: s["inverseBindMatrices"] = acc[s["inverseBindMatrices"]]
    return d, out


if __name__ == "__main__":
    import pyarrow.parquet
    from kenney_cards import CARDS
    did, count = collections.defaultdict(collections.Counter), collections.Counter()
    for k in CARDS: shutil.rmtree(ROOT / "clean" / f"kenney__{k}", ignore_errors=True); (ROOT / "clean" / f"kenney__{k}").mkdir(parents=True)
    for part in pyarrow.parquet.ParquetFile(sys.argv[1]).iter_batches(200, columns=["mesh", "kit_slug", "asset_id", "engine_bytes", "license", "clips"]):
        for r in part.to_pylist():
            k = {"racing-kit": "racing-track-kit"}.get(r["kit_slug"], r["kit_slug"]); m = r["mesh"]["bytes"]; assert len(m) == r["engine_bytes"] and r["license"] == "CC0-1.0"
            name = re.sub(r"(?<=[a-z])(?=[A-Z])", "-", r["asset_id"].split("/", 1)[1]).replace("_", "-").lower(); name = {"banner": "cloth-banner"}.get(name, name); to = ROOT / "clean" / f"kenney__{k}" / f"{name}.glb"; assert not to.exists(), to
            to.write_bytes(clean(m, did[k], k in PALE)); count[k] += 1; did[k]["moves"] += bool(r["clips"])
    assert sum(count.values()) == 4451
    for k, (title, about, tags) in CARDS.items():
        d = ROOT / "clean" / f"kenney__{k}"; c = did[k]; changes = ["The files are the plain .glb models from CodePawl's copy of the kit, with the colors inside each file."]
        if c["metal"] and not c["no light"]: changes.append("The files left out how metallic the colors are, and then the standard says: fully metal. In many engines they looked dark, like metal. They are plain colors now.")
        if c["pale"]: changes.append("The colors were washed out, black tires were light gray: they were saved as you see them, but a .glb file counts them as light. They are strong again, as Kenney mixed them.")
        if c["no light"]: changes.append("The models lay there fully bright, also at night, because the files said to ignore the light and had no normals. They have normals now, and take the light of your game.")
        if k.startswith("retro"): changes.append("Thin walls could only be seen from one side. You see them from both sides now, as in Kenney's other kits.")
        if c["empty extension"]: changes.append("The files asked for a glTF extension that they don't use, which some programs can't read. That is gone.")
        card = {"title": title, "maker": "Kenney", "page": PAGE, "home": "https://kenney.nl/", "license": "CC0", "kind": "3D models", "about": about.format(n=count[k]), "tags": ["low-poly", "kenney", *tags], "ai": "The maker doesn't mention AI", "asks": "Credit isn't needed. If you want to give it: Kenney (kenney.nl).", "changes": changes}
        (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{title} by Kenney (kenney.nl), CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{PAGE}\n", "utf-8"); print(k, count[k], len(card["about"]), dict(c))

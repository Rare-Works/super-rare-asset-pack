"""Step 4: leaves and fences are cut out, not see-through. A material said to be see-through whose picture is nearly all on or off becomes a cut-out
(no more leaves drawn in the wrong order), and one whose picture has no holes becomes solid. Glass stays as it is.
A material that is wholly invisible is shown again."""
import io, json, struct, sys
from collections import Counter
from pathlib import Path
from PIL import Image

done = Counter()
for f in sorted((Path(__file__).resolve().parent.parent.parent / "clean").rglob("*.glb")):
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); rest = b[20 + n:]; body = rest[8:]
    new = False
    for m in j.get("materials", []):
        color = m.get("pbrMetallicRoughness", {}).get("baseColorFactor")
        if color and color[3] == 0:  # wholly invisible: a wrong number in the FBX, never meant
            color[3] = 1; new = True; done["was invisible"] += 1
            m["alphaMode"] = "BLEND" if "baseColorTexture" in m["pbrMetallicRoughness"] else "OPAQUE"  # with a picture: decided by it, below
        tex = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if m.get("alphaMode") != "BLEND" or not tex or "glass" in m.get("name", "").lower() or m["pbrMetallicRoughness"].get("baseColorFactor", [1, 1, 1, 1])[3] < 1: continue
        view = j["bufferViews"][j["images"][j["textures"][tex["index"]]["source"]]["bufferView"]]; at = view.get("byteOffset", 0)
        h = Image.open(io.BytesIO(body[at:at + view["byteLength"]])).convert("RGBA").getchannel("A").histogram(); total = sum(h)
        if sum(h[:200]) / total < .002: m["alphaMode"] = "OPAQUE"
        elif sum(h[40:215]) / total < .15 or f.parent.parent.name.startswith("kkryy__forest"): m["alphaMode"], m["alphaCutoff"] = "MASK", .5
        else: done["left"] += 1; print("left", f.name, m.get("name")); continue
        done[m["alphaMode"]] += 1; new = True
    if new:
        t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
        f.write_bytes(b"glTF" + struct.pack("<II", 2, 12 + 8 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)
print(done)
assert done, "no models found"

"""Step 5: animations get a name that says something. "Armature|Armature|RunForward-loop" becomes RunForward-loop, the only clip "Take 001" is named after its file,
and the spider's clip, which came apart into one clip for each leg, is one clip again."""
import json, re, struct
from pathlib import Path

done = 0
for f in sorted((Path(__file__).resolve().parent.parent.parent / "clean").rglob("*.glb")):
    b = f.read_bytes(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); rest = b[20 + n:]
    clips = j.get("animations", []); before = json.dumps(clips)
    if len(clips) > 1 and all("|C4D Animation Take|" in c["name"] for c in clips):
        whole = {"name": "all moves", "samplers": [], "channels": []}
        for c in clips:
            taken = {(x["target"]["node"], x["target"]["path"]) for x in whole["channels"]}
            whole["channels"] += [x | {"sampler": x["sampler"] + len(whole["samplers"])} for x in c["channels"] if (x["target"]["node"], x["target"]["path"]) not in taken]
            whole["samplers"] += c["samplers"]
        clips = j["animations"] = [whole]
    for c in clips:
        c["name"] = re.sub(r"^(?:Armature\|)+", "", c["name"])
        if len(clips) == 1 and re.fullmatch(r"Take 001|\w*Action", c["name"]):
            c["name"] = re.sub(r"^mech ", "", f.stem).replace("_", " ") if c["name"] == "Take 001" else "move"
    if clips and json.dumps(clips) != before:
        t = json.dumps(j, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
        f.write_bytes(b"glTF" + struct.pack("<II", 2, 12 + 8 + len(t) + len(rest)) + struct.pack("<I", len(t)) + b"JSON" + t + rest)
        done += 1; print(f.name, [c["name"] for c in clips])
assert done, "no clips found"

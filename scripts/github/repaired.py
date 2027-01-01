"""Eight models that were broken at their maker's and are whole again, put into the packs they belong to. Run after polygonal_mind.py and pirate_nation/build.py:
uv run --with pillow,numpy python -X utf8 scripts/github/repaired.py <folder with polygonal-mind__repaired and proof-of-play__pirate-nation-4-files>
Two more of them, a lamp and a plant, turned out to be there already: the maker had each twice."""
import json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; FIXED = Path(sys.argv[1]); sys.path.insert(0, str(Path(__file__).parent))
MIND, SEA = "polygonal-mind__repaired", "proof-of-play__pirate-nation-4-files"
PACKS = {
    "polygonal-mind__beer-fair": ({f"{MIND}/Booth_Food01": "stand-beer"}, [("33 models", "34 models"), ("food, clothes", "beer, food, clothes")], ("Left out: 2 models", "Left out: 1 model"), "The beer stand was black in the maker's file, because of wrong colors in its corners. It shows its own picture now."),
    "polygonal-mind__painted-island": ({f"{MIND}/Tree02": "tree-2", **{f"{MIND}/Cloud0{i}": f"cloud-{i}" for i in range(1, 5)}}, [("113 models", "118 models"), ("bushes, flowers", "clouds, bushes, flowers")], ("Left out: 13 models", "Left out: 8 models"), "The green tree and the four clouds had lost their pictures in the .glb files. They have the maker's own ones again, from the first files. The clouds are flat and faint, as they were painted."),
    "proof-of-play__pirate-nation-island": ({f"{SEA}/fishing-poles": "decorations/fishing poles"}, [("340 things", "341 things")], None, "The fishing poles had an empty part that kept programs from opening them, and the move of the new year dj deck began before time zero. Both are mended."),
    "proof-of-play__pirate-nation-treasure-and-things": ({f"{SEA}/jolly-roger-chest-epic": "chests/chest jolly roger"}, [("289 things", "290 things"), ("64 treasure", "65 treasure")], None, None),
}


def smaller(src, to):
    """One meter for 16 of the maker's blocks, like all of Pirate Nation."""
    b = src.read_bytes(); n, = struct.unpack("<I", b[12:16]); j, rest = json.loads(b[20:20 + n]), b[20 + n:]; s = j["scenes"][j.get("scene", 0)]
    j["nodes"].append({"name": to.stem, "children": s["nodes"], "scale": [1 / 16] * 3}); s["nodes"] = [len(j["nodes"]) - 1]
    t = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
    to.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(t) + len(rest)) + struct.pack("<I4s", len(t), b"JSON") + t + rest)


def from_zero(p):
    """A move with keys before time zero, which the .glb rules forbid: they are skipped."""
    b = p.read_bytes(); n, = struct.unpack("<I", b[12:16]); j, rest = json.loads(b[20:20 + n]), b[20 + n:]; out = 0
    for s in [s for a in j["animations"] for s in a["samplers"]]:
        x, y = j["accessors"][s["input"]], j["accessors"][s["output"]]; at = 8 + j["bufferViews"][x["bufferView"]].get("byteOffset", 0) + x.get("byteOffset", 0)
        if early := sum(t < 0 for t in struct.unpack_from(f"<{x['count']}f", rest, at)):
            assert sum(s["input"] == o["input"] or s["output"] == o["output"] for a in j["animations"] for o in a["samplers"]) == 1; out += early
            for v, size in ((x, 4), (y, {"VEC3": 12, "VEC4": 16}[y["type"]])): v["byteOffset"] = v.get("byteOffset", 0) + early * size; v["count"] -= early
            x["min"] = [struct.unpack_from("<f", rest, at + 4 * early)[0]]
    t = json.dumps(j, ensure_ascii=False, separators=(",", ":")).encode(); t += b" " * (-len(t) % 4)
    p.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(t) + len(rest)) + struct.pack("<I4s", len(t), b"JSON") + t + rest); return out


if __name__ == "__main__":
    from polygonal_mind import fix  # first: it also says where repack is
    from clean import repack
    for pack, (models, *_) in PACKS.items():   # first everything is looked for, so that a run that fails has changed nothing
        for src, name in models.items(): assert (FIXED / f"{src}.glb").is_file(), f"{src}.glb is missing"; assert not (ROOT / "clean" / pack / f"{name}.glb").exists(), f"{pack} has {name} already: make the pack again first"
    for pack, (models, words, left, change) in PACKS.items():
        out = ROOT / "clean" / pack; card = json.loads((out / "pack.json").read_text("utf-8"))
        for src, name in models.items():
            to = out / f"{name}.glb"
            if src.startswith(SEA): smaller(FIXED / f"{src}.glb", to)
            else: repack(FIXED / f"{src}.glb", to, 1024, change=fix(1))
        for a, b in words: assert a in card["about"], a; card["about"] = card["about"].replace(a, b, 1)
        if left: assert sum(left[0] in c for c in card["changes"]) == 1; card["changes"] = [c.replace(*left) for c in card["changes"]]
        if change: card["changes"].append(change)
        assert len(card["about"]) <= 300, (pack, len(card["about"]))
        (out / "pack.json").write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", "utf-8"); print(pack, len(list(out.rglob("*.glb"))))
    assert from_zero(ROOT / "clean/proof-of-play__pirate-nation-island/decorations/new year dj deck.glb") == 2

"""Makes everything that is written from the packs: LICENSE.txt in each of them, catalog.json, CREDITS.md, CHANGES.md, and one zip for each pack in dist/.
Run after a pack was added or changed: uv run --with game-assets python -X utf8 scripts/build.py"""
import hashlib, json, struct, wave, zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from game_assets import glb
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
PACKS, DIST = ROOT / "packs", ROOT / "dist"
URL = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/", "CC-BY 4.0": "https://creativecommons.org/licenses/by/4.0/"}
FULL = {"CC0": "Creative Commons Zero v1.0 Universal (CC0)", "CC-BY 4.0": "Creative Commons Attribution 4.0 International (CC-BY 4.0)"}

def seconds(f):
    b = f.read_bytes()
    if f.suffix == ".wav":
        try:
            with wave.open(str(f)) as w: return w.getnframes() / w.getframerate()
        except wave.Error: pass  # floating point samples: count by the header
        rate = data = 0; i = 12
        while i + 8 <= len(b):
            size = struct.unpack("<I", b[i + 4:i + 8])[0]
            if b[i:i + 4] == b"fmt ": rate = struct.unpack("<I", b[i + 16:i + 20])[0]
            if b[i:i + 4] == b"data": data = min(size, len(b) - i - 8)
            i += 8 + size + size % 2
        return data / rate
    if f.suffix == ".ogg":
        at = b.index(b"\x01vorbis"); rate = struct.unpack("<I", b[at + 12:at + 16])[0]; last = b.rindex(b"OggS")
        return struct.unpack("<q", b[last + 6:last + 14])[0] / rate
    return None

def about(f):
    e = f.suffix.lower(); d = {"size": f.stat().st_size}
    if e == ".glb":
        b = f.read_bytes(); j = json.loads(b[20:20 + struct.unpack("<I", b[12:16])[0]]); d["triangles"] = glb.triangles_drawn(b)
        box = glb.bounds(b)
        if box: d["box"] = [[round(float(x), 3) for x in side] for side in box[:2]]
        if clips := [a.get("name", "") for a in j.get("animations", [])]: d["clips"] = clips
        if j.get("skins"): d["bones"] = max(len(s["joints"]) for s in j["skins"])
    elif e in (".png", ".jpg"): d["pixels"] = list(Image.open(f).size)
    elif e in (".wav", ".ogg") and (s := seconds(f)): d["seconds"] = round(s, 2)
    return d

def build(folder):
    d = json.loads((folder / "pack.json").read_text("utf-8")); name, lic = folder.name, d["license"]
    line = f"{d['title']} by {d['maker']}, {d['page']}, {lic} ({URL[lic]})"
    text = [d["title"], f"by {d['maker']}", d["page"], "", f"License: {FULL[lic]}", URL[lic], "",
            f"Credit line for your game: {line}" if lic != "CC0" else f"No credit needed. If you want to thank the maker: {line}", ""]
    if d.get("asks"): text += [f"The maker asks (a wish, not a rule of the license): {d['asks']}", ""]
    if d.get("changes"): text += ["Changed for this copy:", *("- " + c for c in d["changes"]), ""]
    text += ["This copy is part of https://github.com/Rare-Works/super-rare-asset-pack.", "Your work, and you want it out? Write to alan@rare-works.com."]
    (folder / "LICENSE.txt").write_text("\n".join(text) + "\n", "utf-8", newline="\n")
    files = {f.relative_to(folder).as_posix(): f for f in sorted(folder.rglob("*")) if f.is_file()}
    out = DIST / f"{name}.zip"
    with zipfile.ZipFile(out, "w") as z:
        for path, f in files.items(): z.writestr(zipfile.ZipInfo(path, (2027, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED, 9)
    with zipfile.ZipFile(out) as z: assert z.testzip() is None
    return {"id": name} | d | {"zip": out.name, "bytes": out.stat().st_size, "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                               "files": {p: about(f) for p, f in files.items() if p not in ("pack.json", "LICENSE.txt") and not p.startswith("from the maker/")}}

if __name__ == "__main__":
    DIST.mkdir(exist_ok=True)
    for f in DIST.glob("*.zip"): f.unlink()
    with ProcessPoolExecutor(6) as x: packs = list(x.map(build, sorted(p for p in PACKS.iterdir() if p.is_dir())))
    (ROOT / "catalog.json").write_text('{"packs":[\n' + ",\n".join(json.dumps(p, separators=(",", ":"), ensure_ascii=False) for p in packs) + "\n]}\n", "utf-8", newline="\n")
    def esc(s): return s.replace("|", "\\|")
    def home(p): return "/".join(p["page"].split("/")[:3 if ".itch.io" in p["page"] else 4])
    lines = ["# Credits", "", f"{len(packs)} packs by {len({home(p) for p in packs})} makers, plus the textures of one more and the pixel sprites of another. Each of them put their work out for everyone to use. Thank you.", "",
             "- **CC0**: no credit needed.", "- **CC-BY 4.0**: name the maker in your game. The line to copy is in the pack's LICENSE.txt.", "",
             "Your work, and you want it out, or your name written another way? Write to alan@rare-works.com.", "", "| Pack | Maker | License | Files |", "|---|---|---|---|"]
    t = json.loads((ROOT / "textures" / "textures.json").read_text("utf-8")); every = t["textures"].values()
    lines += [f"| [{len(every)} textures]({t['page']}) | [{t['maker']}]({t['support']}) | [{t['license']}]({URL[t['license']]}) | [look](textures/looks) |",
              f"| [29,999 pixel sprites (AI-made)](https://goemon-labs.github.io/pixel-grove/) | [Goemon](https://github.com/goemon-labs) | [CC0]({URL['CC0']}) | [open](pixel-grove) |"]
    lines += [f"| [{esc(p['title'])}]({p['page']}) | [{esc(p['maker'].split(', http')[0])}]({home(p)}) | [{p['license']}]({URL[p['license']]}) | [open](packs/{p['id']}) |" for p in sorted(packs, key=lambda p: p["title"].lower())]
    (ROOT / "CREDITS.md").write_text("\n".join(lines) + "\n", "utf-8", newline="\n")
    lines = ["# What was changed", "", "The makers' own files are on their pages. These copies are cleaned up for use in a game. What was done to each pack:", ""]
    for p in packs:
        if p.get("changes"): lines += [f"## {p['title']}", "", *("- " + c for c in p["changes"]), ""]
    lines += ["## The textures of cgbookcase", "", *(f"- {c} ({n} of {len(every)})" for c, n in Counter(c for x in every for c in x["changes"]).most_common()), "- Every texture was made in two sizes, with the bigger pictures scaled down.", "", "What was done to each one is in [textures.json](textures/textures.json).", ""]
    (ROOT / "CHANGES.md").write_text("\n".join(lines).rstrip() + "\n", "utf-8", newline="\n")
    print(len(packs), "packs,", sum(p["bytes"] for p in packs) // 1_000_000, "MB zipped;", Counter(Path(f).suffix.lower() for p in packs for f in p["files"]))

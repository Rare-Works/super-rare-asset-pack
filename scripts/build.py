"""Makes everything that is written from the packs: LICENSE.txt in each of them, catalog.json, CREDITS.md, CHANGES.md, and one zip for each pack in dist/.
Run after a pack in packs/ was added or changed: uv run --with game-assets python -X utf8 scripts/build.py
For packs whose files go only into a release, because the repo is full: ... scripts/build.py --release v1.1.0 clean/<pack> ...  Their description and license go into more/."""
import hashlib, json, shutil, struct, sys, wave, zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from game_assets import glb
from PIL import Image
import hdr

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parent.parent
PACKS, MORE, DIST = ROOT / "packs", ROOT / "more", ROOT / "dist"
RELEASE = "https://github.com/Rare-Works/super-rare-asset-pack/releases/download"
URL = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/", "CC-BY 3.0": "https://creativecommons.org/licenses/by/3.0/", "CC-BY 4.0": "https://creativecommons.org/licenses/by/4.0/"}
FULL = {"CC0": "Creative Commons Zero v1.0 Universal (CC0)", "CC-BY 3.0": "Creative Commons Attribution 3.0 Unported (CC-BY 3.0)", "CC-BY 4.0": "Creative Commons Attribution 4.0 International (CC-BY 4.0)"}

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
        if b"OpusHead" in b[:200]: sys.exit(f"{f}: Opus inside an .ogg file, which Unity and Godot cannot read; make it Vorbis")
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
    elif e == ".hdr": d["pixels"] = list(hdr.size(f.read_bytes()))
    elif e in (".wav", ".ogg") and (s := seconds(f)): d["seconds"] = round(s, 2)
    return d

def build(folder, release="v1.0.0"):
    d = json.loads((folder / "pack.json").read_text("utf-8")); pieces = d.pop("pieces", {})  # a pack by many makers: who made each file
    name, lic = folder.name, d["license"]
    line = f"{d['credit'] if 'credit' in d else ', '.join((d['title'] + ' by ' + d['maker'], d['page']))}, {lic} ({URL[lic]})"  # the maker's own words, if they gave any
    text = [d["title"], f"by {d['maker']}", d["page"], "", f"License: {FULL[lic]}", URL[lic], "",
            f"Credit line for your game: {line}" if lic != "CC0" else "No credit needed. If you want to thank a maker, the line for each file is below." if pieces else f"No credit needed. If you want to thank the maker: {line}", ""]
    if d.get("asks"): text += [d["asks"] if d["asks"].startswith("Credit is needed") else f"The maker asks (a wish, not a rule of the license): {d['asks']}", ""]
    if d.get("changes"): text += ["Changed for this copy:", *("- " + c for c in d["changes"]), ""]
    if pieces: text += ["Who made what:", "", *(f"{f}\n  {p['credit']}\n  by {p['by']}: {p['from']}\n  found through {p['via']}" for f, p in pieces.items()), ""]
    text += ["This copy is part of https://github.com/Rare-Works/super-rare-asset-pack.", "Your work, and you want it out? Write to alan@rare-works.com."]
    (folder / "LICENSE.txt").write_text("\n".join(text) + "\n", "utf-8", newline="\n")
    files = {f.relative_to(folder).as_posix(): f for f in sorted(folder.rglob("*")) if f.is_file()}
    art = [p for p in files if p not in ("pack.json", "LICENSE.txt") and not p.startswith("from the maker/")]
    if pieces: assert set(pieces) == set(art), f"{name}: every file needs its maker, and every maker a file"
    out = DIST / f"{name}.zip"
    with zipfile.ZipFile(out, "w") as z:
        for path, f in files.items(): z.writestr(zipfile.ZipInfo(path, (2027, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED, 9)
    with zipfile.ZipFile(out) as z: assert z.testzip() is None
    return {"id": name} | d | {"zip": out.name, "url": f"{RELEASE}/{release}/{out.name}", "bytes": out.stat().st_size, "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                               "files": {p: about(files[p]) | pieces.get(p, {}) for p in art}}

def doubles(packs, new):
    """New packs that are here already under another id: the same title, or half of their files there under the same name and with the same shape, size or length."""
    def letters(t): return "".join(c for c in t.lower() if c.isalnum())
    def what(p): return {(letters(Path(n).stem), str(f.get("triangles") or f.get("pixels") or f.get("seconds") or f["size"])) for n, f in p["files"].items()}
    found = []
    for a in (p for p in packs if p["id"] in new):
        mine = what(a)
        for b in packs:
            if b["id"] == a["id"]: continue
            same = len(mine & what(b))
            if letters(a["title"]) == letters(b["title"]) or same * 2 >= len(mine): found.append(f"{a['id']} looks like {b['id']}: {same} of {len(mine)} files are the same")
    return found

if __name__ == "__main__":
    DIST.mkdir(exist_ok=True); catalog = ROOT / "catalog.json"; known = {p["id"]: p for p in json.loads(catalog.read_text("utf-8"))["packs"]}
    here = {p.name for p in PACKS.iterdir() if p.is_dir()}; known = {k: v for k, v in known.items() if k in here or (MORE / k / "pack.json").exists()}
    if "--release" in sys.argv:
        release, *folders = sys.argv[sys.argv.index("--release") + 1:]; folders = [Path(f).resolve() for f in folders]; assert not here & {f.name for f in folders}
        with ProcessPoolExecutor(6) as x: made = list(x.map(build, folders, [release] * len(folders)))
    else:
        with ProcessPoolExecutor(6) as x: made = list(x.map(build, sorted(PACKS / n for n in here)))
    packs = sorted((known | {p["id"]: p for p in made}).values(), key=lambda p: p["id"])
    if "--release" in sys.argv:
        if "--doubles-ok" not in sys.argv and (found := doubles(packs, {p["id"] for p in made})):
            for p in made: (DIST / p["zip"]).unlink()
            sys.exit("\n".join(found) + "\nReally another pack? Put --doubles-ok before --release.")
        for f in folders:
            (MORE / f.name).mkdir(parents=True, exist_ok=True)
            for n in ("pack.json", "LICENSE.txt"): shutil.copyfile(f / n, MORE / f.name / n)
    catalog.write_text('{"packs":[\n' + ",\n".join(json.dumps(p, separators=(",", ":"), ensure_ascii=False) for p in packs) + "\n]}\n", "utf-8", newline="\n")
    def esc(s): return s.replace("|", "\\|")
    def home(p):
        x = p["page"].split("/")
        if p.get("home"): return p["home"]
        if "huggingface.co/datasets/" in p["page"]: return f"https://huggingface.co/{x[4]}"
        return f"https://store.godotengine.org/publisher/{x[4]}/" if "store.godotengine.org" in p["page"] else "/".join(x[:3 if ".itch.io" in p["page"] else 4])
    def many(p): return any("by" in f for f in p["files"].values())
    def where(p):
        if p["id"] in here: return f"[open](packs/{p['id']})"
        return f"[zip]({p['url']})" + (f", [look](more/{p['id']}/look.jpg)" if (MORE / p["id"] / "look.jpg").exists() else "")
    lines = ["# Credits", "", f"{len(packs)} packs by {len({p["maker"].split(", http")[0].lower() for p in packs if not many(p)} | {f["by"].lower() for p in packs if many(p) for f in p["files"].values()})} makers, plus the textures of one more and the pixel sprites of another. Each of them put their work out for everyone to use. Thank you.", "",
             "- **CC0**: no credit needed.", "- **CC-BY 4.0 and CC-BY 3.0**: name the maker in your game. The line to copy is in the pack's LICENSE.txt.", "",
             "Your work, and you want it out, or your name written another way? Write to alan@rare-works.com.", "", "| Pack | Maker | License | Files |", "|---|---|---|---|"]
    t = json.loads((ROOT / "textures" / "textures.json").read_text("utf-8")); every = t["textures"].values()
    lines += [f"| [{len(every)} textures]({t['page']}) | [{t['maker']}]({t['support']}) | [{t['license']}]({URL[t['license']]}) | [look](textures/looks) |",
              f"| [29,999 pixel sprites (AI-made)](https://goemon-labs.github.io/pixel-grove/) | [Goemon](https://github.com/goemon-labs) | [CC0]({URL['CC0']}) | [open](pixel-grove) |"]
    lines += [f"| [{esc(p['title'])}]({p['page']}) | [{esc(p['maker'].split(', http')[0])}]({home(p)}) | [{p['license']}]({URL[p['license']]}) | {where(p)} |" for p in sorted(packs, key=lambda p: p["title"].lower())]
    for p in packs:
        if not many(p): continue
        by = {}
        for name, f in p["files"].items(): by.setdefault(f["by"], []).append(f"[{esc(Path(name).stem)}]({f['from']}) ([Spritefetch]({f['via']}))")
        lines += ["", f"## Who made what in {p['title']}", "", "The first link is the maker's own page, the second the page of the piece at Spritefetch, where we found it. Spritefetch also worked out the frame sizes. They don't endorse this project.", "",
                  *(f"- **{esc(m)}**: {', '.join(x)}" for m, x in sorted(by.items(), key=lambda i: i[0].lower()))]
    (ROOT / "CREDITS.md").write_text("\n".join(lines) + "\n", "utf-8", newline="\n")
    lines = ["# What was changed", "", "The makers' own files are on their pages. These copies are cleaned up for use in a game. What was done to each pack:", ""]
    for p in packs:
        if p.get("changes"): lines += [f"## {p['title']}", "", *("- " + c for c in p["changes"]), ""]
    lines += ["## The textures of cgbookcase", "", *(f"- {c} ({n} of {len(every)})" for c, n in Counter(c for x in every for c in x["changes"]).most_common()), "- Every texture was made in two sizes, with the bigger pictures scaled down.", "", "What was done to each one is in [textures.json](textures/textures.json).", ""]
    (ROOT / "CHANGES.md").write_text("\n".join(lines).rstrip() + "\n", "utf-8", newline="\n")
    print(len(packs), "packs,", sum(p["bytes"] for p in packs) // 1_000_000, "MB zipped;", Counter(Path(f).suffix.lower() for p in packs for f in p["files"]))

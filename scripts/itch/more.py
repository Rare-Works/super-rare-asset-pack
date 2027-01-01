"""The second round from itch.io (17 packs, December 31, 2026): copies what a game can use from an unpacked download to clean/, one folder per pack.
Models come after it, from more_models.py. Run: python -I -X utf8 more.py <folder with the unpacked downloads>"""
import io, re, shutil, sys, zipfile
from pathlib import Path

SRC, CLEAN = Path(sys.argv[1]), Path(__file__).resolve().parent.parent.parent / "clean"
JUNK = r"(^|/)(__MACOSX/|\.DS_Store|\._)|\.(gif|psd|ase|aseprite|url|html|woff2?|glyphs|blend1?|mtl|obj|fbx|gd|tscn|csv)$"
NOT_ART = {  # besides the junk: what only shows off a pack, or belongs to one game engine
    "ansimuz__sunny-land-pixel-game-art": r"/Previews?/|preview\.png$|Looking-for-more|/PSD/",
    "playpug__simple-vector-ui-pack": r"/preview/",
    "bigshadex__pulselite-ui-sfx-free": r"/engine/|\.json$|README",
    "pixel-boy__ninja-adventure-asset-pack": r"/[^/]*Preview\d?\.png$|/Example |/preview-part|MusicCover|Palette\.png",
    "ggbot__ggbotnet-fonts-cc0": r"\.(png|jpg)$|README",
    "ggbot__psx-style-cars": r"\.png$",  # they go inside the models
    "3dmodelscc0": r".", "barnabe-wild": r".", "avramania": r".",  # all models, or not taken
}
PAPERS = r"licen[cs]e|read ?me|tile_list"
for pack in sorted(SRC.iterdir()):
    bad = next((rx for k, rx in NOT_ART.items() if pack.name.startswith(k)), r"(?!)")
    music = CLEAN / "ansimuz__sunny-land-music"
    dest = CLEAN / pack.name
    for d in (dest, music) if pack.name.startswith("ansimuz") else (dest,): shutil.rmtree(d, ignore_errors=True)
    files = [f for f in sorted(pack.rglob("*")) if f.is_file() and not re.search(JUNK, f.relative_to(pack).as_posix(), re.I) and not re.search(bad, "/" + f.relative_to(pack).as_posix(), re.I)]
    ttf = {f.stem for f in files if f.suffix == ".ttf"}
    n = 0
    for f in files:
        rel = f.relative_to(pack)
        if f.suffix == ".otf" and f.stem in ttf: continue  # the same font
        if f.suffix == ".zip":  # the palettes
            with zipfile.ZipFile(f) as z:
                for name in z.namelist():
                    if name.endswith(".png"): (dest / name).parent.mkdir(parents=True, exist_ok=True); (dest / name).write_bytes(z.read(name)); n += 1
            continue
        if f.suffix == ".pdf" and pack.name.startswith("paleto"): continue
        to, parts = dest, [p for i, p in enumerate(rel.parts) if i == 0 or p != rel.parts[i - 1]]
        if len(parts) > 1: parts = parts[1:]
        if "SunnyLand Music" in rel.parts: to = music; parts = [f.name]
        if "asset_pack" in parts: parts = parts[3:]
        if parts[0] == "Assets" or parts[0] == "PulseLite-UI-SFX-Free-Sample" or parts[0] == "GGBotNet Fonts CC0": parts = parts[1:]
        if parts[0].startswith("PSX_Style") : parts = parts[1:]
        if parts[0] == "Sprites" and pack.name.startswith("luizmelo"): parts = parts[1:]
        if f.suffix == ".ttf" or f.suffix == ".otf": parts = [parts[0], f.name]
        if re.search(PAPERS, f.name, re.I) and f.suffix.lower() in ("", ".7", ".txt", ".md", ".pdf"):
            name = f.name if f.suffix.lower() in (".txt", ".md", ".pdf") else f.name + ".txt"
            parts = ["from the maker", name]
        t = to / Path(*parts); t.parent.mkdir(parents=True, exist_ok=True)
        if t.exists() and t.read_bytes() != f.read_bytes(): raise SystemExit(f"two files want {t}")
        shutil.copyfile(f, t); n += 1
    print(n, pack.name)

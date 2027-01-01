"""Step 1: copies what a game can use from work/ to clean/, one folder per pack, and writes down each file left out and why (left-out.json).
Models that need fixing are listed in models.json for step 2 (fix_models.py, in Blender)."""
import json, re, shutil
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WORK, CLEAN = ROOT / "work", ROOT / "clean"
OUT = {  # the page has CC0 or CC-BY as its license, but the maker's own words, there or inside the pack, say something else
    "ragnapixel__pixel-piano": "the text inside says it may not be shared again",
    "linxuelian__charres-xxwx-murongyi": "the text inside two of its packs says not to share it from other sites",
    "bakudas__generic-dungeon-pack": "made by someone else, and the text inside doesn't allow passing its license on",
    "kalponic-studio__free-stylized-sprite-vfx": "its page says it may not be sold on; the maker said yes to this collection on December 31, 2026, so scripts/github/models.py brings it in",
    "wizp__lowpoly-stylized-fantasy-enviroment-pack": "the text on its page says it can't be resold",
    "kevins-moms-house__four-seasons-platformer-tileset": "adapted from tiles by RottingPixels, who allows using and changing them but gave them no license to pass on",
    "rapidpunches__megamarinepack": "the text inside says CC BY-SA, a license we don't take",
}
WHY = [  # the first rule that fits
    ("left by a Mac or Windows", r"(^|/)(__MACOSX/|\.DS_Store|\._|desktop\.ini|thumbs\.db)|\.ini$"),
    ("leftover of a program (Unity, Ableton, Paint.NET and so on)", r"(^|/)(spider4unity|ProjectSettings)/|\.(meta|unity|unitypackage|mat|asset|shadergraph|asd|sln|userprefs|js|tsx|tmj|p8|blend1|fbm)$|Construct 3/|pico-8/"),
    ("advert, banner, preview or screenshot", r"Looking-for-more\.pdf|/_?Previews?/|Assets/.*preview\.png|city skyline/preview|Icons_display\.png|blacknwhite_example|dunjo_cover|_a84ad7cc|Example_\d\.png|Thank you\.gif|Witchcraft_spr_sheets.*\.gif|mockup|Main Screenshot|Scene Screenshot"
        r"|Cover Art\.jpg|Ships Preview|(^|/)Banner\.png|/Page Assets/|Preview[ _]\d\.png|_preview\.jpg|HowExport|Listing_image|/Render\.png|Thumbnail\.png|/RENDER/|Pet Cats Pack/preview\.png|all-assets-preview|suggestedSettings|AmbientJazz\.jpg|Medieval Assets.*Example|\.url$|Thank You for Purchasing|game-demos/|/eg/|Medieval Assets\.png|arms_uv\.png"),
    ("logos of other companies, or a sheet with a logo on it that is there without", r"Social Buttons|socials_\d|Banjo_tiles\.png"),
    ("an older version of the same thing", r"/Old Versions/|n0ssyndrome[^/]*/.*/Old/"),
    ("everything in one scene; its pieces are there one by one", r"All bushes/All[^/]*\.(glb|fbx)|all_objects\.glb|demoscene\.fbx|Medieval_Voxel_Assets_Example|gems2\.blend|low-poly-people\.blend|lo-fi_assets_2_full_tray/|all_in_one|scene_pack|Blend/Asset\.blend|mesh_full\.fbx"),
    ("a game engine can't open it (the drawing program's own file)", r"\.(psd|ase|aseprite|pdn|c4d|exr)$"),
    ("an animated picture of what is there as a sheet or frames", r"\.gif$"),
    ("the same font for one office program or for web pages", r"otf-LibreOffice/|\.woff2?$"),
    ("a manual, not art", r"User Guide|Swords & Blades List\.pdf"),
]
PAPERS = r"licen[cs]e|read ?me|credit|note|information|important notice|public-license|release\.txt|\.txt$|\.md$|\.pdf$"
gone, models, papers, count = {}, [], {}, Counter()

for pack in sorted(WORK.glob("*__*")):
    left = gone.setdefault(pack.name, {})
    if pack.name in OUT:
        left["the whole pack: " + OUT[pack.name]] = sum(f.is_file() for f in pack.rglob("*")); continue
    kept = []
    for f in sorted(pack.rglob("*")):
        if not f.is_file(): continue
        rel = f.relative_to(WORK).as_posix()
        why = next((w for w, rx in WHY if re.search(rx, rel, re.I)), None)
        if why: left[why] = left.get(why, 0) + 1; continue
        kept.append(f)
    def drop(f, why): kept.remove(f); left[why] = left.get(why, 0) + 1
    # sounds: wav and ogg are enough
    good = {f.stem.lower() for f in kept if f.suffix.lower() in (".wav", ".ogg")}
    for f in [f for f in kept if f.suffix.lower() in (".mp3", ".flac") and f.stem.lower() in good]: drop(f, "the same sound in another format (wav or ogg is there)")
    # models: glb and fbx are enough
    stems = {f.stem.lower() for f in kept if f.suffix.lower() in (".fbx", ".glb")}
    for f in [f for f in kept if f.suffix.lower() in (".obj", ".dae", ".blend", ".mtl")]:
        if f.stem.lower() in stems or f.suffix.lower() == ".mtl" or f.name == "spider1.obj" or f.name == "TreesPack.glb.dae": drop(f, "the same model in another format (glb is there)")
    # drop the folders that hold nothing but one folder
    parts = [f.relative_to(pack).parts for f in kept if not re.search(PAPERS, f.name, re.I)]
    depth = 0
    while parts and all(len(p) > depth + 1 for p in parts) and len({p[depth] for p in parts}) == 1: depth += 1
    names = {}
    for f in kept:
        if re.search(PAPERS, f.name, re.I) and f.suffix.lower() in ("", ".txt", ".md", ".pdf"):
            papers.setdefault(pack.name, []).append(f.relative_to(WORK).as_posix()); continue
        rel = list(f.relative_to(pack).parts[depth:]) or [f.name]
        # a folder in a folder with the same name
        rel = [p for i, p in enumerate(rel) if i == 0 or p != rel[i - 1]]
        name = "/".join(rel)
        if m := re.fullmatch(r"(.*/)?screenshot(?: \((\d+)\))?\.png", name): name = f"{m[1] or ''}{int(m[2] or 0) + 1}.png"
        if name in names: raise SystemExit(f"two files want {name} in {pack.name}: {f} and {names[name]}")
        names[name] = f
        ext = f.suffix.lower()
        if ext in (".fbx", ".blend", ".dae", ".glb", ".obj"): models.append({"pack": pack.name, "from": f.relative_to(WORK).as_posix(), "to": name})
        if ext in (".blend", ".dae", ".obj"): continue
        t = CLEAN / pack.name / name; t.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, t); count[ext] += 1
json.dump(gone, open(ROOT / "left-out.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
json.dump(models, open(ROOT / "models.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
json.dump(papers, open(ROOT / "papers.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(count, len(models), "models")

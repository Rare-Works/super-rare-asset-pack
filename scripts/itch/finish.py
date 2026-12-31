"""Last step: clean/ to packs/, with a pack.json that says what a pack is, who made it and what was changed. After it: scripts/build.py and scripts/check.py.
Run: uv run --with pillow python finish.py <itch-packs.json>, the list with what each pack's page says."""
import json, re, shutil, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check import inside, pixels  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
CLEAN, WORK, PACKS = ROOT / "clean", ROOT / "work", ROOT / "packs"
ASKED = {  # what the maker's own text asks to be called, or whose work is in it too
    "cyrex-studios__universal-ui-soundpack": "Nathan Gibson (Cyrex Studios), https://nathangibson.myportfolio.com",
    "shikashipx__shikashis-fantasy-icons-pack": "Shikashi (shikashipx); based on icons of game-icons.net (CC BY 3.0, https://game-icons.net)",
    "speakthesky__typeface-dicier": "Speak the Sky",
    "retrovandal__spider-low-poly-animated": "RetroVandal (formerly Psionic Games)",
    "retrovandal__100-survival-horror-sound-fx-wavs": "RetroVandal (formerly Psionic Games)",
}
FIXED = {  # by hand, on top of what the scripts say
    "ahmedamirdev__amir-low-poly-modular-characters": ["Its animation clips are left out (they come from Mixamo, which doesn't allow sharing them as files).", "Seven dressed characters were put together from the kit's parts.", "Hats and tools are tied to the skeleton the way the body parts are."],
    "samgrady__mech-low-poly-model-in-pixel-art": ["Its FBX files are in an old format; they were turned into glb, one for each animation, and each clip is named after its move."],
    "retrovandal__spider-low-poly-animated": ["Its animation had come apart into one clip for each leg; it is one clip again, with all of its moves one after the other."],
    "rcorre__modular-mech": ["The names of its clips were made shorter: RunForward-loop."],
    "mreliptik__office-low-poly-pack": ["The files of the desktop computer and the mouse pad were empty; both were taken from the maker's scene with everything in it.", "The clip of the microphone got a name."],
    "hauntedgato__lo-fi-burger-menu-tray-asset-pack": ["Each file hid a spare bun in a second scene; it is gone.", "The file with the sauces was empty; they were taken from the maker's scene with everything in it."],
    "finalbossblues__openrtp-tiles": ["The pink background is see-through now."],
    "k0rveen__lowpoly-environment-pack": ["Its materials said wholly see-through, so nothing showed in a game; they are solid now."],
    "runemarkstudio__poly-desert": ["Its material said wholly see-through, so nothing showed in a game; it is solid now."],
}

ASKS = {  # a wish of the maker that the license doesn't demand
    "eliseastoria__vn-fem-voice-pack": "Please don't use these voices to train AI.",
    "finalbossblues__openrtp-tiles": "Want to share these files? A link to the maker's page would be appreciated.",
}
TAGS = {"farbeyond-studio__heart-of-sin": ["music", "loop", "epic", "dark", "fantasy"]}  # its page has none

KIND = {  # where the page's own category says something else
    "canvas-coven__ground-materials-free-asset": "Textures and skies", "canvas-coven__horror-textures-by-canvas-coven": "Textures and skies", "voxelcorelab__watercolor-terrain-textures": "Textures and skies",
    "ansimuz__cyberpunk-street-environment": "Tilesets and backgrounds", "0x72__microfantasy": "Characters and items", "mattwalkden__free-robot-warfare-pack": "Characters and items",
    **dict.fromkeys(("foozlecc__void-fleet-pack-1", "foozlecc__void-fleet-pack-2", "foozlecc__void-fleet-pack-3"), "Characters and items"),
}
ABOUT = {  # for a page whose own line says nothing, or next to it
    "bakudas__generic-run-n-gun": "A run and gun soldier with enemies, subway and outdoor tiles, and backgrounds, in 16-bit pixel art.",
    "blendervoyage__psx-style-low-poly-modular-graveyard": "Graveyard pieces in PS1 style: walls, gates, tombs, a coffin and tools.",
    "blendervoyage__psxstylelowpolysubmarine": "A submarine in PS1 style, inside and outside.",
    "felixstrefter__medieval-voxel-assets": "Medieval voxel models: houses, walls, flags, banners, market and farm things.",
    "luizmelo__evil-wizard-2": "An evil wizard seen from the side, with idle, run, jump, attack, hit and death animations.",
    "luizmelo__medieval-warrior-pack": "A medieval warrior with a sword seen from the side, with run, jump, roll, crouch, attack and death animations.",
    "luizmelo__pet-cat-pack": "Six cats seen from the side that walk, run, sit, sleep, lick, stretch and meow.",
    "luizmelo__wizard-pack": "A wizard seen from the side, with idle, run, jump, attack, hit and death animations.",
    "mreliptik__office-low-poly-pack": "Office things in low poly: desks, computers, monitors, printers, lamps, a chair and a camera.",
    "paperhatlizard__cryos-mini-gui": "A small pixel art interface: windows, buttons, bars, icons, and buttons of game controllers.",
    "timbeek__casual-soundfx-pack": "Short sounds for casual games: buttons, wins, coins and pops.",
    "verzatiledev__assault-rifle": "One low poly assault rifle with its textures inside.",
}

def pack(job):
    folder, row, left, papers, models = job; name = folder.name; changes = list(FIXED.get(name, [])); to = PACKS / name
    shutil.copytree(folder, to)
    if name.startswith("finalbossblues__openrtp"):
        for f in to.rglob("*.png"):
            im = Image.open(f).convert("RGBA"); im.putdata([(0, 0, 0, 0) if p[:3] == (255, 103, 139) else p for p in im.get_flattened_data()]); im.save(f, optimize=True)
    there = {f.stem.lower() for f in to.rglob("*.glb")}; same = "the same model as an FBX (glb is there, with its pictures inside)"
    for f in [f for f in to.rglob("*.fbx") if f.stem.lower() in there]:
        f.unlink(); left[same] = left.get(same, 0) + 1
    for d in [d for d in to.rglob("*") if d.is_dir() and d.name.lower() == "fbx"]:  # they are glb now
        if any(d.iterdir()): d.rename(d.parent / "models")
        else: d.rmdir()
    if glbs := list(to.rglob("*.glb")):
        within = inside(glbs); why = "a picture that is inside the models already"
        for f in [f for f in to.rglob("*") if f.suffix.lower() in (".png", ".jpg") and pixels(f.read_bytes()) in within]: f.unlink(); left[why] = left.get(why, 0) + 1
    ogg = {f.stem.lower(): f for f in to.rglob("*.ogg")}; why = "the same sound in a second format (wav stays, and ogg for whole songs)"
    for wav in list(to.rglob("*.wav")):
        if twin := ogg.get(wav.stem.lower()):
            (wav if wav.stat().st_size > 5 * 2**20 else twin).unlink(); left[why] = left.get(why, 0) + 1
    if numbers := [f for f in to.rglob("*") if f.is_file() and re.fullmatch(r"\d+", f.stem) and f.parent != to]:  # "Heal/2/1.png" says nothing on its own
        for f in numbers: f.rename(f.with_name("-".join([*f.relative_to(to).parent.parts, f.stem]).lower().replace(" ", "-") + f.suffix))
        changes.append(f"{len(numbers)} files that were only called 1, 2, 3 are named after their folder.")
    for d in sorted((d for d in to.rglob("*") if d.is_dir()), reverse=True):
        if not any(d.iterdir()): d.rmdir()
    if models: changes.append(f"{models} models were turned into glb files with their pictures inside." if models > 1 else "The model was turned into a glb file with its pictures inside.")
    changes += [f"Left out: {n} x {why}." for why, n in left.items()]
    notes, seen = to / "from the maker", {}
    for p in papers:
        data = (WORK / p).read_bytes(); base = p.rsplit("/", 1)[-1]
        if data in seen.values(): continue
        while base in seen: base = "other " + base
        seen[base] = data; notes.mkdir(exist_ok=True); (notes / base).write_bytes(data)
    d = {"title": row["title"].strip(), "maker": ASKED.get(name, row["maker"].strip()), "page": row["url"], "license": "CC0" if row["cc"] == "CC0" else "CC-BY 4.0", "kind": KIND.get(name, row["kind"]), "about": ABOUT.get(name, row["text"].strip()),
         "tags": [t.lower() for t in row["tags"] if t != "no-ai"] or TAGS[name], "ai": row["ai"], "changes": changes} | ({"asks": ASKS[name]} if name in ASKS else {})
    (to / "pack.json").write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")

if __name__ == "__main__":
    shutil.rmtree(PACKS, ignore_errors=True); PACKS.mkdir()
    rows = {re.sub(r"https://([^.]+)\.itch\.io/(.+)", r"\1__\2", x["url"]): x for x in json.load(open(sys.argv[1], encoding="utf-8"))["batch1"]}
    left, papers = (json.loads((ROOT / f"{n}.json").read_text("utf-8")) for n in ("left-out", "papers"))
    made = Counter()
    for f in ROOT.glob("models-?.json"):
        for m in json.loads(f.read_text("utf-8")): made[m["pack"]] += m.get("made", 0)
    with ProcessPoolExecutor(6) as x: list(x.map(pack, [(p, rows[p.name], left.get(p.name, {}), papers.get(p.name, []), made[p.name]) for p in sorted(CLEAN.iterdir())]))

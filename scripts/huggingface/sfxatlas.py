"""48 matching sets of 27 game sounds from SFXAtlas-10K by Bodhisatta Maiti (huggingface.co/datasets/bodhisattamaiti/SFXAtlas-10K).
uv run --with numpy --with soundfile python -X utf8 scripts/huggingface/sfxatlas.py <SFXAtlas-10K.zip>

Only the 1,296 originals: the other 9,072 files are the same sounds lower, softer or shorter, which a game can do itself."""
import csv, io, json, shutil, sys, zipfile
from pathlib import Path
import numpy as np, soundfile as sf

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/bodhisattamaiti/SFXAtlas-10K"; TO = ROOT / "clean/bodhisatta-maiti__matching-menu-and-game-sounds"

if __name__ == "__main__":
    z = zipfile.ZipFile(sys.argv[1]); rows = [r for r in csv.DictReader(io.TextIOWrapper(z.open("metadata.csv"), "utf-8")) if r["variant"] == "original"]; shutil.rmtree(TO, ignore_errors=True); loud, sets = [], {}
    for r in rows:
        x, rate = sf.read(io.BytesIO(z.read(r["file_name"])), always_2d=True); hear = np.nonzero(np.abs(x).max(1) > .001)[0]; loud.append((float(np.abs(x).max()), hear[0] / rate, r["base_id"]))
        name = r["pack"].replace("_", " "); f = TO / name / f"{name.replace(' ', '-')}-{r['action'].replace('_', '-')}.ogg"; f.parent.mkdir(parents=True, exist_ok=True); sets[name] = r["intended_use"].lower()
        sf.write(f, x[:hear[-1] + 1], rate, format="OGG", subtype="VORBIS")
    loud.sort(); print("quietest", loud[:5], "loudest", loud[-2:], "longest wait", max(l[1] for l in loud)); assert len(rows) == 48 * 27 == len(list(TO.rglob("*.ogg")))
    card = {"title": "Matching Menu and Game Sounds", "maker": "Bodhisatta Maiti", "page": PAGE, "license": "CC-BY 4.0", "kind": "Sounds and voices",
        "about": "1,296 short sounds in 48 matching sets, such as woodblock, glass chime, arcade, clockwork, accordion and steam valve. Each set has the same 27: menu select, back, toggle, error, success, save, item pickup, equip, unlock, checkpoint, level start and complete, pause and more.",
        "tags": ["ui", "menu", "interface", "click", "button", "select", "notification", "error", "success", "pickup", "unlock", "level up", "arcade", "8-bit", "wood", "glass", "mechanical", "percussion", "music box", "sfx"],
        "ai": "The maker doesn't mention AI; the sounds were made by a program from digital waves, without recordings", "credit": f"Sound effects from SFXAtlas-10K by Bodhisatta Maiti, CC-BY 4.0, {PAGE}", "asks": "Credit is needed: use the line above.",
        "changes": ["Only the original of each sound. The maker's seven other versions of each are the same sound lower, softer or shorter, and they are on the page.", "The .wav files are .ogg now, and the silence after a sound is cut.",
            "What the maker made each set for: " + "; ".join(f"{k}: {v}" for k, v in sorted(sets.items())) + "."]}
    (TO / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); print(len(card["about"]), len(card["tags"]))
    (TO / "LICENSE.txt").write_text(f"Sound effects from SFXAtlas-10K by Bodhisatta Maiti, CC-BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\n{PAGE}\nChanged for games by Rare Works: only the originals, as .ogg, silence cut, files renamed.\n", "utf-8")

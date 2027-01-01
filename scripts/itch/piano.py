"""Pixel Piano by Raphael Hatencia, RagnaPixel Studio, who said yes to this copy under CC-BY 4.0 on January 1, 2027 (the text in the download still says not to share it).

Run: python -X utf8 scripts/itch/piano.py     (work/ragnapixel__pixel-piano -> clean/)
"""
import json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; SRC = next((ROOT / "work" / "ragnapixel__pixel-piano").rglob("Keys")).parent; OUT = ROOT / "clean" / "ragnapixel__pixel-piano"
COLORS = ["white", "gray", "old", "blue", "green", "red", "yellow"]; CUT = {"1": "plain", "2": "cut-right", "3": "cut-both", "4": "cut-left"}; PART = {"A": "8-keys", "B": "10-keys", "C": "11-keys"}

if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True); n = 0
    for f in sorted(SRC.rglob("*.png")):
        name, down = re.subn("Pressed$", "", f.stem.replace(" ", "")); end = "-pressed" if down else ""
        if f.stem == "Felt1": continue  # the same as Felt
        match f.parent.name:
            case "Keys": to = f"white keys/{name[:-1].lower()}-{CUT[name[-1]]}{end}"
            case "Flats + Sharps": to = f"black keys/for-{name.lower()}{end}"
            case "Octaves": to = f"short pianos/{COLORS[int(name[-1]) - 1]}-{PART[name[-2]]}"
            case "88 Keys Pianos": to = f"whole pianos/{COLORS[int(name[-1]) - 1]}-88-keys"
            case "Felt": to = f"felt/felt-strip-{name[4:] or 0}"
        to = OUT / (to + ".png"); assert not to.exists(), to; to.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, to); n += 1
    page = "https://ragnapixel.itch.io/pixel-piano"
    (OUT / "pack.json").write_text(json.dumps({"title": "Pixel Piano", "maker": "Raphael Hatencia, RagnaPixel Studio", "page": page, "license": "CC-BY 4.0", "kind": "Icons and interface",
        "about": "Pixel-art piano keyboards in seven colors: whole ones with 88 keys, short ones with 8, 10 and 11 white keys, and every key on its own, up and pressed, to build a piano the player can play.",
        "tags": ["piano", "keyboard", "keys", "music", "instrument", "pixel art", "rhythm game", "interface", "2d", "pressed", "octave", "colorful"], "ai": "No generative AI",
        "changes": ["Names that say the color, the shape of the key and whether it is pressed; they were numbers such as Blue3 and PianoB4.", "The drawing program's own file is left out; it is on the maker's page.", "A strip of felt that was there twice is there once."],
        "credit": f"Pixel Piano by Raphael Hatencia, RagnaPixel Studio, {page}", "asks": "Credit is needed: the maker's name and a link to the pack's page. Raphael Hatencia agreed on January 1, 2027 that the pack is here, under CC-BY 4.0."}, indent=2) + "\n", "utf-8"); print(n, "pictures")

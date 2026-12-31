"""Writes what the repo says about the textures of clean.py: textures/textures.json, and a small picture of each in textures/looks.
Run: uv run --with numpy --with pillow python -X utf8 scripts/cgbookcase/list.py <out> <saved copy of cgbookcase.com/textures>"""
import hashlib, io, json, re, shutil, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from clean import OUT

GONE = ["3d-cube-tiles-01", "3d-cube-tiles-02", "fabric-10-large", "fabric-10-medium", "fabric-10-small", "ground-dirt-01", "net-curtain-01-large", "net-curtain-01-small"]  # their download links are broken
HERE = Path(__file__).resolve().parents[2] / "textures"


# One thing on a plain ground, and the maker gave no see-through map. By eye: the pictures were all looked at.
SINGLE = ("bush-leaf", "leaf-nibbled", "manhole-cover", "patch-", "tree-stump")


def row(args):
    out, slug, made = Path(args[0]), args[1], args[2]
    with zipfile.ZipFile(out / "1k" / f"{slug}.zip") as z: color = Image.open(io.BytesIO(z.read(f"{slug}_color.png"))); color.load()
    grey = len(made["maps"]) == 1 and color.mode != "RGBA" and np.ptp(np.asarray(color.convert("RGB").resize((64, 64)), np.int16), axis=2).max() < 4
    use = "cutout" if "opacity" in made["maps"] or color.mode == "RGBA" else "overlay" if grey else "single" if slug.startswith(SINGLE) else "surface"
    d = {"page": f"https://www.cgbookcase.com/textures/{slug}", "use": use, "maps": made["maps"], "pixels": made["pixels"]}
    d["changes"] = made["said"] + (["Saved again by a browser on the way here: the same picture, but not the maker's own file."] if made["maps"] == ["color"] else [])
    for size in ("1k", "2k"):
        data = (out / size / f"{slug}.zip").read_bytes(); d[size] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    return slug, d


if __name__ == "__main__":
    out = Path(sys.argv[1]); made = json.loads((out / "made.json").read_text("utf-8"))
    with ProcessPoolExecutor(6) as x: rows = dict(sorted(x.map(row, [(str(out), s, m) for s, m in made.items()], chunksize=8)))
    theirs = {t["title"].lower().replace(" ", "-"): t for t in json.loads(json.loads(re.search(r'data-url="/api/textures">(.*?)</script>', Path(sys.argv[2]).read_text("utf-8"), re.S)[1])["body"])}
    rows = {s: {"title": theirs[s]["title"], "tags": theirs[s]["tags"]} | d for s, d in rows.items()}  # the maker's own words
    (HERE / "looks").mkdir(parents=True, exist_ok=True)
    for s in rows: shutil.copyfile(out / "looks" / f"{s}.jpg", HERE / "looks" / f"{s}.jpg")
    about = {"maker": "Dorian Zgraggen, cgbookcase.com", "page": "https://www.cgbookcase.com/textures", "support": "https://www.patreon.com/cgbookcase", "license": "CC0",
             "said": "The textures are published under the CC0 1.0 license, which means means you can use them for free without giving credit.", "read": "2026-12-31",
             "left_out": OUT | dict.fromkeys(GONE, "its download link is broken"),
             "zip": "https://github.com/Rare-Works/super-rare-asset-pack/releases/download/cgbookcase-{size}/{id}.zip"}
    lines = ",\n".join(f"{json.dumps(s)}:{json.dumps(d, ensure_ascii=False, separators=(',', ':'))}" for s, d in rows.items())
    (HERE / "textures.json").write_text(json.dumps(about, ensure_ascii=False, indent=1)[:-2] + ',\n "textures": {\n' + lines + "\n}}\n", "utf-8", newline="\n"); print(len(rows))

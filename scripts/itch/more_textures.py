"""Before more_models.py: the pictures of 3dmodelscc0's models, the way a .glb wants them. Normal maps drawn for DirectX are turned to OpenGL
(two already were: measured against their height maps), roughness, metal and shade go into one picture, 16 bits become 8.
Run: uv run --with numpy,pillow python more_textures.py <folder with the unpacked downloads> <folder for the pictures>"""
import re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

OPENGL = {"Makarov", "Suomi_KP"}

def gray(f):
    im = Image.open(f)
    if im.mode.startswith("I"): return (np.asarray(im.convert("I")) >> 8).astype("uint8")
    return np.asarray(im.convert("L"))

def one(job):
    model, out = job
    sets = {}
    for f in model.parent.glob("*.png"):
        m = re.match(r"(.+?)_(Mat_BaseMap|Base_Colou?r?|Mixed_AO|Normal(?:_DirectX)?|Roughness|Metallic|Height|Emissive|Opacity)$", f.stem)
        sets.setdefault(m[1], {})[m[2].split("_")[0]] = f
    for name, s in sets.items():
        d = out / model.stem; d.mkdir(parents=True, exist_ok=True)
        color = np.asarray(Image.open(s.get("Base") or s["Mat"]).convert("RGB"))
        if "Opacity" in s: color = np.dstack([color, gray(s["Opacity"])])
        Image.fromarray(color).save(d / f"{name}_color.png")
        if "Roughness" in s:
            rough = gray(s["Roughness"])
            Image.fromarray(np.dstack([gray(s["Mixed"]) if "Mixed" in s else np.full_like(rough, 255), rough, gray(s["Metallic"]) if "Metallic" in s else np.zeros_like(rough)])).save(d / f"{name}_orm.png")
        if "Normal" in s:
            n = np.asarray(Image.open(s["Normal"]).convert("RGB")).copy()
            if name not in OPENGL: n[..., 1] = 255 - n[..., 1]
            Image.fromarray(n).save(d / f"{name}_normal.png")
        if "Emissive" in s: Image.open(s["Emissive"]).convert("RGB").save(d / f"{name}_glow.png")
    return model.stem, sorted(sets)

if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    with ProcessPoolExecutor(6) as pool:
        for name, sets in pool.map(one, [(f, out) for f in sorted(src.glob("3dmodelscc0__*/**/*")) if f.suffix.lower() in (".fbx", ".obj")]): print(name, sets)

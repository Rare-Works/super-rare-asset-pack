"""Cleans the textures of cgbookcase.com (CC0): from the zips as they were downloaded to one tidy zip for each texture, in 2K and in 1K, with a small picture to choose by.
What it does: plain names for the maps, grey maps saved as grey and not as four colors, normal maps turned so that green points up (OpenGL, what nearly every engine and web page
reads), and maps left out that say nothing (all white or all black). Nothing else in a picture is changed.
Run: uv run --with numpy --with pillow python -X utf8 scripts/cgbookcase/clean.py <folder with the part zips> <names.json> <out> [only these parts or textures...]"""
import io, json, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import unquote
import numpy as np
from PIL import Image, ImageStat

MAPS = {"basecolor": "color", "color": "color", "albedo": "color", "normal": "normal", "roughness": "roughness", "ao": "ao", "height": "height", "metallic": "metallic", "metalness": "metallic", "opacity": "opacity", "mask": "mask",
        "vara": "color", "varb": "color_b", "varc": "color_c", "bw": "black_white"}
EMPTY = {"ao": 255, "metallic": 0, "opacity": 255}  # what an engine takes when the map isn't there
OUT = {"green-leaf-01": "its download holds only the see-through map", "maple-leaf-01": "its maker never finished it: the table it lay on shows around the leaf"}
NOTE = """{title}
A texture by Dorian Zgraggen, https://www.cgbookcase.com/textures/{slug}

License: Creative Commons Zero v1.0 Universal (CC0)
https://creativecommons.org/publicdomain/zero/1.0/
No credit needed. If you want to thank the maker: {title} by cgbookcase.com (Dorian Zgraggen), https://www.patreon.com/cgbookcase

{changes}
The normal map is of the OpenGL kind (green points up). Unreal Engine wants green to point down: tick "Flip Green Channel" on it.

This copy is part of https://github.com/Rare-Works/super-rare-asset-pack.
Your work, and you want it out? Write to alan@rare-works.com.
"""


def like(a, b):
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))


def green(normal, height):
    """1: green points up (OpenGL), -1: down (DirectX), 0: can't tell; and what was measured.
    First by the height map: where the ground falls to the right, red is high, and where it falls downwards, green is low (OpenGL) or high (DirectX); a height map that is upside down
    turns both. Without a clear answer there, by the normal map alone: red and green are two slopes of one surface, so how red changes downwards has to go with how green changes sideways."""
    n = np.asarray(normal, np.float32) / 127.5 - 1; b = np.maximum(n[..., 2], .2)
    x, y = n[..., 0] / b, n[..., 1] / b
    if height is not None and height.size == normal.size:
        best = 0, 0
        for small in (1, 4):
            size = (normal.width // small, normal.height // small)
            h, s, t = (np.asarray(Image.fromarray(np.asarray(a, np.float32)).resize(size, Image.BOX)) for a in (np.asarray(height, np.float32), x, y))
            side, down = like(s[1:-1, 1:-1], h[1:-1, :-2] - h[1:-1, 2:]), like(t[1:-1, 1:-1], h[:-2, 1:-1] - h[2:, 1:-1])
            if min(abs(side), abs(down)) > min(map(abs, best)): best = side, down
        if min(map(abs, best)) > .1: return (-1 if best[0] * best[1] > 0 else 1), "height", [round(v, 2) for v in best]
    fit = like((x[1:, :-1] - x[:-1, :-1]).clip(-1, 1), (y[:-1, 1:] - y[:-1, :-1]).clip(-1, 1))
    return (0 if abs(fit) < .15 else -1 if fit > 0 else 1), "slopes", round(fit, 3)


def png(image):
    out = io.BytesIO(); image.save(out, "PNG", compress_level=7); return out.getvalue()


def smaller(name, image):
    if image.width <= 1024 and image.height <= 1024: return image
    size = tuple(max(1, round(v * 1024 / max(image.size))) for v in image.size)
    if not name.endswith("normal"): return image.resize(size, Image.LANCZOS if "color" in name else Image.BOX) if image.mode != "I;16" else Image.fromarray(np.asarray(Image.fromarray(np.asarray(image, np.float32)).resize(size, Image.BOX)).round().astype(np.uint16))
    v = np.stack([np.asarray(Image.fromarray(c).resize(size, Image.BOX)) for c in np.moveaxis(np.asarray(image, np.float32) / 127.5 - 1, 2, 0)], 2)
    v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)  # an arrow that is the mean of others is too short
    return Image.fromarray(np.clip(np.rint((v + 1) * 127.5), 0, 255).astype(np.uint8))


def clean(job):
    part, inner, slug, out = job; out = Path(out); said, wrong = [], []
    with zipfile.ZipFile(part) as z: data = z.read(inner)
    pics = {}
    if inner.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for f in z.namelist():
                if f.endswith("/"): continue
                words = re.split(r"[_\-. ]", Path(f).stem.lower()); kind = MAPS.get(words[-1])
                if kind and "back" in words: kind = "back_" + kind  # a leaf has two sides
                if len(z.namelist()) == 1 and not kind: kind = "color"
                if not kind or kind in pics or not f.lower().endswith((".png", ".jpg", ".jpeg", ".tif")): wrong.append(f"unknown file {f}"); continue
                pics[kind] = Image.open(io.BytesIO(z.read(f))); pics[kind].load()
    else:
        pics["color"] = Image.open(io.BytesIO(data)); pics["color"].load()
    modes = {k: i.mode for k, i in pics.items()}
    if len({i.size for i in pics.values()}) > 1: wrong.append(f"sizes differ: { {k: i.size for k, i in pics.items()} }")
    if "color" not in pics: wrong.append("no color map, left out")
    for k, i in list(pics.items()):
        see = i.mode in ("RGBA", "LA", "PA") and ImageStat.Stat(i.getchannel("A")).mean[0] < 254  # a few stray pixels are a slip
        if "color" in k or k == "black_white":
            pics[k] = i.convert("RGBA" if see else "RGB")
            if not see and i.mode == "RGBA" and i.getchannel("A").getextrema()[0] < 255: said.append("A see-through layer was taken off the color map: only a few stray pixels were see-through.")
        elif k.endswith("normal"):
            pics[k] = i.convert("RGB")
        else:
            a = np.asarray(i.convert("RGB"), np.int16)
            if (d := int(np.abs(a - a[..., :1]).max())) > 2: wrong.append(f"{k} has colors in it ({d})")
            pics[k] = i.convert("RGB").getchannel(0) if not i.mode.startswith("I") else i
            lo, hi = pics[k].getextrema()
            if lo == hi and EMPTY.get(k.removeprefix("back_")) == lo: del pics[k]; said.append(f"Left out: the {k} map, which was all {'white' if lo else 'black'}.")
            elif lo == hi: wrong.append(f"{k} is one flat tone, {lo}")
    if slug.endswith("road-marking-01") and "opacity" not in pics:  # only its height says where the paint is
        pics["opacity"] = pics["height"].convert("L").point(lambda v: min(255, v * 3)); said.append("A see-through map was added, made of the height map: without it the marking can't lie on a road.")
    way = {}
    for k in ("normal", "back_normal"):
        if k not in pics: continue
        mean = np.asarray(pics[k].resize((64, 64), Image.BOX), np.float32).mean((0, 1))
        if abs(mean[0] - 128) > 25 or abs(mean[1] - 128) > 25 or mean[2] < 150: wrong.append(f"odd normal map, mean {mean.round().tolist()}")
        way[k] = green(pics[k], pics.get(k.replace("normal", "height")))
    return {"slug": slug, "from": inner, "size": max(pics["color"].size if "color" in pics else (0,)), "modes": modes, "way": way, "said": said, "wrong": wrong}, pics


def job(args):
    made, pics = clean(args[:4]); out = Path(args[3])
    if args[4] or "color" not in pics: return made  # only looking, or nothing to keep
    slug, title = made["slug"], made["slug"].replace("-", " ").capitalize()
    said = ["The maps have plain names, and grey ones are saved as grey."] + made["said"]
    if turned := [k for k, (points, *_) in made["way"].items() if points < 1]:  # can't tell: it is nearly flat, and nearly all others point down
        for k in turned: r, g, b = pics[k].split(); pics[k] = Image.merge("RGB", (r, g.point(lambda v: 255 - v), b))
        said.append("The normal map was turned: its green pointed down.")
    if max(pics["color"].size) > 2048: pics = {k: i.resize(tuple(round(v * 2048 / max(i.size)) for v in i.size), Image.LANCZOS) for k, i in pics.items()}; said.append("Made 2K: there was only a bigger one.")
    order = sorted(pics, key=lambda k: (k.startswith("back_"), ["color", "color_b", "color_c", "black_white", "normal", "roughness", "ao", "height", "metallic", "opacity", "mask"].index(k.removeprefix("back_"))))
    for folder, make in (("2k", lambda k: pics[k]), ("1k", lambda k: smaller(k, pics[k]))):
        note = NOTE.format(title=title, slug=slug, changes="Changed for this copy:\n" + "\n".join("- " + s for s in said) + "\n")
        if "normal" not in pics: note = re.sub(r"\nThe normal map is of[^\n]*", "", note)
        with zipfile.ZipFile(out / folder / f"{slug}.zip", "w") as z:
            for name, data in [(f"{slug}_{k}.png", png(make(k))) for k in order] + [("LICENSE.txt", note.encode())]:
                z.writestr(zipfile.ZipInfo(name, (2027, 1, 1, 0, 0, 0)), data, zipfile.ZIP_STORED if name.endswith(".png") else zipfile.ZIP_DEFLATED)
    look = pics["color"].copy()
    if "opacity" in pics: look.putalpha(pics["opacity"].convert("L"))
    look.thumbnail((256, 256), Image.LANCZOS)
    if look.mode == "RGBA": back = Image.new("RGB", look.size, (120, 120, 120)); back.paste(look, mask=look.getchannel("A")); look = back
    look.save(out / "looks" / f"{slug}.jpg", quality=85)
    return made | {"maps": order, "pixels": list(pics["color"].size), "said": said, "bytes": {f: (out / f / f"{slug}.zip").stat().st_size for f in ("2k", "1k")}}


if __name__ == "__main__":
    parts, names, out, only = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text("utf-8")), Path(sys.argv[3]), [a for a in sys.argv[4:] if not a.startswith("--")]
    look = "--look" in sys.argv
    for f in ("2k", "1k", "looks"): (out / f).mkdir(parents=True, exist_ok=True)
    def key(n): return re.sub(r"_(?:MR_)?\d+K$", "", Path(unquote(n)).stem, flags=re.I).lower()
    slug = {key(v): k for k, v in names.items()}; jobs = []
    for part in sorted(parts.glob("*.zip")):
        with zipfile.ZipFile(part) as z:
            for n in z.namelist():
                if n.endswith((".txt", "/")): continue
                if key(n) not in slug: print("NOT IN THE LIST", part.name, n); continue
                if slug[key(n)] in OUT or only and slug[key(n)] not in only and part.stem[-2:] not in only: continue
                jobs.append((str(part), n, slug[key(n)], str(out), look))
    with ProcessPoolExecutor(7) as x: rows = list(x.map(job, jobs, chunksize=2))
    for r in rows:
        if r["wrong"]: print(r["slug"], r["wrong"])
    file = out / ("seen.json" if look else "made.json"); had = json.loads(file.read_text("utf-8")) if file.exists() else {}
    file.write_text(json.dumps(had | {r["slug"]: r for r in rows}, indent=1), "utf-8"); print(len(rows), "textures", file.name)

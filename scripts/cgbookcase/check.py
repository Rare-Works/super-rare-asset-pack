"""Opens every finished zip of clean.py and checks it: whole pictures, all of one size, 2K and 1K with the same maps, a license, and normal maps whose green points up.
Run: uv run --with numpy --with pillow python -X utf8 scripts/cgbookcase/check.py <out>"""
import io, json, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image
from clean import OUT, green


def check(args):
    out, slug, row = Path(args[0]), args[1], args[2]; wrong = []
    for folder, most in (("2k", 2048), ("1k", 1024)):
        with zipfile.ZipFile(out / folder / f"{slug}.zip") as z:
            if z.namelist() != [f"{slug}_{m}.png" for m in row["maps"]] + ["LICENSE.txt"]: wrong.append(f"{folder}: other files {z.namelist()}")
            pics = {m: Image.open(io.BytesIO(z.read(f"{slug}_{m}.png"))) for m in row["maps"]}
            for i in pics.values(): i.load()
            if len({i.size for i in pics.values()}) > 1 or max(pics["color"].size) > most: wrong.append(f"{folder}: sizes { {m: i.size for m, i in pics.items()} }")
            if b"CC0" not in z.read("LICENSE.txt"): wrong.append("no license")
            if folder == "1k":
                for side in ("", "back_"):
                    if side + "normal" in pics and green(pics[side + "normal"], pics.get(side + "height"))[0] < 0: wrong.append(f"{side}normal points down")
    return slug, wrong


if __name__ == "__main__":
    out = Path(sys.argv[1]); made = json.loads((out / "made.json").read_text("utf-8"))
    files = {f: {p.stem for p in (out / f).iterdir()} for f in ("2k", "1k", "looks")}
    if any(s != set(made) for s in files.values()) or set(made) & set(OUT): sys.exit(f"files and list differ: { {f: sorted(s ^ set(made)) for f, s in files.items()} }")
    with ProcessPoolExecutor(6) as x: bad = [(s, w) for s, w in x.map(check, [(str(out), s, r) for s, r in made.items()], chunksize=8) if w]
    for b in bad: print(*b)
    print(len(made), "textures,", len(bad), "with something wrong"); sys.exit(bool(bad))

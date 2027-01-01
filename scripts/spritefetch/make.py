"""Sorts the pieces copied from Spritefetch (with their permission of December 31, 2026) into packs in clean/, each piece with its own credit.
Needs original/spritefetch: the catalog of that day, a record and a file for each piece. Our own words are in packs.json; Spritefetch's descriptions and tags are not ours to use.
uv run --with pillow python -X utf8 scripts/spritefetch/make.py"""
import json, re, shutil
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
FROM = ROOT / "original" / "spritefetch"
OURS = json.loads((Path(__file__).parent / "packs.json").read_text("utf-8"))


def see_through(im, how):
    """Takes the solid background away: everywhere ("color"), or only where the outside reaches it ("edge")."""
    im = im.convert("RGBA"); back = im.getpixel((0, 0))
    if how == "color":
        w, h = im.size
        for at in ((x, y) for y in range(h) for x in range(w)):
            if im.getpixel(at) == back: im.putpixel(at, (0, 0, 0, 0))
        return im
    w, h = im.size; edge = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    for at in edge:
        if im.getpixel(at) == back: ImageDraw.floodfill(im, at, (0, 0, 0, 0))
    return im


def main():
    packs = {}
    for f in sorted((FROM / "records").glob("*.json")):
        r = json.loads(f.read_text("utf-8")); r = r.get("asset", r)
        assert r["license_spdx"] == "CC0-1.0" and r["api_mirroring_allowed"] and not r["ai_generated"], r["id"]
        if r["id"] in OURS["left_out"]: continue
        packs.setdefault(r["category"], []).append(r)
    for kind, pieces in packs.items():
        d = OURS["packs"][kind]; folder = ROOT / "clean" / d.pop("id"); shutil.rmtree(folder, ignore_errors=True); folder.mkdir(parents=True)
        made, done = {}, []
        for r in sorted(pieces, key=lambda r: (r["name"], r["id"])):
            name = re.sub(r"[^a-z0-9]+", "-", r["name"].lower().replace("'", "").replace("’", "")).strip("-")
            group = next((g for g, words in d.get("folders", {}).items() if re.search(words, name)), d.get("rest", "")); at = f"{group}/{name}.png".lstrip("/"); n = 2
            while at in made: at = f"{group}/{name}-{n}.png".lstrip("/"); n += 1
            out = folder / at; out.parent.mkdir(exist_ok=True); src = FROM / "files" / (r["id"] + ".png")
            if how := OURS["see_through"].get(r["id"]): see_through(Image.open(src), how).save(out, optimize=True); done.append(at)
            else: shutil.copyfile(src, out)
            made[at] = {"by": r["author"], "from": r["source_url"], "via": r["page_url"], "credit": r["attribution_text"]}
            if s := r.get("slicing"): made[at]["frames"] = {k: v for k, v in s.items() if v is not None}
        changes = ["Each picture got a readable name and a folder."] + [f"{a}: took away the solid background." for a in done]
        pack = {k: d[k] for k in ("title",)} | {"maker": OURS["maker"], "page": OURS["page"], "license": "CC0"} | {k: d[k] for k in ("kind", "about", "tags")} \
            | {"ai": OURS["ai"], "changes": changes, "pieces": made}
        (folder / "pack.json").write_text(json.dumps(pack, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")
        print(folder.name, len(made), "pictures,", len({p["by"] for p in made.values()}), "makers,", sum("frames" in p for p in made.values()), "with frames", {g: sum(a.startswith(g + "/") for a in made) for g in {a.split("/")[0] for a in made if "/" in a}})


if __name__ == "__main__": main()

"""Plain household things from Google Scanned Objects (Google Research, CC-BY 4.0), from the set CodePawl made ready (huggingface.co/datasets/codepawl/scanned-objects-glb): no stickers or brands, lighter, plain names.
glb/ holds the files of its engine/ folder by id, meta.jsonl is its metadata.jsonl.
uv run --with numpy --with pillow --with scipy --with meshoptimizer python -X utf8 scripts/huggingface/google_scans.py <folder with glb/, meta.jsonl>"""
import json, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, minimum_filter

sys.path.insert(0, str(Path(__file__).resolve().parent)); import google_scans_cards as cards, smithsonian as s  # noqa: E402


def paint(im, spots, flat=None):
    """The spots get the colors around them. The black between the parts of a skin doesn't count as a color."""
    a = np.asarray(im.convert("RGB")).astype(np.float32); H, W = a.shape[:2]; skin = a.max(2) > 14; spot = np.zeros((H, W), bool); fill, got = np.zeros_like(a), np.zeros((H, W, 1), np.float32)
    for x0, y0, x1, y1 in spots: spot[max(int(y0 * H), 0):int(y1 * H) + 1, max(int(x0 * W), 0):int(x1 * W) + 1] = True
    if flat:
        for (x0, y0, x1, y1), how in zip(spots, flat, strict=True):
            y, x = slice(max(int(y0 * H), 0), int(y1 * H) + 1), slice(max(int(x0 * W), 0), int(x1 * W) + 1); near = np.zeros((H, W), bool); g = 0 if how == "inside" else 14
            near[max(y.start - g, 0):y.stop + g, max(x.start - g, 0):x.stop + g] = True; near &= skin if how == "inside" else skin & ~spot; fill[y, x] = np.median(a[near], 0)
    else:
        know = minimum_filter((skin & ~spot).astype(np.float32), 5)
        for r in (3, 6, 12, 24, 48):
            w = gaussian_filter(know, r)[..., None]; c = np.stack([gaussian_filter(a[..., i] * know, r) for i in range(3)], 2) / np.maximum(w, 1e-6); use = np.clip(w * 6, 0, 1) * (1 - got); fill += c * use; got += use
        fill /= np.maximum(got, 1e-6)
    soft = (spot if flat else np.maximum(gaussian_filter(spot.astype(np.float32), 1.5), spot))[..., None] * (skin | spot)[..., None]; grain = np.random.default_rng(1).normal(0, 2.2, (H, W, 1))
    return Image.fromarray(np.clip(a * (1 - soft) + (fill + grain) * soft, 0, 255).astype(np.uint8))


def one(job):
    file, out, name, size = job; i = file.stem; parts, picture = s.read(file); was = sum(len(p[1]) for p in parts) // 3; P = np.concatenate([p[0][0] for p in parts]); lo, hi = P.min(0), P.max(0)
    assert np.allclose(hi - lo, size, atol=.002), (i, hi - lo, size); move = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]); new = []
    for (p, n, u), tri, m, uv in parts:
        A, t = s.lighter(*s.joined([p - move, n, u], tri), cards.TRIANGLES.get(i, max(2000, min(was // 3, 6000)))); new.append((A, t, m, uv))
    s.write(out, new, lambda k: paint(picture(k), cards.SPOTS[i], cards.FLAT.get(i)) if i in cards.SPOTS else picture(k), name, 1024); return out.parent.name, name, was, sum(len(p[1]) for p in new) // 3, out.stat().st_size


if __name__ == "__main__":
    K = Path(sys.argv[1]); size = {m["id"]: m["size_metres"] for m in map(json.loads, (K / "meta.jsonl").read_text("utf-8").splitlines())}; jobs = []
    for g, lines in cards.NAMES.items():
        d = s.ROOT / "clean" / f"google-research__{g}"; shutil.rmtree(d, ignore_errors=True)
        for x in lines.replace("\n", "|").split("|"): i, n = x.split(" ", 1); jobs.append((K / "glb" / f"{i}.glb", d / f"{n}.glb", n.split("/")[-1], size[i]))
    with ProcessPoolExecutor(6) as ex: done = list(ex.map(one, jobs))
    print(len(done), "models", sum(d[2] for d in done), "->", sum(d[3] for d in done), "triangles", sum(d[4] for d in done) >> 20, "MB; heaviest", sorted(done, key=lambda d: -d[3])[:6]); assert len({j[1] for j in jobs}) == len(jobs)
    for g, (title, about, tags) in cards.CARDS.items():
        d = s.ROOT / "clean" / f"google-research__{g}"; n = len(list(d.rglob("*.glb"))); credit = f"{title}, from Google Scanned Objects by Google Research (Copyright 2020 Google LLC), CC-BY 4.0, {cards.PAGE}, changed by Rare Works"
        card = {"title": title, "maker": "Google Research", "page": cards.PAGE, "home": cards.HOME, "license": "CC-BY 4.0", "kind": "3D models", "about": about.format(n=n), "tags": tags, "ai": "The maker doesn't mention AI", "credit": credit, "asks": "Credit is needed: use the line above.", "changes": cards.CHANGES}
        (d / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (d / "LICENSE.txt").write_text(f"{title}, CC-BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\nCredit: {credit}\nChanges: {' '.join(cards.CHANGES)}\nGoogle has no part in this pack and doesn't endorse it. Made ready for the web by CodePawl.\n", "utf-8"); print(g, n, {f.name: len(list(f.iterdir())) for f in d.iterdir() if f.is_dir()})

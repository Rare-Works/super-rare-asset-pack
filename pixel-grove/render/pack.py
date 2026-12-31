"""Packs what the renderer wrote: PNG with only the colors used, then the big file goes. Runs beside it."""
import io, json, os, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
out, small, total = Path("out"), Path("small"), int(sys.argv[1]); small.mkdir(exist_ok=True)
def pack(f):
    im = Image.open(f).convert("RGBA"); a = np.asarray(im).copy(); a[a[..., 3] == 0] = 0
    v = a.view(np.uint32)[..., 0]; colors, ix = np.unique(v, return_inverse=True); b = io.BytesIO()
    if len(colors) <= 256:
        pal = colors.view(np.uint8).reshape(-1, 4); p = Image.fromarray(ix.reshape(v.shape).astype(np.uint8), "P"); p.putpalette(pal[:, :3].tobytes())
        p.save(b, "PNG", optimize=True, transparency=pal[:, 3].tobytes())
        assert (np.asarray(Image.open(io.BytesIO(b.getvalue())).convert("RGBA")) == a).all(), f
    else: Image.fromarray(a, "RGBA").save(b, "PNG", optimize=True)
    return b.getvalue()
n = 0
while True:
    did = 0
    for j in sorted(out.glob("*.json")):
        s = j.stem
        if (small / j.name).exists(): continue
        try: about = json.loads(j.read_text())
        except ValueError: continue
        for i in about:
            f = out / f"{s}-{i}.png"
            if f.exists(): (small / f.name).write_bytes(pack(f))
        (small / j.name).write_text(j.read_text())
        for i in about: (out / f"{s}-{i}.png").unlink(missing_ok=True)
        did += 1; n = len(list(small.glob("*.json"))); print(n, total, flush=True)
    if n >= total: break
    if not did: time.sleep(5)

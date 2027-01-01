"""Reads .hdr light maps (Radiance, RGBE), which Pillow can't: their size, whether they are whole, and a picture of them."""
import re
import numpy as np


def size(data):
    """Width and height."""
    if not data.startswith((b"#?RADIANCE", b"#?RGBE")): raise ValueError("is not a real .hdr")
    m = re.search(rb"\n\n-Y (\d+) \+X (\d+)\n", data[:4096])
    if not m or b"FORMAT=32-bit_rle_rgbe" not in data[:m.start() + 1]: raise ValueError("is an .hdr of a kind engines can't read")
    return int(m[2]), int(m[1])


def light(data):
    """The light in it: height x width x red, green, blue."""
    w, h = size(data); at = data.index(b"\n", data.index(b"\n\n") + 2) + 1; out = np.zeros((h, 4, w), np.uint8)
    for y in range(h):
        if data[at:at + 4] != bytes((2, 2, w >> 8, w & 255)): raise ValueError("is cut off or not packed line by line")
        at += 4
        for c in range(4):
            x = 0
            while x < w:
                n = data[at]
                if n > 128: n -= 128; out[y, c, x:x + n] = data[at + 1]; at += 2
                else: out[y, c, x:x + n] = np.frombuffer(data, np.uint8, n, at + 1); at += 1 + n
                x += n
            if x != w: raise ValueError("is damaged")
    return out[:, :3].transpose(0, 2, 1) * np.where(out[:, 3] > 0, np.exp2(out[:, 3].astype("f4") - 136), 0)[..., None]


def picture(data):
    """As an eye would see it, for a contact sheet."""
    from PIL import Image
    a = light(data); a = a * .35 / max(float(np.median(a)), 1e-6); return Image.fromarray((np.clip(a / (1 + a * .6), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))

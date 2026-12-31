"""Lays the repo of sheets out from small/: sheets/<style>/<key>.png and list.json. Takes what is there, says what is missing."""
import hashlib, json, re, shutil, sys
from pathlib import Path
names = json.load(open("names.json")); small, repo = Path("small"), Path("../pgsheets")
sprites, missing, odd = {}, [], []
for key, (n, batch, said, cat) in names.items():
    styles = {}
    for st in ("16bit", "8bit", "hi", "mono", "iso"):
        j = small / f"{batch}-{st}.json"
        if not j.exists(): missing.append(f"{key}-{st}"); continue
        a = json.loads(j.read_text()).get(str((n - 1) % 10)) or {}
        if "error" in a or not a: odd.append((key, st, a.get("error"))); continue
        if not a["loops"]: odd.append((key, st, "no loop")); continue
        if a["name"] not in (f"{key}_{st}", ""): odd.append((key, st, a["name"]))
        data = (small / f"{batch}-{st}-{(n - 1) % 10}.png").read_bytes()
        f = repo / "sheets" / st / f"{key}.png"; f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists() or f.stat().st_size != len(data): f.write_bytes(data)
        styles[st] = {"w": a["w"], "h": a["h"], "frames": a["n"], "sha256": hashlib.sha256(data).hexdigest()}
    if styles: sprites[key] = {"name": said, "category": cat, "styles": styles}
(repo / "list.json").write_text(json.dumps({"art": "https://github.com/goemon-labs/pixel-grove", "commit": "b7d638b137163b42a16da3ccf7abc97b45161e80", "license": "CC0-1.0", "fps": 12, "columns": 12, "sprites": sprites}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
print(len(sprites), "subjects", sum(len(d["styles"]) for d in sprites.values()), "sheets,", len(missing), "missing,", len(odd), "odd", odd[:20])

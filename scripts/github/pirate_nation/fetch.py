"""Gets the models that files.txt names from proofofplay/piratenation-art. They are in Git LFS there, so the repo's zip doesn't have them.
Run: python -X utf8 fetch.py <work folder>   -> <work folder>/obj/<sha256>, each checked against its hash"""
import hashlib, json, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LFS = "https://github.com/proofofplay/piratenation-art.git/info/lfs/objects/batch"; JSON = "application/vnd.git-lfs+json"
OBJ = Path(sys.argv[1]) / "obj"; OBJ.mkdir(parents=True, exist_ok=True)
WANT = [l.split("|")[2:4] for l in Path(__file__).with_name("files.txt").read_text("utf-8").splitlines()]
WANT = [{"oid": h, "size": int(s)} for h, s in WANT if not (OBJ / h).exists()]

def links(part):
    ask = json.dumps({"operation": "download", "transfers": ["basic"], "objects": part}).encode()
    return json.load(urllib.request.urlopen(urllib.request.Request(LFS, ask, {"Accept": JSON, "Content-Type": JSON}), timeout=60))["objects"]

def one(o):
    a = o["actions"]["download"]
    for again in range(3):
        try: data = urllib.request.urlopen(urllib.request.Request(a["href"], headers=a.get("header", {})), timeout=120).read(); break
        except OSError:
            if again == 2: raise
            time.sleep(3)
    assert hashlib.sha256(data).hexdigest() == o["oid"]; part = OBJ / (o["oid"] + ".part"); part.write_bytes(data); part.replace(OBJ / o["oid"])

with ThreadPoolExecutor(8) as x:
    for i in range(0, len(WANT), 100): list(x.map(one, links(WANT[i:i + 100])))
print(len(WANT), "fetched")

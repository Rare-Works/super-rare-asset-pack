"""Did a maker change a pack since we took it? Reads each pack's own page and compares it with what the page said then (watch.json): the files and their sizes (in Godot's store: the version; on a maker's own site: the files it links to), the license, the word on AI, and every line about what is allowed. It only looks: a person decides, gets the new files and writes down what changed.

python scripts/watch.py               says what is new
python scripts/watch.py --seen x y    keeps what the pages of these packs say now, after you dealt with it (--seen alone: of all packs)"""
import functools, html, json, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "super-rare-asset-pack-watch/1.0 (+https://github.com/Rare-Works/super-rare-asset-pack)"
TERMS = re.compile(r"[^.!?\n]*\b(?:re-?s[eo]l[ld]\w*|s[eo]l[ld]|selling|re-?distribut\w*|re-?(?:upload|post)\w*|licen[cs]\w*|permission|allowed|permitted|prohibited|may not|must not|commercial\w*|credit\w*|attribution|AI|based on|adapted|made by)\b[^.!?\n]*", re.I)


def plain(text):
    return re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br ?/?>|</(?:p|li|h\d|div)>", "\n", text)))).strip()


def said(text):
    return sorted({m[0].strip()[:200] for m in TERMS.finditer(plain(re.sub(r"<iframe.*?</iframe>", "", text, flags=re.S)))})


@functools.cache
def key():
    """Yours, when GitHub's own program is signed in on this computer: without one GitHub answers 60 questions an hour."""
    try: return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
    except OSError: return ""


def github(pages):
    """Repos: when each changed last, its license, and what its readme says about it."""
    files, licenses, terms = {}, set(), set()
    for repo in sorted({"/".join(p.split("/")[3:5]) for p in pages}):
        def ask(what, kind):
            head = {"User-Agent": NAME, "Accept": f"application/vnd.github.{kind}+json"} | ({"Authorization": f"Bearer {key()}"} if key() else {})
            with urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/repos/{repo}{what}", headers=head), timeout=30) as r: return r.read().decode("utf-8", "replace")
        try: a = json.loads(ask("", "v3"))
        except urllib.error.HTTPError as e:
            if e.code in (404, 410, 451): return {"gone": f"the repo {repo} is gone ({e.code})"}
            raise
        try: terms |= set(said(ask("/readme", "raw")))
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
        files[f"{repo}, last change"] = a["pushed_at"][:10]; licenses.add((a["license"] or {}).get("spdx_id", "none named"))
    return {"files": files, "license": ", ".join(sorted(licenses)), "ai": "", "terms": sorted(terms)}


def page_at(url, missing=None):
    """What is there. "missing" is the answer for a page that isn't (404); without it that is an error."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": NAME}), timeout=30) as r: return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code not in (404, 410) or missing is None: raise
        return missing


def huggingface(url):
    """A dataset at Hugging Face: when it changed last, its license, and what its readme says about it."""
    try: a = json.loads(page_at(url.replace("huggingface.co/", "huggingface.co/api/")))
    except urllib.error.HTTPError as e:
        if e.code in (401, 404, 410): return {"gone": f"the dataset is gone ({e.code})"}  # it says 401 for a name it doesn't know
        raise
    free = [t[8:] for t in a["tags"] if t.startswith("license:")]; files = {"last change": a["lastModified"][:10]}
    return {"files": files, "license": ", ".join(free) or "none named", "ai": "", "terms": said(page_at(url + "/raw/main/README.md", ""))}


def nachat(url):
    """Nachat's Aquarium draws its page with a program, and has a list of all files beside it."""
    home = url.rsplit("/", 1)[0]; a = json.loads(page_at(f"{home}/kit/manifest.json")); files = {}
    for v in a["items"].values(): files[v["name"]["en"].lower()] = f"{sum(f['size'] for f in v['files'] if f['path'].endswith('.glb')) >> 10} kB"
    texts = [page_at(f"{home}/kit/{k}/LICENSE.txt", "") for k in ("fish", "objects")]
    return {"files": files, "license": "a license file is gone" if "" in texts else "CC0 1.0" if all("CC0 1.0" in t for t in texts) else "no longer CC0 1.0", "ai": "", "terms": sorted({x for t in texts for x in said(t)})}


def incompetech(url, ours):
    """Kevin MacLeod's list of all his songs, with a license for each. Only the songs in the pack count."""
    plain_name = lambda t: re.sub("[^a-z0-9]", "", t.lower()); his = {plain_name(p["title"]): p["license"] for p in json.loads(page_at(url.rsplit("/", 1)[0] + "/pieces.json"))}
    files = {t: his[plain_name(t)] for t in sorted(Path(f).stem for f in ours if f.endswith((".mp3", ".ogg"))) if plain_name(t) in his}
    if not files: raise ValueError("none of the pack's songs are in his list")
    return {"files": files, "license": ", ".join(sorted(set(files.values()))), "ai": "", "terms": []}


@functools.cache
def openhdri(url):
    """Open HDRI: the skies on its front page, and what its license page says. One look for all of its packs."""
    def get(path):
        with urllib.request.urlopen(urllib.request.Request(url.rstrip("/") + path, headers={"User-Agent": NAME}), timeout=30) as r: return re.sub(r"<(script|head).*?</\1>", "", r.read().decode("utf-8", "replace"), flags=re.S)
    terms = said(get("/license")); files = {f: "linked" for f in re.findall(r'href="/h/([\w-]+)"', get("/"))}
    if not files or not any("CC0" in t for t in terms): raise ValueError("this is not the page of Open HDRI, or its license changed")
    return {"files": files, "license": "CC0", "ai": "", "terms": terms}


def read(url, ours=()):
    """What the page says that matters to us. {"gone": why} when it isn't there. "ours": the files in our pack."""
    if url.startswith("https://github.com/"): return github([url])
    if url.startswith("https://huggingface.co/datasets/"): return huggingface(url)
    if url.startswith("https://cda-social.github.io/aquarium/"): return nachat(url)
    if url == "https://openhdri.org/": return openhdri(url)
    if url.startswith("https://incompetech.com/music/"): return incompetech(url, ours)
    store = url.startswith("https://store.godotengine.org/asset/")
    if store: url = url.replace("/asset/", "/api/v1/assets/")  # the store's own way for programs
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": NAME}), timeout=30) as r:
            page = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (404, 410): return {"gone": f"the page is gone ({e.code})"}
        raise
    if store:
        a = json.loads(page)
        return {"files": {"last change": a["last_updated"][:10]}, "license": a["license_type"], "ai": f"{'AI' if a['uses_ai'] else 'no AI'} {a['uses_ai_reason'] or ''}".strip(), "terms": said(a["body_html"])}
    if ".itch.io/" not in url:  # a maker's own site: the files it links to, also in a Sellfy shop
        files = {urllib.parse.unquote(f).rsplit("/", 1)[-1]: "linked" for f in re.findall(r'href="([^"]+\.(?:zip|mp3|wav|ogg)|https://[\w.-]+\.sellfy\.store/p/[\w-]+)/?"', page)}
        files |= {f"Google Drive folder {f}": "linked" for f in re.findall(r"drive\.google\.com/drive/folders/([\w-]+)", page)}
        if models := re.search(r"Models<div[^>]*>\s*(\d+)", page): files["models"] = models[1]  # Quaternius says how many are in the pack
        free = re.search(r"creativecommons\.org/(?:licenses|publicdomain)/[\w-]+/[\d.]+", page)
        if not files: raise ValueError("no files on the page")
        return {"files": files, "license": free[0] if free else "", "ai": "", "terms": said(page)}
    if 'data-page_name="view_game"' not in page: raise ValueError("this is not a pack's page")
    rows = {plain(k): plain(v) for k, v in re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td></tr>", page, re.S)}
    files = {plain(n): plain(s) for n, s in re.findall(r'class="upload_name"><strong[^>]*>(.*?)</strong>.*?class="file_size"[^>]*>(.*?</span>)', page, re.S)}
    words = re.search(r'class="formatted_description[^>]*>(.*?)<div class="(?:more_information|below_screenshots|buy_row|uploads|row_text)', page, re.S)
    return {"files": files, "license": rows.get("Asset license", ""), "ai": rows.get("Content", ""), "terms": said(words[1]) if words else []}


def differs(old, new):
    if "gone" in new or "gone" in old: return [new.get("gone", "the page is back")] if new != old else []
    out = [f"new file: {n} ({s})" for n, s in new["files"].items() if n not in old["files"]]
    out += [f"file taken away: {n}" for n in old["files"] if n not in new["files"]]
    out += [f"file changed: {n}, {old['files'][n]} is now {s}" for n, s in new["files"].items() if n in old["files"] and s != old["files"][n]]
    out += [f"{'LICENSE' if k == 'license' else 'AI'} changed: \"{old[k]}\" is now \"{new[k]}\"" for k in ("license", "ai") if old[k] != new[k]]
    return out + [f"NEW TERMS: \"{line}\"" for line in new["terms"] if line not in old["terms"]]


def textures():
    """The same for the textures: the list on their page, and its line about the license."""
    ours = json.loads((ROOT / "textures" / "textures.json").read_text("utf-8")); had = {**ours["textures"], **ours["left_out"]}
    with urllib.request.urlopen(urllib.request.Request(ours["page"], headers={"User-Agent": NAME}), timeout=60) as r:
        page = r.read().decode("utf-8", "replace")
    there = set(re.findall(r'href="/textures/([\w-]+)"', page))
    if not there: raise ValueError("this is not the list of textures")
    out = [f"new texture: {s}" for s in sorted(there - set(had))] + [f"texture taken away: {s}" for s in sorted(set(had) - there)]
    return out + ([] if "".join(ours["said"].split()) in "".join(plain(page).split()) else ["LICENSE changed: the page no longer says what it said"])


def spritefetch(packs):
    """The pieces we have from Spritefetch, with their permission: is each one still public there, unchanged, and CC0? Their list of CC0 pieces answers it in a few calls.
    What they took away or put under another license has to leave our packs and the release files too."""
    ours = {p["via"]: f"{name}/{f}" for name, pack in packs.items() for f, p in pack.get("pieces", {}).items() if p["via"].startswith("https://spritefetch.com/")}
    if not ours: return []
    def get(path):
        with urllib.request.urlopen(urllib.request.Request("https://api.spritefetch.dev" + path, headers={"User-Agent": NAME}), timeout=60) as r: return json.loads(r.read())
    public = {(a["id"], str(a["version"])) for a in get("/catalog.json")["assets"]}; free, at = set(), ""
    while True:
        found = get("/v1/search?license_spdx=CC0-1.0&limit=50" + (f"&cursor={urllib.parse.quote(at)}" if at else ""))
        free |= {a["id"] for a in found["results"]}; at = found.get("next_cursor")
        if not at: break
        time.sleep(3)
    if not public or not free: raise ValueError("Spritefetch's list came back empty")
    out = []
    for via, name in ours.items():
        _, piece, _, version = via.strip("/").rsplit("/", 3)
        if not any(i == piece for i, _ in public): out.append(f"TAKE OUT {name}: no longer public at Spritefetch {via}")
        elif piece not in free: out.append(f"TAKE OUT {name}: no longer listed as CC0 {via}")
        elif (piece, version) not in public: out.append(f"new version of {name} {via}")
    if any(o.startswith("TAKE OUT") for o in out): out.insert(0, "We promised Spritefetch: every piece marked TAKE OUT leaves the repo and the release files within a week.")
    return out


def main():
    file = ROOT / "watch.json"; keep = "--seen" in sys.argv; asked = [a for a in sys.argv[1:] if not a.startswith("--")]
    known = json.loads(file.read_text("utf-8")) if file.exists() else {}
    packs = {f.parent.name: json.loads(f.read_text("utf-8")) for f in [*sorted((ROOT / "packs").glob("*/pack.json")), *sorted((ROOT / "more").glob("*/pack.json"))]}
    files = {p["id"]: p["files"] for p in json.loads((ROOT / "catalog.json").read_text("utf-8"))["packs"]}
    if unknown := set(asked) - set(packs): raise SystemExit(f"no such pack: {', '.join(unknown)}")
    known = {k: v for k, v in known.items() if k in packs}; news = failed = 0
    for name, pack in packs.items():
        if asked and name not in asked : continue
        there = [p["from"] for p in pack.get("pieces", {}).values() if not p["via"].startswith("https://spritefetch.com/")]
        if pack.get("pieces") and not there: continue  # those are asked about in spritefetch()
        try:
            now = github(there) if there else read(pack["page"], files.get(name, ()))
        except (OSError, ValueError) as e:
            failed += 1; print(f"COULD NOT READ {name}: {e} {pack['page']}", flush=True); continue
        finally:
            time.sleep(1)  # one page at a time: we are a guest there
        if name in known and (changes := differs(known[name], now)):
            news += 1; print(f"{name} {pack['page']}", *(f"  {c}" for c in changes), sep="\n", flush=True)
        elif name not in known and not keep:
            print(f"NOT SEEN BEFORE {name}: run --seen {name}")
        if keep: known[name] = now
    if not asked:
        try:
            if changes := textures(): news += 1; print("the textures", *(f"  {c}" for c in changes), sep="\n")
        except (OSError, ValueError) as e: failed += 1; print(f"COULD NOT READ the textures: {e}")
        try:
            if changes := spritefetch(packs): news += 1; print("the pieces from Spritefetch", *(f"  {c}" for c in changes), sep="\n")
        except (OSError, ValueError, KeyError) as e: failed += 1; print(f"COULD NOT READ Spritefetch: {e!r}")
    if keep: file.write_text(json.dumps(known, indent=1, ensure_ascii=False, sort_keys=True) + "\n", "utf-8", newline="\n")
    print(f"{len(asked or packs)} packs, {news} changed, {failed} could not be read.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__": main()

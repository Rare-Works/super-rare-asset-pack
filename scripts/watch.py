"""Did a maker change a pack since we took it? Reads each pack's own page and compares it with what the page said then (watch.json): the files and their sizes (in Godot's store: the version),
the license, the word on AI, and every line about what is allowed. It only looks: a person decides, gets the new files and writes down what changed.

python scripts/watch.py               says what is new
python scripts/watch.py --seen x y    keeps what the pages of these packs say now, after you dealt with it (--seen alone: of all packs)"""
import html, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = "super-rare-asset-pack-watch/1.0 (+https://github.com/Rare-Works/super-rare-asset-pack)"
TERMS = re.compile(r"[^.!?\n]*\b(?:re-?s[eo]l[ld]\w*|s[eo]l[ld]|selling|re-?distribut\w*|re-?(?:upload|post)\w*|licen[cs]\w*|permission|allowed|permitted|prohibited|may not|must not|commercial\w*|credit\w*|attribution|AI|based on|adapted|made by)\b[^.!?\n]*", re.I)


def plain(text):
    return re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br ?/?>|</(?:p|li|h\d|div)>", "\n", text)))).strip()


def said(text):
    return sorted({m[0].strip()[:200] for m in TERMS.finditer(plain(re.sub(r"<iframe.*?</iframe>", "", text, flags=re.S)))})


def read(url):
    """What the page says that matters to us. {"gone": why} when it isn't there."""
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


def main():
    file = ROOT / "watch.json"; keep = "--seen" in sys.argv; asked = [a for a in sys.argv[1:] if not a.startswith("--")]
    known = json.loads(file.read_text("utf-8")) if file.exists() else {}
    packs = {f.parent.name: json.loads(f.read_text("utf-8")) for f in [*sorted((ROOT / "packs").glob("*/pack.json")), *sorted((ROOT / "more").glob("*/pack.json"))]}
    if unknown := set(asked) - set(packs): raise SystemExit(f"no such pack: {', '.join(unknown)}")
    known = {k: v for k, v in known.items() if k in packs}; news = failed = 0
    for name, pack in packs.items():
        if asked and name not in asked or not (".itch.io/" in pack["page"] or "store.godotengine.org/" in pack["page"]): continue
        try:
            now = read(pack["page"])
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
    if keep: file.write_text(json.dumps(known, indent=1, ensure_ascii=False, sort_keys=True) + "\n", "utf-8", newline="\n")
    print(f"{len(asked or packs)} packs, {news} changed, {failed} could not be read.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__": main()

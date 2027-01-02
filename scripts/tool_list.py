"""Writes dist/tool.json.gz, the list the game-assets tool reads: every pack, what is known about each of its files, and their checksums. It goes up with every release, so a new pack needs no new version of the tool.
After build.py: uv run --with game-assets python -X utf8 scripts/tool_list.py
The tool takes the list of the newest release. It knows format 1: only add fields to a row, never change what one means."""
import gzip, json, re, statistics, sys, urllib.request, zipfile
from pathlib import Path
from game_assets import sources

ROOT = Path(__file__).resolve().parent.parent
LATEST = "https://github.com/Rare-Works/super-rare-asset-pack/releases/latest/download/tool.json.gz"
FORMAT = 1

KIND = {"Tilesets and backgrounds": "tileset", "Icons and interface": "ui", "Textures and skies": "texture", "Effects": "effect", "Sounds and voices": ""}
# Words in what the catalog says about AI that mean an AI model made the art, or an AI wrote the code that made it.
AI = re.compile(r"^made with ai|ai assisted|with claude, an ai|were made by codex|(?:written|made) with (?:an ai\b|ai help|help from ai)|were generated with ai", re.I)
LOOK = (("pixel", {"pixel-art", "pixel art", "pixelart"}), ("lowpoly", {"low-poly", "low poly", "lowpoly"}), ("realistic", {"realistic", "photorealistic"}))
VIEW = (("isometric", {"isometric"}), ("topdown", {"top-down", "topdown"}), ("side", {"side-scroller", "platformer"}))
# What the catalog there can't say: the view, a tile's size, a kind that differs, and files that are the same art at another size.
HINTS = {
    "0x72__microfantasy": {"view": "side", "tile_px": 16, "frames": True}, "alexkovacsart__free-pixel-art-foods": {"tile_px": 16},
    "ansimuz__cyberpunk-street-environment": {"view": "side", "kind": "background"}, "arks__dungeon-platform-tileset": {"view": "side", "tile_px": 12, "skip": r"_s=2\.png$"},
    "bakudas__generic-run-n-gun": {"view": "side"}, "cicifyre__free-catgirl-fighting-voice-pack": {"kind": "voice"}, "crusenho__icons-essential-pack-free-icons": {"look": "pixel", "tile_px": 16},
    "eliseastoria__vn-fem-voice-pack": {"kind": "voice"}, "finalbossblues__openrtp-tiles": {"view": "topdown", "tile_px": 16},
    **{f"foozlecc__{name}": {"view": "topdown"} for name in ("void-fleet-pack-1", "void-fleet-pack-2", "void-fleet-pack-3", "void-main-ship")},
    "franuka__rpg-townsfolk-pack": {"view": "topdown", "tile_px": 16, "skip": r"^2x/"}, "ghostpixxells__pixelfood": {"tile_px": 32},
    "gimicko__pixel-patterns": {"look": "pixel"}, "grafxkid__seasonal-tilesets": {"view": "side", "tile_px": 16}, "grafxkid__sprite-pack-7": {"view": "side"},
    "henrysoftware__pixel-food": {"tile_px": 16}, "hormelz__8-directional-knight": {"view": "isometric"}, "immortal-burrito__blood-demons": {"view": "side"},
    "joszs__medieval-item-pack": {"look": "painted"},
    "limezu__serenevillagerevamped": {"view": "topdown", "tile_px": 16, "skip": r"(32x32|48x48)\.png$|^RPG_MAKER"},
    "luizmelo__evil-wizard-2": {"view": "side"}, "luizmelo__medieval-warrior-pack": {"view": "side"}, "luizmelo__pet-cat-pack": {"view": "side"}, "luizmelo__wizard-pack": {"view": "side"},
    "markgosbell__70-free-flat-greyscale-dungeon-assets": {"view": "topdown", "tile_px": 70}, "mattwalkden__free-robot-warfare-pack": {"look": "pixel", "view": "topdown", "tile_px": 16},
    "merchant-shade__16x16-mixed-rpg-icons": {"tile_px": 16}, "merchant-shade__16x16-puny-characters": {"view": "topdown", "tile_px": 16},
    "merchant-shade__16x16-puny-world": {"view": "topdown", "tile_px": 16}, "n0ssyndrome__rpg-voice-pack": {"kind": "voice"}, "octoshrimpy__miniworld-plus": {"view": "topdown", "tile_px": 16},
    "poohcom1__soldier-girl-sprite-pack": {"view": "side", "frames": True}, "rapidpunches__freshwater": {"view": "side"}, "shikashipx__shikashis-fantasy-icons-pack": {"look": "pixel", "tile_px": 32},
    "voxelcorelab__watercolor-terrain-textures": {"look": "painted"},
}
# Packs whose models are clearly not in metres (looked at in December 2026): people of 0.3, cars of 19.
ODD_SIZE = {"ahmedamirdev__amir-low-poly-modular-characters", "papptimus__hovercars", "hauntedgato__lo-fi-burger-menu-tray-asset-pack", "kkryy__retro-interior-pack",
                      "godgoldfear__low-poly-gems-pack-2", "styloo__dungeon-asset-pack", "verzatiledev__assault-rifle"}


def crcs(row, before):
    """{path: CRC-32} of a pack's zip: from dist/, else from the last list, else from the list at the end of the zip in its release."""
    mine = ROOT / "dist" / row["zip"]
    if not mine.exists() and (known := before.get(row["id"])) and known["zip"] == row["url"]: return known["files"]
    if mine.exists():
        with zipfile.ZipFile(mine) as z: infos = z.infolist()
    else:
        print("reading", row["url"])
        with sources.remote_zip(row["url"]) as z: infos = z.infolist()
    return {i.filename: f"{i.CRC:08x}" for i in infos if not i.is_dir()}


def rest(row):
    """What a pack holds as the tool sees it: kind, look, view, size, models, sounds, clips, and the maker of each piece where a pack has several."""
    tags, hint = set(row["tags"]), dict(HINTS.get(row["id"], {}))
    skip = hint.pop("skip", "")
    paths = [f for f in row["files"] if f != "pack.json" and not f.startswith("from the maker/") and not (skip and re.search(skip, f, re.I))]
    triangles = [f["triangles"] for f in row["files"].values() if f.get("triangles")]
    look, view = (next((name for name, words in choices if words & tags), "") for choices in (LOOK, VIEW))
    if triangles and not look and statistics.median(triangles) < 5000: look = "lowpoly"
    size = next((int(t.split("x")[0]) for t in row["tags"] if re.fullmatch(r"(8|16|24|32|48|64)x\1", t)), 0) if "tileset" in tags else 0
    p = {"look": look, "view": "3d" if row["kind"] == "3D models" else view, "tile_px": size}
    if kind := KIND.get(row["kind"]): p["kind"] = kind
    if row["license"] != "CC0": p["credit"] = row["license"].replace(" ", "-")
    if row.get("credit"): p["credit_line"] = row["credit"].replace("Song Name", "{title}")  # the maker's own words for it. The tool fills in the piece's name
    if AI.search(row["ai"]): p["made"] = "AI"
    if {".svg", ".png"} <= {f[-4:] for f in paths}: p["pairs"] = True
    p |= hint
    models, facts, pieces, sizes = {}, {}, {}, {}
    for f in sorted(paths):  # the same sky in several sizes is one thing: {the smallest: {"1k": file, "2k": file}}
        if m := re.fullmatch(r"(.+)_(\d+)k\.hdr", f): sizes.setdefault(m[1], {})[int(m[2])] = f
    sizes = {of[min(of)]: {f"{k}k": of[k] for k in sorted(of)} for of in sizes.values() if len(of) > 1}
    for key, (_, files) in sources.index_files(paths).items():
        got = [row["files"][f] for f in files.values()]
        first = lambda what: next((g[what] for g in got if g.get(what)), None)
        said = []
        if box := first("box"):
            high = [round(b - a, 3) for a, b in zip(*box)]
            if row["id"] in ODD_SIZE: said.append(f"not in real size, {high[1]:.3g} high in the file: scale it")
            models[key] = [first("triangles"), [] if row["id"] in ODD_SIZE else high]
        clips = first("clips") or []
        if first("bones"): said.append("rigged")
        if clips: said.append(f"clips: {', '.join(clips)}")
        if seconds := first("seconds"): said.append(f"{seconds:g} s")
        if sheet := first("frames"):
            moves = ", ".join(f"{a['name']} {len(a['frames'])} at {a['fps']:g} a second" for a in sheet.get("animations", []))
            said.append(f"frames of {sheet['frame_width']}x{sheet['frame_height']}" + (f": {moves}" if moves else "") if "frame_width" in sheet else f"tiles of {sheet['tile_width']}x{sheet['tile_height']}")
        if said: facts[key] = ", ".join(said)
        if first("by"): pieces[key] = [first("by"), first("from"), first("credit") or ""]
    return p | {k: v for k, v in (("models", models), ("facts", facts), ("pieces", pieces), ("sizes", sizes)) if v}, set(paths)


def main():
    rows = json.loads((ROOT / "catalog.json").read_text("utf-8"))["packs"]
    if unknown := (set(HINTS) | ODD_SIZE) - {row["id"] for row in rows}: sys.exit(f"not in the catalog: {unknown}")
    try:
        with urllib.request.urlopen(LATEST, timeout=60) as r: before = {p["id"]: p for p in json.loads(gzip.decompress(r.read()))["packs"]}
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
        before = {}
    packs = []
    for row in rows:
        known, (about, mine) = crcs(row, before), rest(row)
        if missing := mine - set(known): sys.exit(f"{row['id']}: not in its zip: {sorted(missing)[:5]}")
        files = {f: crc for f, crc in known.items() if f in mine or f == "LICENSE.txt"}
        packs.append({"id": row["id"], "title": row["title"], "author": row["maker"], "page": row["page"], "zip": row["url"], "tags": " ".join([*row["tags"], row["about"]])} | about | {"files": files})
    release = max((row["url"].split("/")[-2] for row in rows), key=lambda tag: [int(n) for n in tag[1:].split(".")])
    out = ROOT / "dist" / "tool.json.gz"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(gzip.compress(json.dumps({"format": FORMAT, "release": release, "packs": packs}, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0))
    print(f"{release}: {len(packs)} packs, {sum(len(p['files']) for p in packs):,} files, {out.stat().st_size / 2**20:.1f} MB")


if __name__ == "__main__": main()

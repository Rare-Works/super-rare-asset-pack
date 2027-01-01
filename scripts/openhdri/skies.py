"""The 66 skies of Open HDRI (openhdri.org), CC0, by Grzegorz Wronkowski, who said yes to this copy on January 1, 2027. He gave us a list of his files for it: that address is not public, so ask him for it.
Two steps:
uv run --with openexr,numpy,opencv-python-headless python -X utf8 scripts/openhdri/skies.py get <list.json> <folder>     takes each 4K file, slowly and one at a time, and makes .hdr files of 4096, 2048 and 1024 pixels and a .jpg to look at. Can be stopped and started again
python -X utf8 scripts/openhdri/skies.py pack <list.json> <folder>     writes clean/openhdri__..."""
import json, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; FROM = "https://dl.openhdri.org/file/openexr/"
# pack: title, what it shows, tags, its skies
THEMES = {
    "studio-lights": ("Studio Lights", "Twelve photo studios with softboxes, lamps, reflectors and tall windows, from plain white light to pink and purple", "studio softbox lamp indoor product portrait window photo", """big-studio-01 big-studio-02 big-studio-03 big-studio-04 fly-studio-01 fly-studio-02 fly-studio-03 fly-studio-04 fly-studio-05 studio-2nd-floor studio-2nd-floor-cyclorama studio-2nd-floor-snoot"""),
    "halls-and-rooms": ("Old Halls and Rooms", "Eight places with a roof: two chapels, an empty factory and its hall, an old flour mill with a machine room and a meeting room, and an underpass", "indoor interior room factory chapel abandoned industrial mill horror", """abandoned-factory-interior chapel-interior derelict-industrial-hall fluorescent-lit-machinery-room hilberts-mill-conference-room historic-flour-mill ludwikowice-underpass nepomuk-chapel"""),
    "hills-fields-and-forests": ("Hills, Fields and Forests", "25 places in nature: meadows, farmland, a snowy pine forest, rocks, a quarry and an airfield, in clear sun, under clouds, at golden hour and sunset", "outdoor nature meadow field mountain forest sunset sunny cloudy overcast rocks", """broumov-airport-runway broumov-airport-sunset egg-hill-april-late-afternoon egg-hill-autumn-noon egg-hill-cloud-break egg-hill-cloudy egg-hill-distant-valley-glow egg-hill-sunset-clear-sky gruntowa-april-golden-hour gruntowa-april-pre-sunset gruntowa-autumn-sunclouds gruntowa-may-cumulus gruntowa-meadow-afternoon gruntowa-meadow-clear-sky gruntowa-meadow-overcast hausdorf-winter-view jawornik-meadow-noon naroznik-autumn-haze overcast-afternoon-quarry pilgrim-farmland-october-sun pilgrim-farmland-overcast rafalonka-winter-meadow rock-theatre-viewpoint skarpa-winter-forest wlodyka-bunker-entrance"""),
    "towns-and-castles": ("Towns and Castles", "21 places in Polish and Czech towns: castle yards, churches, squares with fountains, village roads, old factories, a schoolyard and a frozen river, in sun, snow and shade", "outdoor urban city town street castle church winter snow sunny overcast ruins", """autumn-bridge-arch brick-wall-alley calvary-hill-chapels factory-road-turnaround jugow-glowna-overcast jugow-jana-overcast molke-sunny-road neogothic-church-exterior overcast-frozen-river polanica-bandshell-morning polanica-fountain-square polanica-fountain-terrace rubinkowo-sandbox-overcast scharfeneck-winter schoolyard-winter stairway-to-basilica sunlit-castle-fountain sunny-industrial-yard west-basilica-courtyard winter-urban-decay zum-bergkeller-ruins"""),
}

DARK = "abandoned-factory-interior egg-hill-autumn-noon egg-hill-cloud-break egg-hill-cloudy wlodyka-bunker-entrance".split()


def get(skies, out):
    import cv2, numpy as np, OpenEXR
    out.mkdir(exist_ok=True); tmp = out / "one.exr"
    for s in skies:
        n = s["url"]; done = out / f"{n}.json"
        if done.exists(): continue
        d = next(x for x in s["downloads"] if x["resolution"] == "4K"); assert d["url"].startswith(FROM), d["url"]
        subprocess.run(["curl", "-sSfL", "--retry", "2", "--retry-delay", "20", "--limit-rate", "12M", "-o", str(tmp), d["url"]], check=True); assert tmp.stat().st_size == d["size"], n
        with OpenEXR.File(str(tmp)) as f: c = f.channels(); p = (c["RGB"] if "RGB" in c else c["RGBA"]).pixels[..., :3].astype("f4") if {"RGB", "RGBA"} & set(c) else np.dstack([c[k].pixels for k in "RGB"]).astype("f4")
        assert p.shape == (2048, 4096, 3) and np.isfinite(p).all(), n; p = np.clip(p, 0, None); info = {"max": float(p.max()), "mean": float(p.mean())}
        for name, w in (("4k", 4096), ("2k", 2048), ("1k", 1024)):
            q = p if w == 4096 else cv2.resize(p, (w, w // 2), interpolation=cv2.INTER_AREA); assert cv2.imwrite(str(out / f"{n}_{name}.hdr"), q[..., ::-1])
        q = cv2.resize(p, (1024, 512), interpolation=cv2.INTER_AREA); q = q * .35 / max(float(np.median(q)), 1e-6); q = np.clip(q / (1 + q * .6), 0, 1) ** (1 / 2.2); cv2.imwrite(str(out / f"{n}.jpg"), (q[..., ::-1] * 255).astype("u1"), [cv2.IMWRITE_JPEG_QUALITY, 90])
        done.write_text(json.dumps(info), "utf-8"); tmp.unlink(); print(n, flush=True); time.sleep(6)


def pack(skies, src):
    ours = [n for *_, names in THEMES.values() for n in names.split()]; assert sorted(ours) == sorted(s["url"] for s in skies), set(ours) ^ {s["url"] for s in skies}
    for key, (title, about, tags, names) in THEMES.items():
        for big in (False, True):
            out = ROOT / "clean" / f"openhdri__{key}{'-4k' if big else ''}"; shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
            for n in names.split():
                for size in ("4k",) if big else ("2k", "1k"): shutil.copyfile(src / f"{n}_{size}.hdr", out / f"{n}_{size}.hdr")
            (out / "from the maker").mkdir(); (out / "from the maker" / "full files.txt").write_text("By Open HDRI. The full file of each sky, up to 29K:\n\n" + "".join(f"{n}: https://openhdri.org/h/{n}\n" for n in names.split()), "utf-8", newline="\n")
            card = {"title": f"HDRI{' in 4K' if big else ''}: {title}", "maker": "Open HDRI", "page": "https://openhdri.org/", "license": "CC0", "kind": "Textures and skies",
                    "about": f"{about}. Light maps to light a scene and to see behind it, {'4096x2048' if big else '2048x1024 and 1024x512'}.", "tags": ["hdri", "hdr", "sky", "skybox", "environment-map", "lighting", "panorama", *(["4k"] if big else []), *tags.split()], "ai": "The maker doesn't mention AI",
                    "asks": "Credit isn't needed, but don't call them your own. The full file of each sky, up to 29K, is on its page: the links are in the folder called from the maker. Not meant for training AI. Open HDRI is the work of one person, and lives from support: https://ko-fi.com/openhdri",
                    "changes": ["Open HDRI gives .exr files. These are .hdr files made from the 4K ones, because every engine reads those as a sky.", "The sun is as bright as in the original, so it throws real shadows."] + [f"{n}: a few specks were darker than black, and are black now." for n in names.split() if n in DARK]}
            (out / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); print(out.name, len(list(out.glob("*.hdr"))), len(card["about"]), sum(f.stat().st_size for f in out.iterdir()) // 10**6, "MB")


if __name__ == "__main__":
    {"get": get, "pack": pack}[sys.argv[1]](json.loads(Path(sys.argv[2]).read_text("utf-8")), Path(sys.argv[3]))

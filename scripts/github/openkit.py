"""Open Kit by GrokCodeReliant as eight packs: four drawn sets from the repo, and the painted tabletop and strategy art from its release. Pink left at the edges of the cut-outs is removed.
Run: python -X utf8 openkit.py <folder with the zips, and OpenKit-2d-screened.zip of release v0.3.3> [pack ...]"""
import io, re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from collect import FREE, card, notes, start, zipped

REPO = "GrokCodeReliant/OpenKit"; PAGE = "https://github.com/" + REPO; BIG = Path(sys.argv[1]) / "OpenKit-2d-screened.zip"
OUT = {"openkit-icons-": "", "openkit-sprites-": "", "openkit-tiles-": "", "openkit-ui-": "", "openkit-20261125-w1-": "", "openkit-20261125-w2-": "", "openkit-20261125-w3-": "", "openkit-": ""}
TWICE = {"sprites-props-hatter-millinery": "hat maker", "sprites-props-milliner-hatter": "hat shop"}
KIND = {"icons": "Icons and interface", "interface": "Icons and interface", "tiles": "Tilesets and backgrounds", "grounds": "Tilesets and backgrounds"}
PALE = {"sanctuary-keeper", "cloister-guard"}   # with a broad rim of pale pink
BAD = {"mimic-chest", "cloister-column", "bridge-sentinel"}   # left out: holes, or a pink rim that does not come off
PURPLE = set("crown victor-wreath dice-bag swashbuckler runestone net-bag halberdier market-vendor road-merchant shadow shadow-beast harpy crystal-cluster apothecary archmage warlock".split())   # really pink or purple

def theme(k):
    for a, b in TWICE.items(): k = k.replace(a, b)
    for a in OUT: k = k.removeprefix(a)
    return re.sub(r"^props |( icons| b1)$", "", re.sub(r" b1$", "", k.replace("-", " "))).strip()

def clean(job):
    """Writes one cut-out. Pink that touches the empty part around the picture is what was left of its backdrop."""
    data, to, cut = job; to.parent.mkdir(parents=True, exist_ok=True)
    if not cut or to.stem in PURPLE: to.write_bytes(data); return to.name, 0, 0
    m = Image.open(io.BytesIO(data)).convert("RGBA"); a = np.array(m); r, g, b, al = (a[..., i].astype(int) for i in range(4))
    pink = (al > 0) & (r > g * 1.6 + 25) & (b > g * 1.35 + 18) & (b > r * .42) & (b < r * 1.25); gone = al == 0; first = gone.sum()
    if first:
        pure = pink & (g < r * .16) & (r > 95)   # further in than an edge only the backdrop itself goes, not a pink feather or gem
        if to.stem in PALE: pure |= (r > g + 30) & (b > g + 8)
        for deep in range(14 if to.stem in PALE else 90):
            near = gone.copy(); near[1:] |= gone[:-1]; near[:-1] |= gone[1:]; near[:, 1:] |= gone[:, :-1]; near[:, :-1] |= gone[:, 1:]; new = near & (pink if deep < 3 else pure) & ~gone
            if not new.any(): break
            gone |= new
    n = int(gone.sum() - first)
    if n: a[gone] = 0; Image.fromarray(a).save(to, optimize=True)
    else: to.write_bytes(data)
    return to.name, n, n / max(1, int((al > 0).sum()))

def drawn(key, word):
    files, z = zipped(REPO); jobs = {}
    for p in sorted(files):
        m = re.fullmatch(r"packs/(openkit-[^/]+)/(?!sheet)(?:[^/]+/)*([^/]+)\.png", p)
        if not m or not word(m[1]): continue
        name = re.sub(r"^(icon|sprite|tile|prop|ui|intwall)-", "", m[2]); name = re.sub(r"^(char|intwall)-", "", name)
        to = f"{theme(m[1])}/{name}.png"; assert to not in jobs, to; jobs[to] = z.read(files[p])
    return jobs, lambda out: notes(files, z, out, REPO, ["README.md", "LICENSE.txt"])

def painted(pick):
    z = zipfile.ZipFile(BIG); jobs = {}
    for p in sorted(z.namelist()):
        to = pick(p)
        if to: assert to not in jobs, to; jobs[to] = z.read(p)
    def texts(out):
        (out / "from the maker").mkdir(); (out / "from the maker" / "LICENSE.txt").write_bytes(z.read("LICENSE.txt"))
    return jobs, texts

def table(kinds):
    def pick(p):
        m = re.fullmatch(r"2d/dnd/(\w+?)-(.+)\.png", p)
        return f"{kinds[m[1]]}/{re.sub(r'-v[0-9]+$', '', m[2])}.png".lstrip("/") if m and m[1] in kinds and m[2] not in BAD else None
    return pick

AGES = [(r"age-units-painted/(cyan|gold|figure)/unit-([^/]+?)-(?:cyan|gold|figure)", lambda m: f"units/{dict(cyan='blue disc', gold='gold disc', figure='no disc')[m[1]]}/{m[2]}"), (r"age-units-painted/disc/unit-([^/]+)", r"units/\1"),
        (r"era-city-ages-painted/(?:prop-eracity-)?([^/]+)", r"cities/\1"), (r"dynasty-portraits-painted(?:-(\w+))?/portrait-dynasty-(?:painted-)?([^/]+)", lambda m: f"portraits/{m[1] or 'medieval'}/{m[2]}"), (r"dynasty-traits-painted/([^/]+)", r"traits/\1"),
        (r"era-tech-(\w+)-icons/icon-eratech-\w+?-([^/]+)", r"inventions/\1/\2"), (r"tiles-relief-terrain/tile-relief-([^/]+)", r"ground/\1"), (r"ui-era-bold/(?:ui-era-)?([^/]+)", r"interface/\1")]
def ages(p):
    for a, b in AGES:
        m = re.fullmatch(r"2d/" + a + r"\.png", p)
        if m: return (b(m) if callable(b) else m.expand(b)) + ".png"

AI = "Made with AI: the maker says it was made with Grok and Grok Imagine"
PINK = "The cut-outs had a thin line of their pink backdrop at the edges; that is gone, except from a few that are purple themselves."
SVG = "The repo also has most of them as .svg files."
NAMES = "Words such as icon, tile or prop in front of the names are gone; the folders say what it is."
CARDS = {
    "icons": ("Open Kit Icons", lambda: drawn("icons", lambda k: "icons" in k), "{n} drawn icons of 256 pixels with a dark outline, in {d} groups: potions, weapons, armor, spells, quests, weather and faces, and whole sets for trades and hobbies such as fishing, beekeeping, pottery, diving and making tea.", "2d icons inventory items skills status quest crafting food weapons armor potions weather rpg outline", [SVG, NAMES]),
    "props": ("Open Kit Props and Creatures", lambda: drawn("props", lambda k: "-sprites-" in k), "{n} drawn sprites of 256 pixels with a dark outline: 16 characters, 16 creatures, vehicles, weapons, furniture and plants, and the insides of about 60 places such as a tavern, a bakery, a wizard tower, a bank, a greenhouse and a train station.", "2d sprites props furniture shop workshop village dungeon farm characters creatures vehicles medieval fantasy outline", [SVG, NAMES]),
    "tiles": ("Open Kit Tiles", lambda: drawn("tiles", lambda k: "-tiles-" in k), "{n} square ground and wall tiles of 256 pixels for {d} kinds of places, such as an autumn orchard, a sewer, a coral reef, a volcano, the moon, a snowy plain, a castle dungeon, roofs and the inside of a house.", "2d tiles tileset ground floor wall roof water dungeon forest desert snow lava space top-down", [SVG, NAMES]),
    "interface": ("Open Kit Interface", lambda: drawn("interface", lambda k: "-ui-" in k), "{n} pieces for menus in wood, parchment and gold: mouse pointers, panels, buttons, checkboxes, bars, item slots for five grades of rarity, badges and frames.", "2d ui interface cursors buttons panels frames slots badges bars rpg fantasy", [SVG, NAMES]),
    "people": ("Open Kit Tabletop Monsters and People", lambda: painted(table({"monster": "monsters", "token": "people"})), "{n} painted pictures for fantasy games on a table or a screen: 146 monsters, from a giant rat to a frost wyvern, and 270 people, from baker to archmage, most of them round like a token.", "2d painted fantasy monsters creatures characters portraits tokens tabletop rpg dragon undead realistic", [PINK]),
    "things": ("Open Kit Tabletop Things", lambda: painted(table({"prop": ""})), "{n} painted things for fantasy games: furniture, workshops, chests, traps, siege weapons, altars, lanterns, market stalls, camps, and strange things from the frozen north, the fairy woods, heaven and hell.", "2d painted fantasy props items furniture traps siege market dungeon tavern tabletop rpg realistic", [PINK]),
    "grounds": ("Open Kit Tabletop Grounds", lambda: painted(table({"tile": ""})), "{n} painted grounds seen from above for battle maps: dungeons, caves, towns, workshops, temples, woods, deserts, ice, swamps, battlefields, ships, heaven and hell.", "2d painted fantasy ground floor battlemap map top-down dungeon town forest desert ice lava tabletop realistic", [PINK, "They are single pictures of different sizes; not all of them repeat without a seam."]),
    "ages": ("Open Kit Ages and Dynasties", lambda: painted(ages), "{n} pictures for a strategy game that goes from tribes over bronze and iron to the Middle Ages: units with and without a colored disc, 12 towns, 32 portraits of ruling families, icons for 32 inventions, ground and a blue and gold interface.", "2d painted strategy 4x civilization history units portraits cities technology icons terrain ui bronze-age medieval", [PINK, "The smaller copies stayed out."]),
}

if __name__ == "__main__":
    for key in sys.argv[2:] or CARDS:
        title, get, about, tags, changes = CARDS[key]; jobs, texts = get(); out = start("grokcodereliant__" + title.lower().replace(" ", "-"))
        with ProcessPoolExecutor(6) as x: done = list(x.map(clean, [(d, out / to, PINK in changes) for to, d in jobs.items()], chunksize=8))
        texts(out); n, d = len(jobs), len({to.rsplit("/", 1)[0] for to in jobs})
        card(out, title=title, maker="GrokCodeReliant", page=PAGE, license="CC0", kind=KIND.get(key, "Characters and items"), about=about.format(n=n, d=d), tags=tags.split(), asks=FREE, ai=AI, changes=changes)
        print(key, n, d, "cleaned", sum(k > 0 for _, k, _ in done), "most", [(a, round(s, 2)) for a, _, s in sorted(done, key=lambda t: -t[2])[:14]])

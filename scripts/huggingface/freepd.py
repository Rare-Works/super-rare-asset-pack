"""Music from freepd.com, which closed in December 2025, from a copy on Hugging Face (huggingface.co/datasets/Youmiel/FreePD-Data).
uv run --with soundfile python -X utf8 scripts/huggingface/freepd.py <copy: music/, pieces.csv> <pieces.json from incompetech.com/music/royalty-free/> <Dance of the Tuba Plum Fairy.mp3 from there>

Kevin MacLeod shares some of these songs on his own site today, where they are CC-BY 4.0. That stricter word counts here, so they are in packs of their own, with his credit line."""
import csv, json, re, shutil, struct, sys
from pathlib import Path
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]; COPY = "https://huggingface.co/datasets/Youmiel/FreePD-Data"; HIS = "https://incompetech.com/music/royalty-free/music.html"
SITE = "https://web.archive.org/web/20251208231549/https://freepd.com/"  # its last copy
KM, BT = "Kevin MacLeod", "Bryan Teoh"
# On their own sites they ask for credit or sell licenses; nobody knows who "Anonymous" is
OUT = {"Alexander Nakarada", "Rafael Krux", "Jason Shaw", "Anonymous"}
FOLDERS = {"Romantic Sentimental": "romantic", "Epic Dramatic": "epic", "Miscellaneaous": "other", "Miscellaneaous Chill": "calm", "Miscellaneaous Classical": "classical", "Miscellaneaous Jazz": "jazz", "Miscellaneaous Country": "country", "Miscellaneaous Rock": "rock", "Underscoring": "background"}
RATES = {3: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], 2: [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160]}; HZ = {3: [44100, 48000, 32000], 2: [22050, 24000, 16000]}


def frame(b, i):
    """How long the piece of an mp3 at i is, in bytes and in seconds; None if there is none."""
    if i + 4 > len(b) or b[i] != 255 or b[i + 1] & 0xE0 != 0xE0: return None
    v, layer, rate, hz = b[i + 1] >> 3 & 3, b[i + 1] >> 1 & 3, b[i + 2] >> 4, b[i + 2] >> 2 & 3
    if v not in RATES or layer != 1 or rate in (0, 15) or hz == 3: return None
    return (144 if v == 3 else 72) * RATES[v][rate] * 1000 // HZ[v][hz] + (b[i + 2] >> 1 & 1), (1152 if v == 3 else 576) / HZ[v][hz]


def sound_only(b):
    """The sound of an mp3 without tags, covers and the empty bytes behind it. -> bytes, seconds"""
    i = 10 + sum((b[6 + k] & 127) << 7 * (3 - k) for k in range(4)) if b[:3] == b"ID3" else 0
    while not ((f := frame(b, i)) and frame(b, i + f[0])): i += 1
    start, seconds = i, 0
    while (f := frame(b, i)) and i + f[0] <= len(b): i += f[0]; seconds += f[1]
    return b[start:i], seconds


def tag(**words):
    """A small ID3 tag, so that a player shows the title and who made it."""
    body = b"".join(k.encode() + struct.pack(">IH", len(t := b"\x01" + v.encode("utf-16")), 0) + t for k, v in words.items()); n = len(body); return b"ID3\x03\0\0" + bytes((n >> 7 * (3 - i)) & 127 for i in range(4)) + body


if __name__ == "__main__":
    K, pieces, fairy = map(Path, sys.argv[1:]); plain = lambda s: re.sub("[^a-z0-9]", "", s.lower()); his = {plain(p["title"]): p for p in json.loads(pieces.read_text("utf-8"))}; files = {f.name: f for f in (K / "music").rglob("*.mp3")}; P = {}
    for d in csv.DictReader((K / "pieces.csv").read_text("utf-8").splitlines(True)):
        name, who = d["Filename"].removesuffix(".mp3"), d["Artist"]
        if d["Filename"] not in files or who in OUT: continue
        assert "publicdomain/zero" in json.loads(d["Schema"].replace("NaN", "null"))["license"], name
        b, seconds = sound_only((fairy if name == fairy.stem else files[d["Filename"]]).read_bytes()); own = his.get(plain(name)) if who == KM else None; assert not own or "by/4.0" in own["license"]
        group = ("kevin-macleod__hour-long-calm-music" if seconds > 3000 else "kevin-macleod__music-with-credit") if own else "kevin-macleod__free-music" if who == KM else "bryan-teoh__free-music" if who == BT else "freepd__music-by-eight-makers"
        where = files[d["Filename"]].parent.name.removesuffix("_mp3").replace("_", " "); folder = FOLDERS.get(where, where.lower()); words = list(dict.fromkeys(w.lower() for k, m in (("Genre", 4), ("Mood", 2)) for n in range(1, m + 1) if float(d[f"{k} {n} Confidence"] or 0) >= 40 for w in [d[f"{k} {n}"]] if w and w.lower() != "neutral"))
        P.setdefault(group, []).append((name, who, folder, b, seconds, words))
    credit = lambda n: f'"{n}" Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0, http://creativecommons.org/licenses/by/4.0/'
    fixes = ["The sound is the site's own, unchanged. Covers and old tags inside the files are gone, and each file says its title and maker.", "songs.json gives the length, style and mood of each song, from the site's own list."]; cut = lambda *n: f"Empty bytes at the end of {len(n)} files are gone; some programs could not open those songs."
    first = "The maker doesn't mention AI; the songs are from a site that began long before AI music makers"; asks = "Credit isn't needed."
    C = {"kevin-macleod__free-music": ("Kevin MacLeod's FreePD Songs", KM, COPY, "{n} songs the composer of Incompetech gave away on his site FreePD, which closed in 2025: funny tunes, horror, epic pieces, jazz, lounge, electronic, world music, medieval dances and calm pieces.", ["comedy", "horror", "epic", "jazz", "electronic", "world", "fantasy", "romantic", "medieval", "silly", "calm", "funk"]),
        "kevin-macleod__music-with-credit": ("Kevin MacLeod's Ragtime, Taverns and Titans", KM, HIS, "{n} songs by the composer of Incompetech: ragtime, tavern music, battles and titans, waltzes for witches and circus folk, calm synths, a tarantella and bluegrass. These need a line of credit.", ["ragtime", "medieval", "tavern", "epic", "battle", "circus", "comedy", "calm", "ambient", "bluegrass", "jazz", "fantasy"]),
        "kevin-macleod__hour-long-calm-music": ("Hour-Long Calm Music", KM, HIS, "{n} very long calm pieces of almost an hour each, for a game that should not repeat itself: winds, waves, a forest and an elf's meditation. These need a line of credit.", ["ambient", "calm", "meditation", "long", "background", "relaxing", "forest", "wind", "sleep", "drone", "nature", "elf"]),
        "bryan-teoh__free-music": ("Bryan Teoh's FreePD Songs", BT, COPY, "{n} songs from the site FreePD, which closed in 2025: battle and hero music, heists, mystery, funk, folk, mall music from the 1980s, waltzes and silly tunes.", ["battle", "epic", "funk", "folk", "jazz", "comedy", "mystery", "western", "heist", "calm", "synthwave", "adventure"]),
        "freepd__music-by-eight-makers": ("Music by Eight Makers", "FreePD", COPY, "{n} songs from the site FreePD, which closed in 2025, by Komiku, Brian Boyko, dogsounds, statusq, Arthur Fordsworthy, Phase Shift, James Anderson and Brett VanDonsel: folk, funk, a concerto, electronic music and steps in the attic.", ["folk", "funk", "classical", "electronic", "horror", "rock", "jazz", "fantasy", "western", "bach", "calm", "waltz"])}
    assert set(C) == set(P), sorted(P)
    for g, (title, maker, page, about, tags) in C.items():
        to = ROOT / "clean" / g; shutil.rmtree(to, ignore_errors=True); to.mkdir(parents=True); by = page == HIS; long = "hour" in g; songs = {}; empty = 0
        for name, who, folder, b, seconds, words in sorted(P[g]):
            ext = "ogg" if long else "mp3"; f = to / ("" if long else folder) / f"{name}.{ext}"; f.parent.mkdir(exist_ok=True)
            if long:
                with sf.SoundFile(files[f"{name}.mp3"]) as i, sf.SoundFile(f, "w", i.samplerate, i.channels, format="OGG", subtype="VORBIS", compression_level=.7) as o: [o.write(x) for x in i.blocks(65536, always_2d=True)]
            else: f.write_bytes(tag(TIT2=name, TPE1=who) + b)
            songs[f.relative_to(to).as_posix()] = {"maker": who, "seconds": round(seconds), "style and mood": words, **({"credit": credit(name)} if by else {})}
        (to / "songs.json").write_text(json.dumps(songs, indent=1, ensure_ascii=False) + "\n", "utf-8"); n = len(songs)
        changes = ["The .mp3 files of 135 MB each are .ogg now and much smaller.", fixes[1]] if long else fixes + (["The maker's whole Dance of the Tuba Plum Fairy. On FreePD it stopped in the middle."] if "with-credit" in g else ["Songs whose maker asks for credit on their own site are not in this pack."])
        card = {"title": title, "maker": maker, "page": page, "license": "CC-BY 4.0" if by else "CC0", "kind": "Music", "about": about.format(n=n), "tags": ["music", *tags], "ai": first, "asks": "Credit is needed. songs.json has the line for each song." if by else asks, "changes": changes}
        card["home"] = "https://incompetech.com/" if maker == KM else SITE
        if by: card["credit"] = "Music by Kevin MacLeod (incompetech.com), licensed under Creative Commons: By Attribution 4.0, http://creativecommons.org/licenses/by/4.0/"
        (to / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); deed = "CC-BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/" if by else "CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/"
        (to / "LICENSE.txt").write_text(f"{title} by {maker}, {deed}\n{page}\n" + ("Changed for games by Rare Works: " + ("saved as .ogg.\n" if long else "covers and old tags taken out of the files.\n") if by else ""), "utf-8"); print(g, n, len(card["about"]), sum(f.stat().st_size for f in to.rglob("*")) >> 20, "MB", round(sum(s["seconds"] for s in songs.values()) / 60), "min")

"""60 looping pieces of game music by Purple Maple (huggingface.co/datasets/AI-Purple-maple/purplemaple-anime-game-bgm): 40 are CC0, 20 need credit.
uv run --with numpy --with soundfile python -X utf8 scripts/huggingface/purplemaple.py <folder with metadata.jsonl, audio/>"""
import json, re, shutil, sys
from pathlib import Path
import numpy as np, soundfile as sf

ROOT = Path(__file__).resolve().parents[2]; PAGE = "https://huggingface.co/datasets/AI-Purple-maple/purplemaple-anime-game-bgm"; CREDIT = "Music by AI王紫楓 (Purple Maple) — https://bgm.ai-purplemaple.com"
FOLDERS = {"jrpg-battle": "battle", "anime-boss": "boss", "mecha-action": "mecha", "cyberpunk-city": "cyberpunk city", "wagakki-fantasy": "japanese fantasy", "fantasy-town": "fantasy town", "vn-daily": "daily life", "vn-emotional": "emotional", "anime-chiptune": "chiptune", "mystery-system": "mystery and menus"}
TAGS = ["music", "loop", "battle", "boss", "jrpg", "anime", "mecha", "cyberpunk", "japanese", "town", "visual novel", "chiptune", "8-bit", "mystery", "menu", "emotional", "piano", "title screen"]


def loop(f):
    """Where the loop starts and how long it is, in samples, as the file itself says."""
    t = {k.upper(): int(v) for k, v in re.findall(rb"(LOOPSTART|LOOPLENGTH)=(\d+)", f.read_bytes()[:65536], re.I)}; return t[b"LOOPSTART"], t[b"LOOPLENGTH"]


if __name__ == "__main__":
    K = Path(sys.argv[1]); R = list(map(json.loads, (K / "metadata.jsonl").read_text("utf-8").splitlines())); assert len(R) == 60; jumps = []
    for g, license, title, about in (("looping-game-music", "CC0-1.0", "Looping Game Music", "{n} pieces of anime game music that loop without a gap: battles, bosses, mecha, neon cities, samurai festivals, fantasy towns, school days, sad scenes, chiptune and mystery. Each comes whole, with its intro, and as the loop alone."),
            ("looping-game-music-with-credit", "CC-BY-4.0", "More Looping Game Music, with Credit", "{n} pieces of anime game music that loop without a gap, two for each of ten moods from battle and boss to town, chiptune and title screen. Each comes whole, with its intro, and as the loop alone. Needs a line of credit.")):
        to = ROOT / "clean" / f"purple-maple__{g}"; shutil.rmtree(to, ignore_errors=True); songs = {}
        for r in R:
            if r["license"] != license: continue
            name = re.sub(r"^pm-\d+-", "", r["track_id"]).replace("-", " "); d = to / FOLDERS[r["pack_id"]]; d.mkdir(parents=True, exist_ok=True); whole, alone = d / f"{name}.ogg", d / f"{name} loop.ogg"; shutil.copyfile(K / r["file_name"], whole); shutil.copyfile(K / r["loop_only_file"], alone)
            at, long = loop(whole); x, rate = sf.read(whole, always_2d=True); y, _ = sf.read(alone, always_2d=True); assert abs(len(y) - long) < 3 and at + long <= len(x) + 3, (name, len(x), len(y), at, long)
            jumps.append((round(float(np.abs(y[0] - y[-1]).max() / (np.abs(np.diff(y, axis=0)).max() + 1e-9)), 2), name)); songs[whole.relative_to(to).as_posix()] = {"seconds": round(len(x) / rate), "loop from": round(at / rate, 3), "loop to": round((at + long) / rate, 3), "beats per minute": r["bpm"], "key": r["musical_key"]}
        n = len(songs); by = license != "CC0-1.0"; (to / "songs.json").write_text(json.dumps(songs, indent=1, ensure_ascii=False) + "\n", "utf-8")
        card = {"title": title, "maker": "Purple Maple", "page": PAGE, "license": "CC-BY 4.0" if by else "CC0", "kind": "Music", "about": about.format(n=n), "tags": TAGS, "ai": "Made with AI: the maker's site says the music was generated with the AI model ACE-Step 1.5, then mastered and made to loop by Purple Maple", "asks": "Credit is needed: use the line above." if by else "Credit isn't needed.",
            "changes": ["The songs are unchanged. They are sorted into folders by mood, and the numbers in the file names are gone.", "songs.json gives the length, speed and key of each song, and where its loop starts and ends, in seconds. RPG Maker reads the loop from the file itself."]}
        if by: card["credit"] = CREDIT
        (to / "pack.json").write_text(json.dumps(card, indent=2, ensure_ascii=False) + "\n", "utf-8"); (to / "LICENSE.txt").write_text(f"{title} by Purple Maple, " + (f"CC-BY 4.0\nhttps://creativecommons.org/licenses/by/4.0/\n{PAGE}\n{CREDIT}\nChanged by Rare Works: only the file names.\n" if by else f"CC0 1.0\nhttps://creativecommons.org/publicdomain/zero/1.0/\n{PAGE}\n"), "utf-8"); print(g, n, len(card["about"]), sorted(songs)[:4])
    print("biggest jump where a loop starts again, against the biggest step inside:", sorted(jumps)[-6:])

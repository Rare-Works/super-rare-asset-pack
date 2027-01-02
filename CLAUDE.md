# Review rules
This repo is free game art. The art is in the release zips, so a pull request that adds packs shows only text: `catalog.json` (one line per pack, with every file name), `CREDITS.md`, `CHANGES.md`, `README.md`, pictures in `more/`, and the scripts that cleaned the files.

Check each new line of `catalog.json` against its own `files`, and report:
- `about` names something that no file shows, leaves out a large part of the pack, or gives a number that doesn't match. Also text that reads like an advert: it should say what is there, in plain words.
- `tags` that don't fit the files, or an obvious word people would search for that is missing. At most 20.
- `kind` that doesn't fit: 3D models, Characters and items, Tilesets and backgrounds, Icons and interface, Textures and skies, Effects, Music, Sounds and voices, Fonts.
- `license` other than "CC0", "CC-BY 4.0" or "CC-BY 3.0" (older work, such as game-icons.net; both ask for the same: credit). A CC-BY pack needs a `credit` line, and `asks` must say that credit is needed.
- `ai` that claims more than the maker said. No statement from the maker means "The maker doesn't mention AI".
- File names that point to a known game, film, brand or company logo, to previews, banners and screenshots, or that say nothing.
- Counts in `README.md` that don't match the catalog. An icon that is there as `.svg` and `.png` counts once.

Fine as it is, don't report: names of real guns and tools, file names kept as the maker wrote them, long lines in `catalog.json`, and the same picture twice in a row of frames. `CHANGES.md`, `CREDITS.md` and `catalog.json` are written by `scripts/build.py`: ask for a fix in the script or the pack's card, not in them. The rules for people who send art are in `CONTRIBUTING.md`.

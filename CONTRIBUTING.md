# Contributing

Thanks for helping. There are three ways: [send a link to your art](https://github.com/Rare-Works/super-rare-asset-pack/issues/new?template=pack.yml), open a pull request with a pack, or [report a file that is broken](https://github.com/Rare-Works/super-rare-asset-pack/issues/new?template=broken.yml).

These rules aren't there to be strict. Most of them come from what we ran into while cleaning the first packs: models that were invisible in a game, empty files, a spare hamburger bun hidden in ten files, and hundreds of files that no game can load.

## 1. It has to be yours to give
- **You made it**, or everyone who did agrees. Don't send someone else's pack, also not when it is CC0: ask them to send it, or send us the link and we'll look at their page.
- **License: CC0 or CC-BY 4.0.** Is your art out under CC-BY 3.0 already? That is fine too. Nothing with NC (non-commercial), SA (share-alike) or ND (no changes), and no terms of your own such as "don't share again".
- **Nothing in it from others that can't be passed on.** Mixamo animations are the usual one: you may use them in a game, not share them as files. The same goes for paid textures, sound libraries and fonts.
- **Nothing from a known game, film or brand**, also not redrawn: no characters, logos or names.
- **Made with AI?** That's fine, but say so in `pack.json`. People can choose to leave it out.
- **We take your word for it.** When you say "No AI", we believe you and tell everyone so in your name. If it turns out that something you told us about your pack isn't true, we send you an email, and you have 30 days to correct it. If it isn't corrected by then, the pack is taken out until it is corrected in full. Give us an email address we can reach you at; without one, we write under your submission. Art that turns out to be someone else's doesn't get the 30 days: it comes out right away.
- You can't take back a license from people who have the files already. We do take your pack out when you ask.

## 2. One folder, one pack
```
packs/yourname__forest-props/
  pack.json
  trees/oak-tree.glb
  trees/pine-tree.glb
  rocks/rock-mossy.glb
  from the maker/readme.txt      (only if you want to say something)
```
The folder is called `yourname__name-of-the-pack`: small letters, digits and dashes, with two underscores between. `LICENSE.txt`, the credits and the zips are written by our script, so leave them out.

## 3. Say what it is
`pack.json` is what people find your pack by:
```json
{
  "title": "Forest Props",
  "maker": "Your Name",
  "page": "https://yourname.itch.io/forest-props",
  "license": "CC-BY 4.0",
  "kind": "3D models",
  "about": "24 low poly trees, rocks, logs and mushrooms for a forest.",
  "tags": ["3d", "low-poly", "forest", "tree", "rock", "nature"],
  "ai": "No generative AI"
}
```
| Field | What goes in it |
|---|---|
| `title` | The name of the pack |
| `maker` | Your name as it should stand in a game's credits. It is public |
| `page` | Where people find you: the pack's page, your site or your profile |
| `license` | `CC0`, `CC-BY 4.0` or `CC-BY 3.0` |
| `kind` | `3D models`, `Characters and items`, `Tilesets and backgrounds`, `Icons and interface`, `Textures and skies`, `Effects`, `Music`, `Sounds and voices` or `Fonts` |
| `about` | One or two sentences, 15 to 300 characters: **what is in it, how many, which style.** "24 low poly trees, rocks and logs" is found. "My best pack yet!!" isn't |
| `tags` | Up to 20 words people would type, in small letters: the style, the view (`top-down`, `side-scroller`), the size (`16x16`), the things in it |
| `credit` | Not needed. The credit line you want in a game, in your own words. Without it we write title, maker and page |
| `asks` | Not needed. A wish your license doesn't demand: `Please don't use these voices to train AI.` It goes into the pack's LICENSE.txt |
| `home` | Not needed. Your own page, for CREDITS.md, when `page` is on somebody else's site |
| `ai` | `No generative AI`, or what AI was used for: `Textures made with AI`, `Sounds made with AI` |

## 4. Names decide whether it is found
People and agents search with plain words, and read the names of your files and folders.

| Do | Not |
|---|---|
| `wooden-barrel-broken.png` | `brl_02_fin.png` |
| `golem-stone.glb` | `golemstone.glb` |
| `knight/knight-walk-down-1.png` | `new folder/2.png` |
| `button-red.png` | `untitled.png`, `Layer 3 copy.png` |

Animations need names too: `walk`, `attack`, `die`, not `Armature|Take 001`.

## 5. Only files a game loads
| What | Send | Because |
|---|---|---|
| Models | `.glb`, one thing in each file | One file that every engine reads. `.fbx` and `.obj` lose their pictures on the way |
| Pictures | `.png`, `.jpg` or `.webp`; `.svg` for icons; `.hdr` for the light of a sky | |
| Sprite sheets | `.png`, and if you have it the frame list as `.json` with the same name | |
| Sounds | `.wav` for short sounds, `.ogg` for whole songs; one sound in each file | `.mp3` only if you have nothing else |
| Fonts | `.ttf` or `.otf` | |

**Leave out:**
- **Working files:** `.blend`, `.max`, `.c4d`, `.psd`, `.aseprite`, `.kra`, `.flp`, `.als` and the like. Keep them on your own page if you want to share them.
- **The same thing twice:** a model as `.glb` and `.fbx`, a sound as `.wav` and `.ogg`, a picture that is inside the model already, the old version beside the new one, or a scene with everything in it next to the pieces.
- **Leftovers:** `.DS_Store`, `__MACOSX`, `Thumbs.db`, `desktop.ini`, `.meta`, `.import`, Unity, Godot and Unreal projects.
- **Things that show off the pack:** previews, banners, screenshots, mockups, ads, thank-you notes, links to your shop. They belong on your page, and we link to it. Notes about the art itself go in a folder called `from the maker`.
- **Archives and programs:** no `.zip`, `.rar`, `.exe`, scripts or web links.

## 6. It has to work
**Models**
- The pictures are inside the `.glb`. If the file needs another file, it breaks when someone moves it.
- One scene in the file, with only the model in it. Hidden objects and second scenes get loaded along.
- You can see it. A material whose alpha is 0 looks fine in some programs and is invisible in a game.
- Leaves, fences and hair are cut out (`Alpha Clip` or `MASK`), not blended. Otherwise the far leaves are drawn in front of the near ones. Real glass can be blended.
- It stands on the ground, upright, with its middle at 0, 0, and in metres: a door is about 2 high, not 200.
- Hats, hair and tools that move along are weighted to a bone, like the body.
- Export without Draco or Meshopt compression.

**Pictures**
- A real see-through background. No pink or white one, and no checkerboard.
- Pixel art at its real size, not made 2 or 4 times bigger.
- Every frame of a sheet has the same size, without words, lines or your logo on it.
- 8192 pixels at most on the longest side. No empty pictures.

**Sounds**
- No silence at the start, no clipping. If it loops, say `loop` in the name.

**Sizes:** 50 MB for a file, and please under 200 MB for a pack.

## 7. Check it yourself
```sh
pip install pillow numpy
python scripts/check.py packs/yourname__forest-props
```
Lines with `FIX` have to be solved. Lines with `LOOK` are for a person to judge. The same check runs by itself on your pull request.

It can't see everything: whether you made it, whether it looks right, or whether the scale is right. **A person looks at every pack** before it goes in, opens the models and listens to the sounds. If something is missing, we say what, and we're glad to help you fix it.

## The pull request
- One pack in each pull request, and nothing else in it.
- No Git LFS: the files have to be in the repo itself.
- Already have a pack here and made it better? Change the files, and say in `changes` in `pack.json` what is new.

## When we change something
We may fix small things: a wrong name, a missing picture, a leftover file. We write it in `changes`, and it shows in [CHANGES.md](CHANGES.md). We don't redraw your art.

## For whoever merges
1. Look at the maker's page. Is the license there the same as in `pack.json`? Is it really their account?
2. Look at the art: every model, a good part of the pictures, some of the sounds. Read the texts in `from the maker`.
3. After the merge: `uv run --with game-assets python -X utf8 scripts/build.py`. It writes the `LICENSE.txt` files, the catalog, the credits and the zips. Commit, and put the zip in a new release.
4. Many or big packs? The repo is nearly as big as GitHub wants it to be. Keep their files out of it: put the packs in `clean/`, draw their picture with `scripts/look.py`, and run `scripts/build.py --release <new tag> clean/<pack> ...`. Only the description, the license and the picture go into [more](more), and the art goes into the release.
5. For every release: `uv run --with game-assets python -X utf8 scripts/tool_list.py` (game-assets 0.104 or newer), and put `dist/tool.json.gz` in the release beside the zips. game-assets reads it there, so new packs are found without an update of the tool. A release without it hides the newest packs from everybody who uses the tool.

[scripts/itch](scripts/itch) holds what cleaned the packs from itch.io (the four `more` files: the 18 of v1.4.0), and [scripts/godot](scripts/godot) what turned 43 packs of Godot's Asset Store into plain files: first `blend.py` in Blender, then `clean.py`. [scripts/spritefetch](scripts/spritefetch) sorted the pieces from Spritefetch, each with its own credit in `pieces`. [scripts/gameart2d](scripts/gameart2d) cut the button sheets of GameArt2D into single pictures. [scripts/github](scripts/github) took what makers share on GitHub: `clean.py` for v1.7.0, `collect.py` for v1.8.0. Its folder `rostock` gave 750 street models English names and put whole lamps together. `kenney.py` and `psy.py` are for v1.13.0. `meta.py` and `openkit.py` are for v1.15.0, and `duelyst.py`, `duelyst_painted.py` and `mixed.py` for v1.16.0. `khronos.py`, `vector_art.py` and `piano.py` (in `scripts/itch`) are for v1.17.0, `polygonal_mind.py` for v1.18.0, `vcsl.py` for v1.19.0 and `scandi.py` and `sfxatlas.py` (in `scripts/huggingface`) for v1.20.0, `nachat.py` for v1.21.0, `worldfish.py` (in `scripts/huggingface`) for v1.22.0, and `freepd.py` and `purplemaple.py` (there too) for v1.23.0. `screaming_brain.py` (in `scripts/itch`) is for the 62 packs of v1.33.0. You don't need them for a new pack. `pirate_nation` fetched, renamed and resized the models of v1.14.0; its `files.txt` names each file by its hash in the maker's repo.

Be kind to each other: [the code of conduct](CODE_OF_CONDUCT.md) is short.

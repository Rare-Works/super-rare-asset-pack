# super-rare-asset-pack

Free game art, cleaned up and ready to drop into a game: 90 packs by 71 makers, with 1,244 models, over 3,600 pictures and over 900 sounds. Everything is **CC0** or **CC-BY 4.0**, so you can use it in any game, also one you sell.

![One piece each from 64 of the packs: characters, monsters, houses, trees, cars, food, icons, tiles and textures.](docs/cover.jpg)

The art was made by the people in [CREDITS.md](CREDITS.md), not by us. They gave it away on their own pages. We checked each license, took out what a game can't use, repaired what was broken, and wrote down [what we changed](CHANGES.md).

## Get the art
**One pack:** find it in [CREDITS.md](CREDITS.md), and take its zip from the [latest release](https://github.com/Rare-Works/super-rare-asset-pack/releases/latest). The zip has the name of the pack's folder.

**One file:** open the pack's folder in [packs](packs) and download it.

**Let your AI agent do it:** this repo is made to be read by [game-assets](https://github.com/Rare-Works/game-assets), our free tool that lets Claude, Codex, Cursor and others search game art, show it to you and put it in your game with the credits written down.

**In your own program:** [catalog.json](catalog.json) lists every pack and file, with triangles, size and animations of models, pixels of pictures, and seconds of sounds.

## What you may do with it
| License | Use it, change it, sell your game | Credit |
|---|---|---|
| [CC0](LICENSES/CC0-1.0.txt) | Yes | Not needed |
| [CC-BY 4.0](LICENSES/CC-BY-4.0.txt) | Yes | Needed: name the maker in your game |

Each pack has its own license. It is in the pack's `LICENSE.txt`, with the credit line to copy. There is no single license for the whole repo, because the art isn't ours: only its maker can say what may be done with it. The scripts and texts by us are under the [MIT license](LICENSES/MIT.txt). The [LICENSE](LICENSE) file says it in full.

## What we promise
- **Every maker is named and linked**, also when the license doesn't ask for it.
- **Every change is written down**, pack by pack, in [CHANGES.md](CHANGES.md).
- **Nothing is hidden.** The scripts that cleaned the packs are in [scripts](scripts), and the check every pack has to pass is [one file](scripts/check.py).
- **AI is said out loud.** Each `pack.json` says whether AI was used, in the maker's own words. The makers of the first 90 packs all state that no generative AI was used. We go by what they say; we can't look over their shoulder.
- **Out means out.** Your work, and you don't want it here? Write to alan@rare-works.com or [open an issue](https://github.com/Rare-Works/super-rare-asset-pack/issues/new?template=remove.yml), and we take it out. You don't have to say why.

## What it isn't
- Not one style. These are packs by many people, and they don't all match. Packs by the same maker do best together.
- Not the newest version for ever. A maker may have added to a pack since. Each pack links to its own page: look there, and tip the makers whose work you use.
- Not proof against mistakes. We read the page of every pack and the texts inside it, and left packs out where the two didn't agree. Found one we got wrong? [Tell us](https://github.com/Rare-Works/super-rare-asset-pack/issues/new?template=broken.yml).

## Add your own art
Yes, please. You keep your rights, your name goes on it, and it is found by everyone who uses the tool.

- **The easy way:** [send us the link](https://github.com/Rare-Works/super-rare-asset-pack/issues/new?template=pack.yml). No code, no Git.
- **The quick way:** a pull request with your pack in a folder of its own. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules and a check you can run yourself.

The rules in short:

| Send | Don't send |
|---|---|
| Art you made, under CC0 or CC-BY 4.0 | Someone else's art, or a license with NC, SA or ND |
| Models as `.glb`, with their pictures inside | `.blend`, `.fbx`, `.obj`, or pictures lying beside the model |
| Pictures as `.png`, sounds as `.wav` or `.ogg` | `.psd`, `.aseprite`, `.gif`, `.zip`, project files of an engine |
| Names that say what it is: `wooden-barrel.glb` | `untitled2.glb`, `final_NEW.glb` |
| A line that says what is in the pack | Previews, banners, ads and links to your shop |

## Support the project
This is free and stays free. If it saved you some time, you can [buy us a coffee](https://buymeacoffee.com/rareworks). None of the tips are used for personal gain: they go to testing and to the services we use. The makers get nothing from it, so if you like a pack, tip its maker on their own page first. A star or a bug report helps just as much.

[Join us on Discord](https://discord.gg/wACuQ84bZr). Show what you're making, or ask.

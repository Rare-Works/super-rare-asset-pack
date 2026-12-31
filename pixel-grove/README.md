# Pixel Grove

[Pixel Grove](https://github.com/goemon-labs/pixel-grove) by [goemon-labs](https://github.com/goemon-labs) is a collection of 30,000 animated pixel sprites: 6,000 subjects, each in 5 styles. Its maker publishes them as JavaScript that draws them. This folder holds the same sprites as plain PNG sheets, for programs that want a picture and not code.

**All of the art is Goemon's.** We only drew it into files. See everything, and copy or download it, in [the maker's own catalog](https://goemon-labs.github.io/pixel-grove/).

## What is here

- `sheets/<style>/<name>.png`: one sheet for each sprite. Styles: `16bit`, `8bit`, `hi`, `mono`, `iso`.
- `list.json`: every sprite with its name in English, its category, and for each style the frame size (`w`, `h`), the number of frames and the SHA-256 of the file.
- `render/`: the programs that made the sheets.

Frames go from left to right, 12 to a row, then on to the next row. Play them at 12 a second. All the frames of a sheet are one loop.

## How they were made

The drawing code ran once, in a headless browser, inside a frame that can't load or send anything. Each sprite was drawn for up to a few hundred frames, and the shortest run that repeats became its sheet. One sprite, `evolution_button` in `mono`, never repeats and is left out: 29,999 sheets. The PNGs hold only the colors they use; every pixel is the same as what the code drew.

Made from commit `b7d638b137163b42a16da3ccf7abc97b45161e80`.

## License

[CC0 1.0](../LICENSES/CC0-1.0.txt), like the original: free for any use, no credit needed. The maker says the sprites were made with AI (Codex), so say so where a store asks.

Not affiliated with goemon-labs. Made for [game-assets](https://github.com/Rare-Works/game-assets), a free tool that finds and places game art.

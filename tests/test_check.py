"""The check has to find what went wrong in the first packs. Run: python -m unittest discover -s tests"""
import json, struct, sys, tempfile, unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check import check  # noqa: E402

GOOD = {"title": "Props", "maker": "Me", "page": "https://me.itch.io/props", "license": "CC0", "kind": "3D models", "about": "Two low poly barrels.", "tags": ["barrel"], "ai": "No generative AI"}


def glb(**more):
    doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}], "meshes": [{"primitives": []}]} | more
    text = json.dumps(doc).encode(); text += b" " * (-len(text) % 4)
    return b"glTF" + struct.pack("<III", 2, 20 + len(text), len(text)) + b"JSON" + text


def sky(w=16, h=8, color=(128, 64, 32, 130)):
    """An .hdr of one color: each line holds red, green, blue and the exponent as runs."""
    line = bytes((2, 2, w >> 8, w & 255)) + b"".join(bytes((128 + w, c)) for c in color)
    return b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n" % (h, w) + line * h


class Check(unittest.TestCase):
    def found(self, files, name="me__props", **about):
        with tempfile.TemporaryDirectory() as d:
            pack = Path(d) / name; pack.mkdir()
            (pack / "pack.json").write_text(json.dumps(GOOD | about), "utf-8")
            for f, data in files.items():
                (pack / f).parent.mkdir(parents=True, exist_ok=True)
                data.save(pack / f) if isinstance(data, Image.Image) else (pack / f).write_bytes(data)
            fix, look = check(pack)
            return "\n".join(fix), "\n".join(look)

    def test_a_sky(self):
        import hdr
        self.assertEqual(self.found({"meadow_1k.hdr": sky()}), ("", "")); self.assertEqual(hdr.size(sky()), (16, 8))
        self.assertEqual([float(x) for x in hdr.light(sky())[3, 5]], [2.0, 1.0, 0.5])
        self.assertIn("is cut off", self.found({"meadow.hdr": sky()[:-9]})[0])
        self.assertIn("twice as wide", self.found({"meadow.hdr": sky(h=16)})[0])
        flat = b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 2 +X 4\n" + bytes((128, 64, 32, 130)) * 8   # not packed
        self.assertEqual(self.found({"meadow.hdr": flat}), ("", "")); self.assertEqual([float(x) for x in hdr.light(flat)[1, 3]], [2.0, 1.0, 0.5])
        self.assertIn("cut off", self.found({"meadow.hdr": flat[:-1]})[0])
        self.assertIn("is empty", self.found({"meadow.hdr": sky(8, 0).replace(b"+X 8", b"+X 0")})[0])
        self.assertIn("8192 is the most", self.found({"meadow.hdr": b"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 8192 +X 16384\n"})[0])
        self.assertIn("not a real .hdr", self.found({"meadow.hdr": b"PNG"})[0])

    def test_a_good_pack(self):
        self.assertEqual(self.found({"barrel.glb": glb(), "icon.png": Image.new("RGBA", (8, 8), "red"), "from the maker/readme.txt": b"For commercial and non-commercial games."}), ("", ""))

    def test_both_versions_of_the_credit_license(self):
        for v in ("CC-BY 4.0", "CC-BY 3.0"): self.assertEqual(self.found({"barrel.glb": glb()}, license=v), ("", ""))

    def test_a_word_inside_a_name_is_fine(self):
        self.assertEqual(self.found({"social housing blocks.glb": glb()}), ("", ""))

    def test_files_that_do_not_belong(self):
        for f, why in {"barrel.blend": "working file", "barrel.fbx": "as one .glb", "all.zip": "unpack", "a.png.meta": "game engine", "run.exe": "programs", "preview.png": "own page", "socials_01.png": "own page", "social-media-banner.png": "own page", "social_media01.png": "own page", "Previews/a.png": "own page",
                       "untitled 2.png": "name that says", "walk/2.png": "name that says", "__MACOSX/a.png": "left behind", ".DS_Store": "left behind", "readme.txt": "from the maker"}.items():
            with self.subTest(f): self.assertIn(why, self.found({"barrel.glb": glb(), f: Image.new("RGB", (4, 4)) if f.endswith(".png") else b"x"})[0])

    def test_models_that_do_not_work(self):
        for doc, why in [({"scenes": [{"nodes": [0]}, {}]}, "2 scenes"), ({"nodes": [{}]}, "shows nothing"), ({"images": [{"uri": "wood.png"}]}, "needs other files"),
                         ({"materials": [{"pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 0]}}]}, "invisible"), ({"animations": [{"name": "mixamo.com"}]}, "Mixamo"), ({"animations": [{"name": "Armature|Take 001"}]}, "name of its move"),
                         ({"extensionsRequired": ["KHR_draco_mesh_compression"]}, "without compression")]:
            with self.subTest(why): self.assertIn(why, self.found({"barrel.glb": glb(**doc)})[0])
        self.assertIn("not a whole", self.found({"barrel.glb": glb()[:-4]})[0])

    def test_pictures_and_sounds(self):
        self.assertIn("see-through", self.found({"axe.png": Image.new("RGBA", (4, 4))})[0])
        self.assertIn("can't be opened", self.found({"axe.png": b"no picture"})[0])
        self.assertIn("not a real .wav", self.found({"a.wav": b"no sound"})[0])
        self.assertIn("two formats", self.found({"ogg/click.ogg": b"OggS", "mp3/click.mp3": b"ID3"})[0])

    def test_the_notes_are_a_list(self):
        self.assertIn("changes has to be a list", self.found({"barrel.glb": glb()}, changes="Turned into glb.")[0])
        self.assertEqual(self.found({"barrel.glb": glb()}, changes=["Turned into glb."])[0], "")

    def test_what_it_says_about_itself(self):
        for about, why in [({"license": "CC BY-NC 4.0"}, "license"), ({"about": "Nice!"}, "15 to 300"), ({"tags": ["Barrel"]}, "small letters"), ({"page": "me.itch.io"}, "https"), ({"ai": ""}, "ai is missing"), ({"kind": "Stuff"}, "kind")]:
            with self.subTest(why): self.assertIn(why, self.found({"barrel.glb": glb()}, **about)[0])
        self.assertIn("maker__pack", self.found({"barrel.glb": glb()}, name="My Pack")[0])
        self.assertIn("does it go with", self.found({"barrel.glb": glb(), "from the maker/terms.txt": b"You may not redistribute this pack."})[1])
        self.assertIn("does it go with", self.found({"barrel.glb": glb(), "from the maker/terms.txt": b"License: CC BY-SA 4.0"})[1])


if __name__ == "__main__":
    unittest.main()

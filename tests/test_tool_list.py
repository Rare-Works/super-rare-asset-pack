"""The list for game-assets has to say what a pack holds. Run: python -m unittest discover -s tests"""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from tool_list import rest  # noqa: E402

ROW = {"id": "me__props", "kind": "Characters and items", "tags": ["pixel-art", "top-down"], "license": "CC0", "ai": "No generative AI", "files": {}}


class Rest(unittest.TestCase):
    def test_ai(self):
        for said, made in (("No generative AI", False), ("Made without AI, says the maker", False), ("The maker doesn't mention AI", False), ("The maker doesn't mention AI; the songs are from a site that began long before AI music makers", False),
                           ("The maker says the meshes and pictures aren't AI-generated: their own code builds them in Blender, and that code was written with AI help", True),
                           ("Made with AI: the maker says it was made with Grok", True), ("The maker's page says: AI assisted, graphics", True)):
            self.assertEqual(rest(ROW | {"ai": said})[0].get("made") == "AI", made, said)

    def test_what_is_known(self):
        files = {"pack.json": {"size": 1}, "from the maker/readme.txt": {"size": 1}, "models/hero.glb": {"size": 9, "triangles": 300, "box": [[0, 0, 0], [1, 2, 0.5]], "bones": 20, "clips": ["walk", "run"]},
                 "sheet/hero.png": {"size": 5, "pixels": [64, 16], "by": "Ann", "from": "https://ann.example", "credit": "Hero by Ann", "frames": {"frame_width": 16, "frame_height": 16, "animations": [{"name": "walk", "frames": [0, 1, 2, 3], "fps": 8}]}}}
        about, paths = rest(ROW | {"files": files, "license": "CC-BY 3.0", "credit": "Music: Ann - Song Name"})
        self.assertEqual(paths, {"models/hero.glb", "sheet/hero.png"})
        self.assertEqual((about["look"], about["view"], about["credit"], about["credit_line"]), ("pixel", "topdown", "CC-BY-3.0", "Music: Ann - {title}"))
        self.assertEqual(about["models"], {"models/hero": [300, [1, 2, 0.5]]})
        self.assertEqual(about["facts"], {"models/hero": "rigged, clips: walk, run", "sheet/hero.png": "frames of 16x16: walk 4 at 8 a second"})
        self.assertEqual(about["pieces"], {"sheet/hero.png": ["Ann", "https://ann.example", "Hero by Ann"]})

    def test_a_sky_in_two_sizes_is_one(self):
        about, _ = rest(ROW | {"files": {"dawn_2k.hdr": {"size": 2}, "dawn_1k.hdr": {"size": 1}, "dusk_4k.hdr": {"size": 4}}})
        self.assertEqual(about["sizes"], {"dawn_1k.hdr": {"1k": "dawn_1k.hdr", "2k": "dawn_2k.hdr"}})


if __name__ == "__main__":
    unittest.main()

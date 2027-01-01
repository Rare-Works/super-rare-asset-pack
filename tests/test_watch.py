"""What the check for updated packs reads from a page, and what it calls a change."""
import urllib.error
import sys, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import watch  # noqa: E402

PAGE = """<body data-host="itch.io" data-page_name="view_game"><div class="formatted_description user_formatted"><p>Two cats.</p><p>{words}</p></div>
<div class="more_information_toggle"></div><table><tbody><tr><td>Asset license</td><td><a href="x">{license}</a></td></tr><tr><td>Content</td><td><a href="y">No generative AI was used</a></td></tr></tbody></table>
<div class="upload"><div class="upload_name"><strong class="name" title="Cats.zip">Cats.zip</strong> <span class="file_size"><span>{size}</span></span></div></div></body>"""


def page(words="Have fun &amp; play.", license="CC0", size="72 kB"):
    text = PAGE.format(words=words, license=license, size=size)
    with mock.patch("urllib.request.urlopen") as get:
        get.return_value.__enter__.return_value.read.return_value = text.encode()
        return watch.read("https://me.itch.io/cats")


class Watch(unittest.TestCase):
    def test_reads_the_page(self):
        self.assertEqual(page(), {"files": {"Cats.zip": "72 kB"}, "license": "CC0", "ai": "No generative AI was used", "terms": []})

    def test_reads_godots_store(self):
        text = '{"last_updated": "2026-08-06T12:24:12", "license_type": "CC0 1.0 Universal", "uses_ai": false, "uses_ai_reason": "", "body_html": "<h2>License</h2><p>No credit required.</p><p>Two cats.</p>"}'
        with mock.patch("urllib.request.urlopen") as get:
            get.return_value.__enter__.return_value.read.return_value = text.encode()
            self.assertEqual(watch.read("https://store.godotengine.org/asset/me/cats/"), {"files": {"last change": "2026-08-06"}, "license": "CC0 1.0 Universal", "ai": "no AI", "terms": ["License", "No credit required"]})
            self.assertEqual(get.call_args[0][0].full_url, "https://store.godotengine.org/api/v1/assets/me/cats/")

    def test_reads_a_makers_own_site(self):
        text = '<p>All songs: <a href="https://creativecommons.org/licenses/by/4.0/">CC-BY</a>.</p><a href="./My%20Songs/01%20It\'s%20Late.mp3">play</a><a href="./all.zip">get</a>'
        with mock.patch("urllib.request.urlopen") as get:
            get.return_value.__enter__.return_value.read.return_value = text.encode()
            self.assertEqual(watch.read("https://ann.com/music/"), {"files": {"01 It's Late.mp3": "linked", "all.zip": "linked"}, "license": "creativecommons.org/licenses/by/4.0", "ai": "", "terms": []})
            get.return_value.__enter__.return_value.read.return_value = b"<p>Hello</p>"
            self.assertRaises(ValueError, watch.read, "https://ann.com/music/")

    def test_reads_hugging_face(self):
        with mock.patch("watch.page_at", side_effect=['{"lastModified": "2026-11-19T15:10:34.000Z", "tags": ["3d", "license:cc-by-4.0"]}', "Chairs.\n\nPlease credit Ann."]) as get:
            self.assertEqual(watch.read("https://huggingface.co/datasets/ann/chairs"), {"files": {"last change": "2026-11-19"}, "license": "cc-by-4.0", "ai": "", "terms": ["Please credit Ann"]})
            self.assertEqual([c[0][0] for c in get.call_args_list], ["https://huggingface.co/api/datasets/ann/chairs", "https://huggingface.co/datasets/ann/chairs/raw/main/README.md"])

    def test_reads_open_hdri(self):
        watch.openhdri.cache_clear()
        with mock.patch("urllib.request.urlopen") as get:
            get.return_value.__enter__.return_value.read.side_effect = [b"<p>All maps are CC0, redistribution is allowed.</p>", b'<a href="/h/egg-hill">x</a><a href="/h/old-mill">y</a>']
            for _ in range(2): self.assertEqual(watch.read("https://openhdri.org/"), {"files": {"egg-hill": "linked", "old-mill": "linked"}, "license": "CC0", "ai": "", "terms": ["All maps are CC0, redistribution is allowed"]})
            self.assertEqual(get.call_count, 2)
        watch.openhdri.cache_clear()

    def test_reads_nachats_list(self):
        kit = '{"items": {"koi": {"name": {"en": "Koi"}, "files": [{"path": "fish/koi.glb", "size": 2048}, {"path": "fish/koi_head.webp", "size": 9000}]}}}'
        with mock.patch("watch.page_at", side_effect=[kit, "CC0 1.0 Universal", "CC0 1.0 Universal"]):
            self.assertEqual(watch.read("https://cda-social.github.io/aquarium/models-gallery.html"), {"files": {"koi": "2 kB"}, "license": "CC0 1.0", "ai": "", "terms": []})
        with mock.patch("watch.page_at", side_effect=[kit, "CC0 1.0 Universal", "All rights reserved"]):
            self.assertEqual(watch.read("https://cda-social.github.io/aquarium/models-gallery.html")["license"], "no longer CC0 1.0")
        with mock.patch("watch.page_at", side_effect=[kit, "CC0 1.0 Universal", ""]):
            self.assertEqual(watch.read("https://cda-social.github.io/aquarium/models-gallery.html")["license"], "a license file is gone")

    def test_reads_incompetech(self):
        by = "https://creativecommons.org/licenses/by/4.0/"; songs = lambda **l: __import__("json").dumps([{"title": t.replace("_", " "), "license": x} for t, x in l.items()])
        def ask(answer):
            with mock.patch("watch.page_at", return_value=answer): return watch.read("https://incompetech.com/music/royalty-free/music.html", ["calm/Night Vigil.mp3", "Still Pickin.ogg", "songs.json"])
        old = ask(songs(Night_Vigil=by, Still_Pickin=by)); self.assertEqual(old["license"], by)
        self.assertEqual(watch.differs(old, ask(songs(Night_Vigil=by, Still_Pickin=by, Someone_Elses="ask me"))), [])  # not one of ours
        self.assertIn(f"file changed: Still Pickin, {by} is now ask me", watch.differs(old, ask(songs(Night_Vigil=by, Still_Pickin="ask me"))))
        self.assertEqual(watch.differs(old, ask(songs(Night_Vigil=by))), ["file taken away: Still Pickin"])
        self.assertRaises(ValueError, ask, songs(Someone_Elses=by))

    def test_a_missing_page(self):
        gone = urllib.error.HTTPError("https://a.com/README.md", 404, "Not Found", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=gone):
            self.assertEqual(watch.page_at("https://a.com/README.md", ""), ""); self.assertRaises(urllib.error.HTTPError, watch.page_at, "https://a.com/README.md")

    def test_reads_quaternius(self):
        page = b'<div class="infoitem">Models<div class="text-right">6</div></div><a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a><button onclick="window.open(\'https://drive.google.com/drive/folders/1Qf-x?usp=sharing\')">'
        with mock.patch("urllib.request.urlopen") as get:
            get.return_value.__enter__.return_value.read.return_value = page
            self.assertEqual(watch.read("https://quaternius.com/packs/ships.html"), {"files": {"Google Drive folder 1Qf-x": "linked", "models": "6"}, "license": "creativecommons.org/publicdomain/zero/1.0", "ai": "", "terms": []})

    def test_nothing_new(self):
        self.assertEqual(watch.differs(page(), page(words="Other words.")), [])

    def test_a_changed_file_license_and_terms(self):
        found = "\n".join(watch.differs(page(), page("This can't be resold.", "All rights reserved", "90 kB")))
        self.assertIn("file changed: Cats.zip, 72 kB is now 90 kB", found)
        self.assertIn('LICENSE changed: "CC0" is now "All rights reserved"', found)
        self.assertIn("NEW TERMS: \"This can't be resold\"", found)

    def test_a_new_file_and_a_page_that_is_gone(self):
        old = page(); new = old | {"files": {"Cats 2.zip": "80 kB"}}
        self.assertEqual(watch.differs(old, new), ["new file: Cats 2.zip (80 kB)", "file taken away: Cats.zip"])
        self.assertEqual(watch.differs(old, {"gone": "the page is gone (404)"}), ["the page is gone (404)"])

    def test_textures(self):
        ours = watch.json.loads((watch.ROOT / "textures" / "textures.json").read_text("utf-8")); names = [*ours["textures"], *ours["left_out"]]
        def says(names, words):
            with mock.patch("urllib.request.urlopen") as get:
                get.return_value.__enter__.return_value.read.return_value = "".join([f'<a href="/textures/{n}">x</a>' for n in names] + [f"<p>{words}</p>"]).encode()
                return watch.textures()
        self.assertEqual(says(names, ours["said"]), [])
        self.assertEqual(says([*names[1:], "lava-01"], "All rights reserved"), ["new texture: lava-01", f"texture taken away: {names[0]}", "LICENSE changed: the page no longer says what it said"])

    def test_spritefetch(self):
        def piece(i): return {"by": "Ann", "via": f"https://spritefetch.com/assets/asset_{i}/v/1/"}
        packs = {"many__sprites": {"pieces": {f"{i}.png": piece(i) for i in "abcd"}}, "me__cats": {}}
        answers = [{"assets": [{"id": "asset_a", "version": 1}, {"id": "asset_b", "version": 1}, {"id": "asset_d", "version": 2}]},
                   {"results": [{"id": "asset_a"}], "next_cursor": "x="}, {"results": [{"id": "asset_d"}], "next_cursor": None}]
        with mock.patch("urllib.request.urlopen") as get, mock.patch("time.sleep"):
            get.return_value.__enter__.return_value.read.side_effect = [watch.json.dumps(a).encode() for a in answers]
            found = watch.spritefetch(packs)
            self.assertIn("cursor=x%3D", get.call_args[0][0].full_url)
        self.assertIn("within a week", found.pop(0))
        self.assertEqual([f.split(" https")[0] for f in found], ["TAKE OUT many__sprites/b.png: no longer listed as CC0", "TAKE OUT many__sprites/c.png: no longer public at Spritefetch", "new version of many__sprites/d.png"])
        self.assertEqual(watch.spritefetch({"me__cats": {}}), [])

    def test_another_page_is_not_taken_for_a_pack(self):
        with mock.patch("urllib.request.urlopen") as get, self.assertRaises(ValueError):
            get.return_value.__enter__.return_value.read.return_value = b"<body>Are you a robot?</body>"
            watch.read("https://me.itch.io/cats")


if __name__ == "__main__": unittest.main()

#!/usr/bin/env python3
# Tests for the cleanui branch of skills/scene-flow/scripts/build.py and add-sfx.py. One fixture project is
# built with tests/theme-fixture.sh; each case copies it, breaks one input in cues.json, and runs build.py.
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = None
FIXTURE_RUN = None
FIXTURE16 = None
FIXTURE16_RUN = None
TMP = None


def setUpModule():
    global FIXTURE, FIXTURE_RUN, FIXTURE16, FIXTURE16_RUN, TMP
    TMP = tempfile.mkdtemp(prefix="cleanui-build-test-")
    FIXTURE_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), TMP, "--theme", "cleanui"],
                                 capture_output=True, text=True)
    FIXTURE = os.path.join(TMP, "demo")
    FIXTURE16_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), os.path.join(TMP, "16x9"),
                                    "--theme", "cleanui", "--format", "16x9"], capture_output=True, text=True)
    FIXTURE16 = os.path.join(TMP, "16x9", "demo")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class CleanuiBuild(unittest.TestCase):
    def project(self):
        self.assertEqual(FIXTURE_RUN.returncode, 0, "theme-fixture.sh --theme cleanui failed: " + FIXTURE_RUN.stderr[-400:])
        d = tempfile.mkdtemp(dir=TMP)
        shutil.rmtree(d)
        shutil.copytree(FIXTURE, d, ignore=shutil.ignore_patterns("snapshots"))
        return d

    def run_in(self, d, script):
        return subprocess.run([sys.executable, os.path.join("scripts", script)], cwd=d, capture_output=True, text=True,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def edit_look(self, d, change):
        p = os.path.join(d, "look.json")
        with open(p, encoding="utf-8") as f:
            look = json.load(f)
        change(look)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(look, f, ensure_ascii=False)

    def edit_cues(self, d, change):
        p = os.path.join(d, "cues.json")
        data = json.load(open(p, encoding="utf-8"))
        change(data)
        json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False)

    def rejects(self, d, detail):
        r = self.run_in(d, "build.py")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("cues.json", r.stderr)
        self.assertIn(detail, r.stderr)

    def test_valid_build_writes_seams_and_cues(self):
        d = self.project()
        r = self.run_in(d, "build.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        ledger = json.load(open(os.path.join(d, "ledger.json"), encoding="utf-8"))
        seams = {s["id"]: s for s in ledger["seams"]}
        self.assertEqual(len(seams), 8)
        # swoosh only on hard cuts (cut); never on slides or fades
        self.assertTrue(seams["hook->ch1"]["swoosh"])
        self.assertTrue(seams["draft->ch2"]["swoosh"])
        self.assertTrue(seams["check->pick"]["swoosh"])
        self.assertTrue(seams["ask->ec"]["swoosh"])
        for slide in ("ch1->draft", "pick->done", "done->ask"):
            self.assertFalse(seams[slide]["swoosh"], slide)
            self.assertNotIn("type", seams[slide], slide)
        self.assertFalse(seams["ch2->check"]["swoosh"])
        self.assertEqual(seams["ch2->check"]["type"], "hard")
        self.assertEqual(seams["ch2->check"]["technique"], "dissolve")
        self.assertEqual(seams["check->pick"]["type"], "hard")
        self.assertEqual(seams["ask->ec"]["type"], "hard")
        self.assertEqual(len(ledger["cues"]), 8)
        self.assertTrue(all(c["sound"] in ("pop", "laser", "click") for c in ledger["cues"]))

    def test_build_is_deterministic(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        first = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(first, open(os.path.join(d, "index.html"), encoding="utf-8").read())

    def test_rejects_beat_outside_its_scene(self):
        d = self.project()
        # ch1-mascot is a beat of ch1 (sentence 3); a word from sentence 1 falls in hook, not ch1
        self.edit_cues(d, lambda c: c["beats"].update({"ch1-mascot": {"sentence": 1, "word": "làm"}}))
        self.rejects(d, "beat outside its scene")

    def test_rejects_scenes_out_of_order(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["scenes"][2].update({"at": {"sentence": 2, "word": "Mỗi"}}))
        self.rejects(d, "scenes not in order")

    def test_rejects_unknown_sound(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["sfx"].append({"beat": "ch1-mascot", "sound": "whoosh"}))
        self.rejects(d, "each sfx needs beat")

    def test_rejects_anchor_word_not_in_sentence(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["beats"].update({"ask-send": {"sentence": 9, "word": "zzz"}}))
        self.rejects(d, "anchor not found")

    def test_rejects_scene_id_ec(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["scenes"][1].update({"id": "ec"}))
        self.rejects(d, "invalid scene id")

    def test_rejects_removed_open_seam(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["scenes"][1].update({"in": "open"}))
        self.rejects(d, "invalid in")

    def test_rejects_unknown_caption_band(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["scenes"][6].update({"band": "low"}))
        self.rejects(d, "band must be one of")

    def test_page_has_one_tail_pin_and_caption_container(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(self.run_in(d, "karaoke.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertEqual(page.count('id="kara"'), 1)
        self.assertEqual(page.count("tl.set({}, {}, 38.85);"), 1)
        self.assertNotIn("@@", page)

    def add_media(self, d, name="talk.mp4", **media):
        """A media scene 'talk' between pick and done, on "phần" in sentence 7, after every pick beat."""
        f = os.path.join(d, "assets", "video", name)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        src = "testsrc2=s=640x360:r=30:d=8" if name.endswith(".mp4") else "testsrc2=s=640x360"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-frames:v", "240" if name.endswith(".mp4") else "1",
                        "-pix_fmt", "yuv420p", f], check=True)
        digest = hashlib.sha256(open(f, "rb").read()).hexdigest()
        row = {"id": "talk", "in": "slide", "at": {"sentence": 7, "word": "phần"},
               "media": dict({"file": "assets/video/" + name, "sha256": digest}, **media)}
        self.edit_cues(d, lambda c: c["scenes"].insert(6, row))
        p = os.path.join(d, "parts", "scenes.part")
        text = open(p, encoding="utf-8").read().replace(
            '      <div class="scene clip" id="sc-ec"',
            '      <div class="scene" id="sc-talk">\n        <div class="wrap" id="w-talk">@@media:talk@@</div>\n      </div>\n\n'
            '      <div class="scene clip" id="sc-ec"', 1)
        open(p, "w", encoding="utf-8").write(text)

    def test_media_video_card(self):
        d = self.project()
        self.add_media(d, **{"from": 1})
        r = self.run_in(d, "build.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        ledger = json.load(open(os.path.join(d, "ledger.json"), encoding="utf-8"))
        cut = {s["id"]: s["cut"] for s in ledger["seams"]}
        start, end = cut["pick->talk"], cut["talk->done"]
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn('<video id="m-talk" class="clip media" data-start="%.2f" data-duration="%.2f" data-media-start="1.00" '
                      'data-track-index="2" src="assets/video/talk.mp4" muted playsinline></video>' % (start, end - start), page)
        self.assertIn('var MEDIA = [["#m-talk",%s]];' % start, page)
        self.assertIn("[%s,980]" % start, page)  # a media scene defaults to the mid band
        self.assertNotIn("@@", page)

    def test_media_image_card(self):
        d = self.project()
        self.add_media(d, name="still.png")
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn('<img id="m-talk" class="media" src="assets/video/still.png" alt="">', page)

    def test_no_media_leaves_an_empty_list(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertIn("var MEDIA = [];", open(os.path.join(d, "index.html"), encoding="utf-8").read())

    def test_rejects_media_hash_mismatch(self):
        d = self.project()
        self.add_media(d, sha256="0" * 64)
        self.rejects(d, "media hash mismatch")

    def test_rejects_media_too_short(self):
        d = self.project()
        self.add_media(d, **{"from": 7.5})
        self.rejects(d, "media too short")

    def test_rejects_media_on_top_band(self):
        d = self.project()
        self.add_media(d)
        self.edit_cues(d, lambda c: c["scenes"][6].update({"band": "top"}))
        self.rejects(d, "needs band mid")

    def test_rejects_from_on_media_image(self):
        d = self.project()
        self.add_media(d, name="still.png", **{"from": 1})
        self.rejects(d, "remove from")

    def test_rejects_media_without_slot(self):
        d = self.project()
        self.add_media(d)
        p = os.path.join(d, "parts", "scenes.part")
        open(p, "w", encoding="utf-8").write(open(p, encoding="utf-8").read().replace("@@media:talk@@", ""))
        self.rejects(d, "missing media slot")

    def test_dark_look_reaches_index_and_captions(self):
        d = self.project()

        def dark(look):
            look["palette"].update(paper="#141617", surface="#1E2124", ink="#EDEDED", **{"on-ink": "paper"})
            look["background"].update(kind="grid", color="#2F3439")
        self.edit_look(d, dark)
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(self.run_in(d, "karaoke.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn("--paper:#141617;", page)
        self.assertIn("--surface:#1E2124;", page)
        self.assertIn("--on-ink:#141617;", page)
        self.assertIn("--bg-color:#2F3439;", page)
        self.assertIn("#bg { background-image:linear-gradient(var(--bg-color) 1px", page)
        self.assertIn('color: "#EDEDED"', page)  # caption.lit = ink, read by karaoke.py

    def test_page_pattern_follows_background_kind(self):
        rules = {"dots": "radial-gradient(circle, var(--bg-color) 3px",
                 "grid": "linear-gradient(var(--bg-color) 1px",
                 "gradient": "background:linear-gradient(180deg, var(--bg-color), var(--bg-to));",
                 "plain": "background:var(--bg-color);"}
        for kind, rule in rules.items():
            with self.subTest(kind=kind):
                d = self.project()
                self.edit_look(d, lambda look: look["background"].update(kind=kind))
                self.assertEqual(self.run_in(d, "build.py").returncode, 0)
                self.assertIn(rule, open(os.path.join(d, "index.html"), encoding="utf-8").read())

    def test_rejects_unknown_background_kind(self):
        d = self.project()
        self.edit_look(d, lambda look: look["background"].update(kind="stripes"))
        r = self.run_in(d, "build.py")
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("look.json background.kind", r.stderr)


class CleanuiBuild16x9(unittest.TestCase):
    run_in = CleanuiBuild.run_in
    edit_cues = CleanuiBuild.edit_cues
    rejects = CleanuiBuild.rejects

    def project(self):
        self.assertEqual(FIXTURE16_RUN.returncode, 0,
                         "theme-fixture.sh --theme cleanui --format 16x9 failed: " + FIXTURE16_RUN.stderr[-400:])
        d = tempfile.mkdtemp(dir=TMP)
        shutil.rmtree(d)
        shutil.copytree(FIXTURE16, d, ignore=shutil.ignore_patterns("snapshots"))
        return d

    def test_page_is_1920x1080_with_plain_subtitles(self):
        d = self.project()
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn('data-width="1920" data-height="1080"', page)
        self.assertIn(open(os.path.join(d, "parts", "layout.css"), encoding="utf-8").read().strip(), page)
        self.assertIn("var BANDS = [];", page)
        self.assertIn('class="kin"', page)
        self.assertNotIn('class="kw"', page)
        self.assertNotIn("@@", page)

    def test_rejects_band(self):
        d = self.project()
        self.edit_cues(d, lambda c: c["scenes"][6].update({"band": "mid"}))
        self.rejects(d, "remove band")


if __name__ == "__main__":
    unittest.main()

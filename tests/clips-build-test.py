#!/usr/bin/env python3
# Tests for the clips theme: build.py's cues.json branch shared with cleanui, its checks of each scene's clip
# (file, sha256, length), and its banned-API scan of the timeline. One fixture project is built with
# tests/theme-fixture.sh, which makes a test-pattern clip per scene; each case copies it.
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
    TMP = tempfile.mkdtemp(prefix="clips-build-test-")
    FIXTURE_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), TMP, "--theme", "clips"],
                                 capture_output=True, text=True)
    FIXTURE = os.path.join(TMP, "demo")
    FIXTURE16_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), os.path.join(TMP, "16x9"),
                                    "--theme", "clips", "--format", "16x9"], capture_output=True, text=True)
    FIXTURE16 = os.path.join(TMP, "16x9", "demo")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class ClipsBuild(unittest.TestCase):
    def project(self):
        self.assertEqual(FIXTURE_RUN.returncode, 0, "theme-fixture.sh --theme clips failed: " + FIXTURE_RUN.stderr[-400:])
        d = tempfile.mkdtemp(dir=TMP)
        shutil.rmtree(d)
        shutil.copytree(FIXTURE, d, ignore=shutil.ignore_patterns("snapshots"))
        return d

    def run_in(self, d, script):
        return subprocess.run([sys.executable, os.path.join("scripts", script)], cwd=d, capture_output=True, text=True,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def edit_cues(self, d, change):
        p = os.path.join(d, "cues.json")
        data = json.load(open(p, encoding="utf-8"))
        change(data)
        json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False)

    def clip(self, data, sid):
        return next(s for s in data["scenes"] if s["id"] == sid)["clip"]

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
        self.assertEqual(list(seams), ["fold->fix", "fix->toss", "toss->throw", "throw->ec"])
        self.assertTrue(seams["fold->fix"]["swoosh"])
        self.assertFalse(seams["fix->toss"]["swoosh"])
        self.assertEqual(seams["toss->throw"]["technique"], "dissolve")
        self.assertEqual([c["sound"] for c in ledger["cues"]], ["click"])

    def test_build_is_deterministic(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        first = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(first, open(os.path.join(d, "index.html"), encoding="utf-8").read())

    def test_rejects_clip_hash_mismatch(self):
        d = self.project()
        self.edit_cues(d, lambda c: self.clip(c, "fix").update({"sha256": "0" * 64}))
        self.rejects(d, "clip hash mismatch")

    def test_rejects_clip_too_short(self):
        d = self.project()
        # the test clips last 8 s; toss lasts 6.4 s, so it cannot start 7.5 s into its clip
        self.edit_cues(d, lambda c: self.clip(c, "toss").update({"from": 7.5}))
        self.rejects(d, "clip too short")

    def test_rejects_missing_clip(self):
        d = self.project()
        os.remove(os.path.join(d, "assets", "video", "throw.mp4"))
        self.rejects(d, "missing clip")

    def test_rejects_real_time_api_in_timeline(self):
        d = self.project()
        p = os.path.join(d, "parts", "timeline.js")
        text = open(p, encoding="utf-8").read().replace("var SLIDES", "var r = Math.random();\n      var SLIDES", 1)
        open(p, "w", encoding="utf-8").write(text)
        self.rejects(d, "banned API")

    def test_callouts_render_on_their_beat(self):
        d = self.project()
        self.edit_cues(d, lambda c: c.update({"callouts": [
            {"beat": "fix-crease", "text": "Nếp & gấp", "x": 540, "y": 1100, "arrow": "down", "hold": 1.5},
            {"beat": "fix-crease", "text": "Hai", "x": 300, "y": 900}]}))
        r = self.run_in(d, "build.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn('<div class="co" id="co0" style="left:540px;top:1100px;"><div class="co-pill co-down">Nếp &amp; gấp</div></div>', page)
        self.assertIn('<div class="co" id="co1" style="left:300px;top:900px;"><div class="co-pill">Hai</div></div>', page)
        # the fix-crease beat is at 5.5 s; without hold the second callout lasts until toss starts
        toss = dict((s["id"].split("->")[1], s["cut"]) for s in json.load(open(os.path.join(d, "ledger.json")))["seams"])["toss"]
        self.assertIn('var CALLOUTS = [["#co0",5.5,7.0],["#co1",5.5,%s]];' % toss, page)
        self.assertNotIn("@@", page)

    def test_no_callouts_leaves_an_empty_layer(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn('<div id="callouts" data-layout-allow-overlap="true"></div>', page)
        self.assertIn("var CALLOUTS = [];", page)

    def test_rejects_callout_unknown_beat(self):
        d = self.project()
        self.edit_cues(d, lambda c: c.update({"callouts": [{"beat": "fix-nope", "text": "x", "x": 540, "y": 900}]}))
        self.rejects(d, "unknown beat")

    def test_rejects_callout_past_its_scene(self):
        d = self.project()
        self.edit_cues(d, lambda c: c.update({"callouts": [{"beat": "fix-crease", "text": "x", "x": 540, "y": 900, "hold": 30}]}))
        self.rejects(d, "callout outside its scene")

    def test_rejects_callout_bad_arrow(self):
        d = self.project()
        self.edit_cues(d, lambda c: c.update({"callouts": [{"beat": "fix-crease", "text": "x", "x": 540, "y": 900, "arrow": "in"}]}))
        self.rejects(d, "invalid callout")

    def test_end_card_text_on_canvas_falls_back_to_ink(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertIn("--on-canvas:#FFFFFF;", page)
        self.assertIn("width:936px; color:var(--on-canvas);", page)   # the brand
        self.assertIn("width:912px; color:var(--on-canvas);", page)   # the slogan
        p = os.path.join(d, "look.json")
        data = json.load(open(p, encoding="utf-8"))
        data["palette"].update({"canvas": "#F4EFE6", "on-canvas": "#1A2B4C"})
        json.dump(data, open(p, "w", encoding="utf-8"))
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertIn("--on-canvas:#1A2B4C;", open(os.path.join(d, "index.html"), encoding="utf-8").read())

    def test_audit_sync_says_nothing_to_audit(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        align = {"sentences": [{"oldA": 0.3, "oldB": 4.0, "newA": 0.3, "newB": 4.0, "text": "x"}]}
        json.dump(align, open(os.path.join(d, "vo-alignment.json"), "w", encoding="utf-8"))
        r = self.run_in(d, "audit-sync.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(r.stdout.strip().splitlines()), 1, r.stdout)
        self.assertIn("nothing to audit", r.stdout)

    def test_page_has_one_tail_pin_and_muted_clips(self):
        d = self.project()
        self.edit_cues(d, lambda c: self.clip(c, "toss").update({"from": 1.25}))
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(self.run_in(d, "karaoke.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertEqual(page.count('id="kara"'), 1)
        self.assertEqual(page.count("tl.set({}, {}, 20.05);"), 1)
        self.assertEqual(page.count("<video "), 4)
        self.assertEqual(page.count(" muted playsinline></video>"), 4)
        self.assertIn('data-media-start="1.25" data-track-index="1" src="assets/video/toss.mp4"', page)
        self.assertNotIn("@@", page)


class ClipsBuild16x9(unittest.TestCase):
    run_in = ClipsBuild.run_in
    edit_cues = ClipsBuild.edit_cues
    rejects = ClipsBuild.rejects

    def project(self):
        self.assertEqual(FIXTURE16_RUN.returncode, 0,
                         "theme-fixture.sh --theme clips --format 16x9 failed: " + FIXTURE16_RUN.stderr[-400:])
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

    def test_callout_bounds_follow_the_frame(self):
        d = self.project()
        self.edit_cues(d, lambda c: c.update({"callouts": [{"beat": "fix-crease", "text": "x", "x": 1800, "y": 900}]}))
        r = self.run_in(d, "build.py")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.edit_cues(d, lambda c: c.update({"callouts": [{"beat": "fix-crease", "text": "x", "x": 540, "y": 1500}]}))
        self.rejects(d, "y must be a pixel position from 0 to 1080")


if __name__ == "__main__":
    unittest.main()

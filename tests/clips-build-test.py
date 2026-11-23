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
TMP = None


def setUpModule():
    global FIXTURE, FIXTURE_RUN, TMP
    TMP = tempfile.mkdtemp(prefix="clips-build-test-")
    FIXTURE_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), TMP, "--theme", "clips"],
                                 capture_output=True, text=True)
    FIXTURE = os.path.join(TMP, "demo")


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


if __name__ == "__main__":
    unittest.main()

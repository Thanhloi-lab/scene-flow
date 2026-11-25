#!/usr/bin/env python3
# Tests for the stickman theme: build.py's cues.json branch shared with cleanui, its banned-API scan of the kit and
# timeline, and the kit's drawings. One fixture project is built with tests/theme-fixture.sh; each case copies it.
import json
import os
import re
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
    TMP = tempfile.mkdtemp(prefix="stickman-build-test-")
    FIXTURE_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), TMP, "--theme", "stickman"],
                                 capture_output=True, text=True)
    FIXTURE = os.path.join(TMP, "demo")
    FIXTURE16_RUN = subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), os.path.join(TMP, "16x9"),
                                    "--theme", "stickman", "--format", "16x9"], capture_output=True, text=True)
    FIXTURE16 = os.path.join(TMP, "16x9", "demo")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class StickmanBuild(unittest.TestCase):
    def project(self):
        self.assertEqual(FIXTURE_RUN.returncode, 0, "theme-fixture.sh --theme stickman failed: " + FIXTURE_RUN.stderr[-400:])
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
        self.assertEqual(list(seams), ["hook->eyes", "eyes->reach", "reach->dog", "dog->calm", "calm->ec"])
        self.assertTrue(seams["hook->eyes"]["swoosh"])
        self.assertFalse(seams["eyes->reach"]["swoosh"])
        self.assertEqual(seams["reach->dog"]["technique"], "dissolve")
        self.assertEqual(len(ledger["cues"]), 4)
        self.assertTrue(all(c["sound"] == "pop" for c in ledger["cues"]))

    def test_build_is_deterministic(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        first = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(first, open(os.path.join(d, "index.html"), encoding="utf-8").read())

    def test_rejects_beat_outside_its_scene(self):
        d = self.project()
        # dog-land is a beat of dog (sentence 4); a word from sentence 1 falls in hook
        self.edit_cues(d, lambda c: c["beats"].update({"dog-land": {"sentence": 1, "word": "cầm"}}))
        self.rejects(d, "beat outside its scene")

    def test_rejects_real_time_api_in_timeline(self):
        d = self.project()
        p = os.path.join(d, "parts", "timeline.js")
        text = open(p, encoding="utf-8").read().replace("SK.fill(document);", "SK.fill(document); var r = Math.random();")
        open(p, "w", encoding="utf-8").write(text)
        self.rejects(d, "banned API")

    def test_page_has_one_tail_pin_kit_and_caption_container(self):
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        self.assertEqual(self.run_in(d, "karaoke.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        self.assertEqual(page.count('id="kara"'), 1)
        self.assertEqual(page.count("tl.set({}, {}, 24.85);"), 1)
        self.assertEqual(page.count('<script src="assets/stickman/kit.js"></script>'), 1)
        self.assertTrue(os.path.isfile(os.path.join(d, "assets", "stickman", "kit.js")))
        self.assertTrue(os.path.isfile(os.path.join(d, "assets", "stickman", "LICENSE")))
        self.assertNotIn("@@", page)

    def test_every_art_slot_draws_and_keeps_its_aspect(self):
        # each data-art slot in the page names a kit drawing, and its CSS box has the drawing's aspect ratio
        d = self.project()
        self.assertEqual(self.run_in(d, "build.py").returncode, 0)
        page = open(os.path.join(d, "index.html"), encoding="utf-8").read()
        slots = re.findall(r'data-art="(\w+)" data-opts=\'([^\']*)\'[^>]*width:(\d+)px; height:(\d+)px;', page)
        self.assertEqual(len(slots), 12)
        script = ("global.window={};require(process.argv[1]);const out=JSON.parse(process.argv[2]).map(([a,o])=>{"
                  "const S=window.SK,d=S.drawings;const f={phone:o=>d.phone(o.lit!==false),cup:o=>d.cup(o.filled!==false),"
                  "hand:o=>d.hand(!!o.short),eyes:o=>d.eyes(o.look||0),figure:S.figure,dog:S.dog,lapPose:S.lapPose}[a];"
                  "const b=f(JSON.parse(o)).bounds;return b.width/b.height});console.log(JSON.stringify(out))")
        r = subprocess.run(["node", "-e", script, os.path.join(d, "assets", "stickman", "kit.js"),
                            json.dumps([[a, o] for a, o, _, _ in slots])], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for (art, _, w, h), aspect in zip(slots, json.loads(r.stdout)):
            self.assertAlmostEqual(int(w) / int(h), aspect, delta=0.01, msg=art)


class StickmanBuild16x9(unittest.TestCase):
    run_in = StickmanBuild.run_in
    test_every_art_slot_draws_and_keeps_its_aspect = StickmanBuild.test_every_art_slot_draws_and_keeps_its_aspect

    def project(self):
        self.assertEqual(FIXTURE16_RUN.returncode, 0,
                         "theme-fixture.sh --theme stickman --format 16x9 failed: " + FIXTURE16_RUN.stderr[-400:])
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


if __name__ == "__main__":
    unittest.main()

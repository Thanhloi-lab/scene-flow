#!/usr/bin/env python3
# Tests for the toon3d branch of skills/scene-flow/scripts/build.py. One fixture project is built with
# tests/theme-fixture.sh; each case copies it, breaks one input, and runs build.py in the copy.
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
FIXTURE16 = None
TMP = None


def setUpModule():
    global FIXTURE, FIXTURE16, TMP
    TMP = tempfile.mkdtemp(prefix="toon3d-build-test-")
    subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), TMP, "--theme", "toon3d"],
                   check=True, stdout=subprocess.DEVNULL)
    FIXTURE = os.path.join(TMP, "demo")
    subprocess.run(["bash", os.path.join(ROOT, "tests", "theme-fixture.sh"), os.path.join(TMP, "16x9"), "--theme", "toon3d",
                    "--format", "16x9"], check=True, stdout=subprocess.DEVNULL)
    FIXTURE16 = os.path.join(TMP, "16x9", "demo")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class Toon3dBuild(unittest.TestCase):
    def project(self):
        d = tempfile.mkdtemp(dir=TMP)
        shutil.rmtree(d)
        shutil.copytree(FIXTURE, d, ignore=shutil.ignore_patterns("snapshots"))
        return d

    def build(self, d):
        return subprocess.run([sys.executable, "scripts/build.py"], cwd=d, capture_output=True, text=True,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def edit_data(self, d, change):
        p = os.path.join(d, "vignettes.json")
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        change(data)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)

    def edit_vignettes(self, d, change):
        self.edit_data(d, lambda data: change(data["vignettes"]))

    def rejects(self, d, problem, detail):
        r = self.build(d)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("vignettes.json " + problem, r.stderr)
        self.assertIn(detail, r.stderr)

    def test_valid_build_prints_table_ledger_and_light(self):
        d = self.project()
        r = self.build(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("toon3d vignette table:", r.stdout)
        kinds = dict(re.findall(r"^  (\w+)\s+\| (\w+)\s+\|", r.stdout, re.M))
        kinds.pop("vignette")   # the header row
        self.assertEqual(kinds, {"open": "move", "food": "move", "evap": "move", "pipe": "move", "squeeze": "cut",
                                 "condense": "move", "capillary": "move", "loop": "light", "end": "move"})
        with open(os.path.join(d, "ledger.json"), encoding="utf-8") as f:
            ledger = json.load(f)
        self.assertEqual([s["id"] for s in ledger["seams"]], ["toon->ec"])
        self.assertEqual(ledger["vignettes"][3]["in"], {"kind": "move", "dur": 0.8, "occlude": True})
        # a swoosh on the one hard cut; pops at least POP_GAP apart, the dropped one is printed
        cut = ledger["vignettes"][4]["t"]
        self.assertEqual([c["t"] for c in ledger["cues"] if c["sound"] == "swoosh"], [cut])
        pops = [c["t"] for c in ledger["cues"] if c["sound"] == "pop"]
        self.assertTrue(all(b - a >= 3.0 for a, b in zip(pops, pops[1:])), pops)
        self.assertIn("sfx: pop at", r.stdout)
        # the light state carries over: loop ramps day -> night, end stays at night
        with open(os.path.join(d, "index.html"), encoding="utf-8") as f:
            page = f.read()
        self.assertIn('"id":"loop"', page)
        self.assertRegex(page, r'"id":"loop".*?"light":\{"from":\{"time":"day","dim":1\.0\},"to":\{"time":"night"')
        self.assertRegex(page, r'"id":"end".*?"light":\{"from":\{"time":"night"')

    def test_invalid_transitions(self):
        def first_not_open(vs):
            vs[0]["in"] = {"kind": "move"}

        def open_later(vs):
            vs[1]["in"] = {"kind": "move", "open": True}

        cases = {
            "must be one of cut, move, light": lambda vs: vs[1].update({"in": {"kind": "fly"}}),
            "has unknown fields": lambda vs: vs[1].update({"in": {"kind": "cut", "dur": 0.3}}),
            "in.dur must be between 0.43 and 1.37": lambda vs: vs[1].update({"in": {"kind": "move", "dur": 2.0}}),
            "in.ease must be inOut or stop": lambda vs: vs[1].update({"in": {"kind": "move", "ease": "linear"}}),
            "in.occlude must be": lambda vs: vs[1].update({"in": {"kind": "move", "occlude": "orange"}}),
            "in.to must be one of day, dusk, night": lambda vs: vs[1].update({"in": {"kind": "light", "to": "noon"}}),
            "needs to (day, dusk or night) or dim": lambda vs: vs[1].update({"in": {"kind": "light"}}),
            "in.dim must be between 0.3 and 1.0": lambda vs: vs[1].update({"in": {"kind": "light", "dim": 0.1}}),
            "is the first vignette": first_not_open,
            "only the first vignette opens": open_later,
        }
        for detail, change in cases.items():
            with self.subTest(detail=detail):
                d = self.project()
                self.edit_vignettes(d, change)
                self.rejects(d, "invalid transition", detail)

    def test_invalid_start_light(self):
        d = self.project()
        self.edit_data(d, lambda data: data.update(light="noon"))
        self.rejects(d, "invalid light", "day, dusk, night")

    def test_invalid_sfx(self):
        for sfx in ([{"beat": "store", "sound": "ding"}], [{"beat": "nope", "sound": "pop"}], {"beat": "store"}):
            with self.subTest(sfx=sfx):
                d = self.project()
                self.edit_vignettes(d, lambda vs: vs[1].update(sfx=sfx))
                self.rejects(d, "invalid sfx", "'food'")

    def test_transition_too_long(self):
        d = self.project()

        def short_open(vs):
            vs[0].update({"in": {"kind": "move", "open": True, "dur": 3.0}, "beats": {}, "sfx": []})
            vs[1]["anchor"] = {"sentence": 1, "word": "nó"}
        self.edit_vignettes(d, short_open)
        self.rejects(d, "transition too long", "'open'")

    def test_missing_module(self):
        d = self.project()
        os.remove(os.path.join(d, "vignettes", "pipe.js"))
        self.rejects(d, "missing vignette module", "pipe")

    def test_banned_api(self):
        targets = (os.path.join("vignettes", "pipe.js"), os.path.join("vignettes", "fridge", "fridge.js"),
                   os.path.join("assets", "toon3d", "kit", "fx.js"))
        for path in targets:
            for code in ("const x = Math['random']();", "// Date.now() would make frames depend on wall time",
                         "requestAnimationFrame(update);"):
                with self.subTest(path=path, code=code):
                    d = self.project()
                    with open(os.path.join(d, path), "a", encoding="utf-8") as f:
                        f.write("\n" + code + "\n")
                    self.rejects(d, "banned API", path)

    def test_rejects_bad_look_colour(self):
        d = self.project()
        p = os.path.join(d, "look.json")
        with open(p, encoding="utf-8") as f:
            look = json.load(f)
        look["palette"]["accent"] = "red"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(look, f)
        r = self.build(d)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn("look.json palette.accent", r.stderr)



class Toon3dBuild16x9(unittest.TestCase):
    def test_page_is_1920x1080_with_plain_subtitles(self):
        with open(os.path.join(FIXTURE16, "index.html"), encoding="utf-8") as f:
            page = f.read()
        with open(os.path.join(FIXTURE16, "parts", "layout.css"), encoding="utf-8") as f:
            layout = f.read().strip()
        self.assertIn('data-width="1920" data-height="1080"', page)
        self.assertIn('<canvas id="toon3d-canvas" width="1920" height="1080"', page)
        self.assertIn("const WIDTH = 1920;\n        const HEIGHT = 1080;", page)
        self.assertIn(layout, page)
        self.assertIn('class="kin"', page)
        self.assertNotIn('class="kw"', page)
        self.assertNotIn("@@", page)


if __name__ == "__main__":
    unittest.main()

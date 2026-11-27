# Start a new video project from the skill: the template (parts/, package.json, hyperframes.json,
# SCRIPT.md), the pipeline scripts, and the house assets (sound effects, music bed,
# fonts, brand marks) — everything the series uses, in the places the scripts expect.
#
# usage:
#   python "<skill>/scripts/new-project.py" <project-folder> [--name "Video title"] [--voice "<recording>"] --theme neon3d|toon3d|cleanui|stickman|clips [--format 9x16|16x9]
#
# --format picks the frame: 9x16 (1080x1920, the default) or 16x9 (1920x1080). A 16x9 project also takes the files in
# template/themes/<theme>/16x9/, which replace the theme's files of the same name; parts/layout.css holds the 16:9 layout.
#
# Then, from inside the project folder, follow SKILL.md (voice first): put the script in SCRIPT.md,
# one sentence per line, and run the alignment chain. Nothing here overwrites an existing file unless
# --force is given, except .skills-dir, which is rewritten on every run.
import argparse
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# the voice-first pipeline (and the voice-last helpers) that every project carries in scripts/
PIPELINE = [
    "colab.py", "prep-voice.py", "tts.py", "asr.py", "plan-beats.py", "align-asr.py", "syl-times.py", "fix-syl.py", "silences.py",
    "karaoke.py", "add-sfx.py", "build.py", "look.py", "make.sh", "make-media.py", "cdp.mjs", "sheet.py", "edit_helpers.py",
    "audit-sync.py", "word-times.py", "install-map.py", "resfx.py", "synth-sfx.py",
    "postiz.py", "sfx-gain.py", "settings.py", "scriptmd.py", "lint.py", "gen-media.py", "checkpoint.py",
]
# (skill source, project destination)
ASSETS = [
    ("assets/audio", "assets/audio"),
    ("assets/fonts", "assets/fonts"),
    ("assets/logos", "assets/logos"),
    ("assets/vendor/gsap", "assets/vendor/gsap"),
]
NEON3D_ASSETS = [("assets/vendor/three", "assets/vendor/three"), ("assets/neon3d", "assets/neon3d")]
TOON3D_ASSETS = [("assets/vendor/three", "assets/vendor/three"), ("assets/toon3d", "assets/toon3d")]
# neon3d and toon3d: the vignette list and modules live at the project root, read by build.py and the page
NEON3D_ROOT = ("vignettes.json", "vignettes", "SCRIPT.md", "look.json")
# cleanui only: the scene list, beats and sounds live at the project root, read by build.py
CLEANUI_ROOT = ("cues.json", "SCRIPT.md", "look.json")
CLEANUI_ASSETS = [("assets/cleanui", "assets/cleanui")]   # the mascot and starburst art the scenes reference
# stickman: the same root files as cleanui; the kit draws every stick figure, dog and prop the scenes name
STICKMAN_ASSETS = [("assets/stickman", "assets/stickman")]
# clips: the same root files as cleanui and no theme assets; the author's clips go to assets/video/


def slug(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "video"


def put(src, dst, force):
    if os.path.isdir(src):
        for name in os.listdir(src):
            if name in ("__pycache__",) or name.endswith(".pyc"):
                continue
            put(os.path.join(src, name), os.path.join(dst, name), force)
        return
    if os.path.exists(dst) and not force:
        return
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    shutil.copy2(src, dst)


ap = argparse.ArgumentParser()
ap.add_argument("dest")
ap.add_argument("--name", default=None)
ap.add_argument("--voice", default=None)
ap.add_argument("--theme", choices=["neon3d", "toon3d", "cleanui", "stickman", "clips"], required=True)
ap.add_argument("--format", choices=["9x16", "16x9"], default="9x16")
ap.add_argument("--force", action="store_true")
ap.add_argument("--claude-shim", action="store_true", help="also write CLAUDE.md with @AGENTS.md for Claude Code")
a = ap.parse_args()

THEME_DIR = os.path.join(SKILL, "template", "themes", a.theme)
# theme file name -> source; a 16x9 project takes the files in the theme's 16x9/ folder over the same names
SOURCES = {e: os.path.join(THEME_DIR, e) for e in os.listdir(THEME_DIR) if e != "16x9"}
if a.format != "9x16":
    FORMAT_DIR = os.path.join(THEME_DIR, a.format)
    if not os.path.isdir(FORMAT_DIR):
        sys.exit("theme %s has no %s layout yet; use --format 9x16 or another theme" % (a.theme, a.format))
    SOURCES.update({e: os.path.join(FORMAT_DIR, e) for e in os.listdir(FORMAT_DIR)})
clash = sorted(set(SOURCES) & set(os.listdir(os.path.join(SKILL, "template", "parts"))))
if clash:
    sys.exit("theme %s collides with template/parts/: %s" % (a.theme, ", ".join(clash)))

dest = os.path.abspath(a.dest)
os.makedirs(dest, exist_ok=True)
pid = slug(os.path.basename(dest))
name = a.name or os.path.basename(dest)
meta = os.path.join(dest, "meta.json")
if os.path.exists(meta) and not a.force:
    old = json.load(io.open(meta, encoding="utf-8"))
    if old.get("id") != "my-video" and old.get("format", "9x16") != a.format:
        sys.exit("%s is a %s project; a new format needs a new folder" % (dest, old.get("format", "9x16")))

for entry in os.listdir(os.path.join(SKILL, "template")):
    if entry != "themes":  # the chosen theme goes into parts/ below
        put(os.path.join(SKILL, "template", entry), os.path.join(dest, entry), a.force)
for entry, src in sorted(SOURCES.items()):
    if (a.theme in ("neon3d", "toon3d") and entry in NEON3D_ROOT) or (a.theme in ("cleanui", "stickman", "clips") and entry in CLEANUI_ROOT):
        target = os.path.join(dest, entry)
        # the theme's sample script replaces the shared one, never an author's script
        fresh = entry == "SCRIPT.md" and io.open(target, encoding="utf-8").read() == \
            io.open(os.path.join(SKILL, "template", "SCRIPT.md"), encoding="utf-8").read()
        put(src, target, a.force or fresh)
        continue
    put(src, os.path.join(dest, "parts", entry), a.force)
for f in PIPELINE:
    put(os.path.join(SKILL, "scripts", f), os.path.join(dest, "scripts", f), a.force)
for src, dst in ASSETS + (NEON3D_ASSETS if a.theme == "neon3d" else []) + (CLEANUI_ASSETS if a.theme == "cleanui" else []) \
        + (STICKMAN_ASSETS if a.theme == "stickman" else []) + (TOON3D_ASSETS if a.theme == "toon3d" else []):
    put(os.path.join(SKILL, src), os.path.join(dest, dst), a.force)
for d in ("assets/video/src", "assets/img", "research/shots", "snapshots"):
    os.makedirs(os.path.join(dest, d), exist_ok=True)
pointer = os.path.join(dest, ".skills-dir")
io.open(pointer, "w", encoding="utf-8", newline="\n").write(os.path.dirname(SKILL) + "\n")
if a.claude_shim:
    shim = os.path.join(dest, "CLAUDE.md")
    if a.force or not os.path.exists(shim):
        io.open(shim, "w", encoding="utf-8", newline="\n").write("@AGENTS.md\n")

if a.force or not os.path.exists(meta) or json.load(io.open(meta, encoding="utf-8")).get("id") == "my-video":
    json.dump({"id": pid, "name": name, "createdAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), "theme": a.theme, "format": a.format},
              io.open(meta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
ckpt_cmd = [sys.executable, os.path.join(SKILL, "scripts", "checkpoint.py"), "init", dest, "--no-sync"] + (["--force"] if a.force else [])
subprocess.run(ckpt_cmd, check=True)
pkg = os.path.join(dest, "package.json")
p = json.load(io.open(pkg, encoding="utf-8"))
if p.get("name") in (None, "my-video"):
    p["name"] = pid
    json.dump(p, io.open(pkg, "w", encoding="utf-8"), indent=2)
    io.open(pkg, "a", encoding="utf-8").write("\n")

print("project: %s  (id %s, %s)" % (dest, pid, a.format))
if a.voice:
    subprocess.run([sys.executable, os.path.join("scripts", "prep-voice.py"), os.path.abspath(a.voice)], cwd=dest, check=True)
print('''
next (from the project folder):
  1. SCRIPT.md        the script, one sentence per line, exactly as spoken
  2. python scripts/prep-voice.py "<recording>"        (skip if you passed --voice)
  3. python scripts/asr.py small
     python scripts/plan-beats.py                     (edit SCENES first)
     python scripts/align-asr.py
     python scripts/syl-times.py
     python scripts/fix-syl.py
     python scripts/silences.py                       (cut points in silence)
  4. author parts/ at the times in syl-times.json, set SC in scripts/build.py
  5. bash scripts/make.sh  ->  npm run check  ->  npx hyperframes snapshot ...
  6. npx hyperframes preview --background   — hand over the link; render only when asked
''')

#!/usr/bin/env bash
# Build a fixed sample project from the template, for theme regression checks.
# usage: bash tests/theme-fixture.sh <out-dir> [new-project.py options, e.g. --theme neon3d]
# Prints the sha256 of the built index.html. The project is <out-dir>/demo.
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/../skills/scene-flow" && pwd)"
OUT="$1"; shift
ARGS=("$@")
THEME=neon3d
SIZE=360x640   # the clips theme's test-pattern size: 9:16, or 640x360 for --format 16x9
for ((i = 0; i < ${#ARGS[@]}; i++)); do
  if [[ "${ARGS[$i]}" == "--format" && "${ARGS[$((i + 1))]:-}" == "16x9" ]] || [[ "${ARGS[$i]}" == "--format=16x9" ]]; then
    SIZE=640x360
  fi
done
for ((i = 0; i < ${#ARGS[@]}; i++)); do
  if [[ "${ARGS[$i]}" == "--theme" ]]; then
    THEME="${ARGS[$((i + 1))]:-neon3d}"
    break
  elif [[ "${ARGS[$i]}" == --theme=* ]]; then
    THEME="${ARGS[$i]#--theme=}"
  fi
done
[[ " ${ARGS[*]-} " == *" --theme"* ]] || ARGS+=(--theme neon3d)
rm -rf "$OUT/demo"; mkdir -p "$OUT"
python3 "$SKILL/scripts/new-project.py" "$OUT/demo" --name "Demo" "${ARGS[@]}" >/dev/null
cd "$OUT/demo"
VOICE_SECONDS=81.00
if [[ "$THEME" == "cleanui" ]]; then VOICE_SECONDS=36.50; fi  # the cleanui sample SCRIPT.md has 89 words, the last ends at 35.8 s
if [[ "$THEME" == "stickman" ]]; then VOICE_SECONDS=22.50; fi  # the stickman sample SCRIPT.md has 54 words, the last ends at 21.8 s
if [[ "$THEME" == "clips" ]]; then VOICE_SECONDS=17.70; fi  # the clips sample SCRIPT.md has 42 words, the last ends at 17.0 s
if [[ "$THEME" == "toon3d" ]]; then VOICE_SECONDS=42.80; fi  # the toon3d sample SCRIPT.md has 105 words, the last ends at 42.2 s
# PCM WAV content keeps the probed duration exact on every ffmpeg version; MP3 padding is not.
ffmpeg -v error -y -f lavfi -i anullsrc=r=44100:cl=mono -t "$VOICE_SECONDS" -c:a pcm_s16le -f wav assets/audio/voiceover.mp3
python3 - <<'PY'
import json
out = []
time = 0.3
sentence = 0
for line in open("SCRIPT.md", encoding="utf-8"):
    if not line.strip() or line.strip().startswith(("#", "-", ">", "|")):  # the headings, keyword lists and notes scriptmd.py skips
        continue
    sentence += 1
    for word in line.split():
        out.append({"i": sentence, "syl": word, "s": round(time, 2), "e": round(time + 0.3, 2)})
        time += 0.4
json.dump(out, open("syl-times.json", "w", encoding="utf-8"), ensure_ascii=False)
PY
if [[ "$THEME" == "clips" ]]; then
  # one 8 s test-pattern clip per scene, hashed into cues.json. index.html names the files, not their bytes,
  # so the printed hash does not depend on the ffmpeg build.
  SIZE="$SIZE" python3 - <<'PY'
import hashlib, json, os, subprocess
cues = json.load(open("cues.json", encoding="utf-8"))
for scene in cues["scenes"]:
    f = scene["clip"]["file"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=%s:r=30:d=8" % os.environ["SIZE"],
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", f], check=True)
    scene["clip"]["sha256"] = hashlib.sha256(open(f, "rb").read()).hexdigest()
json.dump(cues, open("cues.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
fi
bash scripts/make.sh >/dev/null
sha256sum index.html | cut -d' ' -f1

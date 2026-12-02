# Author style for scene-flow videos

This file holds one author's preferences for every video in this folder. It overrides the
plugin's `references/style.md` where they disagree, and each project's `AGENTS.md` overrides it.
Edit the entries below to match the author; delete the ones that do not apply.

When the author gives feedback that should apply to every future video, add one entry under the
right heading: the rule, then the reason in one line.

## Voice and script

- Register: long, comma-paced spoken sentences of 15 to 25 syllables, joined with "thì", "là",
  "rồi", "mà", "nhé", "đấy", "luôn". Answer a rhetorical question at once, such as "Vậy cài có
  khó không?" followed by "Dễ lắm anh em ạ."
- Address terms such as "anh em" and "các con vợ" are part of the voice. Keep them in the script
  and in captions.
- When a recording runs long, the author has preferred a 1.2x time-stretch over tightening
  pauses. Still offer the options.
- Local VieNeu-TTS (optional, when `vieneu` lives in a standalone `.venv` instead of global Python):
  run `tts.py --provider local` using `<path-to-VieNeu-TTS>\.venv\Scripts\python.exe` (or set
  `VIENEU_PYTHON` in `~/.config/scene-flow/.env`, e.g. `C:\PersonalProject\VieNeu-TTS\.venv\Scripts\python.exe`),
  default voice `Hải Đăng`.

## Mascot and bookends

- Mascot: about 800 px tall, lower-left corner, head near y 1340, legs off the bottom edge. Leave
  room for a pointing arm that reaches x ≈ 600; side captions start there
  (`.kc.side.hk { left:600px }`). A full-body mascot at ~500 px was rejected.
- The end card runs at 2x: 5.5 s becomes 2.75 s. Note it in `BRIEF.md` so the author can ask
  for the full-length card back.

## Opening

- When the author supplies the opening footage, it is the picture. Show only the product marks,
  such as ChatGPT and Claude: no check marks, tags, people chips or bot badges.
- A full-screen clip gets no overlay at all; the mascot leaves before it, under the flash.

## Sound

- Keep the house sound set and levels from the previous video.
- About 28 pops in a 100-second video is the accepted density.

## Branding

- `BRAND_NAME`, `BRAND_LOGO` and `SLOGAN` for `scripts/build.py`: fill in the author's values.

## Model roles and delegation

- Creative / Planning model (roadmaps, topic scouting, `SCRIPT.md`, fact-check, script review): `<set by author, e.g. Neon (High)>`.
- Execution / Production model (TTS, ASR, alignment, 2D/3D composing, build, preview, render): `<set by author, e.g. Hydrogen (High)>`.
- Subagent tier for production (`episode-runner`, `storyboard`, `scene-composer`, `model-builder`, `video-reviewer`): `<inherit | pro | flash>` (keep `inherit` or higher unless faster execution is desired; author choice wins).
- Thin orchestrator: keep series-level context (`AGENTS.md` plus `series.py context <id>`) in the main conversation, delegate heavy per-episode work to subagents, and require concise 5–10 line reports back.

## Series state (`series.json`)

- Keep the series roadmap, multi-format episodes (`9x16` parts and/or `16x9`), statuses, and summaries in `series.json` at the channel root.
- Query `python scripts/series.py next` and `python scripts/series.py context <video-id>` at the start of every video instead of reading the whole JSON or old episode folders under `videos/`.
- Create planned video folders via `python scripts/series.py spawn <video-id>`, update milestones via `python scripts/series.py set . --status <status> ...`, and optionally export `SERIES.md` with `python scripts/series.py render-md`.

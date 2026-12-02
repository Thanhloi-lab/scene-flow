---
name: scene-flow-batch
description: >-
  Batch pre-production for scene-flow series from series.json: spawn 3-5 videos, one full episode
  (all 9x16 parts and/or 16x9), or up to 10 videos, write and lint SCRIPT.md, run parallel
  fact-checker and script-reviewer, write production-ready STORYBOARD.md, update series.json after
  each video, export SERIES.md, and prepare cross-machine handoff for local models. Use when the
  author asks to "tạo hàng loạt", "viết kịch bản 3 bài", "làm trước 1 tập", "batch script",
  "biên tập trước nhiều bài", or "chuẩn bị bàn giao local".
---

# Batch pre-production (`scene-flow-batch`)

Run Phase 1 (Creative / Planning: spawn, script, fact-check, script review, storyboard, `series.json` state update) cleanly for a controlled batch of videos in one series conversation, ready for Phase 2 (`episode-runner` or a local-model machine).

## When to use & batch sizing

- **Recommended default:** **3 to 5 videos**, or **1 complete episode** (all its `9x16` parts plus optional `16x9` video).
- **Maximum batch size:** **10 videos** per batch. Larger batches accumulate factual drift and prevent real-render voice/layout feedback from updating `AGENTS.md` before dozens of scripts are written.
- **Phase separation:** This skill covers Phase 1 (pre-production) only. Do NOT run TTS, ASR, alignment, `make.sh`, or MP4 renders here unless the author explicitly asks for production too.

## Order of work

### 1. Preflight & confirm batch scope

1. Read the channel's `AGENTS.md` (style rules, voice choice, Creative/Planning vs Execution/Production model roles, and subagent tier preference). Never hardcode vendor model names.
2. Run compact queries instead of reading the full `series.json` or old `videos/*` folders:
   ```bash
   python "<scene-flow>/scripts/series.py" status
   python "<scene-flow>/scripts/series.py" next --limit 10
   ```
3. If the prompt did not specify exact IDs or count, propose the next **3–5 videos** (or the next complete episode) and ask one concise question confirming:
   - The list of `<video-id>` items to process.
   - Whether to generate `STORYBOARD.md` for each item (**Recommended: Yes**, essential before handing off to a local model or lower-tier Phase-2 runner).
   Wait for confirmation before creating or writing files.

### 2. Sequential thin-orchestrator loop (in series order)

Process videos **one by one in series order** so every video commits its summary, continuity, and covered concepts into `series.json` before the next video reads `context`:

For each `<video-id>` in the confirmed batch:

1. **Spawn (skip if `folder` already exists in `series.json`):**
   ```bash
   python "<scene-flow>/scripts/series.py" spawn <video-id>
   ```
2. **Pull compact context slice (~25–45 lines):**
   ```bash
   python "<scene-flow>/scripts/series.py" context <video-id>
   ```
3. **Script & format check:** Delegate to sub-agent `script-writer` (pass project folder path + compact `context` output; require a concise 5–10 line report back) to write `SCRIPT.md`. Verify syntax and sentence structure:
   ```bash
   python "<project>/scripts/scriptmd.py" "<project>/SCRIPT.md"
   ```
   Fix any formatting errors before QA.
4. **Parallel QA:** Delegate `fact-checker` and `script-reviewer` **in parallel** on `<project>/SCRIPT.md`. Apply any factual correction (`Sai`) or critical clarity/runtime edit, then re-run `scriptmd.py` if `SCRIPT.md` changed.
5. **Storyboard (default ON):** Delegate to sub-agent `storyboard` (pass project path + compact `context`; require concise summary report) to write `STORYBOARD.md` with exact theme components (e.g., `cleanui` icon tiles, `.crow`/`.cslot`, terminal blocks, starbursts), `SCENES` sentence grouping for `plan-beats.py`, and media/model checklists so Phase-2 / local coder models can build scenes deterministically without guessing layout.
6. **Immediate `series.json` commit:** Run immediately after finishing `<video-id>` so `<video-id + 1>` picks up fresh continuity:
   ```bash
   python "<scene-flow>/scripts/series.py" set <video-id> --status scripted --summary "..." --continuity "..." --concepts "a;b" --notes "scriptmd OK; fact-checked; storyboard ready"
   ```

### 3. Batch wrap-up & handoff check

1. Validate and export the read-only Markdown overview:
   ```bash
   python "<scene-flow>/scripts/series.py" validate
   python "<scene-flow>/scripts/series.py" render-md
   ```
2. Return one compact **Batch Summary Table** (`ID | Format | Folder | Est. Duration | Fact-Check | Storyboard | Status`) plus any open decisions.
3. Add a 1-line **Context Hygiene** note: after a **3–5 video** batch you may `/compact` once or twice; after **~10 scripted videos** (or a 10-video batch), start a fresh conversation because `series.json` already carries 100% of series memory.

## Cross-machine / local-model handoff

When sending the channel folder to another machine for Phase 2 production (or running local models):

1. **Include:** `AGENTS.md`, `brand/`, `series.json`, `SERIES.md`, `new-video.ps1` / `new-video.sh`, and `videos/*/` (`SCRIPT.md`, `STORYBOARD.md`, `meta.json`, `look.json`, `parts/`, `scripts/`, custom `assets/`).
2. **Exclude heavy/generated folders:** `renders/`, `publish/`, `snapshots/`, `assets/audio/src/`, `node_modules/`.
3. **On the receiving machine:**
   - Install prerequisites and the plugin (`install.ps1` / `install.sh` / `install-agy-ide.py`).
   - Re-point every project's `.skills-dir` file to the local machine's plugin path from the channel root:
     ```bash
     python "<scene-flow>/scripts/series.py" relink-skills
     ```
   - Use the exact VieNeu-TTS preset voice (or shared `--ref` sample clip) configured in `AGENTS.md`, then run `episode-runner` (or local `tts.py --provider local` — invoked with `VIENEU_PYTHON` from `~/.config/scene-flow/.env` or `AGENTS.md` when `vieneu` lives in a standalone `VieNeu-TTS` `.venv` — plus `asr.py --local` or Colab ASR + alignment + composition + `make.sh`) on each `status: "scripted"` video.

## Hard rules

- Honor the author's model roles and subagent tier in `AGENTS.md` (run this batch pre-production skill on the **Creative / Planning** model).
- Never paste full `SCRIPT.md`, `STORYBOARD.md`, or `series.json` contents into the main orchestrator conversation.
- Never run `hyperframes render` or Postiz publishing unasked.

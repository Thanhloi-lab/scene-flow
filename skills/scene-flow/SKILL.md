---
name: scene-flow
description: >-
  Build a narrated video in HyperFrames, a vertical short (TikTok, Reels, Shorts; 1080x1920) or a
  YouTube long-form video (16:9; 1920x1080), from a script and a voiceover, with picture and voice in sync to the syllable. The voice can be the author's
  recording, a TTS API, or VieNeu-TTS on a local GPU or a Colab server. Themes: neon3d, toon3d, cleanui, stickman, clips;
  the author picks one for every project. Ships the project template, pipeline, house sound set, and assets. Use it for ANY
  narrated short: when the author sends a script to make into a video, says "làm video",
  "tạo video tiktok", "đây là file audio nói", "đây là voice", "giọng đọc", "tôi sẽ thu âm",
  sends a .wav or .mp3 of narration, asks to learn the previous video's style ("học phong cách
  video trước"), says voice and picture do not line up ("chưa khớp", "hình nhanh hơn voice",
  "mất voice"), or asks to post a render via Postiz. Load it before designing the first frame.
license: Apache-2.0
compatibility: Requires Node 22+, Python 3.10+ with the packages in requirements.txt, ffmpeg on PATH, and for ASR and TTS either a Colab server started with scripts/colab-session.py up, whisper.cpp and vieneu on a local NVIDIA GPU or Apple Silicon per scripts/gpu-check.py, or a standalone local VieNeu-TTS venv (CPU via ONNX or GPU) configured via VIENEU_PYTHON in ~/.config/scene-flow/.env or AGENTS.md. Optional Blender 4.2+ for detailed 3D models. Optional Postiz publishing needs POSTIZ_URL and POSTIZ_API_KEY in ~/.config/scene-flow/.env.
---

# Narrated short pipeline

Two jobs, in this order:

1. **Build what the author wants.** The rules live in three tiers: [style.md](references/style.md) with the selected theme guide, the author's style file, and the project's `AGENTS.md` (or legacy `CLAUDE.md`). See [Recording feedback](#recording-feedback).
2. **Put the picture exactly on the voice.** Every cue is written in recorded seconds.

`<skill>` below means this skill's folder. "The author" is the person making the video.

## Where to look and what to invoke

Read the reference before the step. In Claude Code, delegate to the listed sub-agent (`scene-flow:<name>`, shipped in this plugin's `agents/` folder). In agy and the Antigravity IDE, delegate to the plugin agent `<name>`. In Codex, delegate to the custom agent `scene-flow-<name>`. On other hosts, such as Pi, follow the reference yourself. Pick the model per [Sub-agent models](#sub-agent-models).

| Task | Read | Invoke |
|---|---|---|
| Set up a channel folder for many videos, or suggest channel ideas | none | skill `scene-flow-channel` |
| Batch pre-produce 3–10 videos (spawn, script, fact-check, storyboard, handoff) | `series.json` | skill `scene-flow-batch` |
| Find a video topic | none | sub-agent `topic-scout` |
| Write or revise `SCRIPT.md` | [style.md §8 and §9](references/style.md#9-the-script) | sub-agent `script-writer` |
| Fact-check the script | [style.md §8](references/style.md#8-content-and-accuracy) | sub-agent `fact-checker` |
| Review hook, pacing, length | [style.md §3 and §9](references/style.md) | sub-agent `script-reviewer` |
| Plan scenes and visuals | [style.md §3 to §6](references/style.md), theme guide | sub-agent `storyboard` |
| Align voice to script | [alignment.md](references/alignment.md) | none |
| Get stock, images, icons, cutouts | [style.md §5](references/style.md#5-real-media) | skill `media-use` |
| Add a sound outside the house set | [audio-mix.md](references/audio-mix.md#sounds-outside-the-house-set-freesound) | skill `freesound` |
| Compose scenes in `parts/` | theme guide, [traps.md](references/traps.md) | skills `hyperframes` and `motion-doctrine`, which routes to `cut-the-curve`, `seam-craft`, `oversized-cursor` |
| Build or reuse a 3D character or object for neon3d or toon3d | theme guide, "Models" section: [neon3d.md](references/themes/neon3d.md), [toon3d.md](references/themes/toon3d.md) | sub-agent `model-builder`, which uses skill `3dviz-pro-max` |
| Compose 3D vignettes for neon3d or toon3d | theme guide, [traps.md](references/traps.md) | sub-agent `scene-composer` |
| Build cleanui cards, tiles, and the mascot | [cleanui.md](references/themes/cleanui.md) | none |
| Build stickman scenes from the kit drawings | [stickman.md](references/themes/stickman.md) | none |
| Place generated or filmed clips on the voice | [clips.md](references/themes/clips.md) | none |
| Write prompts for clips from an image or video model | [clips.md](references/themes/clips.md#prompt-packs) | none |
| Snapshot, preview, render | [verification.md](references/verification.md) | skill `hyperframes-cli` |
| Review motion, consistency, and sync in a built video | [verification.md](references/verification.md), skill `motion-doctrine` | sub-agent `video-reviewer` |
| Mix audio | [audio-mix.md](references/audio-mix.md) | none |
| Write post caption and hashtags | none | sub-agent `caption-writer` |
| Share a reviewed render to the community showcase | [showcase.md](references/showcase.md) | none |
| Run voice, ASR, align, 2D scenes, build, snapshots, and `series.json` updates | [alignment.md](references/alignment.md), [verification.md](references/verification.md), [traps.md](references/traps.md) | sub-agent `episode-runner` |
| Clone a reference video into a new theme | all theme guides | sub-agent `theme-designer` |
| Make a stickman video | [Stickman videos](#stickman-videos) | none |

Theme guides: [neon3d.md](references/themes/neon3d.md), [toon3d.md](references/themes/toon3d.md), [cleanui.md](references/themes/cleanui.md), [stickman.md](references/themes/stickman.md), [clips.md](references/themes/clips.md).

### Sub-agent models

Every sub-agent inherits the session's model unless the call names one. Name a cheaper model for routine work:

| Sub-agent | Claude Code, Agent tool `model` | Codex, stated in the request | agy |
|---|---|---|---|
| `caption-writer` | `haiku` | `gpt-6-luna`, reasoning effort `high` | `flash`, set in the agent file |
| `topic-scout`, `script-reviewer`, `storyboard`, `scene-composer`, `model-builder`, `video-reviewer` | `sonnet` | `gpt-6.2-sol` | `flash`, set in the agent file |
| `script-writer`, `fact-checker`, `theme-designer`, `episode-runner` | none | none | inherit |

- Only step down. When the session already runs the listed model or a cheaper one, name none.
- The author's choice wins. When the author names a model for the session or a sub-agent, use it. Never force a production subagent (`episode-runner`, `storyboard`, `scene-composer`, `model-builder`, `video-reviewer`) down to `flash` if the author's `AGENTS.md` specifies `inherit` or a higher tier.
- When a sub-agent's result fails its check or the author rejects it, run it again once with no model named.
- In Codex, name none when the author's plan or client does not offer the listed model.

### Model roles and thin-orchestrator delegation

Split multi-episode work into two abstract roles rather than hardcoding model names in the plugin (the author records their current model names and preferred subagent tier in the channel's `AGENTS.md`, and can update them anytime without changing the plugin):

- **Creative / Planning role:** series roadmap (`series.json`), topic scouting, script writing (`SCRIPT.md`), fact-checking, script review, theme design.
- **Execution / Production role:** TTS, ASR, alignment, 2D/3D scene composition, build, lint, snapshots, preview, render.

Two-phase `series.json` handoff & context hygiene:

- **Two-phase handoff:** Complete Creative / Planning for a video, update `series.json` (`python scripts/series.py set <id> --status scripted --summary "..." --continuity "..." --concepts "..."`), then hand off cleanly to Execution / Production (switching the session model, delegating to subagents, or pinning workers under `/swarm` per `AGENTS.md`).
- **Thin orchestrator:** Keep only `AGENTS.md` and minimal `scripts/series.py context <id>` slices in the main conversation (never read full `series.json` or old `videos/*` folders). Delegate heavy per-episode steps (`script-writer`, `fact-checker`, `script-reviewer`, `storyboard`, `model-builder`, `scene-composer`, `episode-runner`, `video-reviewer`) to subagents and require concise 5–10 line reports back so one conversation can manage an entire multi-episode series without context bloat.

## Setup

Install `pip install -r requirements.txt` (numpy, Pillow). Run `npx --yes hyperframes@0.9.84 doctor` once per machine; HyperFrames runs through `npx`, pinned in each project's `package.json`, and the first run downloads headless Chrome. Stop if Node, ffmpeg, ffprobe, or Chrome fails. Ignore the upgrade notice and the optional engines Kokoro and MusicGen.

Credentials and machine config live only in `~/.config/scene-flow/.env` (mode 600, one `NAME=value` per line), read through `scripts/settings.py`; scripts never read them from environment variables. The author adds each key to that file. Never ask for a key in chat, never print the file or a key, and never copy a key into a project. If the author pastes a key into chat, do not use it: ask them to add it to the file and tell them once to rotate it. Machine-specific paths such as `HYPERFRAMES_WHISPER_PATH` or `VIENEU_PYTHON` (pointing to a standalone `VieNeu-TTS` venv Python, e.g. `C:\PersonalProject\VieNeu-TTS\.venv\Scripts\python.exe`) also belong in `~/.config/scene-flow/.env`.

Run `python "<skill>/scripts/gpu-check.py"` once per machine. On `recommendation: local`, an NVIDIA GPU or Apple Silicon was found: suggest local speech to the author before any Colab session, for example "Máy bạn có GPU, dùng whisper.cpp và VieNeu-TTS ngay trên máy thay vì Colab nhé?", and give the install steps it prints. Once the author picks local and the steps are done, use `asr.py --local` and `tts.py --provider local`. Even on `recommendation: colab` (CPU-only machines), `VieNeu-TTS` (`v3turbo`) runs locally on CPU via ONNX when `VIENEU_PYTHON` is set (or `vieneu` is installed in an external `VieNeu-TTS` `.venv`); check `python scripts/settings.py VIENEU_PYTHON` or `AGENTS.md` before falling back to Colab for TTS. On `recommendation: colab`, Colab still covers ASR unless `whisper-cli` is installed locally.

## What ships with this skill

| Folder | Contents |
|---|---|
| `template/` | shared starter files in `parts/`, plus one folder per theme in `themes/`; `new-project.py` copies the selected theme into `parts/` |
| `scripts/` | the pipeline, copied into each project ([scripts/README.md](scripts/README.md)) |
| `references/` | style rules, theme guides, alignment, audio mix, verification, traps |
| `author/` | `AGENTS.template.md`, the starting author style file; not copied into projects |
| `assets/audio/` | house sound set: `sfx-thud`, `sfx-swoosh`, `sfx-pop`, `sfx-laser`, `sfx-click` (shutter), `sfx-riser`, `sfx-risercut3`, `bgm-chill-background.mp3` |
| `assets/fonts/` | Be Vietnam Pro, woff2 subsets under SIL OFL |
| `assets/logos/` | official product marks and `soi-repo-mark.svg` |

No mascot ships. The author may add a transparent `.webm`; its size and placement belong in the author's style file.

## Order of work

1. **Read the author style and series context, then ask for the theme.** Read `AGENTS.md` in the folder that holds the author's projects, or the nearest `AGENTS.md` above the project, such as a channel folder from the `scene-flow-channel` skill. When `series.json` exists at the channel root, run `python "<skill>/scripts/series.py" next` or `python "<skill>/scripts/series.py" context <video-id>` for continuity, covered concepts, and brief instead of opening the full JSON or old episode folders under `videos/`. If `AGENTS.md` is missing, ask the author whether to create it from [author/AGENTS.template.md](author/AGENTS.template.md); see [Recording feedback](#recording-feedback). There is no default theme. Before creating any project, ask which of neon3d, toon3d, cleanui, stickman, or clips to use, and mark the latest project's theme as the suggestion when there is one. Never pick a theme the author has not named. Ask for the format in the same message: `9x16` for TikTok, Reels, and Shorts, or `16x9` for YouTube long-form; mark the latest project's `format` in `meta.json` as the suggestion. `16x9` exists for every theme; read [style.md §10](references/style.md#10-formats). Carry the latest project's other style choices forward.
2. **Get the script.** `SCRIPT.md` holds one sentence per plain line, exactly as spoken. `plan-beats.py` skips lines starting with `#`, `-`, `>`, or `|`, so a markdown table yields zero sentences. Three optional marks, read by `scripts/scriptmd.py`, never reach alignment or captions: a leading `[tense]`, `[normal]`, or `[calm]` sets the delivery, which `tts.py` sends to ElevenLabs and Vibi on `eleven_v3` as an audio tag; a `[pause:0.6s]` line sets the silence after the sentence above it; and `[cười]`, `[thở dài]`, or `[hắng giọng]` inside a sentence is a non-verbal cue that only VieNeu-TTS performs, experimental upstream.

   The author may bring a script written anywhere, such as ChatGPT, in any shape: a scene table, labelled prose, or paragraphs. Normalize it into `SCRIPT.md` before step 3:
   - Save the author's text unchanged as `SCRIPT.source.md`.
   - Keep only the spoken words: the voiceover column of a table, or the body of prose. Drop beat labels such as `Hook:`, timestamps, list numbers, quotes around a line, markdown, and visual, camera, music, or sound notes; those stay in `SCRIPT.source.md` for the storyboard.
   - Put one sentence per line, splitting at `.`, `?`, and `!`. Keep the author's words and their order. Change only numbers, times, percentages, and symbols into the words a speaker says, such as `90%` into "chín mươi phần trăm".
   - Carry over what maps onto the marks: tone cues as `[tense]`, `[normal]`, or `[calm]`; a pause without a length as `[pause:0.6s]`; and a laugh, sigh, or throat clear as `[cười]`, `[thở dài]`, or `[hắng giọng]`. Leave out marks the source does not suggest.
   - Run `python "<skill>/scripts/scriptmd.py" SCRIPT.md`. It prints the sentences, or stops on lines that still hold markdown, timestamps, labels, or list numbers.
   - Tell the author what changed, which sentences pass 20 syllables, and that the facts are not checked yet. Do not rewrite the script unless the author asks.
   - Once the script (and optional fact-check/review) is approved, record `status: scripted` with summary, continuity handoff, and covered concepts in `series.json` via `python scripts/series.py set <id> --status scripted ...` (see [Series state (`series.json`)](#series-state-seriesjson)).
3. **Get the voice.** If there is no recording yet, see [Voice sources](#voice-sources).
4. **Start the project.**
   ```bash
   python "<skill>/scripts/new-project.py" "<folder>" --name "Tên video" --voice "<recording>" --theme <theme> --format <format>
   ```
   `--theme` is required and takes the author's answer from step 1. `--format` is `9x16` by default; `16x9` copies the theme's `16x9/` layout over the theme files and is written to `meta.json`. Each project keeps one format. Each theme gets only its own assets, plus `vignettes.json` and `vignettes/`. The voice is leveled to -21.0 LUFS by plain gain (`prep-voice.py`).
5. **Align.**
   ```bash
   python scripts/asr.py small          # -> asr-words.json; add --local for local speech
   python scripts/plan-beats.py         # -> beats.json; group sentences in SCENES
   python scripts/align-asr.py          # -> vo-alignment.json
   python scripts/syl-times.py          # -> syl-times.json
   python scripts/fix-syl.py            # moves starts stamped inside a pause onto the voice
   python scripts/silences.py           # cut points in silence
   ```
   Trust the map only at 90% exact match or better; below that, rerun ASR with a larger model. Cross-check distinct brand names and numbers directly in `asr-words.json`. After alignment passes, update `series.json` to `voiced` via `python scripts/series.py set . --status voiced` (or delegate steps 3, 5, 7, 8 to sub-agent `episode-runner`).
6. **Prepare media and models.** On neon3d and toon3d, theme kits hold only the look and the stage; every character and object the storyboard needs is a model in the project's `vignettes/<name>/`. For each model the storyboard lists, reuse it from the channel library `<channel>/library/<theme>/<name>/` by copying the folder into `vignettes/`, or build it. Use the sub-agent `model-builder` where sub-agents exist; otherwise follow `agents/model-builder.md` in the plugin root yourself. Save a new model to the channel library only after the author agrees. The model contract is in the theme guide's "Models" section. Retime recordings and blur private data with `scripts/make-media.py`. Capture public pages with `node scripts/cdp.mjs shot <url> research/shots/x.png --w 1280 --dpr 2`. Use official logo files only; never generate or trace a logo. For pictures of an idea, use licensed stock through `media-use` first; use text-to-image on the Colab media server or an image tool in the agent session only when no stock fits; see [style.md §5](references/style.md#5-real-media).
7. **Compose.** Build scenes in `parts/` at syllable times from `syl-times.json`. On 3D themes, compose each vignette in `vignettes/<id>.js` with the sub-agent `scene-composer` where sub-agents exist; otherwise follow `agents/scene-composer.md` in the plugin root yourself. Per-project settings:

   | File | Settings |
   |---|---|
   | `look.json` | colors and background: palette roles, background kind, caption colors; see the theme guide. Change colors here, never in `theme.css` or as raw hex in scenes |
   | `scripts/build.py` | `SC` scene cuts, `STEPS` step counter, `BRAND_NAME`, `BRAND_LOGO`, `SLOGAN` |
   | `scripts/karaoke.py` | captions: `SIDES`, `DARK`, `SKIP` |
   | `scripts/add-sfx.py` | cues: `RISER`, `LASER`, `CLICK`, `POP`, `EXTRA`; gains are constants at the top of the file |

   The end card lives in `template/themes/<theme>/timeline.js` and reads `BRAND_NAME`, `BRAND_LOGO`, and `SLOGAN` (placeholder `Slogan của bạn`).
8. **Build and verify.**
   ```bash
   bash scripts/make.sh
   npm run check
   npx hyperframes snapshot --at 0.6,4.5,9.9 --no-end -o snapshots/v1
   npx hyperframes snapshot --at 45.5 --no-end --zoom "#b-glyph" -o snapshots/zoom
   node "<motion-doctrine>/scripts/seam-gate.mjs" verify --ledger ledger.json --url http://127.0.0.1:3002
   ```
   Snapshot 0.2 to 0.4 s after every cut, and zoom on every icon. Set `CHROME_PATH` to the HyperFrames headless Chrome for `seam-gate.mjs`. Verify sync against the recording with `scripts/audit-sync.py`, never against captions. Update `series.json` to `built` via `python scripts/series.py set . --status built` once build and snapshot verification pass.
9. **Hand over the preview.** Run `npx hyperframes preview --background` and give the author the URL.
10. **Render only when the author asks.**
    ```bash
    npx --yes hyperframes@0.9.84 render --browser-gpu -o renders/<name>.mp4
    ```
    Add `--player-ready-timeout 180000`. The summary's second line must say `hardware gpu`; `software gpu` means the capture ran on the CPU. If render says "Chrome not found" while snapshot works, see the `~/.cache` entry in [traps.md](references/traps.md). After render succeeds (or when published/completed), update `series.json` via `python scripts/series.py set . --status rendered --render renders/<name>.mp4`.
11. **Publish only when the author asks.** See [Publishing via Postiz](#publishing-via-postiz).
12. **Offer the showcase once.** After the author has reviewed a render, ask once whether to share the project to the community showcase. Share only when the author agrees; see [showcase.md](references/showcase.md).

## Voice sources

When a script arrives without audio, offer these three options in this order. If the author says "dùng giọng AI miễn phí" or "tạo giọng luôn", go straight to option 3. The author's choice of provider is final: run its scripts without asking again, including services that charge credits and Colab sessions.

1. **Self-recording.** Give the author the script line by line and wait for the audio.
2. **Third-party TTS** such as ElevenLabs or OpenAI. The key goes in `~/.config/scene-flow/.env` (see [Setup](#setup)).
   For Vibi (`api.vibi.pro`, ElevenLabs voices), with `VIBI_API_KEY` in that file, `tts.py` does the whole voice with `python scripts/tts.py --provider vibi [--voice <ElevenLabs voice id>] [--lang vi] [--model eleven_v3]`. Default voice is Quang Toan (`ZsjEJaLQy3sgvwxicmDx`). Vibi charges credits per character of `SCRIPT.md`. The run has no time limit, prints its progress, and can take several minutes. Run it in the background and wait for it to finish, so a command timeout does not kill it after credits are spent.
   For ElevenLabs directly, with `ELEVENLABS_API_KEY` in that file, run `python scripts/tts.py --provider elevenlabs` with the same `--voice`, `--lang`, and `--model` options and the same default voice. `--list` prints the voices in the author's ElevenLabs account. A Voice Library voice must be added to that account first. ElevenLabs also charges credits per character.
3. **VieNeu-TTS on this machine or on Colab.** With local speech set up (see [Setup](#setup)), run `python scripts/tts.py --provider local [--voice "<name>" | --ref "<clip.wav>"]`; `--list` works too, and no Colab session is needed. When `vieneu` lives in a standalone `VieNeu-TTS` `.venv` (check `python scripts/settings.py VIENEU_PYTHON` or `AGENTS.md`, e.g. `C:\PersonalProject\VieNeu-TTS\.venv\Scripts\python.exe`), invoke `tts.py` with that `.venv` Python (`"<VIENEU_PYTHON>" scripts/tts.py --provider local ...`) instead of global `python` — `v3turbo` runs on CPU via ONNX even without a GPU (`prep-voice.py`, `asr.py`, and other scripts still use normal `python`). Otherwise use Colab. A session spends the author's Colab compute units. The `colab` CLI must be signed in to the author's Google account.
   ```bash
   python "<skill>/scripts/colab-session.py" up       # T4 session; waits for /health
   python scripts/tts.py --list                      # preset voices
   python scripts/tts.py [--voice "<name>" | --ref "<clip.wav>"]
   python "<skill>/scripts/colab-session.py" down     # as soon as voice and ASR are done
   ```
   `up` saves the URL and token to `~/.config/scene-flow/colab.json` (mode 0600), which `tts.py` and `asr.py` read. Never print, copy, or commit the token. `COLAB_URL` and `COLAB_TOKEN` in `~/.config/scene-flow/.env` take precedence, for a server started by hand ([user guide](https://github.com/Thanhloi-lab/scene-flow/blob/main/USER-GUIDE.md#2-preparing-content)). `tts.py` writes `assets/audio/voiceover.mp3`.

   Agents in other project folders on this machine share the same server. `up` reuses a running server of the same kind. `up` with the other kind, and `down`, stop when another project folder used the server in the last 10 minutes or a job is running; wait and retry. Pass `--force` only after the author confirms no other agent needs the server.

## Voice last

The standard mode is voice first: cues use recorded seconds directly. When the picture must be built before the recording:

1. Build against the estimates in `beats.json` from `plan-beats.py`, with every tween routed through the time map:
   ```js
   var OLD = [], NEW = [];
   var TL = { to: (a,b,t) => tl.to(a,b,T(t)), fromTo: (a,b,c,t) => tl.fromTo(a,b,c,T(t)), set: (a,b,t) => tl.set(a,b,T(t)) };
   ```
   `T()` is a piecewise-linear map from estimated to recorded time. It moves positions, not durations, and extrapolates past the last anchor.
2. Give the author the script and wait for the recording.
3. Align it, then run `install-map.py`, which fills `OLD` and `NEW`.
4. Run `resfx.py` for SFX. Keep bookends and end cards in real seconds.

Details in [scripts/README.md](scripts/README.md) and [audio-mix.md](references/audio-mix.md).

## Stickman videos

When the author asks for a stickman video, such as "video người que" or "stickman", suggest the `stickman` theme in step 1 and follow the order of work as for any theme. The theme draws a stick figure, a dog, and everyday props in code on a plain page, in 9:16 or 16:9. Read [stickman.md](references/themes/stickman.md) before composing scenes. If the author wants the scenes made by a video model instead, suggest the `clips` theme and write each prompt from a pack in [stickman-styles/](references/stickman-styles/). Read [clips.md](references/themes/clips.md) first. Ask the author before every call to a video generation tool, because it sends the prompt to an outside service.

Stickman videos made from AI-generated video clips are not supported yet. Tell the author so; do not route them elsewhere.

## Publishing via Postiz

Run `scripts/postiz.py` only when the author asks, and only after the author has reviewed the render. The default creates drafts. Use `--schedule <ISO 8601 with offset>` or `--now` only when the author asks for automatic publishing. This is not `npm run publish`, which uploads to HyperFrames hosting. Never add it to `make.sh` or to a render.

```bash
python scripts/postiz.py channels
python scripts/postiz.py renders/<file>.mp4 --dry-run
python scripts/postiz.py renders/<file>.mp4
```

- `POSTIZ_URL` and `POSTIZ_API_KEY` come from `~/.config/scene-flow/.env` (mode 600). Never ask the author to paste the key into the chat.
- `postiz.json` holds `caption`, `hashtags`, `ai_generated` (`true` or `false`), `youtube_title`, and `channels`. The `caption-writer` sub-agent drafts the copy.
- When `postiz-receipt.json` shows the file was already posted, `--schedule` and `--now` are refused unless `--again` is passed; a draft only warns.
- Setup: [user guide §6](https://github.com/Thanhloi-lab/scene-flow/blob/main/USER-GUIDE.md#6-publishing-with-postiz).

## Series state (`series.json`)

Multi-episode channels and courses store their unified roadmap, multi-format episodes (`9x16` parts and/or `16x9`), video statuses, and summaries in a single `series.json` at the channel root, managed by `scripts/series.py`:

| Command | Purpose |
|---|---|
| `python scripts/series.py status` / `next` | Compact episode progress (`overall_status` auto-computed) and next unfinished videos |
| `python scripts/series.py context <target>` | Compact ~25–45 line context slice (target brief, previous 2 summaries, covered concepts); use instead of reading full `series.json` or old `videos/*` folders |
| `python scripts/series.py spawn <id>` | Create flat `videos/<YYYY-MM>-<slug>/` folder via `new-project.py` with branding and record `folder` in `series.json` |
| `python scripts/series.py set . --status <s> ...` | Update video milestone (`planned` -> `scripted` -> `voiced` -> `built` -> `rendered` -> `published` -> `done`), summary, continuity, and concepts; auto-updates `overall_status` |
| `python scripts/series.py render-md` | Export a read-only `SERIES.md` overview for human browsing |

- Every new episode MUST run `scripts/series.py context <target>` before drafting scripts or storyboards.

## Recording feedback

Rules live in three tiers. The more specific tier wins.

| Tier | File | Write here when the feedback |
|---|---|---|
| Plugin | `references/style.md`, theme guides | never; these change only through the plugin repository |
| Author | `AGENTS.md` in the folder that holds the author's projects | should apply to every future video |
| Project | `AGENTS.md` in the project folder | applies to this video only |

- If the author does not say which tier, ask: "Áp dụng cho mọi video sau, hay chỉ video này?"
- Write one entry under the matching heading: the rule, then the reason in one line.
- To create the author file, ask the author first. Copy `<skill>/author/AGENTS.template.md` to `<projects folder>/AGENTS.md`. Only write `<projects folder>/CLAUDE.md` containing `@AGENTS.md` (or pass `--claude-shim` to `new-project.py`) if the author also uses Claude Code. Antigravity and other hosts read `AGENTS.md` directly. Never create it in the home folder or the filesystem root.
- Never write feedback into the plugin's install folder; a plugin update overwrites it.

## Hard rules

- **Never render unasked.** Snapshots answer picture questions in seconds; a render takes minutes.
- **`npm run check` checks structure only**, not layout or sync.
- **Never verify sync against captions.** Captions and cues share one timing model. Use `scripts/audit-sync.py`, a rare-word check, or the author's ears ([verification.md](references/verification.md)).
- **Read [traps.md](references/traps.md) before composing.** It covers hidden scenes, `autoAlpha` on seek, timed `<video>` nesting, z-order, and shell escaping.
- **Studio rewrites `index.html` on preview load.** Edit `parts/` and rebuild with `make.sh`. For a file the author edited in Studio, patch through `scripts/edit_helpers.py` (`replace_el`, `retop`, `sub`). Write patch scripts with the file-editing tool, never with shell heredocs or `python -c`.
- **Keys and tokens never enter a project file, a video, or the chat output.**
- **Cleanui, stickman, and clips have a swoosh only on hard cuts.** Their seams are set per row in `cues.json` and the theme guides override the every-cut rule. Read [references/themes/cleanui.md](references/themes/cleanui.md) [references/themes/stickman.md](references/themes/stickman.md), or [references/themes/clips.md](references/themes/clips.md) before writing a scene or choosing a sound.

## Reading author feedback

Take it literally and find which case it is; the fixes are opposite.

| The author says | Meaning | Fix |
|---|---|---|
| "hình nhanh hơn voice" | cues fire before their words | the map, or the cue's position |
| "lướt qua nhanh quá" | too little screen time | the duration, or cut something |
| "chưa đẹp", "nhỏ quá" | a style miss | re-read style.md §3 and §4 |
| "chưa thể hiện được nội dung" | skeleton where substance was needed | real phrases, style.md §4 |

Reporting the wrong one as fixed is worse than not fixing it. After two attempts that do not land, stop patching and question the approach.

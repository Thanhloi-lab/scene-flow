# scene-flow: narrated videos with AI Agents

[![CI](https://github.com/Thanhloi-lab/scene-flow/actions/workflows/ci.yml/badge.svg)](https://github.com/Thanhloi-lab/scene-flow/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

[Tiếng Việt](README.md) · Forked from [sitien173/scene-flow](https://github.com/sitien173/scene-flow), personalized for Antigravity IDE, generic `AGENTS.md` templates, local VieNeu-TTS, unified `series.json` state (`scripts/series.py`) for multi-format series (`9x16`/`16x9`), and flexible model roles.

scene-flow turns a script and a voice recording into a 9:16 video for TikTok, Reels, and YouTube Shorts, or a 16:9 video for YouTube. Pictures, captions, and sound effects follow the voice word by word. You describe the video in plain language, review it in your browser, and ask for changes until you are happy. Claude exports the MP4 only when you ask.

## Prepare your channel first

Prepare these once and every video on your channel carries the same identity. Anything you skip falls back to a built-in default, so you can still make your first video right away.

### 1. Channel logo

Make a logo with an image tool or design it yourself. An SVG file, or a square PNG with a transparent background, works best. The logo appears on the end card of every video, next to the channel name and the slogan.

Claude never draws a logo. The logo always comes from the file you provide. Without one, the end card uses the template logo for now.

### 2. Voice

Pick one voice and keep it for every video on the channel. scene-flow supports four voice sources:

| Voice source | What you need | Default voice |
|---|---|---|
| Your own recording | A microphone and a quiet room. This is the most distinctive choice. | None |
| Vibi, ElevenLabs voices | A `VIBI_API_KEY` line in `~/.config/scene-flow/.env`. Vibi charges credits per character of the script. | Quang Toan |
| ElevenLabs API | An `ELEVENLABS_API_KEY` line in `~/.config/scene-flow/.env`. ElevenLabs charges credits per character of the script. | Quang Toan |
| VieNeu-TTS (Local or Google Colab) | Run locally with `python scripts/tts.py --provider local` (or with a standalone `VieNeu-TTS` `.venv` Python via `VIENEU_PYTHON` in `~/.config/scene-flow/.env`; works on CPU via ONNX as well as GPU), or on Colab via `colab`. No per-character charge. | Hải Đăng |

If you are not sure which voice to use, just pick a source and scene-flow uses that source's default voice. For an AI voice that sounds like you, ask Claude to clone it from a sample recording. Clone only your own voice or the voice of someone who has agreed. Details are in [Choose a voice](#3-choose-a-voice).

### 3. Sound

Pick a music bed and a level of sound effects for your channel. The music bed can be any track; Claude measures it and levels it under the voice. Use only music you have the right to use. Say whether you want more or fewer sound effects.

Without your own choices, scene-flow uses its built-in sound set:

- **Music bed:** "Little Things Immaterial" for every look.
- **Sound effects:** a whoosh on each scene change, one thud at the start of the video, a pop when an important icon appears, and a click for an important number. `cleanui`, `stickman`, and `clips` have a whoosh only on hard cuts and at the start of each chapter.

### 4. Visual look

Claude asks which look to use for each video. Keep a channel to one or two looks so viewers recognize it from the first frame. Pick by topic:

| Look | What it looks like | Good for |
|---|---|---|
| `neon3d` | Short 3D scenes on a dark neon stage with bloom | Technology, AI tools, software, digital products |
| `toon3d` | One outlined cartoon 3D world, the camera flying between setups, callout labels with leader lines | Science explainers, how things work |
| `cleanui` | A light 2D stage with rounded cards and icon tiles, word-by-word captions in the top band, and an original mascot | AI tools, apps, software, and step-by-step how-tos |
| `stickman` | Hand-drawn stick figures, a dog, and everyday objects on a plain page, all drawn in code | Stories, life lessons, light explainers |
| `clips` | One AI-generated video clip per scene, with captions and sound from scene-flow. Prompt packs for stick-figure styles are included | Stories that need real motion or a cartoon look |

### 5. Real pictures and footage

Use real pictures and footage instead of text. Record your screen while you use a tool. Claude trims the clips, retimes them, and blurs private data. Send a web link and Claude captures the page. Product logos always come from official files. For pictures of an idea, Claude prefers licensed stock and makes AI images only when no stock fits, on the Colab media server or with an image tool in the agent session.

### 6. Branding and voice of the channel

Choose your channel name, the slogan on the end card, how you address viewers, a fixed opening or closing line, and a fixed set of hashtags.

The `/scene-flow:channel` command asks for these choices and writes them into the channel's `AGENTS.md`, so Claude applies them to every later video. See [A TikTok channel with many videos](#a-tiktok-channel-with-many-videos) and [Your style](#your-style).

## Install

Open a terminal and paste one line. The installer checks each tool first and skips the ones you already have. Before installing anything, it asks you to confirm.

You need at least one coding agent installed first: Claude Code, Codex, Pi, agy, or the Antigravity IDE. The installer does not install an agent. If it finds none, it stops before doing anything else.

**Windows:** open PowerShell and run:

```powershell
irm https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/install.ps1 | iex
```

**macOS and Linux:** open Terminal and run:

```bash
curl -fsSL https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/install.sh | bash
```

The installer sets up:

| Tool | Version |
|---|---|
| Git (on Windows, includes Git Bash) | any |
| Python, with the numpy and Pillow packages | 3.10 or newer |
| Node.js | 22 or newer |
| FFmpeg | any |
| Blender, optional, for detailed 3D characters and models | 4.2 or newer |
| The scene-flow plugin, for each agent on your computer that you agree to | latest |

After installing, run the HyperFrames doctor check via `npx` to verify Node, FFmpeg, and download headless Chromium:

```bash
npx --yes hyperframes@0.9.84 doctor
```

Standard `npx` preview and GPU render commands used by the pipeline:

```bash
npx --yes hyperframes@0.9.84 preview --background
npx --yes hyperframes@0.9.84 render --browser-gpu --player-ready-timeout 180000 -o renders/<name>.mp4
```

To browse and preview multiple projects from one dashboard without manually running `preview` on port `3002` per folder, launch **SceneFlow Preview Studio** (`Start-Preview-Studio.bat` on Windows or `node preview-studio/server.mjs` at `http://127.0.0.1:4173`): pick a root folder, scan all projects, and click any card to switch and embed its Studio preview.

Speech recognition and AI voice can run locally (VieNeu-TTS `--provider local`) or on Google Colab. Setup is in the [user guide](USER-GUIDE.md#voiceover).

### Update

The updater brings scene-flow to the latest version for each agent that already has it. It skips agents without scene-flow and prints one line per agent. Restart each updated agent afterward. *(On Windows, close all Antigravity IDE windows before updating so the plugin directory is not locked.)*

**Windows:** open PowerShell and run:

```powershell
irm https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/update.ps1 | iex
```

**macOS and Linux:** open Terminal and run:

```bash
curl -fsSL https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/update.sh | bash
```

### Install the plugin by hand

The installer adds the plugin for each agent it finds. To add it yourself, install the tools above first, then run:

| Agent | Command |
|---|---|
| Agent Skills CLI (`npx`) | `npx skills add Thanhloi-lab/scene-flow` |
| Claude Code | `claude plugin marketplace add Thanhloi-lab/scene-flow` then `claude plugin install scene-flow@scene-flow` |
| Codex | `codex plugin marketplace add Thanhloi-lab/scene-flow` then `codex plugin add scene-flow@scene-flow` |
| Pi | `pi install https://github.com/Thanhloi-lab/scene-flow` |
| agy | `git clone https://github.com/Thanhloi-lab/scene-flow` then `agy plugin install scene-flow` |
| Antigravity IDE | `git clone https://github.com/Thanhloi-lab/scene-flow` -> close Antigravity IDE on Windows -> run `python install-agy-ide.py` from the clone folder; see [Antigravity IDE](#antigravity-ide) |

The commands below work only in Claude Code. The helper agents also run in agy, the Antigravity IDE, and Codex.

#### Antigravity IDE

If you installed scene-flow with `agy plugin install`, the Antigravity IDE already loads it. Skip this section. The script refuses that folder.

Otherwise, close all Antigravity IDE windows (on Windows, an open window locks `~/.gemini/config/plugins/scene-flow`), clone the repository, and run the install script from an external terminal (Python 3.10+):

```bash
git clone https://github.com/Thanhloi-lab/scene-flow
cd scene-flow
python install-agy-ide.py
```

This copies the plugin to `~/.gemini/config/plugins/scene-flow` for every workspace. To install it for one project only, pass the project folder. The plugin goes to `<project>/.agents/plugins/scene-flow`:

```bash
python install-agy-ide.py --project <project>
```

Restart the Antigravity IDE after you install, update, or uninstall.

To update, pull the clone and run the same command again:

```bash
git pull
python install-agy-ide.py
```

To uninstall, add `--uninstall`. For a project install, also pass `--project <project>`:

```bash
python install-agy-ide.py --uninstall
```

The script replaces or removes only a folder it created. It prints one line: `installed`, `updated`, `removed`, `not installed`, or `refused:` with the reason.

## A TikTok channel with many videos

When you post regularly for one channel, keep every video in one channel folder so Claude remembers your branding and style between videos. Type `/scene-flow:channel`, or say:

```text
Set up a new TikTok channel for me.
```

If you have no idea yet, Claude asks what you like, who you want to talk to, and which voice you will use, then suggests three channel ideas. Each idea has a niche, an audience, a matching look, name ideas, and three first-video topics. Claude then asks for the channel name, slogan, logo, and the folder to create it in, shows you the full path, and creates it only after you agree:

```text
<channel-name>/
├── AGENTS.md              # channel-wide rules: voice, branding, hashtags, model roles, series.json policy
├── series.json            # single source of truth: roadmap, multi-format episodes (9x16/16x9), status & summaries
├── SERIES.md              # optional read-only Markdown overview exported via `python scripts/series.py render-md`
├── CLAUDE.md              # optional (Claude Code only): @AGENTS.md
├── brand/
│   ├── brand.json         # channel name, logo file, slogan
│   └── logos/             # the channel's official logos
├── new-video.sh           # creates a new video and applies the branding; new-video.ps1 on Windows
├── videos/
│   └── <yyyy-mm>-<slug>/  # each video is its own scene-flow project (includes AGENTS.md)
└── publish/
    └── <yyyy-mm>-<slug>.mp4
```

Create a new video for the channel (from `series.json` or standalone):

```bash
python scripts/series.py spawn <video-id>
# or standalone:
./new-video.sh <slug> "Video name" <neon3d|toon3d|cleanui|stickman|clips> [voice file]
```

On Windows:

```powershell
python scripts\series.py spawn <video-id>
# or standalone:
powershell -ExecutionPolicy Bypass -File .\new-video.ps1 <slug> "Video name" <neon3d|toon3d|cleanui|stickman|clips> [voice file]
```

Put what applies to every video of the channel in `AGENTS.md`, for example brand colors, address terms, **Creative / Planning** vs **Execution / Production** model roles, a fixed closing line, or "at most 5 hashtags, always include #xuhuong". For multi-episode series in Antigravity, the orchestrator follows a **Thin Orchestrator** flow: query compact context via `python scripts/series.py context <video-id>` instead of reading full `series.json` or old episode folders under `videos/`, delegate heavy steps to sub-agents (including `episode-runner` at `inherit` tier for TTS/ASR/align/2D scenes/build/snapshots), and update milestones via `scripts/series.py set` (`planned` -> `scripted` -> `voiced` -> `built` -> `rendered` -> `published` -> `done`, auto-computing each episode's `overall_status`). To pre-produce batches of **3–5 videos** (or a full episode, up to 10 videos) to `scripted` + `STORYBOARD.md` for Phase-2 or local-model handoff, invoke the `scene-flow-batch` skill (on the receiving machine, run `python scripts/series.py relink-skills` to refresh `.skills-dir`). If you use Git, ignore `publish/` and each video's `renders/`, `snapshots/`, and `assets/audio/src/` folders, since they are large.

## Make a video with prompts

You do not need to remember commands. Each step below has a sample prompt to type into Claude Code, and a shortcut command if you prefer to call it directly. Claude does one step at a time and waits for your approval. Prompts work in Vietnamese or English.

### 1. Find a topic

Name the niche and the audience. The more specific, the closer the topics.

```text
Find 5 trending topics about AI tools for office workers aged 22 to 35.
```

Shortcut: `/scene-flow:topic <niche and audience>`. Claude returns a ranked list and asks you to pick one.

### 2. Write and check the script

Give Claude the topic, source links, or your notes. The script lives in `SCRIPT.md`, one sentence per line.

```text
Write a script of about 60 seconds on topic 2. Source: <link>.
Open with a question, keep it conversational, and end by asking viewers to comment the keyword CHATBOT.
```

If you already have a script, paste it into the message. Then ask Claude to check it:

```text
Fact-check the script and point out sentences that are hard to read aloud.
```

Shortcuts: `/scene-flow:script` to write or revise, `/scene-flow:review` to fact-check and review.

### 3. Choose a voice

If you have no voice file yet, Claude offers four options in this order:

| Option | What to tell Claude | What you need |
|---|---|---|
| Your own recording | `Voice file: recordings/voice.wav` | Record from `SCRIPT.md`. Claude can give you the script one sentence at a time. |
| Vibi, ElevenLabs voices | `Use a Vibi voice` | A `VIBI_API_KEY` line in `~/.config/scene-flow/.env`. Vibi charges credits per character of the script. |
| ElevenLabs API | `Use an ElevenLabs voice` | An `ELEVENLABS_API_KEY` line in `~/.config/scene-flow/.env`. ElevenLabs charges credits per character of the script. A Voice Library voice must be added to your account first. |
| VieNeu-TTS (Local or Google Colab) | `Use the free AI voice` | Either a standalone local `VieNeu-TTS` `.venv` (`VIENEU_PYTHON` in `~/.config/scene-flow/.env`, runs on CPU via ONNX or GPU), or the `colab` CLI signed in to your Google account. No per-character charge. |

To keep the default, do not name a voice. The VieNeu-TTS default is Hải Đăng; the Vibi and ElevenLabs default is Quang Toan. To pick another voice:

```text
List the available VieNeu voices.
Use the voice "<voice name>".
Clone the voice from voice-sample.wav.
Use Vibi with voice id <ElevenLabs id>.
List the voices in my ElevenLabs account.
Use ElevenLabs with voice id <ElevenLabs id>.
```

Add `VIBI_API_KEY=<key>` or `ELEVENLABS_API_KEY=<key>` to `~/.config/scene-flow/.env` yourself, then run `chmod 600 ~/.config/scene-flow/.env`. scene-flow reads keys and config only from this file, never from environment variables. Do not paste the key into the chat. Shortcut for VieNeu-TTS: `/scene-flow:voice`.

### 4. Pick a look and build the video

```text
Make a video from this script. Show the logos of the tools it mentions. Keep text on screen short.
```

Claude asks you to pick `neon3d`, `toon3d`, `cleanui`, `stickman`, or `clips`, lines up the pictures with the voice, and sends a preview link. Name the look in the prompt if you already know which one you want.

A look sets only color, light, camera, and motion. 3D characters and objects come from your script: Claude builds them new in that look, then asks whether to save them to the channel library. If you agree, the model is saved under the channel's `library/<look>/`, and later videos on the channel reuse it instead of building it again.

### 5. Give feedback, render, and publish

- Open the preview link and press play. Ask for changes in plain words, for example "the text is too small" or "switch scene 3 to the GitHub logo".
- Say **"render video"** to get the MP4.
- Say "write the caption and hashtags" for a title, description, and hashtags.
- Say "send it to Postiz" to create a draft. Claude posts immediately or schedules only when you ask for it explicitly.

The [user guide](USER-GUIDE.md) covers each step in detail, including voice options, feedback, publishing, and troubleshooting.

### Full prompt examples

To have Claude run the whole pipeline from one message, state every requirement up front. Claude still stops at each step for your approval, and asks for anything the prompt leaves out, such as the look or the voice.

**TikTok video from an existing script, 9:16**

```text
Make a TikTok video from this script:
<paste the script in any form: a transcript, one sentence per line, or one paragraph>
Requirements:
1. Show the logo of every tool the video mentions.
2. Use real reference images from the internet. Use image or video generation tools when needed.
3. Keep on-screen text short; explain with footage and pictures.
4. Use the 9:16 format.
```

When you use images from the internet, credit the author on screen, or show the image as a snapshot of its source page so viewers see where it came from. Prefer images whose license allows reuse, because a credit does not replace permission.

**Long YouTube video, 16:9**

```text
Make a YouTube video of about 10 minutes about <topic>, 16:9, cleanui look.
Split the script into 4 or 5 chapters, each opened by a heading.
Source: <link>. Use the free AI voice.
```

**Video with your own recording**

```text
Make a 9:16 stickman video from this script:
<paste the script>
Voice file: recordings/voice.wav
Keep the pictures simple, one character action per sentence.
```

**Start from an idea**

```text
I want a 60-second video about <idea> for <audience>.
Find the strongest angle, write the script, fact-check it, then build a 9:16 neon3d video with the Vibi voice.
```

## Commands

In Claude Code, type these commands to run one step at a time:

| Command | What it does |
|---|---|
| `/scene-flow:channel` | Sets up a channel folder or suggests channel ideas |
| `/scene-flow:topic` | Finds trending topics for your niche |
| `/scene-flow:script` | Writes or edits the script |
| `/scene-flow:review` | Checks facts and reviews the script |
| `/scene-flow:new` | Creates a video project |
| `/scene-flow:voice` | Generates the AI voice on Colab |
| `/scene-flow:align` | Lines up the script with the voice |
| `/scene-flow:storyboard` | Plans scenes and the pictures for each line |
| `/scene-flow:build` | Builds the video and opens the preview |
| `/scene-flow:review-video` | Reviews motion, consistency, and sync in the built video |
| `/scene-flow:render` | Exports the MP4 |
| `/scene-flow:caption` | Writes the post title, description, and hashtags |
| `/scene-flow:publish` | Sends the video to Postiz as a draft |
| `/scene-flow:share` | Shares a rendered project to the community showcase through a pull request |
| `/scene-flow:theme` | Clones a reference video into a new theme |

You can also just describe what you want. Claude picks the right step.

## Your style

The agent saves your feedback so it does not repeat a mistake. Preferences for all your videos (including model roles and `series.json` workflow) go in `AGENTS.md` in the folder that holds them; feedback for one video goes in that video's `AGENTS.md` (`CLAUDE.md` is only added when `--claude-shim` is passed for Claude Code). See [Keeping feedback for later videos](USER-GUIDE.md#keeping-feedback-for-later-videos).

## License

The code and documentation use the [Apache-2.0](LICENSE) license; see [NOTICE](NOTICE). Fonts use the SIL Open Font License, icons come from [Lucide](https://lucide.dev), and logos belong to their owners. Check the audio and background licenses in [SOURCES.md](skills/scene-flow/assets/SOURCES.md) before commercial use. Sounds downloaded from Freesound are CC0 or CC BY; credit CC BY sounds in your post.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and the [Code of Conduct](CODE_OF_CONDUCT.md).

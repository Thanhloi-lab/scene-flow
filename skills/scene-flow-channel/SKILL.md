---
name: scene-flow-channel
description: >-
  Set up a folder for a TikTok, Reels, Shorts, or YouTube channel that holds many scene-flow videos: the
  channel's AGENTS.md style file, brand logos, a new-video script that creates each video with the
  channel branding, and videos/ and publish/ folders. Also suggests channel ideas: niche, audience,
  look, voice, and first topics. Use it when the author wants to start or organize a channel, says
  "tạo kênh", "lập kênh tiktok", "xây kênh", "dựng kênh", "khởi tạo kênh", or asks for channel ideas
  ("gợi ý ý tưởng kênh"). For a single video, use the scene-flow skill instead.
---

# scene-flow channel setup

This skill creates a channel folder. Each video inside it is a normal scene-flow project, made with
the `scene-flow` skill. Talk to the author in their language; the questions below are in Vietnamese
because most authors are.

## Order of work

Do one step at a time and wait for the author's answer.

1. **Find the channel idea.** If the author already has a channel name and niche, skip to step 2.
   Otherwise ask: "Bạn am hiểu hoặc thích chủ đề gì? Muốn nói với ai? Bạn tự thu giọng hay dùng
   giọng AI? Mỗi tuần đăng được mấy video?" Then propose three channel ideas, each with:
   - niche and audience;
   - the look that fits it, from the table below;
   - a voice option: the author's own recording, Vibi, or VieNeu-TTS on Colab;
   - two or three name ideas;
   - three first-video topics.
   Prefer niches where the author can show real footage or real expertise. In Claude Code you may
   check that the topics are current with the `scene-flow:topic-scout` sub-agent.

   | Look | Fits |
   |---|---|
   | `neon3d` | technology, AI tools, software, digital products |
   | `toon3d` | science explainers and how things work, in one cartoon 3D world |
   | `cleanui` | AI tools, apps, and software explained step by step on a light 2D UI |
   | `stickman` | everyday habits, life lessons, and simple explainers acted out by a stick figure on a plain page |
   | `clips` | stories told with video clips from a video model or a camera, such as stickman clips |

2. **Collect the channel values.** Ask for any that are missing:
   - channel name and folder name: suggest a lowercase ASCII slug, such as `tiktok-goc-nhin-mo`;
   - parent folder: ask "Bạn muốn tạo kênh trong thư mục nào?";
   - slogan for the end card;
   - official logo files: the author's own files only. Never generate, draw, or trace a logo;
   - looks the channel will use, voice choice, address terms, and fixed hashtags;
   - **model roles & delegation** (ask interactively, using `ask_question` when available, without hardcoding vendor/version names):
     1. Which model the author currently uses for **Creative / Planning** (`ROADMAP.md`, `SCRIPT.md`, fact-checking, script review).
     2. Which model the author currently uses for **Execution / Production** (TTS, ASR, alignment, composing scenes, build, preview, render).
     3. Which subagent tier they prefer for production subagents (`inherit`, `pro`, or `flash` — noting `inherit` or a higher tier preserves full quality, and model names can be updated anytime in `AGENTS.md`).
   Leave an answer blank when the author has none yet.

3. **Confirm the path.** Show the full target path, `<parent>/<folder name>`, and the tree from
   "Layout" with the script name for this OS. Ask: "Tạo kênh tại `<path>`?" Write nothing before the
   author confirms. Refuse the home folder itself, the filesystem root, and any folder inside a
   plugin install or cache. If the target exists and is not empty, list what is there and ask
   before adding to it; never overwrite an existing file.

4. **Create the layout.** See "Layout" and "Files".

5. **Check it.**
   - macOS or Linux: `bash -n new-video.sh`.
   - Windows: `powershell -NoProfile -Command "Get-Command -Syntax .\new-video.ps1"` prints the
     usage line, or the parse error.

6. **Hand over.** Tell the author how to make the first video and offer to run it now:
   - macOS or Linux: `./new-video.sh [--format 16x9] <slug> "Tên video" <neon3d|toon3d|cleanui|stickman|clips> [voice file]`
   - Windows: `powershell -ExecutionPolicy Bypass -File .\new-video.ps1 <slug> "Tên video" <neon3d|toon3d|cleanui|stickman|clips> [voice file] [-Format 16x9]`
   Then open the agent in `videos/<yyyy-mm>-<slug>/` and continue with the `scene-flow` skill,
   starting from a topic or a script.

## Layout

```text
<folder name>/
├── AGENTS.md              # channel rules: voice, branding, hashtags, model roles, series state policy
├── series.json            # single source of truth: roadmap, multi-format episodes (9x16/16x9), status & summaries
├── SERIES.md              # optional read-only Markdown view generated via `series.py render-md`
├── CLAUDE.md              # optional, Claude Code only: @AGENTS.md
├── brand/
│   ├── brand.json         # channel name, logo file name, slogan
│   └── logos/             # the channel's official logo files
├── library/               # created on the first saved model
│   └── <theme>/<model>/   # 3D characters and objects reused across videos
├── new-video.sh           # macOS and Linux; new-video.ps1 on Windows
├── videos/
│   └── <yyyy-mm>-<slug>/  # one scene-flow project per video (9x16 part or 16x9)
└── publish/
    └── <yyyy-mm>-<slug>.mp4
```

Create `videos/` and `publish/` empty. Write only the script for the author's OS; write both only
if the author asks.

## Files

- **`AGENTS.md`.** Start with the title and the two opening paragraphs of
  `<scene-flow skill>/author/AGENTS.template.md`, where `<scene-flow skill>` is the base directory
  of the `scene-flow` skill. Add a `## Channel` heading with the name, niche, audience, looks, and
  voice choice. Under the template's other headings ("Voice and script", "Branding", "Model roles
  and delegation", "Series state (`series.json`)"), write what the author chose for model roles,
  subagent tier, address terms, and fixed hashtags. Do not copy the template's example entries;
  they describe another author.
- **`series.json` (and optional `SERIES.md`).** Initialize the unified series file by running
  `python "<scene-flow skill>/scripts/series.py" init "<channel path>" --name "<channel name>" --theme <theme> --format <9x16|16x9>`.
  Populate episodes and `9x16`/`16x9` videos with `add-episode` and `add-video`, spawn folders with
  `series.py spawn <id>`, and optionally export a read-only `SERIES.md` via `series.py render-md`.
  Agents read compact slices via `series.py context <id>` instead of opening old folders in `videos/`.
- **`CLAUDE.md` (optional, Claude Code only).** Create with one line (`@AGENTS.md`) only when the
  author uses Claude Code; Antigravity, Codex, and other hosts read `AGENTS.md` directly.
- **`brand/brand.json`.** `{"name": "<channel name>", "logo": "<file name in brand/logos, or empty>", "slogan": "<slogan>"}`,
  written as UTF-8 JSON. Copy the author's logo files into `brand/logos/`. When there is no logo
  yet, leave `logo` empty and tell the author that the end card keeps the template logo until
  they add one.
- **New-video script.** Copy `templates/new-video.sh` or `templates/new-video.ps1` from this skill
  and replace `__SCENE_FLOW_SKILL__` with the absolute path of the `scene-flow` skill directory.
  On macOS and Linux, make `new-video.sh` executable. Write `new-video.ps1` as UTF-8 with a BOM,
  so Windows PowerShell 5.1 reads a non-ASCII path correctly.
  The script finds the skill in this order: `SCENE_FLOW_SKILL` in `~/.config/scene-flow/.env`, the
  Antigravity IDE plugin (`~/.gemini/config/plugins/scene-flow/skills/scene-flow`), the newest
  version in the Claude Code plugin cache, then the path written at setup. It copies `brand/logos/`
  when non-empty, sets `BRAND_NAME`, `BRAND_LOGO`, and `SLOGAN` in `scripts/build.py` from
  `brand/brand.json`, and links the created folder in `series.json` if a matching video entry
  exists (`series.py set <slug> --folder <dest> --if-exists`). Each build reads `brand/brand.json`
  again, so an edit to it reaches every video on its next build.

## Rules

- Ask before writing anything, and write only inside the confirmed folder.
- Never put API keys, tokens, or passwords in any channel file. Keys stay in `~/.config/scene-flow/.env`.
- Record later feedback that applies to every video of the channel in the channel's `AGENTS.md`,
  following the scene-flow skill's "Recording feedback" section.
- Final renders go to `publish/<yyyy-mm>-<slug>.mp4` when the author asks to publish or archive
  them.
- `library/<theme>/<model>/` holds the 3D characters and objects of this channel, in the folder
  shape from the scene-flow theme guides' "Models" section. A model is saved there only after the
  author agrees, and each video copies the models it uses into its own `vignettes/`.

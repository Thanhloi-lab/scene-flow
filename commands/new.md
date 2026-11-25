---
description: Start a new scene-flow video project. Asks for the theme first.
argument-hint: <folder> [video name] [voice file]
---

Start a new narrated-short project. Arguments: $ARGUMENTS

1. Load the `scene-flow` skill. `<skill>` below is its base directory.
2. Read the author's style file, `AGENTS.md` in the folder that will hold the project or the nearest folder above it. If it is missing, follow the skill's "Recording feedback" section and ask whether to create it.
3. Ask the author which theme to use: neon3d, toon3d, cleanui, stickman, or clips. Find the latest project's `meta.json` and mark its theme as the suggestion. Do not pick a theme yourself. If the arguments already name a theme, use it.
   In the same message, ask for the format: `9x16` for TikTok, Reels, and Shorts, or `16x9` for YouTube long-form, which every theme supports. Suggest the latest project's `format`.
4. Ask for any missing value: the project folder, the video name, and the voice file. If there is no voice file yet, offer the voice sources from the skill, or point to `/scene-flow:voice`.
5. Run:
   ```bash
   python "<skill>/scripts/new-project.py" "<folder>" --name "<video name>" --voice "<voice file>" --theme <theme> --format <format>
   ```
6. Report the folder, the theme, the format, and the next step: `/scene-flow:align`.

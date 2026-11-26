# Sharing to the showcase

The community showcase at https://sitien173.github.io/scene-flow-showcase/ shows videos made with scene-flow with their script, storyboard, feedback, `parts/` source, and a summary of the prompts. Share only when the author agrees, and only a render the author has reviewed. In Claude Code, `/scene-flow:share` runs these steps. Run the commands from a fork of `sitien173/scene-flow-showcase`, cloned once with `gh repo fork sitien173/scene-flow-showcase --clone` in a folder the author picks.

```bash
python3 tools/share.py pack <project> --slug <slug> --title "<title>" --author "<name>"
python3 tools/share.py prompts <project> > /tmp/prompts.md
python3 tools/share.py submit <slug>
```

- `pack` re-encodes the latest render in `renders/` and writes only `projects/<slug>/` and a temp folder. It never copies the voice recording, `assets/`, `research/`, or `.env`. It stops on anything that looks like a key, and its `check:` lines flag emails and machine paths.
- Write `projects/<slug>/PROMPTS.md` from `/tmp/prompts.md`: the first idea, the main steps with a few representative prompts as quotes, the important revisions and why, and the lessons. Keep only prompts for this video. Remove names, emails, machine paths, keys, and other private details. Delete the TODO line.
- Show the author every file in `projects/<slug>/` before `submit`. Shared content is licensed CC BY 4.0, and the author must hold the rights to the images, music, and voice in the video.
- `submit` asks for confirmation, then creates a release with the video on the author's fork, pushes `share/<slug>`, and opens a pull request. Pass `--yes` only after the author has approved in the chat.
- Requires `gh auth login`, Python 3.10+, and ffmpeg.

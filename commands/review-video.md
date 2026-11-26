---
description: Review a built video for motion quality, consistency, and sync with the video-reviewer sub-agent.
argument-hint: [project folder] [render path]
---

Review the built video for the project and render given in `$ARGUMENTS`. With no project folder, use the working directory. With no render path, use the newest MP4 in the project's `renders/`, or review from snapshots when there is none.

1. Delegate to the `scene-flow:video-reviewer` sub-agent, model `sonnet`, with the project folder and the render path.
2. Relay the verdict for each area and the findings table, with blocking findings first.
3. Do not edit the project. Ask the author which fixes to apply, then apply them and rebuild with `/scene-flow:build`.

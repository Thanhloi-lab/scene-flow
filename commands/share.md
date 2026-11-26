---
description: Share a reviewed render, with its script and prompts, to the scene-flow community showcase through a pull request.
argument-hint: [project folder]
disable-model-invocation: true
---

Share to the community showcase. Arguments: $ARGUMENTS

1. Load the `scene-flow` skill and follow `references/showcase.md`. The project is the argument, or the current project when there is none.
2. Confirm the author has reviewed the render. Ask for the slug, the title, the author name to show on the site, and an optional https link.
3. Ask where to keep the showcase clone. Reuse an existing clone after `git pull` on `main`; otherwise run `gh repo fork sitien173/scene-flow-showcase --clone` in that folder.
4. From the clone, run `share.py pack` and show the author its `check:` lines.
5. Run `share.py prompts` and write `projects/<slug>/PROMPTS.md` from its output.
6. Show the author every file in `projects/<slug>/`, state that the content is shared under CC BY 4.0, and ask for approval.
7. Only after the author approves, run `python3 tools/share.py submit <slug> --yes`. Report the pull request URL.

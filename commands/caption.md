---
description: Write post captions, hashtags, and hooks with the caption-writer sub-agent.
argument-hint: [platforms, e.g. tiktok reels shorts]
---

Write post copy for the project in the working directory. Platforms: `$ARGUMENTS`, or, when empty, TikTok, Reels, and Shorts for a 9x16 project and YouTube for a 16x9 project, from `format` in `meta.json`.

Delegate to the `scene-flow:caption-writer` sub-agent, model `haiku`, with the project folder and the platforms. Show the result, and ask the author before writing it into `postiz.json`.

# Stickman style A1: classic minimalist

Prompt pack for clips made by a video model for the `clips` theme. Derived from
[kaomei/stickman-video-director](https://github.com/kaomei/stickman-video-director) commit `7e6dd42`
under the MIT license; the notice is in `assets/stickman/LICENSE`.

## Choose the page

- **Light:** a flat, uniform, pure-white canvas. No gray tint, paper texture, gradients, shadows,
  lighting, bloom, fog or 3D depth.
- **Dark:** a flat, uniform, pitch-black canvas. White line art with high-contrast accent colours.

Pick one for the whole video. Set `look.json` `palette.canvas` to the same colour so the end card
and the clips match.

## Character anchor

Copy the anchor for the chosen page into every clip prompt, word for word.

**Light:**

```text
Use minimalist two-dimensional black line animation. Show the same consistent stick figure with a hollow circular head, no face, no eyes, no mouth, no hair, no clothing, no filled body, stable proportions, connected line limbs, and uniform medium line weight. Exactly two arms and two legs are visible per figure. Each limb appears only in its current pose: raising or lowering the right arm replaces that arm's previous line, never leaving a resting arm beneath an active arm. The figure stays black; accent colors affect only props and graphic effects.
```

**Dark:**

```text
Use minimalist two-dimensional white line animation. Show the same consistent stick figure with a hollow circular head, no face, no eyes, no mouth, no hair, no clothing, no filled body, stable proportions, connected line limbs, and uniform medium line weight. Exactly two arms and two legs are visible per figure. Each limb appears only in its current pose: raising or lowering the right arm replaces that arm's previous line, never leaving a resting arm beneath an active arm. The figure stays white; accent colors affect only props and graphic effects.
```

## Rules

- Freeze the anchor before the first clip. Do not add ratios, rig definitions, pen paths, or hand,
  foot or body-volume descriptions.
- Put pose, movement, props and camera in a timed action after the anchor, such as
  `0-3s medium shot: ...`.
- The anchors name the right arm. If the story needs a left-arm lead, change the anchor once before
  freezing it, never clip by clip.
- Draw motion trails on props or detached graphics, not as extra limb poses.
- **Expressions:** the anchors are faceless. If the author wants simple expressions, replace only
  `no face, no eyes, no mouth,` with `occasional simple line expressions, no detailed facial features,`
  before freezing. Keep any negative wording consistent with that choice.
- **Palette:** at most three saturated accent colours, named in plain words such as vivid red,
  electric blue or warm gold. No hex, RGB or Pantone codes.
- Ask for no music or speech in the clip. Narration, music and sound come from the scene-flow pipeline.

## Tested scope

Upstream tested both anchors in Omni 1.1 Flash at 16:9, 720p, in independent 10 s clips. Sampled
frames showed no extra limbs or sudden head growth. Hand and foot ends and line weight across clips
still varied. The 9:16 framing, the expression variant and the left-arm variant are untested.

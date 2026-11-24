# Prompt pack: toon-shaded 3D miniature diorama

Prompt pack for the `clips` theme, in the format described in
[clips.md, Prompt packs](../themes/clips.md#prompt-packs). Each scene is a first frame from an image
model, then a clip from an image-to-video model that starts on that frame. The look is a small world
seen from above, like a model-railway diorama: solid shapes with dark outlines, flat two-tone shading
and soft pastel colour.

## Page

The frames are light, so the clips sit on a light pastel canvas. Set `look.json` `palette.canvas` to
the frames' sky or ground colour, such as a pale cream, and `palette.on-canvas` to a dark navy. The
default `ink` is white, and the end card and callouts would vanish on the light canvas.

## Style anchor

Fill the palette slot once for the video, with three to five colours of the subject's world in plain
words, then freeze the paragraph and copy it word for word into every frame prompt.

```text
Stylized 3D render, toon shader, like a clean low-poly 3D animated explainer: solid three-dimensional volumes with visible thickness, crisp dark outlines on every edge, flat cel-shaded colour with two tones per surface, clear hard cast shadows from a low sun, faint hand-painted paper grain over the render. Warm pastel palette: <subject colours, such as peach-pink stucco walls, pale grey concrete roofs, fresh green grass and round puffy trees>, lavender-violet shadows. High-angle three-quarter view like a miniature diorama, orthographic-like perspective, soft daylight, calm and clear mood. Not a flat drawing, not a watercolor painting, not photoreal. No text, no letters, no numbers, no captions, no logos, no watermark. Vertical 9:16 frame, full bleed; keep the top quarter of the frame as plain sky or roof.
```

A frame prompt is the anchor, then the scene, then the framing line:

```text
<style anchor> Scene: <one place, the objects in it, their materials and counts>. Layout: every important object sits between about 28 and 74 percent of the frame height. Nothing important touches the frame edges.
```

Example scene, from the tested video: `Scene: the flat concrete rooftop of a narrow three-storey
townhouse. Exactly two rows of six blue solar panels, twelve panels in total, on low metal frames tilt
toward the sun. A thick black cable runs from the panels along the parapet to a small white inverter
box mounted beside the stairwell door.`

## Framing

- Keep the top quarter plain sky, roof or wall. The captions sit at y 300 to 460 of 1920. If a scene
  sets `band: "mid"`, keep the middle clear in that scene's prompt instead.
- Keep every important object between about 28 and 74 percent of the frame height. Below that band the
  platform's buttons and caption cover the picture.
- Name counts in words and as a total, such as "exactly two rows of six panels, twelve in total".
- For a close-up, give the subject's share of the frame, such as "fills about a third of the frame
  width", and name the viewpoint, such as "close-up at eye level".
- Vary the viewpoint from scene to scene: high aerial, three-quarter diorama, eye-level close-up, street
  side. The anchor already holds the look steady, so the scenes need the variety.

## Negatives

- Every frame: the anchor already rules out text, letters, numbers, captions, logos and watermarks, and
  flat, watercolour and photoreal looks. Labels come from `callouts` in `cues.json`.
- Every motion prompt ends with `No speech, no music, no text.` The pipeline supplies narration and
  sound.
- Scene negatives: name what the image-to-video model tends to add to that subject. For electricity,
  write `No lightning, no sparks, no flashes, no electric arcs.` and show current as `soft round
  glowing yellow dots` moving along the wire. In testing, a clip of power lines without that sentence
  added white lightning bolts that read as danger.
- Add `Everything else stays still.` when only one thing should move.

## Motion prompts

A motion prompt has a style line, one slow camera move, one or two actions in order, the scene
negatives, and the closing negative:

```text
Toon-shaded 3D miniature diorama, crisp dark outlines, flat two-tone cel shading, warm pastel palette. <camera move>. <action>. <scene negatives>. No speech, no music, no text.
```

- Start with the style line. Without it the model drifts in palette over the clip.
- Use one slow move: `Very slow dolly in toward <subject>`, `Very slow push in toward <subject>`,
  `Very slow dolly sideways along <place>`, or `Slow dolly out and rise over <place>`. Models often
  move faster than asked, so ask for slower than you want.
- Name objects as the frame prompt named them, such as "the black cable" and "the white inverter
  box", so the action lands on what the frame shows.
- Keep actions small and physical: light glints across glass, dots travel along a cable, a status light
  turns green.

Example: `Small glowing yellow dots travel along the black cable into the white inverter box, and its
small status light turns green. Very slow push in toward the box. No speech, no music, no text.`

## Tested scope

Tested on one 72 s explainer of 19 scenes with no people in them. First frames were 768x1376; clips
came back at 720x1280 and 7.93 s each. All but one scene were kept on the first attempt; the power-line
clip needed a second attempt with the lightning negative. One kept clip moved faster than asked and
added an object that was not in its frame. The tested motion prompts had no style line; the rule to add
one comes from the palette drift seen in that run. Characters, night-only videos and 16:9 framing are
untested.

# Stickman style A7: 1930s rubber hose

Prompt pack for clips made by a video model for the `clips` theme. Derived from
[kaomei/stickman-video-director](https://github.com/kaomei/stickman-video-director) commit `7e6dd42`
under the MIT license; the notice is in `assets/stickman/LICENSE`.

Every clip prompt has four blocks in this order. Blocks 1 and 2 are fixed: copy them word for word.
Blocks 3 and 4 change per clip.

## Block 1: fixed character

```text
ONE original stickman, drawn as a literal thin-line stick figure. Flat paper-white circular face, two black oval eyes, tiny brows and mouth, exactly two short curved black hair tufts. Head outline directly touches a short black neck. Neck, vertical spine, two arms and two legs are each a SINGLE uniform fine ink stroke, like a pen-drawn stick diagram, about 2 pixels wide at 360p. Background remains visible immediately beside both edges of the narrow spine, even between the shoulders. Two small white outlined hands and two short black curved feet. All joints visibly connected; head size and line width remain constant during bending. Bare line body; no clothing, tie, black filled chest, triangular neck shape or rounded torso.
```

`about 2 pixels wide at 360p` describes how thin the line is. It is not an output size. Keep it
when generating at 720p.

## Block 2: fixed drawing and palette

```text
An original early hand-inked theatrical cartoon with a fine-line stickman and an exquisitely HAND-DRAWN 1930s background painting. A subdued colored palette: dusty sage-gray green, pearl-gray plaster, muted gray-taupe, pale ivory furnishings and tiny faded brick-red details. Not pure monochrome, not sepia. The face and hands are flat clean neutral WHITE with no yellow tint. Every room object is defined first by a confident visible black pen outline, with small hand-drawn seams, hinges, joints and irregular edges. Color inside those contours is laid in as flat matte paint shapes with delicate visible brush texture, soft stippling and sparse hatch strokes. Use a few broad, simple painted tone regions for depth, not smooth shading wrapped around furniture. Uniform diffuse stage illumination: lamps remain OFF, walls and work surfaces have even tones; no lit pools, glints, bloom, window glow or directional cast-light effects. Period craftsmanship and fine architectural drawing provide richness, while shapes remain clear and quiet around the stickman. Distinct 2D ink-and-paint cartoon scenery, no CGI, 3D renders, ambient occlusion, smooth bevels, plastic, photoreal material, airbrushed gradients, film border, heavy scratches or existing cartoon character.
```

## Block 3: scene

Keep it short. Name the 1930s location, a few inked construction details and flat painted areas,
the main prop, and clear space around the stickman. Block 2 already carries the style.

Upstream example, a post office:

```text
A small 1930s post office: a finely inked timber service counter, pigeonhole mail shelves, frosted window and scuffed floorboards. A dusty sage-gray and pale ivory stage with quiet painted wear and clear space around the hero. One small parcel tied with string and a mechanical pan scale establish the task.
```

Upstream ended this block with `The reference kitchen is not a location in this film.` because its
tests also sent a kitchen reference image. That image is not bundled, so drop the sentence.

## Block 4: timed action and camera

Write a causal performance: anticipation, action, consequence, reaction. Give each beat a time range
and a framing. State grips, releases, foot contacts and prop states. Repeat that the head, neck and
limbs stay connected and the spine stays a fine line. Ask for no music or speech in the clip.

Upstream example for a 10 s clip:

```text
0-2.5s medium side view: the hero walks two clear planted steps to the counter, carrying one small parcel in both hands, then places it on the scale and visibly releases it. 2.5-5s cut closer: the scale pan sinks much farther than he expects; he leans down, peers, raises his eyebrows, then tries to lift the surprisingly heavy parcel. 5-7.5s medium-wide view: he braces both feet and pulls with both hands, stretching elastically while his connected trunk stays a fine ink line; the parcel suddenly comes free, making him take two quick backward balancing steps. 7.5-10s closer reaction: he regains his balance, hugs the parcel carefully and gives the camera an exhausted, embarrassed little smile. The counter, scale and parcel stay coherent. Each beat has anticipation, action and a readable reaction. Keep the fine two hair tufts, head-neck connection and bare thin body throughout; no clothing or filled torso.
```

## Tested scope

Upstream accepted these blocks in 10 s tests that also used a kitchen image as a material
reference. That image is not bundled because its redistribution rights are unconfirmed. Text-only
prompts may drift from the accepted look. 9:16 framing is untested.

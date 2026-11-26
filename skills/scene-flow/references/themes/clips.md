# Clips theme

Clips plays one video clip per scene, full screen, on the voiceover's sentence times. The clips come from outside
the composition: made by a video model, filmed, or screen-recorded. Captions sit on top with a dark halo. Spoken
words turn the accent colour, unread words are white. Select it with `--theme clips` when creating a project.
It supports both formats; see [16:9 layout](#169-layout).

Use it for videos whose scenes come from a video model. A prompt pack gives the fixed prompt text for one look;
see [Prompt packs](#prompt-packs).

## Create and build a project

```bash
python3 "<skill>/scripts/new-project.py" "<folder>" --name "Tên video" --voice "<recording>" --theme clips
cd "<folder>"
```

The project root gets `cues.json`, `look.json`, and the sample `SCRIPT.md`, about a paper airplane. The theme
ships no assets: put one MP4 per scene in `assets/video/`. The alignment, caption, seam, and sound steps are the
standard ones in `scripts/make.sh`.

## `cues.json` and clips

Clips reads `cues.json` with the same code and rules as cleanui: scenes with `in` kinds `slide`, `fade`, and
`cut`, an optional `band` of `top` or `mid`, beats named `<scene>-<what>`, and `sfx` rows naming a beat and one
of `pop`, `laser`, `click`. Read the `cues.json` structure section of [cleanui.md](cleanui.md) for the full table.

Each scene also needs a `clip`:

| Key | Meaning |
|---|---|
| `file` | Path under `assets/`, such as `assets/video/fold.mp4`. |
| `sha256` | The file's SHA-256. Pins the exact clip, so a swapped file fails the build. |
| `from` | Optional. Second inside the clip where the scene starts. Default `0`. |

```json
{"id": "toss", "in": "slide", "at": {"sentence": 3, "word": "Người"},
 "clip": {"file": "assets/video/toss.mp4", "sha256": "<hash>", "from": 1.5}}
```

The clip plays from `from` for the scene's whole length. `build.py` raises these errors:

| Error | Cause |
|---|---|
| `invalid clip` | No `clip`, `file` not under `assets/`, or `from` below 0. |
| `missing clip` | The file does not exist. |
| `clip hash mismatch` | `sha256` is missing or wrong. The message prints the file's actual hash. Check the clip is the right one, then paste the hash in. |
| `clip too short` | The clip ends before the scene does. Use a longer clip, an earlier `from`, or a shorter scene. |

### Callouts

An optional top-level `callouts` list puts a short label over the clip on a beat, such as the name of a part
when the narrator says it. Keep text out of the clips themselves; models draw it badly. Labels go here instead.

| Key | Meaning |
|---|---|
| `beat` | A name from `beats`. The label appears at that beat's time. |
| `text` | The label, one line. |
| `x`, `y` | The label's centre in frame pixels: `x` from 0 to 1080, `y` from 0 to 1920; in 16:9, `x` from 0 to 1920, `y` from 0 to 1080. |
| `arrow` | Optional. `up`, `down`, `left`, or `right` adds a pointer on that side of the label. |
| `hold` | Optional. Seconds on screen. Default: until the beat's scene ends. |

```json
"callouts": [{"beat": "fix-crease", "text": "Crease", "x": 540, "y": 1100, "arrow": "down", "hold": 1.5}]
```

The label is a pill with a `canvas` fill, an `accent` border and pointer, and `on-canvas` text, 46 px bold. It
rises in on its beat and fades out as its hold ends. It sits below the captions. Keep it clear of the caption band
and the platform's buttons: `npm run check` reports `outside_safe_zone` for a label too near the frame edge. In
testing, a label at `y` 1300 got that warning and one at `y` 1100 did not.

| Error | Cause |
|---|---|
| `unknown beat` | `beat` is not in `beats`. The message lists the beat names. |
| `invalid callout` | An entry is not an object, `text` is empty, `x` or `y` is outside the frame, `arrow` is not one of the four, or `hold` is not above 0. |
| `callout outside its scene` | `hold` runs past the end of the beat's scene. Shorten `hold`. |
| `invalid callouts` | `callouts` is not a list, or `parts/` lacks the `@@callouts@@` token. A project made before callouts needs the `#callouts` layer from the template's `scenes.part` and the `CALLOUTS` block from its `timeline.js`. |

## Scene markup

`parts/scenes.part` holds one `div.scene` per scene with a muted `<video>` filled from `cues.json`. The video is
scaled with `object-fit: cover`, so a 720x1280 clip fills 1080x1920 and a 16:9 clip is cropped at the sides.
Clip audio is never played. The end card is `#sc-ec`.

## Generating clips

1. Write one prompt per scene from a [prompt pack](#prompt-packs). Freeze the fixed blocks and change only the
   scene and action.
2. Make the clip. The author can generate it in any tool and save the MP4 to `assets/video/<scene>.mp4`.
3. If a video generation tool is connected, the agent may use it, but only after the author confirms each call.
   Every call sends the prompt, and any reference image, to an outside service and may cost credits. On the
   Colab media server, start it with `colab-session.py up --server media --models video`, then run
   `python scripts/gen-media.py video "<prompt>" -o assets/video/<scene>.mp4 --width 480 --height 832`.
   Wan 2.1 1.3B makes at most 129 frames, so `--frames 81 --fps 16` gives 5 s.
4. Probe each clip's length with `ffprobe`. Video tools often cannot set the length, so plan scene lengths around
   what came back.
5. Set `sha256` with `sha256sum assets/video/<scene>.mp4`.

`scripts/make-media.py` can trim a clip or hold a frame to make it longer. Narration, music, and sound effects come
from the normal pipeline, so ask the model for no speech or music.

## Prompt packs

A prompt pack is one markdown file per look. It holds the prompt text that stays the same in every scene, so all
the clips of a video share one look. Write each scene's prompt from the pack and change only the scene and the
action. A pack has these sections:

| Section | Holds |
|---|---|
| Page | The canvas colour behind the clips, and the `look.json` values that match it. |
| Style anchor | One paragraph that fixes the look: medium, line, shading, palette, viewpoint, and what the look is not. It is copied word for word into every prompt. |
| Framing | Where the subject sits in the 9:16 frame, clear of the caption band and the platform's buttons. |
| Negatives | What every prompt rules out, such as text and logos, and what the model tends to add to a given subject. |
| Motion prompts | How to write the camera move and the action of a clip. |
| Tested scope | What the pack was tested on, and what is untested. |

The packs:

- [Toon-shaded 3D miniature diorama](../prompt-packs/toon-diorama.md): a first frame from an image model, then a
  clip from an image-to-video model. Light pastel canvas.
- [Stickman A1 classic minimalist](../stickman-styles/a1-classic-minimalist.md) and
  [stickman A7 1930s rubber hose](../stickman-styles/a7-rubber-hose.md): clips from a text prompt. They predate this
  format. A1's `Choose the page` is its Page and its `Character anchor` is the style anchor; its `Rules` hold the
  negatives and the timed action. A7 splits the same content into four numbered blocks.

To add a pack, copy [toon-diorama.md](../prompt-packs/toon-diorama.md) to a new file in
[prompt-packs/](../prompt-packs/), replace each section, and fill Tested scope from a real video.

## Style frames and image-to-video

Make each scene in two steps when the look must hold across the whole video: a first frame from an image model,
then a clip from an image-to-video model that starts on that frame. A clip cannot repair its frame, so approve
every frame before making any clip.

1. Write each frame prompt as the pack's style anchor, then the scene, then the framing line. Keep the anchor
   word for word.
2. Generate each frame from its text prompt alone. Do not pass one approved frame as a reference image for the
   others: in testing, that made every composition alike, and four frames had to be made again from text with
   explicit framing. Fix a frame that drifts with sharper framing text.
3. Check each frame: the look, the object counts, the caption band clear, and no text or marks. Generate frames at
   9:16, the clip's aspect ratio.
4. Crop a corner mark or stray mark instead of generating again. Use one fixed crop for the whole video and scale
   back to the frame size. For example, for a mark in the bottom-right corner of a 768x1376 frame:
   ```bash
   ffmpeg -i frame.png -vf "crop=704:1252:0:0,scale=768:1376" frame-clean.png
   ```
5. Write the motion prompt from the pack, starting with the pack's style line. Without it the clip drifts in
   palette away from its frame.
6. Check each clip against its frame: the same look, no added objects, and motion no faster than asked. Then probe
   its length and set `sha256` as in [Generating clips](#generating-clips).
7. Log every attempt, kept or rejected, in a TSV in the project, such as `research/attempts.tsv`, with the columns
   tag, scene, duration, size, file id, verdict, and reason. The rejects show which prompt lines to change. The
   kept rows give the entries for the project's `SOURCES.md`.

## Look

`look.json` sets `palette.canvas`, `ink`, `unread`, `accent`, the `background`, and `caption.lit` and
`caption.unlit`. The canvas shows behind a slide or fade and behind the end card. Match it to the clips' page
colour.

`palette.on-canvas` is optional and defaults to `ink`. It colours text drawn on the canvas: the end-card brand and
slogan, and callout labels. The default `ink` is white, so set `on-canvas` to a dark colour on a light canvas.

## 16:9 layout

`new-project.py ... --theme clips --format 16x9` copies `themes/clips/16x9/layout.css` into `parts/`. `build.py`
adds it after the theme CSS. Read [style.md §10](../style.md#10-formats) first.

- Each clip fills 1920 x 1080 with `object-fit: cover`. Use landscape clips, 1280x720 or 1920x1080. A vertical clip
  loses most of its height. Ask the video model for 16:9.
- Keep callout labels in x 160 to 1760 and y 80 to 900, clear of the subtitle line at y 960 to 1024.
- Subtitles replace the captions below: one plain white line on a dark box at the bottom, with no word lighting
  and no `band`.
- The end card is centred in the landscape frame.

## Captions

Captions are 50 px, white with a dark halo, so they read over any footage. They sit in the top band unless a scene
sets `band: "mid"`. Keep important action out of the caption band when writing prompts.

## Sound map

The sample plays `thud` at the start, a `swoosh` on the hard cut into `fix` and into the end card, and a `click`
on the `fix-crease` beat. `cues.json` `sfx` is the source of truth. Music is the house bed under the voice.

## Determinism

Frames depend only on seek time. HyperFrames seeks each video to the frame for that time, and `sha256` pins the
clip bytes. `build.py` scans `parts/timeline.js` for the same banned APIs as neon3d's vignettes and fails the
build on a match. Generation happens before the build, never during render.

## Checks

```bash
python3 tests/clips-build-test.py
bash tests/theme-fixture.sh /tmp/sf-check-clips --theme clips | tail -1
```

The fixture makes a test-pattern clip per scene. Its hash is in `.github/workflows/ci.yml`. Then take snapshots as
in [verification.md](../verification.md).

## Open items

- Three prompt packs exist. A1 and A7 were tested upstream at 16:9 only. The toon diorama pack was tested on one
  9:16 video with no characters.
- A7 was accepted upstream with a kitchen reference image that is not bundled, so text-only clips may drift.
- Video tools may not output 1080x1920. Lower sizes are scaled up and look softer.

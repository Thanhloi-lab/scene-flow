# Stickman theme

Stickman is a flat 2D look for everyday explainers. A plain warm page carries one stick figure, a small dog, and
a few props: a phone, a cup, a hand, a pair of eyes, and a book. Every drawing is SVG made in code by the kit,
so there is no image file and no WebGL. Text on screen is the caption only.
Captions sit in the top band, or in the mid band on the scenes that set it. Spoken words turn ink and stay ink,
unread words are grey. Select it with `--theme stickman` when creating a project. Add `--format 16x9` for a
16:9 video; see "16:9 layout".

The drawings are ported from the B5 character explainer of kaomei/stickman-video-director, under the MIT License.
The license travels with the kit as `assets/stickman/LICENSE`.

## Create and build a project

```bash
python3 "<skill>/scripts/new-project.py" "<folder>" --name "Tên video" --voice "<recording>" --theme stickman
cd "<folder>"
```

The project root gets `cues.json`, `look.json`, and the sample `SCRIPT.md`, which is about putting the phone
down in the morning. The kit is copied to `assets/stickman/`. The alignment, caption, seam, and sound steps
are the standard ones in `scripts/make.sh`.

## `cues.json`, seams, and bands

Stickman reads `cues.json` with the same code and rules as cleanui: scenes with `in` kinds `slide`, `fade`, and
`cut`, an optional `band` of `top` or `mid`, beats named `<scene>-<what>` that must sit inside their scene, and
`sfx` rows naming a beat and one of `pop`, `laser`, `click`. Read the `cues.json` structure section of
[cleanui.md](cleanui.md) for the full table and the errors `build.py` raises. Like cleanui, stickman plays a
swoosh only on hard cuts.

## 16:9 layout

`new-project.py ... --theme stickman --format 16x9` copies `themes/stickman/16x9/` over the theme: `layout.css`,
which `build.py` adds after the theme CSS, and a 16:9 `scenes.part` with the sample drawings placed for the
wide frame. Read [style.md §10](../style.md#10-formats) first. In 16:9, these rules replace the caption bands:

- The frame is 1920 x 1080. Keep drawings in x 160 to 1760 and y 80 to 900, centred on x = 960. A hand or arm
  may enter from the frame edge.
- Subtitles: one plain line of white text, 44 px, on a dark box with its bottom 56 px above the frame edge, so
  about y 960 to 1024. There is no word lighting. Scenes take no `band`; `build.py` rejects one.
- A desk line spans the full 1920 px width.
- Keep each slot at its drawing's aspect ratio, as in 9:16. Scale a drawing so it fits the 820 px of height.
- The end card is centred: logo at top 240, brand at top 530, slogan at top 640.

## Drawings and scene markup

Each scene in `scenes.part` is a `div.scene.clip` with id `sc-<id>`, a wrapper `#w-<id>`, and
`@@start:<id>@@` and `@@dur:<id>@@` tokens. A drawing is an empty slot:

```html
<svg class="art" id="hook-man" data-art="figure" data-opts='{"pose":"stand","look":1}' aria-hidden="true"
     style="left:150px; top:760px; width:420px; height:609px;"></svg>
```

`timeline.js` calls `SK.fill(document)` first. The kit draws each slot once and sets its `viewBox` from the
drawing's bounds. Size each slot to the drawing's aspect ratio, or the drawing is letterboxed in its box.
`tests/stickman-build-test.py` checks every slot in the sample.

| `data-art` | `data-opts` | Aspect, width / height |
|---|---|---|
| `figure` | `pose`: `stand`, `seat`, `read`. `look`: gaze offset. `expression`: `smile` or `surprise`. | stand 0.690, read 0.829 |
| `dog` | `pose`: `ready`, `air`, `land`, `rest`. `tail`: wag angle. `blink`. | air 1.631 |
| `lapPose` | `dogPose`, `look`, `expression`, `tail`, `book`: a seated figure with the dog on its lap | 0.829 |
| `pawContact` | a paw touching a hand | measure with the kit |
| `phone` | `lit`: `true` shows the red notification screen | 0.619 |
| `cup` | `filled` | 1.190 |
| `hand` | `short` | 2.431 |
| `eyes` | `look`: `0` ahead, `1` down | 3.127 |
| `book` | none | measure with the kit |

To measure a drawing, run `node -e "global.window={};require('./assets/stickman/kit.js');console.log(window.SK.dog({pose:'rest'}).bounds)"` in the project.

A pose change is a swap: draw both poses in two slots at the same place, and switch them with `tl.set` on the
beat, as the sample does for the eyes and the dog. Motion between poses is GSAP on the slot: `pop`, `show`,
`bump` from `parts/script.js`, and plain `x`, `y`, `rotation`, `scale` tweens.

## Look

`look.json` sets the page and caption colours, as in cleanui: `palette.paper`, `surface`, `ink`, `on-ink`,
`unread`, `accent`, the `background` pattern (`dots`, `grid`, `gradient`, `plain`), and `caption.lit` and
`caption.unlit`. The sample uses a plain `#EBE7E1` page. The drawings keep the kit's own ink, paper, and red
colours; `look.json` does not recolour them.

## Sound map

Sounds come from the house set. The sample plays `thud` at the start, a `swoosh` on the hard cut into `eyes` and
on the cut into the end card, and a `pop` on four beats: the phone lighting up, the eyes looking down, the dog
landing, and the book. `cues.json` `sfx` is the source of truth. Music is the house bed under the voice.

## Determinism

Frames depend only on seek time. `build.py` scans `assets/stickman/kit.js` and `parts/timeline.js` for the same
banned APIs as neon3d's vignettes, such as `Math.random`, `Date`, `requestAnimationFrame`, timers, and network
calls, and fails the build on a match. The kit draws each slot once at load, and all motion is on the timeline.

## Checks

```bash
python3 tests/stickman-build-test.py
bash tests/theme-fixture.sh /tmp/sf-check-stickman --theme stickman | tail -1
```

The fixture hash is in `.github/workflows/ci.yml`. Then take snapshots as in [verification.md](../verification.md).

## Open items

- Only the B5 explainer drawings are ported. Other upstream styles are not part of the theme.
- The drawings use the kit's fixed colours, so a dark page needs new drawing colours in the kit.
- For stickman videos made with a video model, use the [clips](clips.md) theme.

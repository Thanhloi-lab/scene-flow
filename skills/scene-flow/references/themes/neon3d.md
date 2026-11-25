# Neon3d theme

Neon3d is a sequence of short 3D vignettes on a dark neon stage with bloom. Each vignette is one idea
from the script. It starts on a spoken word and ends where the next vignette starts. Select it with
`--theme neon3d` when creating a project.

## Create and build a project

Create the project from the skill directory. Pass a recording with `--voice` to prepare it during
project creation.

```bash
python3 "<skill>/scripts/new-project.py" "<folder>" --name "Tên video" --voice "<recording>" --theme neon3d
cd "<folder>"
```

The project root gets `vignettes.json`, a `vignettes/` folder with one module per vignette, and a sample
`SCRIPT.md` about AI reward hacking. Replace the sample script, vignettes, and anchors with your own.
Run the normal alignment steps to create `syl-times.json`, then build with `bash scripts/make.sh`.
Before `plan-beats.py`, set `SCENES` in `scripts/plan-beats.py` to cover every sentence of `SCRIPT.md`,
for example one entry per vignette. The default `SCENES` covers only sentences 1 to 5, and
`align-asr.py` fails on a longer script.

```bash
python scripts/asr.py small
python scripts/plan-beats.py
python scripts/align-asr.py
python scripts/syl-times.py
python scripts/fix-syl.py
bash scripts/make.sh
```

`scripts/build.py` validates `vignettes.json`, resolves every anchor against `syl-times.json`, and
prints a vignette table with each id, transition, anchor, start, and end. Fix any reported error before
previewing. Do not run `scripts/build.py` alone; it does not add captions.

## `vignettes.json` structure

The root object has one `vignettes` list. Vignettes play in list order.

| Field | Rule |
|---|---|
| `id` | Lowercase letters, digits, `-` or `_`. The module is `vignettes/<id>.js`. Ids are unique. |
| `anchor` | `{ "sentence": n, "word": "..." }`. The vignette starts when that word is spoken. The first vignette has no anchor and starts at 0. |
| `beats` | Optional object of name to anchor. Each beat must fall inside its own vignette. The module reads it with `kit.beat(name)`. |
| `in` | `{ "kind": "cut" \| "fly" \| "flash", "dur": seconds }`. Default kind `cut`. `dur` is 0.2 to 2.0; default 0.9 for fly and 0.3 otherwise. |

The last vignette ends when the end card starts. The end card starts at the later of 2.5 s after the
last vignette starts and 0.3 s after the last spoken syllable in `syl-times.json`, so it never
covers the narration.

## Transitions

| Kind | Behavior | Build rule |
|---|---|---|
| `cut` | Hard cut on the anchor word. | The voice must have a quiet 20 ms window below -45 dBFS in the 0.4 s before the anchor. |
| `fly` | The outgoing camera dives into the previous vignette's `portal()` object until its color fills the frame. The new vignette pulls back out of the same color. | The previous module must return `portal()`. `dur` must be at most 60% of the previous vignette. |
| `flash` | A short capped flash with time-seeded glitch slices. | At most 3 flash transitions in any 1 s, per WCAG 2.3.1. The shader caps flash brightness. |

Transitions between vignettes have no sound effects. The seam into the end card uses the
same blur push and sound cue as every scene cut.

## Vignette modules

Each module exports `build(kit)`. It runs once when the page loads and returns:

| Key | Required | Meaning |
|---|---|---|
| `scene` | yes | A `THREE.Scene`, usually from `kit.stage()`. |
| `camera` | yes | A Three.js camera, usually from `kit.camera(fov)`. |
| `update(t)` | yes | Poses the scene for local time `t`, in seconds since the vignette started. |
| `hero` | for checks | The main object, or a list of objects. The layout check keeps it clear of captions, watermarks, and a 24 px frame margin. |
| `portal()` | before a fly | Returns the object the camera dives into. Its `userData.portalColor` or material color sets the fill color. |

`update(t)` must depend on `t` only. It must not keep state between calls, because the renderer seeks
backward and forward. `build.py` rejects any vignette or kit file that contains these words, even in a
comment: `random`, `Date`, `performance`, `requestAnimationFrame`, `setAnimationLoop`, `setTimeout`,
`setInterval`, `Clock`, `Timer`, `getDelta`, `GlitchPass`, `FilmPass`, `fetch`, `XMLHttpRequest`,
`WebSocket`, and network URLs. Use `kit.rand(seed)` for seeded randomness.

Keep heroes above the caption band, which sits about 640 px above the bottom of the 1080 x 1920 frame. In 16:9, keep them above the subtitle line at y 960.
Typed labels sit near y 300.

## 16:9 layout

`new-project.py ... --theme neon3d --format 16x9` copies `themes/neon3d/16x9/layout.css` into `parts/`. `build.py` adds
it after the theme CSS and sets the canvas and the stage renderer to 1920 x 1080. Read
[style.md §10](../style.md#10-formats) first.

- The kit reads the frame from `#root` through `assets/neon3d/kit/frame.js` and exposes it as `kit.W` and `kit.H`.
  Without a page, as in Node tests, it falls back to 1080 x 1920.
- Cameras keep their vertical FOV and gain width, so a pose built for 9:16 shows more of the scene at the sides.
  Move the camera closer or narrow the FOV when the subject looks small.
- `kit.type()` centres on `kit.W / 2` and defaults to `y = kit.H * 5 / 32`: 300 in 9:16, about 169 in 16:9.
- Keep subjects and overlays in x 160 to 1760 and y 80 to 900. Subtitles replace the captions: one plain white line
  on a dark box at y 960 to 1024, with no word lighting.
- Write overlay positions from `kit.W` and `kit.H`, such as `y: kit.H - 200`, when a vignette must work in both
  formats.
- Watermarks sit in the corners and the end card is centred.

## Look: colors and background

`look.json` in the project root sets every colour and the background. Change the look there. Do not change
`theme.css`, `assets/neon3d/kit/look.js`, or the colours in a sample vignette.

At build time `build.py` writes the file into the page as `window.SF_LOOK`. The kit builds `PALETTE` and the
`stage()` defaults from it. `scripts/look.py` checks every value on each build. A colour is `#RRGGBB`, or the
name of another palette role whose value is `#RRGGBB`. A bad value stops the build and the message names the key.

| `look.json` key | Default | Drives |
|---|---|---|
| `palette.primary` | `#7C4DFF` | `PALETTE.primary`, the main hue. The default colour of `neon()`. Tints the sky and grid when `background.sky` is `null`. |
| `palette.secondary` | `#FF3DCB` | `PALETTE.secondary`, the second hue for characters and beams. |
| `palette.accent` | `#3DE8FF` | `PALETTE.accent`, highlights, label glow, and trails. |
| `palette.highlight` | `#FFB23D` | `PALETTE.highlight`, rewards, exits, and shortcuts. |
| `palette.good` | `#14E3B0` | `PALETTE.good`, passes and healthy states. |
| `palette.bad` | `#FF4D6A` | `PALETTE.bad`, alerts and failures. |
| `palette.ink` | `#F4F1FF` | `PALETTE.ink`, the overlay text and the page text (`--ink`). |
| `palette.muted` | `#D8CFF5` | The corner watermark text (`--muted`). |
| `palette.soft` | `#CFC4F0` | The end-card slogan (`--soft`). |
| `background.canvas` | `#0B0820` | `PALETTE.bg`, the page colour (`--bg-canvas`), the outline around captions, and the bottom of the sky. |
| `background.glow` | `#1E1145` | The centre of the page's radial background. |
| `background.edge` | `#07051A` | The edge of the page's radial background. |
| `background.sky` | `null` | The top of the 3D sky. `null` mixes `fog` 22% toward `primary`. |
| `background.fog` | `#120A2A` | `PALETTE.fog`, the distance fog, the middle of the sky, and the default `stage({ fog })`. |
| `background.floor` | `null` | The ground disc. `null` mixes `canvas` 35% toward `fog`. |
| `background.grid` | `true` | Shows the 24-unit grid on the ground, drawn darker than the sky colour. |
| `background.ground` | `true` | Shows the ground disc. |
| `caption.lit` | `#FFC247` | The word being spoken (`karaoke.py`). |
| `caption.unlit` | `#FFFFFF` | Words not yet spoken (`karaoke.py` and `--caption-unlit`). |

The defaults match the sample look as it shipped. `palette.soft` is an addition for the slogan colour.

Rules for new vignettes and models:

- Use `PALETTE.<role>` only, never raw hex. `PALETTE` holds the palette roles, `bg` (the canvas), and `fog`.
  If a scene needs a mood that no role gives, add a role to `look.json` and use it.
- The sample still has raw hex in five scenes: the `fog` and `top` values of `watch`, `metr`, `o3`, `reward`,
  and `monitor`, plus the white glints in `reward-core` and `thought-graph`. They match no role, so they stay.
  Do not copy them.
- In `model.json`, a colour option holds the role name that the vignette passes, such as `"accent"` for
  `PALETTE.accent`. No script reads these values.

## Kit

`assets/neon3d/kit/index.js` builds the `kit` object passed to `build`. The source files are the
reference for every option.

| Group | Members |
|---|---|
| Look, `look.js` | `PALETTE` (roles from `look.json`), `stage({ fog })`, `neon(color)` toon material with rim light, `glow(color, intensity)` for bloom, `halo(color)`, `canvasTexture` |
| GLB, `glb.js` | `loadGlb`, `validateClip`, `cloneGlb`, `clipPose`; see [Models](#models) |
| Motion, `motion.js` | `clamp01`, `lerp`, `ease`, `progress`, `pop`, `rand`, `dolly`, `orbit`, `pixels`, `trail`, `type` |
| Per vignette | `THREE`, `camera(fov)`, `beat(name)`, and `type(text, opts)` bound to the vignette's text layer |

Glowing parts use colors brighter than 1.0, so only they cross the bloom threshold. The kit ships no
characters or objects. The sample project's models in `vignettes/agent-bot/`, `holo-panel/`,
`maze-board/`, `reward-core/`, `server-tower/`, and `thought-graph/` show the theme's construction
style. Do not copy a channel's mascot.

## Models

The kit holds the look and the stage. Every character and object the script needs is a model:
an original module the agent builds once, or reuses from the channel library. Build and reuse
models with the `model-builder` sub-agent, or follow `agents/model-builder.md` yourself on hosts
without sub-agents.

A model lives in `vignettes/<name>/`, where `<name>` is kebab-case and is not a vignette id:

```text
vignettes/ship-name/
  ship-name.js     exports the factory
  model.json       name, theme, kind, factory, glb, clips, opts, scene_flow_version
  preview.png      one snapshot of the model
  ship-name.glb    optional
```

```js
// vignettes/ship-name/ship-name.js
export function shipName(kit, opts = {}) {
  return {
    group,             // root Object3D
    hero,              // Object3D or array, passed into the vignette's hero
    update(t, state),  // depends only on t; safe under out-of-order seeks
    portal,            // () => Object3D, the screen a fly transition enters
  };
}
```

- The factory takes everything from `kit` and never imports a kit file. It is `async` only when
  it loads a GLB.
- Vignettes import it with `import { shipName } from "./ship-name/ship-name.js";`. Do not list
  model folders in `vignettes.json`.
- `build.py` scans model folders with the same banned-API check as vignettes.
- GLB route: `const gltf = await kit.loadGlb("./vignettes/ship-name/ship-name.glb")`, then
  `const root = kit.cloneGlb(gltf)` and `const walk = kit.clipPose(root, gltf, "Walk")` in the
  factory, and `walk.pose(t)` in `update`. `kit.validateClip(modelName, clipName, vignetteId,
  names)` throws a clear error for a clip name the GLB lacks. `build.py` rejects GLBs that use
  Draco, meshopt, or KTX2.
- The channel library is `<channel>/library/<theme>/<name>/`, with the same files. Copy a library
  model into `vignettes/`; never import from the library.
- neon3d: build materials with `kit.neon`, `kit.glow`, and `kit.halo` so the model belongs to the
  theme. A vignette that ends in a `fly` transition must return `portal: () => model.portal()`.

## Checks

From a scene-flow source checkout, run the layout and determinism check on a built project:

```bash
CHROME_PATH="<path-to-chrome-headless-shell>" node "<checkout>/tests/neon3d-check.mjs" "<project>"
```

It scans for banned APIs, seeks each vignette out of order and compares frame hashes, rejects blank
frames, checks hero and label rectangles against captions, watermarks, and the frame edge, and fails on
console errors. It prints a budget table and ends with `NEON3D CHECK: PASSED` or
`NEON3D CHECK: FAILED - <reason>`. It runs WebGL in software, so a 9-vignette project takes several
minutes. Image quality and timing against the voice still need a contact sheet and a human viewer:

```bash
npx --yes hyperframes@0.9.84 snapshot --at "<t1>,<t2>" --no-end --timeout 170000 -o snapshots/neon3d
```

Render with the hardware GPU and check that the second line of the render summary says `hardware gpu`:

```bash
npx --yes hyperframes@0.9.84 render "<project>" --browser-gpu --player-ready-timeout 180000 -o out.mp4
```

On Intel Iris Xe, a 52.9-second sample took 129 seconds at `--quality draft` with 3 workers. SwiftShader
used 1 worker and captured 0.275 frames per second, about 96 minutes for the same video.

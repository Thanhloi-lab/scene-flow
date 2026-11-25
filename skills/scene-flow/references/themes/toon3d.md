# Toon3d theme

Toon3d is one cartoon 3D world with ink outlines, flat toon shading, and a light paper background. The
camera flies between setups in that world, the time of day changes between day, dusk, and night, and
callout pills with a leader line point at objects. Each vignette is one idea from the script. It starts
on a spoken word and ends where the next vignette starts. Select it with `--theme toon3d` when creating
a project.

## Create and build a project

Create the project from the skill directory. Pass a recording with `--voice` to prepare it during
project creation.

```bash
python3 "<skill>/scripts/new-project.py" "<folder>" --name "Tên video" --voice "<recording>" --theme toon3d
cd "<folder>"
```

The project root gets `vignettes.json`, `look.json`, a `vignettes/` folder with one module per
vignette and four sample models, and a sample `SCRIPT.md` about how a fridge moves heat. Replace the
sample script, vignettes, models, and anchors with your own. Run the normal alignment steps to create
`syl-times.json`, then build with `bash scripts/make.sh`. Before `plan-beats.py`, set `SCENES` in
`scripts/plan-beats.py` to cover every sentence of `SCRIPT.md`.

```bash
python scripts/asr.py small
python scripts/plan-beats.py
python scripts/align-asr.py
python scripts/syl-times.py
python scripts/fix-syl.py
bash scripts/make.sh
```

`scripts/build.py` validates `vignettes.json`, resolves every anchor and beat against `syl-times.json`,
and prints the `toon3d vignette table:` with each id, transition, anchor, start, and end. Fix any
reported error before previewing. Do not run `scripts/build.py` alone; it does not add captions.

## `vignettes.json` structure

The root object has an optional `light` and one `vignettes` list. Vignettes play in list order.

| Field | Rule |
|---|---|
| `light` | Root field. The time of day at the start: `day`, `dusk`, or `night`. Default `day`. |
| `id` | Lowercase letters, digits, `-` or `_`. The module is `vignettes/<id>.js`. Ids are unique. |
| `anchor` | `{ "sentence": n, "word": "..." }`. The vignette starts when that word is spoken. The first vignette has no anchor and starts at 0. |
| `beats` | Optional object of name to anchor. Each beat must fall inside its own vignette. The module reads it with `kit.beat(name)`. |
| `in` | The transition into this vignette; see [Transitions](#transitions). The first vignette may only use `{ "kind": "move", "open": true }`. |
| `sfx` | Optional list of `{ "beat": "<beat name of this row>", "sound": "pop" \| "laser" \| "click" }`. See [Sound](#sound). |

The last vignette ends when the end card starts. The end card starts at the later of 2.5 s after the
last vignette starts and 0.3 s after the last spoken syllable in `syl-times.json`, so it never
covers the narration.

## Shared worlds

Several vignettes can share one world. A world is a factory that builds the set once per page:

```js
const world = await kit.world("kitchen", kitchenWorld);
```

`kit.world(key, factory)` runs `factory(kit)` once and returns the same `{ scene, update?(time) }` to
every vignette that asks for `key`. A factory may also return a `THREE.Scene` alone. A world's
`update(time)` gets the film time. Put objects only one vignette shows into `kit.group`; the stage shows
that group only while its vignette is on screen or in a flight from or to it. Shared objects go into the
world. Export the world factory from one module and import it in the others, as the sample's `food.js`
imports `kitchenWorld` from `open.js`.

## Setting

`kit.stage()` builds the reference neighbourhood around every world by default: a paper yard of half-size
`yard`, 6 by default, inside a pink parapet with a cream cap and a gate toward the camera, a lawn, a street
with pavements and a dashed centre line behind the yard, rows of houses with framed windows, power poles with
sagging wires, picket fences, trees, and a sky dome that fades from white at the horizon to blue overhead.
Nothing but the parapet stands within `yard + clear` units of the origin, with `clear` 6 by default, so set
`yard` to cover the set and its apron; the sample uses 11 for the kitchen, 9 for the compressor, and 7 for
the bench. `seed` reshuffles the houses and trees. House windows are `windowMaterial`s, so they light at
dusk and night, and the sky dome follows the preset sky. `stage({ surroundings: false })` keeps the bare
paper ground of `size`. `kit.surroundings({ yard, clear, seed })` returns the setting as a group, and
`kit.SETTING` holds its sampled colours.

## Transitions

Each `in` is an object with a `kind`. Durations are in seconds and were measured on the reference at 30 fps.

| Kind | Fields | Behavior |
|---|---|---|
| `cut` | none | Hard cut on the anchor word. The voice must have a quiet 20 ms window below -45 dBFS in the 0.4 s before the anchor. |
| `move` | `dur` 0.43 to 1.37, default 25 frames (0.83 s); `ease` `inOut` (default) or `stop`; `occlude`; `light` | In the same world, the camera flies from the outgoing vignette's pose at the seam to the incoming vignette's start pose. Between different worlds, the camera dives into the outgoing world, a near-surface fill covers about 3 frames at mid-flight, and the camera backs out into the new world. Each fill is the pass-through surface: a lit wall slab with a white-framed paper window and an inked edge that slides across the lens, under the scene's light. |
| `move` with `open: true` | `dur` 1.0 to 3.0, default 76 frames (2.53 s) | First vignette only. A crane from high above down onto the first pose. The default shortens to 60% of a short first vignette. |
| `light` | `to` `day`, `dusk` or `night`; `dim` 0.3 to 1.0; `dur` 0.27 to 1.2, default 0.6 | A time-of-day change with `inOut` easing. It needs `to` or `dim`. |

- `ease: "stop"` puts the speed peak late, so the camera decelerates hard onto the new pose. The speed
  peaks are 45% for `inOut`, 70% for `stop`, and 10% for the opening crane.
- `occlude` on a same-world `move` adds the pass-through surface at mid-flight: `true` uses `palette.wall`,
  or give a `#RRGGBB` colour. On a move between worlds it only sets the wall colour. The surface covers the
  whole frame for about 3 frames and its edges show on the frame before and after.
- `light` on a `move` changes the time of day along the flight.
- The light state carries over: each vignette ramps from the state before its transition to the state after it.
- A `move` or `light` longer than 60% of its own vignette stops the build. Moves and light changes play
  inside the 3D scene and need no silence.

Unknown fields, kinds, eases, light names, or out-of-range values stop the build with an
`invalid transition` error that names the vignette.

## Vignette modules

```js
// vignettes/<id>.js
export async function build(kit) {
  const world = await kit.world("kitchen", kitchenWorld);
  const camera = kit.camera({ pos: [0, 3, 9], look: [0, 1.5, 0], fov: 32 });
  return {
    scene: world.scene,
    camera,
    update(t) { /* set everything from t, the local vignette time in seconds */ },
    hero,          // Object3D or array, used by the overlap check
  };
}
```

- The camera pose after `update(0)` is the start pose a `move` flies to.
- `update(t)` depends only on `t` and is safe under out-of-order seeks.
- Lighting comes from `vignettes.json`; the stage applies it every frame. Do not set the time of day in a module.
- `build.py` rejects `random`, `Date`, `performance`, `requestAnimationFrame`, `setAnimationLoop`,
  `setTimeout`, `setInterval`, `Clock`, `Timer`, `getDelta`, `GlitchPass`, `FilmPass`, `fetch`,
  `XMLHttpRequest`, `WebSocket`, and `http`, `https`, or `ws` URLs in vignettes, models, and
  `assets/toon3d/`, comments included. Use `kit.hash(n)` or `kit.rand(seed)` for variation.

## Captions

Captions sit in the top band at y 179 px, one line of 3 to 5 words in Be Vietnam Pro 80 px/800. Each word
is a grey ghost in `caption.unlit` until it is spoken, then turns `caption.lit` and stays lit until the
line is replaced. A line cuts in and out with no fade, with a 0.10 s gap before the next line.

Keywords turn `caption.key`, red by default, once spoken. Set them per video in `KEYS` in
`scripts/karaoke.py`:

```python
KEYS = ["tủ lạnh", "hơi nóng", "dàn lạnh", "ga lạnh", "máy nén", "dàn nóng", "giảm áp", "lưng tủ"]
```

A multi-word keyword is lit as one unit, like `COMPOUNDS`, and is matched without case or punctuation.
Replace the sample list for each video.

## 16:9 layout

`new-project.py ... --theme toon3d --format 16x9` copies `themes/toon3d/16x9/layout.css` into `parts/`. `build.py` adds
it after the theme CSS and sets the canvas and the stage renderer to 1920 x 1080. Read
[style.md §10](../style.md#10-formats) first.

- The kit reads the frame from `#root` through `assets/toon3d/kit/frame.js` and exposes it as `kit.W` and `kit.H`.
  Without a page, as in Node tests, it falls back to 1080 x 1920.
- Cameras keep their vertical FOV and gain width, so a pose built for 9:16 shows more of the scene at the sides.
  Move the camera closer or narrow the FOV when the subject looks small.
- `bigText` and `label` centre on `kit.W / 2`. Callout pills sit between y 80 and 860 instead of 362 and 864.
- Keep subjects and overlays in x 160 to 1760 and y 80 to 900. Subtitles replace the captions: one plain white line
  on a dark box at y 960 to 1024, with no word lighting.
- Write overlay positions from `kit.W` and `kit.H`, such as `y: kit.H - 200`, when a vignette must work in both
  formats.
- Watermarks sit in the corners and the end card is centred.

## Look: colors and background

`look.json` in the project root sets every colour. Change the look there. Do not change `theme.css`,
`assets/toon3d/kit/look.js`, or the colours in a sample vignette.

At build time `build.py` writes the file into the page as `window.SF_LOOK`. The kit builds `PALETTE` and
the light presets from it. `scripts/look.py` checks every value on each build. A colour is `#RRGGBB`, or
the name of another palette role whose value is `#RRGGBB`. A bad value stops the build and the message
names the key.

| `look.json` key | Default | Drives |
|---|---|---|
| `palette.paper` | `#D8D8C8` | `PALETTE.paper`, paper surfaces. |
| `palette.ground` | `#D6D2C7` | `PALETTE.ground`, the default `stage()` yard. |
| `palette.grass` | `#9BD06B` | `PALETTE.grass`. |
| `palette.wall` | `#EFC7AD` | `PALETTE.wall`, walls and the default near-surface fill of a `move`. |
| `palette.shade` | `#9F88A5` | `PALETTE.shade`, the shadow tint. |
| `palette.ink` | `#18191E` | `PALETTE.ink`, text on cards and the end card. |
| `palette.outline` | `#1C1C20` | `PALETTE.outline`, the `ink()` outline and the callout pill border. |
| `palette.accent` | `#DD3428` | `PALETTE.accent`, alerts and the X mark. |
| `palette.highlight` | `#FCD53E` | `PALETTE.highlight`, the big yellow text. |
| `palette.good` | `#2D884E` | `PALETTE.good`, the card title bar and the check mark. |
| `palette.card` | `#E6E6E1` | The 2D card background. |
| `palette.pill` | `#FAFCFB` | The callout pill background. |
| `background.sky` | `#E0E8E2` | The day sky. |
| `background.sky-dusk` | `#D7C4BC` | The dusk sky. |
| `background.sky-night` | `#33426F` | The night sky. |
| `background.window` | `#FBFCB6` | Lit windows and string lights at night. |
| `caption.lit` | `#18191E` | A spoken caption word. |
| `caption.unlit` | `#A5A6AA` | A caption word not yet spoken. |
| `caption.key` | `#DD3428` | A spoken keyword from `KEYS`. |

## Kit

Every vignette's `build(kit)` gets the kit. Times are seconds of local vignette time. `kit.frames(n)`
converts 30 fps frames to seconds.

| Group | Members |
|---|---|
| World | `world(key, factory)`, `group`, `beat(name)` |
| Look | `PALETTE`, `PRESETS`, `toon(color, { map, emissive })`, `ink(object, { width = 2.5, color, shadows = true })`, `windowMaterial(day, lit?)`, `paperTexture(repeat)`, `stage({ ground, size, shadow, color, repeat, direction, surroundings, yard, clear, seed })`, `surroundings({ yard, clear, seed })`, `SETTING`, `lightRig()`, `canvasTexture(w, h, draw)` |
| Camera | `camera({ pos, look, fov })`, `setPose(cam, pose)`, `blendPose(a, b, x, arc)`, `fly(cam, t, { from, to, start, dur = 25 f, ease: "inOut" \| "stop" \| "open" \| "drift", arc })`, `drift(cam, t, { from, to, start, dur = 40 f })`, `crane(cam, t, { pos, look, height, start, dur })`, `push(cam, t, { pos, look, amount, start, dur })`, `orbit(cam, t, { center, radius, height, angle, speed })` |
| Motion | `clamp01`, `lerp`, `ease(x, "in" \| "out" \| "inOut" \| "linear")`, `flight(x, peak)`, `overshoot(x, { over, at })`, `progress(t, start, dur)`, `frames(n)`, `pop(t, start, dur)`, `hash(n)`, `rand(seed)`, `viNumber(value, decimals)` |
| Effects | `beads(points, { distance, fov, color, glow, start, end, closed, speed, spacing, reverse })` returns `{ group, update(t) }`; `popIn(object, t, start, { dur })`; `popSeq(objects, t, start, { span = 62 f, dur })`; `counter({ from, to, start, dur, steps, decimals, prefix, suffix })` returns `value(t)`; `pxToWorld(px, distance, fov)`; `timeOfDay(from, to, x, { fromDim, toDim })` |
| Overlays | `callout`, `card`, `bigText`, `label`, `mark`, `sweep`, `screenOf(anchor, camera)`; see [Markup catalogue](#markup-catalogue) |
| GLB | `loadGlb`, `cloneGlb`, `clipPose`, `validateClip` |

## Markup catalogue

Overlays are 2D HTML in the vignette's layer. Declare them in `build` or `update` with a start time
`at` and a `hold` in seconds; the stage draws them after `update`. An `anchor` is an `Object3D` or
`[x, y, z]`, tracked on screen every frame.

| Call | Use |
|---|---|
| `callout({ text, anchor, at, hold = 1.5, gap = 230, place, dx })` | White pill with a dark border, a leader line, and a dot on the anchor. Text 62 px/800; pill 120 px high. Pills keep 43 px from the frame edge and sit between y 362 and 864, below the caption band. |
| `card({ title, body, at, hold = 2.5, anchor, x = 80, y = 400, width = 620 })` | 2D card with a title bar and a 56 px body. |
| `bigText({ text, at, hold = 1.5, x = 540, y = 640, size = 104 })` | Big yellow text. |
| `label({ text, at, hold = 1.5, x = 540, y = 640, size = 62, color })` | Plain label. |
| `mark({ kind: "x" \| "check", anchor, at, hold = 1.2, size = 150 })` | X or check mark on an anchor. |
| `sweep({ at, dur = 24 f })` | Diagonal sun sweep across the frame. |

Keep text at 62 px or more, per style.md §3. The reference callout text is about 45 px; the theme uses the
floor and scales the pill, border, leader line, and dot by 62/45.

## Models

The kit holds the look, the camera, and the overlays. Every character and object is a model: an
original module built once, or reused from the channel library. Build and reuse models with the
`model-builder` sub-agent, or follow `agents/model-builder.md` yourself on hosts without sub-agents.
The folder layout, `model.json`, GLB route, and channel library rules are the same as in the
[neon3d guide](neon3d.md#models). The sample models are `kitchen`, `fridge`, `compressor`, and `food`.

```js
// vignettes/fridge/fridge.js
export function fridge(kit, opts = {}) {
  return {
    group,             // root Object3D
    hero,              // Object3D or array, passed into the vignette's hero
    update(t, state),  // depends only on t; safe under out-of-order seeks
  };
}
```

- Build materials with `kit.toon(color)` and call `kit.ink(group)` once, so every mesh gets the outline
  and shadows.
- A model that sets a whole place can be the factory of a shared world; see [Shared worlds](#shared-worlds).
- Toon3d models need no `portal()`.

## Sound

Toon3d uses the house set in `assets/audio` only, mixed by `scripts/add-sfx.py`. `build.py` writes the
cues into `ledger.json`.

| Event | Sound | Gain |
|---|---|---|
| Hard `cut` between vignettes | `swoosh` | 0.70 |
| Seam into the end card | `swoosh` | 0.70 |
| `sfx` row with `pop`, such as a callout appearing | `pop` | 0.40 |
| `sfx` row with `laser` | `laser` | 0.55 |
| `sfx` row with `click` | `click` | 0.60 |
| `move` and `light` transitions | none | |

Pops are rationed per style.md §7: at least 3.0 s apart, and none within 0.5 s of a swoosh or of the
end card. `build.py` prints each dropped pop, for example `sfx: pop at 19.10 dropped, 1.60 s after the
last pop`. The reference video uses dings and pops on each label; the house set has no ding, so the
theme maps labels to rationed pops.

## Checks

Build with `bash scripts/make.sh` and read the printed toon3d vignette table and any dropped pops.
From a scene-flow source checkout, `python3 tests/toon3d-build-test.py` covers the build rules.
Image quality and timing against the voice need a contact sheet and a human viewer:

```bash
npx --yes hyperframes@0.9.84 snapshot --at "<t1>,<t2>" --no-end --timeout 170000 -o snapshots/toon3d
```

Take snapshots in the middle of each `move` and `light` transition. Check that callouts stay inside the
frame and never overlap the caption band. Render with the hardware GPU and check that the second line of
the render summary says `hardware gpu`:

```bash
npx --yes hyperframes@0.9.84 render "<project>" --browser-gpu --player-ready-timeout 180000 -o out.mp4
```

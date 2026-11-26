# Cleanui theme

Cleanui is a flat 2D explainer look for short narrated videos about working with AI tools. A warm
off-white page with a faint dot grid carries white icon tiles with soft shadows, product marks, a chat card,
a checklist, a screenshot slot, media cards for the author's footage, and one original teal mascot at each chapter opener. Text on screen is short:
a chapter title, product names, and the picture's own labels. The spoken line stays in the captions only.
Captions sit in the top band, or in the mid band on the scenes that set it. They show one word at a time:
spoken words turn ink and stay ink, unread words are grey.
Select it with `--theme cleanui` when creating a project. There are no 3D assets and no WebGL.

This theme has no vignettes. Its scene list, beats, and sounds live in `cues.json`, and its sample
`SCRIPT.md` is about splitting work between AI tools.

## Create and build a project

```bash
python3 "<skill>/scripts/new-project.py" "<folder>" --name "Tên video" --voice "<recording>" --theme cleanui
cd "<folder>"
```

The project root gets `cues.json` and the sample `SCRIPT.md`. The theme assets are copied to
`assets/cleanui/` (mascot and starburst art). The alignment, caption, seam, and sound steps are the
standard ones in `scripts/make.sh`.

## `cues.json` structure

`cues.json` has three keys. Times are never typed in by hand. Each one is an anchor, a sentence number and
a word, resolved against `syl-times.json` by `build.py`.

| Key | Meaning |
|---|---|
| `scenes` | Ordered scene list. The first scene starts at 0 and has no `in` or `at`. Every later scene needs `in` and `at`. A scene may set `band` and `media`. |
| `beats` | Named anchor words that drive the motion. The name is `<scene>-<what>` and the anchor must sit inside its scene. |
| `sfx` | Sound per beat. Each row names a beat and one of `pop`, `laser`, `click`. |

Scene `in` kinds:

| `in` | Seam into the scene | Ledger type | Swoosh | Motion |
|---|---|---|---|---|
| `slide` | Blur slide left. The outgoing scene blurs out in 0.20 s, the incoming scene clears from 8 px blur in 0.47 s. | none (x-axis cut row) | no | blur only, on top of the x-axis cut |
| `fade` | Dissolve. The outgoing scene fades out in 0.23 s, the incoming scene fades in over 0.27 s. | `hard` | no | opacity only, no blur |
| `cut` | Hard cut. Visibility only, no motion. | `hard` | yes | none |

The end card `ec` always starts with a hard cut, so it gets a swoosh. Its time is the later of the last scene
plus 2.50 s and the last spoken syllable plus 0.30 s.

Scene `band` (optional, default `top`):

| `band` | Caption top edge | Use |
|---|---|---|
| `top` | y 170 | default |
| `mid` | y 980 | scenes whose top area holds a large marks or a tile, such as the done scene, and every media scene |

Rules that `build.py` enforces with an error:

- Scene ids are lowercase letters or digits, unique, and not `ec`.
- Scene start times are strictly increasing.
- `in` must be `slide`, `fade`, or `cut`. The former `open` kind is removed, and a build with `open` fails with `invalid in`.
- `band` must be `top` or `mid`. Any other value fails with `band must be one of`.
- A beat name must start with an existing scene id, and its time must fall inside that scene.
- A sound must name an existing beat and one of the three sound names.

## Media cards: talking heads, live action, and AI footage

A scene may show one media card: the author's talking head, live-action b-roll, AI-generated clip, screen
recording, or still. The look comes from reference video 01 of `@ayaichonguoidilam` (2026-11-21), at 8 to 14 s
and 46 to 48 s. The card is 16:9, 936 by 527 px at x 72, y 400, radius 28 px, with the tile shadow. On its scene's
start it slides in from 260 px right, tilted 6 degrees, scaled 1.06 and blurred 10 px, and settles in 0.53 s
(`power3.out`). The seam blurs it out with its scene. The entry values are read by eye from 15 fps frames, not
measured per pixel. The caption reads under the card in the mid band, as in the reference.

```json
{"id": "talk", "in": "slide", "at": {"sentence": 3, "word": "Tên"},
 "media": {"file": "assets/video/talk.mp4", "sha256": "<hash>", "from": 1.5}}
```

| Key | Meaning |
|---|---|
| `file` | Path under `assets/`. `.png`, `.jpg`, `.jpeg` and `.webp` are stills; any other file is a muted video. |
| `sha256` | The file's SHA-256. A swapped file fails the build, and the message prints the actual hash. |
| `from` | Videos only. Second inside the clip where the scene starts. Default `0`. |

A media scene defaults to `band` `mid`; `top` fails with `needs band mid`. Its markup in `scenes.part` is an
untimed scene, because a video must not sit inside a timed element. `build.py` fills the slot with a timed
`<video class="clip media">` or an `<img class="media">`:

```html
<div class="scene" id="sc-talk">
  <div class="wrap" id="w-talk">@@media:talk@@</div>
</div>
```

Use landscape footage. The card is cover-fit, so a vertical clip loses its top and bottom; a vertical clip that
must play whole belongs in the clips theme. The video plays muted; the voiceover stays the only voice track.

`build.py` errors: `invalid media`, `missing media`, `media hash mismatch`, `media too short`, and
`missing media slot` when `scenes.part` lacks exactly one `@@media:<id>@@` for the scene.

## Scene markup and tokens

Each scene in `scenes.part` is a `div.scene.clip` with id `sc-<id>` and a wrapper `#w-<id>`. Its
`data-start` and `data-duration` use `@@start:<id>@@` and `@@dur:<id>@@`, which `build.py` fills in.

`timeline.js` reads beat times through `@@t:<beat>@@`. It calls the shared helpers in `parts/script.js`
(`pop`, `show`, `bump`, `tl`). Two tokens come from `build.py`:

- `@@slides@@` holds the blur and fade seams. `timeline.js` adds the blur or opacity tweens for each one.
- `@@bands@@` holds the caption band per scene, and `timeline.js` sets `.kc` top at each scene start.

`timeline.js` must end with the tail pin `tl.set({}, {}, @@end@@);`, because `karaoke.py` requires exactly one.

The screenshot slot `.shot` is an empty styled frame. It holds no image and no text. The author places a
screenshot there in a later step, so a slot never carries a third-party image.

Text sizes:

- Chapter title: `.h1.chap` with `.bot` at 104 px, weight 800. This is the style.md floor for chapter titles. It is
  one line and it is a short label, not the spoken sentence.
- In-scene headline: `.h1` with `.top` at 72 px and `.bot` at 88 px. The sample uses none, because the caption
  already carries every spoken line.
- Number and step counter: `.num` at 104 px, accent colour.
- Number callout: `.callnum` at 120 px, weight 800, white, on a starburst.
- Label pill: `.label` at 62 px, weight 800, white on the ink pill (style.md section 3 label size).

## On-screen text and the sample scene plan

The rules come from style.md sections 3 and 4. Each scene shows only what the caption does not:

- The hook has a radial ray overlay behind the two product marks. The marks pop in on their words, and the names sit under them.
- Each chapter opener has a number, a short title that the chapter's word reveals (`ch1-title` on "viết",
  `ch2-title` on "kiểm"), a large icon tile that shows the meaning (sparkles for a draft, a search glass for a
  check), a starburst, and the teal mascot.
- The draft card body is a structure outline, "Mở bài · Thân bài · Kết luận". It is not the spoken line.
  Below the card, an empty screenshot slot waits for the author's image.
- The checklist is three chips under the ChatGPT tile. They are a picture of the list, not a copy of the sentence.
- The pick scene shows the two product marks, a starburst with the number "2", a dashed leader, and the label
  "Claude". The label is a product name, not the spoken verb.
- The done scene shows a file tile, a download glyph, and a two-line terminal mock: the command and the saved
  file name. Its caption uses the mid band.
- The ask scene shows the two product marks, the send button, and a chrome sphere, with no question text.

No scene shows a word from its spoken line as a headline or label. Product names and the picture's own labels
are the only text.

## Look: colors and background

`look.json` in the project root sets every colour and the page background. Change the look there. Do not change
`theme.css`, a scene, or `timeline.js` to change a colour.

At build time `build.py` writes the palette as CSS variables (`--paper`, `--ink`, and so on) and writes the page
pattern from `background`. `karaoke.py` reads the `caption` colours. `scripts/look.py` checks every value on each
build. A colour is `#RRGGBB`, or the name of another palette role whose value is `#RRGGBB`.

| `look.json` key | Default | Drives |
|---|---|---|
| `palette.paper` | `#F5F5F5` | `--paper`, the page behind the pattern |
| `palette.surface` | `#FFFFFF` | `--surface`, icon tiles, the chat card, chips, the screenshot slot, and the OpenAI tile |
| `palette.ink` | `#1F1F1F` | `--ink`, text, the label pill, the chip tick box, the leader lines, and the OpenAI mark |
| `palette.on-ink` | `surface` (`#FFFFFF`) | `--on-ink`, text on the label pill |
| `palette.on-accent` | `#FFFFFF` | `--on-accent`, the number callout and the send button icons |
| `palette.unread` | `#A3A3A3` | `--unread`. The page reads it through `caption.unlit`. |
| `palette.accent` | `#D97656` | `--accent`, the chapter number, the send buttons, the starburst, and the radial rays |
| `palette.mascot` | `#2A9D8F` | The teal mascot body |
| `palette.face` | `#1C1C1C` | The mascot's eyes and smile |
| `palette.term` | `#141414` | `--term`, the terminal panel |
| `palette.term-text` | `#39D353` | `--term-text`, the terminal text |
| `palette.term-dim` | `#8F8F8F` | `--term-dim`, dimmed terminal text |
| `palette.line` | `#E4E4E4` | `--line`, the screenshot slot border |
| `background.kind` | `dots` | `dots`: radial dots. `grid`: 1 px lines. `gradient`: a top-to-bottom gradient from `color` to `to`. `plain`: no pattern. |
| `background.color` | `#DADADA` | The dot or line colour, or the top of a gradient |
| `background.to` | `paper` (`#F5F5F5`) | The bottom of a gradient. The other kinds ignore it. |
| `background.pitch` | `60` | The pattern pitch in px, from 10 to 200. Dots sit half a pitch in from the edge. |
| `caption.lit` | `ink` (`#1F1F1F`) | The spoken word. A read word keeps this colour. |
| `caption.unlit` | `unread` (`#A3A3A3`) | Words not yet read |

Sources of the defaults: the page, ink, accent, and unread values come from the SPEC and the reference frames.
The 60 px dot pitch is a SPEC value. The reference pitch of 156 px was read from one frame and is not confirmed.
The mascot, face, and terminal values are original designs.

Fixed colours that the look does not change: `--claude` in `theme.css` (`#D97757`) is Claude's brand tile, and
its white glyph and the Claude header in the chat card keep white. The product marks, the chrome sphere, the
drop shadows, and the white mask stroke of the pick leader are fixed too.

Rules for new scenes and CSS:

- Use `var(--<role>)` only, never raw hex. For a tint, use `color-mix(in srgb, var(--accent) 22%, transparent)`,
  as the radial rays do.
- A dark look changes only `look.json`. The dark example below was rendered and checked. It sets `paper` to
  `#141617`, `surface` to `#1E2124`, `ink` to `#EDEDED`, `on-ink` to `paper`, `unread` to `#8A8F96`, `line` to
  `#33383E`, `term` to `#0B0C0D`, and `background` to `kind` `grid` with `color` `#2F3439`.

## Type

Typeface: Be Vietnam Pro, weights 600, 700 and 800, subset woff2 in `assets/fonts/`, under SIL OFL 1.1.
Caption text is 54 px at weight 700. Chips are 44 px, labels 62 px, body lines 44 to 56 px. Nothing is
below the 40 px floor.

## Captions

- Top band, top edge at `y = 170`, just under the platform top bar, so the main content gets the most room. Mid band, top edge at `y = 980`, set per
  scene with `band`. The caption box is 160 px high in both bands.
- `maxu` 6 units and `maxc` 40 characters per line, from the cleanui settings in `scripts/karaoke.py`. Per-word
  timing comes from `syl-times.json`.
- Unread words use `caption.unlit` (default `#A3A3A3`). A word that is being read takes `caption.lit` (default
  `#1F1F1F`) at its start and keeps it, because the theme is `sticky`. Read words never fade back.
- No text halo. The lit and unlit shadows are both `LIT`, a transparent value.

## Frame layout

- Center every visual on x = 540, the caption axis. Leave no extra right margin.
- The main content gets the largest area: fill the band from the caption bottom, y 330, to y 1560, and center it in that band. Scale cards and tiles up until the widest one leaves about 40 px at each frame edge.
- Put a footer row, such as a step dock, at y 1580 to 1730, below the main content.
- A scene or moment built on a real screenshot or photo fills the whole 1080 x 1920 frame, with no card border, radius, or shadow. The caption sits on a frosted pill: `.capbg`, left 21, top 150, 1038 x 110, radius 55, white at 0.82 opacity, backdrop blur 14 px. Pan and zoom the image so each focus point sits near y 945 and below the pill. Fade the pill in and out with the image when the scene has other parts. If the scene carries a scale transform, size the image box to the inverse of that transform so it still covers the frame.

## 16:9 layout

`new-project.py ... --theme cleanui --format 16x9` copies `themes/cleanui/16x9/` over the theme: `layout.css`,
which `build.py` adds after the theme CSS, and 16:9 versions of `scenes.part` and `cues.json`. Read
[style.md §10](../style.md#10-formats) first. In 16:9, these rules replace Captions and Frame layout:

- The frame is 1920 x 1080. Keep the main content in x 160 to 1760 and y 80 to 900, centred on x = 960.
- Subtitles: one plain line of white text, 44 px, on a dark box with its bottom 56 px above the frame edge, so
  about y 960 to 1024. There is no word lighting. Scenes take no `band`; `build.py` rejects one.
- Titles `.h1` and `.num` start at x 160. Chat, shot, and terminal cards are 800 px wide, so two fit side by side.
- A media card is 1344 x 756 at left 288, top 96. The frosted pill `.capbg` is hidden. A real screenshot or photo
  fills the whole 1920 x 1080 frame.
- A leader SVG uses `viewBox="0 0 1920 1080"`.
- The end card is centred: logo at top 240, brand at top 530, slogan at top 640.

## Cards, tiles, and components

- Icon tile: white, 184 px, radius 40 px, soft shadow `0 18px 40px rgba(0,0,0,0.14)`.
- Product tile: the product mark on its own tile. Claude uses the fixed brand colour `#D97757` (`--claude`) with a
  white mark. ChatGPT uses the surface colour with an ink mark. Both marks come from `assets/logos/` through the `mk-claude` and `mk-openai`
  symbols in `head.part`, as style.md section 6 requires.
- Chat card: 936 by 520 px, radius 36 px, Claude header, body at 56 px, accent send button of 88 px.
- Screenshot slot: 936 by 420 px, radius 28 px, surface colour, 2 px `line` border, empty.
- Media card: 936 by 527 px, radius 28 px, tile shadow, the author's clip or still, cover-fit.
- Checklist chip: white pill, `width: auto` (min 220 px, max 936 px) by 68 px, square tick box, 44 px text. Three chips stack at 90 px pitch,
  centred at x 390 under the ChatGPT tile.
- Large icon tile: 320 by 320 px, radius 72 px, glyph 170 px. Used for chapter openers and the done scene.
- Terminal panel: near-black `term` (`#141414`), 936 by 340 px, radius 28 px, green `term-text` (`#39D353`) at 44 px.
  It is an original CSS mock, not a screenshot.
- Black label pill: 78 px high, 62 px text at weight 800, `on-ink` text on the `ink` pill.
- Starburst: `assets/cleanui/starburst.svg`, 180 px by default. The chapter bursts and the pick burst change
  size and rotation with inline styles.
- Chrome sphere: 200 px, a CSS radial gradient with a soft shadow. It holds no image.
- Download glyph: 150 px, a dashed ring with the Lucide download icon at 70 px in the centre.
- Radial rays: 1000 px circle, accent rays from a conic gradient, faded out at the rim by a radial mask.

- Horizontal rows (`.crow` / `.cslot`): never hard-code `left:` pixel offsets for 2–4 column rows of nodes, slots, or cards. Wrap the row in `.crow` (`display: flex; justify-content: space-evenly`) and place each icon + label inside `.cslot` with `white-space: normal` so `>= 40 px` text never collides across columns.

## Camera and transition timings

No camera moves. All motion is 2D: slides, blur, dissolves, pops, and draws.

| Move | Timing |
|---|---|
| Blur slide | 0.20 s exit blur to 8 px (`power3.in`), 0.47 s entry clear from 8 px (`power4.out`) |
| Dissolve | 0.23 s exit fade (`power1.in`), 0.27 s entry fade (`power1.out`) |
| Hard cut | 0 s, visibility only |
| Pop on beat | `pop()` with `back.out(1.6)`, 0.5 s |
| Press on send button | `bump()` to 0.86 scale, 0.12 s down, 0.3 s back |
| Pick emphasis | Claude tile `bump` to 1.08, ChatGPT tile to 0.35 alpha over 0.3 s |
| Leader draw | dashed path drawn through a mask, 0.43 s, `power2.out`, after a 0.1 s fade in |
| Radial rays | scale 0.6 to 1 and opacity 0 to 1 over 0.2 s, fade out over 0.3 s starting 0.2 s later |
| Terminal slide | 0.53 s from x -110% and blur 8 px to rest (`power3.out`) |
| Download ring | dash offset 0 to -38 over 0.8 s, linear |
| Media card entry | 0.53 s from x +260 px, rotation 6 degrees, scale 1.06 and blur 10 px to rest (`power3.out`) |

Seams are stamped into `index.html` by `motion-doctrine`'s `seam-stamp.mjs` from `ledger.json`. Slide rows
carry no `type` key and use the x axis. Fade and cut rows are `hard`, which seam-stamp turns into visibility
only. The blur and the opacity tweens come from `@@slides@@` in `timeline.js`.

## Patterns and where the kit uses them

The patterns come from the cleanui reference breakdown (`research/theme-cleanui/SHOTS.md`, section 8).
Each row names the kit part that implements it.

| Pattern | Kit part | Used in the sample |
|---|---|---|
| P01 hard cut | `cut` seam, `hard` ledger row | hook to ch1, draft to ch2, check to pick, ask to ec |
| P02 blur slide | `slide` seam, `SLIDES` blur tweens | ch1 to draft, pick to done, done to ask |
| P03 dissolve | `fade` seam, `SLIDES` opacity tweens | ch2 to check. The ledger technique name is `dissolve`; the tween changes opacity only, with no blur. |
| P04 pop | `pop()` helper | marks, bursts, mascots, chips, file tile, sphere |
| P05 radial overlay | `#hook-radial` | hook |
| P06 leader line draw | `#pick-leader`, `#pick-draw` | pick |
| P07 number callout | `.callnum` on a starburst | pick, "2" |
| P08 starburst variants | `.burst` with inline size and rotation | ch1, ch2, pick |
| P09 black label pill | `.label` | pick, "Claude" |
| P10 caption word highlight | `karaoke.py` with `.kin`, `.kw`, `.kb` | every scene |
| P11 terminal slide with blur | `#done-term` | done |
| P12 chrome sphere | `.sphere` | ask |
| P14 dashed download glyph | `.glyph`, `#done-glyph` | done |

Not in the kit: P13 composited hands, dropped by the SPEC, and P15 the dog mascot, which is a third-party
character and is not cloned.

## Sound map

Sounds come from the house set in `assets/audio/` only. No Freesound clips are used.

| Sound | Use | Level |
|---|---|---|
| `thud` | start of the video, added by `add-sfx.py` | house default |
| `swoosh` | hard cut seams only: hook to ch1, draft to ch2, check to pick, ask to ec | house default, see the rule below |
| `pop` | pop beats, such as the hook marks, chapter mascots, check chip, and pick number | `G_POP` |
| `laser` | send button press, pick | `G_LASER` |
| `click` | reserved for numbers, not used in the sample | `G_CLICK` |

The sample's beats and sounds are the rows in `cues.json` `sfx`. The file is the source of truth.

Music: `bgm-chill-background.mp3`, the house bed, under the voice. In the sample build the bed sits 12 dB
under the voice. The reference tempo is estimated at 87 BPM, with low confidence. The genre is not
verified, see the open items below.

### Theme rule: swoosh only on hard cuts

This rule is specific to cleanui. It overrides the house rule in `style.md` section 7, which puts a swoosh
on every cut. `style.md` is unchanged.

- Each ledger seam row carries `swoosh`. `add-sfx.py` adds a swoosh only when the flag is true. Its default
  is true, so other themes are unchanged.
- cleanui sets `swoosh` true for `cut` seams only. Slide and fade seams are false.
- Slides and fades do not play a swoosh, so the blur or the dissolve carries the transition without extra sound.

## Original assets and what cleanui does not use

Cleanui uses only redistributable or original assets. Every file is listed in
`skills/scene-flow/assets/SOURCES.md`.

- Mascot: an original teal squircle with two dot eyes and a smile. `stage.part` draws it inline from the geometry
  of `assets/cleanui/mascot.svg`, so `mascot` and `face` colour it. The SVG is not referenced by the scenes.
- Starburst: an original six-ray accent. `stage.part` draws it inline from the geometry of
  `assets/cleanui/starburst.svg`, so `accent` colours it. The SVG's fill is `#D97656`, the default accent.
- Product marks: `assets/logos/` (Claude and OpenAI), house set, used under style.md section 6.

Not used: any character, mascot, or hoodie from the reference video, any third-party app or site
screenshot, any stock photo, any footage or person from the reference videos, and the reference's music or
sound effects. Media cards hold only files the author supplies and may publish. Terminal and chat panels are
drawn in CSS. Screenshot slots stay empty until the author supplies an image.

## Checks

```bash
bash tests/theme-fixture.sh /tmp/sf-cleanui --theme cleanui
python3 tests/cleanui-build-test.py
```

The fixture's voice is 36.50 s for the 89-word sample script. Its hash is set in `.github/workflows/ci.yml`
(the cleanui fixture hash step). The current value is `1bd676a7b3ecb6877712c965fd315ffd9273dd86c72bfea7f461dcec1ba2d036`.
Snapshot the sample project before any render, with `npx --yes hyperframes@0.9.84 snapshot --at <times>
--no-end -o snapshots/<name>`. Check the chapter opener frames, the hard cut frames, the fade frames, the
pick leader frames, and the end card.

## Open items and mismatches

Facts from the build are above. These items are open or differ from the SPEC:

- Number callout colour. The number is white on the accent starburst, so it reads on the burst. The SPEC lists
  the callout as accent, and it also places the starburst beside the number, not behind it. The author should
  confirm which layout the reference uses.
- Hands (P13) are not built, and the dog mascot (P15) is not in the kit.
- Stems. Source separation was not run, so there are no reference music or SFX stems. The house bed and house
  sounds stand in.
- Tempo and genre of the reference bed. The 87 BPM value is estimated with low confidence.
- Voice-under-music level in LUFS. The reference level is not measured, so the 12 dB setting is a proposal.
- Fade curve. The dissolve is an opacity tween with the eases listed above. It is not a measured curve.
- Safe areas: captions from y 170, main content from y 350 to 1560, a footer row from y 1580 to 1730. Platform guidance has not been checked.
- Text review: the sample no longer repeats captions as headlines. The author should confirm this in the
  preview before the first real video.

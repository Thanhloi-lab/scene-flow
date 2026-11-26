# Bundled Asset Sources

Assets in `assets/` are shared across projects. `scripts/new-project.py` copies them into each new project.
The neon3d theme uses Be Vietnam Pro and the Soi Repo mark. The toon3d theme uses Be Vietnam Pro.
Each project records its own source material (snapshots, clips, logos) in `assets/logos/SOURCES.md`.

## Audio: `assets/audio/`

Sourced from the author's sound effects and music library. Original file names indicate sources where available (Pixabay numeric ID at end of name).
Licenses belong to each file's original creator: verify individual licenses before commercial use.

| File | Original library filename | Video usage |
|---|---|---|
| `sfx-thud.mp3` | `thud-sound-effect-405470.mp3` (Pixabay) | once at 0s, gain 0.30 |
| `sfx-swoosh.mp3` | `universfield-swoosh-ngắn.mp3` (Universfield, Pixabay) | every scene cut, gain 0.70 |
| `sfx-pop.mp3` | `pop-402324.mp3` (Pixabay) | key icons only, gain 0.40 (0.26 in fast cascade) |
| `sfx-laser.mp3` | "laser" sound in author library | control click on screen, gain 0.55 |
| `sfx-click.mp3` | camera shutter cut from `sound chụp ảnh nhanh.m4a` | shutter on key numbers, gain 0.60 |
| `sfx-riser.mp3` | `cinematic-riser-sound kịch tính.mp3` | full track |
| `sfx-risercut3.mp3` | first 3.20s of the riser file above (to peak) | opening hook: peak lands on dead stop, gain 0.17 |
| `bgm-little-things.mp3` | `Little Things Immaterial.mp3` (author music library) | former house bed; not used by default |
| `bgm-chill-background.mp3` | "chill background music.mp3" by ZHRØ, [Freesound 584430](https://freesound.org/people/ZHR%C3%98/sounds/584430/), original 320 kbps MP3, MD5 `a0bd51071f6678c8645914bf493756cf`, CC BY 4.0, retrieved 2026-11-26 | house bed from 0:00, gain 0.653 (~12 dB under voice) |

`bgm-chill-background.mp3` is CC BY 4.0: every video that uses it must credit it in the post description:
`"chill background music.mp3" by ZHRØ (https://freesound.org/people/ZHR%C3%98/sounds/584430/), licensed under CC BY 4.0 https://creativecommons.org/licenses/by/4.0/`

## Fonts: `assets/fonts/`

- **Be Vietnam Pro:** from Google Fonts via Fontsource, split into latin / latin-ext / vietnamese subsets, woff2, weights 600, 700, and 800. Files: `BeVietnamPro-{latin,latin-ext,vietnamese}-{600,700,800}.woff2`. SIL Open Font License 1.1: [fonts/BeVietnamPro-OFL.txt](fonts/BeVietnamPro-OFL.txt).

## Logos: `assets/logos/`

External product logos are trademarks of their respective owners, used solely for product reference within videos. Official assets are used; do not generate or trace them with AI.

| File | Source |
|---|---|
| `openai.svg`, `openai-path.txt` | official OpenAI logo |
| `claude.svg` | official Claude logo |
| `github-mark.svg` | official GitHub mark |
| `google-g.png` | official Google "G" mark |
| `soi-repo-mark.svg` | Soi Repo mark; clean SVG drawn by author's assistant from AI draft |

## Icons

Icons in `template/parts/head.part` come from [Lucide](https://lucide.dev) (ISC license). Custom icons for PDF, laptop, teacup were drawn specifically for this project.

## Vendored GSAP

`vendor/gsap/gsap.min.js` was copied byte-identically from `dist/gsap.min.js` in the GSAP `3.14.2` npm tarball (`https://registry.npmjs.org/gsap/-/gsap-3.14.2.tgz`), so renders load it from the project instead of a CDN. GSAP ships under the Standard "No Charge" GSAP License (`https://gsap.com/standard-license`), which allows use and reproduction on websites and web apps and forbids use in no-code visual animation builders that compete with Webflow. The file keeps its licence header unaltered, as the licence requires.

## Vendored Three.js loader addons

`GLTFLoader.js`, `BufferGeometryUtils.js`, and `SkeletonUtils.js` were copied byte-identically from the Three.js `0.187.0` npm tarball (`https://registry.npmjs.org/three/-/three-0.187.0.tgz`). The package's MIT licence is `assets/vendor/three/LICENSE`.

For the neon3d theme, `addons/postprocessing/EffectComposer.js`, `Pass.js`, `RenderPass.js`, `ShaderPass.js`, `MaskPass.js`, `UnrealBloomPass.js`, `OutputPass.js` and `addons/shaders/CopyShader.js`, `LuminosityHighPassShader.js`, `OutputShader.js` were copied byte-identically from the same tarball's `examples/jsm/` folder.

## Cleanui assets: `assets/cleanui/`

Original art drawn for the cleanui theme with plain SVG geometry. No third-party character, logo, or artwork is used. Licence: the same as this repository.

| File | Source | Notes | SHA-256 |
|---|---|---|---|
| `assets/cleanui/mascot.svg` | Original work, scene-flow project | Teal squircle with two dot eyes and a smile. Not derived from any reference character. | `4e253f5bc6f130a0f67e980a5b95babb0b62dc7fcaeeb29ebbdd43e6bb9ff011` |
| `assets/cleanui/starburst.svg` | Original work, scene-flow project | Six-ray orange accent drawn as a stroked asterisk. | `d9eb550a43f89624895e8865669576456f71fae3181351453e7448e5d0f1d414` |

## Stickman assets: `assets/stickman/`

Code-drawn SVG art for the stickman theme. No image file, character likeness, or third-party artwork is used.

| File | Source | Notes | SHA-256 |
|---|---|---|---|
| `assets/stickman/kit.js` | Ported from [`skills/directing-stickman-videos/scripts/b5-art-kit.cjs`](https://github.com/kaomei/stickman-video-director/blob/7e6dd4241a73abc1e97341136c36cbff73c22458/skills/directing-stickman-videos/scripts/b5-art-kit.cjs), kaomei/stickman-video-director commit `7e6dd4241a73abc1e97341136c36cbff73c22458` | MIT License. The drawing functions are unchanged; the CommonJS export became `window.SK`, and `SK.fill` was added to draw `[data-art]` slots. | `7d79436c3deceb0d6eb4888c9b194ed56548aba8c4b3c1d6b0e84237d9356e11` |
| `assets/stickman/LICENSE` | Upstream root `LICENSE` at the same commit | The MIT notice that must travel with `kit.js` | `39db520f9483ddb84418c21d59547f39da00083bf2dae1039166299d64f715c3` |

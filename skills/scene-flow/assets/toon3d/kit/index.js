// The toon3d kit handed to every vignette's build(kit). API summary (times are seconds of local vignette time):
//
// Vignette module vignettes/<id>.js:
//   export async function build(kit) -> { scene, camera, update(t), hero?, light? }
//   - scene: a THREE.Scene, usually a shared world: const world = await kit.world("kitchen", k => buildKitchen(k));
//     kit.world(key, factory) runs factory(kit) once per page and returns the same { scene, update?(time) } to every
//     vignette that asks for key; update(time) of a world gets the film time. factory may return a Scene alone.
//     Vignettes on the same world fly into each other on a "move"; different worlds pass through a wall surface.
//   - objects only this vignette shows go into kit.group (the stage adds it to scene and shows it only while the
//     vignette is on screen or in a flight from or to it); shared objects go into the world.
//   - camera: kit.camera({ pos, look, fov }); its pose after update(0) is the start pose a "move" flies to.
//   - update(t) sets everything from t only. hero: Object3D or list, used by the overlap check.
//   Lighting (day, dusk, night, dim) comes from vignettes.json transitions; the stage applies it every frame.
// Model module vignettes/<model>/<model>.js: export function makeThing(kit, opts) -> { group, update(t, ...) };
//   build with kit.toon(color) materials and call kit.ink(group) once so every mesh gets the outline and shadows.
//
// Look: PALETTE, PRESETS, toon(color, { map, emissive }), ink(object, { width = 2.5, color, shadows = true }),
//   windowMaterial(day, lit?), paperTexture(repeat), stage({ ground, size, shadow, color, repeat, direction,
//   surroundings = true, yard = 6, clear = 6, seed = 7 }), surroundings({ yard, clear, seed }), SETTING,
//   lightRig(), canvasTexture(w, h, draw).
// Camera (pose = { pos, look, fov }): camera(pose), setPose(cam, pose), blendPose(a, b, x, arc),
//   fly(cam, t, { from, to, start, dur = 25 f, ease: "inOut" | "stop" | "open" | "drift", arc }),
//   drift(cam, t, { from, to, start, dur = 40 f }), crane(cam, t, { pos, look, height, start, dur }),
//   push(cam, t, { pos, look, amount, start, dur }), orbit(cam, t, { center, radius, height, angle, speed }).
// Motion: clamp01, lerp, ease(x, "in" | "out" | "inOut" | "linear"), flight(x, peak), overshoot(x, { over, at }),
//   progress(t, start, dur), frames(n), pop(t, start, dur), hash(n), rand(seed), viNumber(value, decimals).
// Effects: beads(points, { distance, fov, color, glow, start, end, closed, speed, spacing, reverse }) -> { group, update(t) },
//   popIn(object, t, start, { dur }), popSeq(objects, t, start, { span = 62 f, dur }),
//   counter({ from, to, start, dur, steps, decimals, prefix, suffix }) -> value(t), pxToWorld(px, distance, fov),
//   timeOfDay(from, to, x, { fromDim, toDim }).
// Overlays (drawn by the stage after update): callout({ text, anchor, at, hold = 1.5, gap, place, dx }),
//   card({ title, body, at, hold, anchor, x, y, width }), bigText({ text, at, hold, x, y, size = 104 }),
//   label({ text, at, hold, x, y, size = 62, color }), mark({ kind: "x" | "check", anchor, at, hold, size }),
//   sweep({ at, dur = 24 f }), screenOf(anchor, camera). anchor: Object3D or [x, y, z].
// Frame: W, H, the frame size in pixels, 1080 x 1920 or 1920 x 1080 in a 16x9 project; overlay x and y use it.
// Other: beat(name) -> seconds from the vignette start to a beat in vignettes.json; loadGlb, cloneGlb, clipPose, validateClip.
import * as THREE from "three";
import { LOOK, PALETTE, PRESETS, toon, ink, windowMaterial, paperTexture, stage, lightRig, canvasTexture, applyLight } from "./look.js";
import { clamp01, lerp, ease, flight, FLIGHT_PEAK, overshoot, progress, frames, pop, hash, rand, viNumber } from "./motion.js";
import { makeCamera, setPose, blendPose, fly, drift, crane, push, orbit } from "./camera.js";
import { beads, popIn, popSeq, counter, pxToWorld, timeOfDay } from "./fx.js";
import { createOverlay, screenOf } from "./overlay.js";
import { loadGlb, validateClip, cloneGlb, clipPose } from "./glb.js";
import { surroundings, SETTING, passSurface, PASS_EDGE } from "./setting.js";
import { W, H } from "./frame.js";

// for the stage (template stage.part)
export { applyLight, timeOfDay, PRESETS, flight, FLIGHT_PEAK, ease, passSurface, PASS_EDGE };

const WORLDS = new Map();

export function createKit({ id, beats = {}, layer }) {
  const overlay = createOverlay(layer);
  const group = new THREE.Group();
  group.name = "toon3d-vignette-" + id;
  const kit = {
    THREE, LOOK, PALETTE, PRESETS, id, layer, group, W, H,
    toon, ink, windowMaterial, paperTexture, stage, lightRig, canvasTexture, surroundings, SETTING,
    clamp01, lerp, ease, flight, overshoot, progress, frames, pop, hash, rand, viNumber,
    camera: makeCamera, setPose, blendPose, fly, drift, crane, push, orbit,
    beads, popIn, popSeq, counter, pxToWorld, timeOfDay,
    callout: overlay.callout, card: overlay.card, bigText: overlay.bigText, label: overlay.label,
    mark: overlay.mark, sweep: overlay.sweep, screenOf,
    loadGlb, validateClip, cloneGlb, clipPose,
    draw: overlay.draw,
    worldRef: null,
    // A world built once per page and shared by every vignette that names key.
    async world(key, factory) {
      if (!WORLDS.has(key)) {
        WORLDS.set(key, Promise.resolve(factory(kit)).then(made => {
          const world = made && made.isScene ? { scene: made } : made;
          if (!world || !world.scene || !world.scene.isScene) throw new Error("toon3d: world " + key + " must return a Scene or { scene }");
          world.key = key;
          return world;
        }));
      }
      kit.worldRef = await WORLDS.get(key);
      return kit.worldRef;
    },
    beat(name) {
      if (!(name in beats)) throw new Error("toon3d: vignette " + id + " has no beat " + JSON.stringify(name));
      return beats[name];
    },
  };
  return kit;
}

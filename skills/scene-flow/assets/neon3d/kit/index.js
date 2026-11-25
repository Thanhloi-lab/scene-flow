// The neon3d kit handed to every vignette's build(kit).
import * as THREE from "three";
import { PALETTE, stage, neon, glow, halo, canvasTexture } from "./look.js";
import { loadGlb, validateClip, cloneGlb, clipPose } from "./glb.js";
import { clamp01, lerp, ease, progress, pop, rand, dolly, orbit, pixels, trail, type } from "./motion.js";
import { W, H } from "./frame.js";

export function createKit({ id, beats = {}, layer }) {
  return {
    THREE, PALETTE, id, layer, W, H,
    stage, neon, glow, halo, canvasTexture,
    clamp01, lerp, ease, progress, pop, rand, dolly, orbit, pixels, trail,
    loadGlb, validateClip, cloneGlb, clipPose,
    type: (text, options) => type(layer, text, options),
    // Camera for the frame: 1080 x 1920, or 1920 x 1080 in a 16x9 project.
    camera: (fov = 40) => new THREE.PerspectiveCamera(fov, W / H, 0.1, 120),
    // Seconds from the vignette start to a beat named in vignettes.json.
    beat(name) {
      if (!(name in beats)) throw new Error("neon3d: vignette " + id + " has no beat " + JSON.stringify(name));
      return beats[name];
    },
  };
}

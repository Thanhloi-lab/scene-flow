// Camera poses and moves, measured on the reference (SPEC.md section 3). A pose is { pos: [x, y, z], look: [x, y, z], fov }.
// Every function sets the camera from the time passed in only.
import * as THREE from "three";
import { clamp01, lerp, flight, FLIGHT_PEAK, progress } from "./motion.js";
import { W, H } from "./frame.js";

const DEFAULT_FOV = 40;   // the reference's vertical FOV is 35-45 degrees
const v = new THREE.Vector3();

// A camera for the frame, 1080 x 1920 or 1920 x 1080, set to pose.
export function makeCamera(pose = {}) {
  const camera = new THREE.PerspectiveCamera(pose.fov || DEFAULT_FOV, W / H, 0.1, 200);
  if (pose.pos) setPose(camera, pose);
  return camera;
}

export function setPose(camera, { pos, look = [0, 1, 0], fov }) {
  camera.position.set(...pos);
  camera.up.set(0, 1, 0);
  camera.lookAt(v.set(...look));
  if (fov && fov !== camera.fov) { camera.fov = fov; camera.updateProjectionMatrix(); }
  camera.updateMatrixWorld();
}

// Blend of two poses at x in 0..1, the look point blended too, with an optional lift of arc units at mid-flight.
export function blendPose(a, b, x, arc = 0) {
  const lift = arc * Math.sin(Math.PI * clamp01(x));
  return {
    pos: a.pos.map((p, i) => lerp(p, b.pos[i], x) + (i === 1 ? lift : 0)),
    look: (a.look || [0, 1, 0]).map((p, i) => lerp(p, (b.look || [0, 1, 0])[i], x)),
    fov: lerp(a.fov || DEFAULT_FOV, b.fov || DEFAULT_FOV, x),
  };
}

// Fly from pose `from` to pose `to` between start and start + dur seconds.
// ease: "inOut" (common flight, 13-41 frames, median 25, speed peak at 45 %), "stop" (hard stop, peak at 70 %),
// "open" (the opening crane, 76 frames, peak at 10 %, long slowdown), "drift" (slow in-shot move, 23-57 frames).
export function fly(camera, t, { from, to, start = 0, dur = 25 / 30, ease = "inOut", arc = 0 }) {
  const x = flight(progress(t, start, dur), FLIGHT_PEAK[ease] ?? FLIGHT_PEAK.inOut);
  setPose(camera, blendPose(from, to, x, arc));
  return x;
}

// Slow in-shot drift (dolly-in, crane, truck or pull-back): fly with the drift ease and a default of 40 frames.
export const drift = (camera, t, options) => fly(camera, t, { dur: 40 / 30, ease: "drift", ...options });

// Crane: rise or fall by height while looking at look; a drift with a vertical move.
export function crane(camera, t, { pos, look = [0, 1, 0], height = 3, start = 0, dur = 40 / 30, fov }) {
  const to = { pos: [pos[0], pos[1] + height, pos[2]], look, fov };
  return fly(camera, t, { from: { pos, look, fov }, to, start, dur, ease: "drift" });
}

// Push in (amount > 0) or pull back (amount < 0) along the line of sight by amount units.
export function push(camera, t, { pos, look = [0, 1, 0], amount = 2, start = 0, dur = 40 / 30, fov, ease = "drift" }) {
  const d = new THREE.Vector3(look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]).normalize().multiplyScalar(amount);
  const to = { pos: [pos[0] + d.x, pos[1] + d.y, pos[2] + d.z], look, fov };
  return fly(camera, t, { from: { pos, look, fov }, to, start, dur, ease });
}

// Orbit around center at radius and height, starting at angle (radians), turning speed radians per second.
export function orbit(camera, t, { center = [0, 1, 0], radius = 8, height = 3, angle = 0, speed = 0.1, look, fov }) {
  const a = angle + speed * t;
  setPose(camera, { pos: [center[0] + radius * Math.sin(a), center[1] + height, center[2] + radius * Math.cos(a)], look: look || center, fov });
}

// 3D effects measured on the reference (SHOTS.md section 5): energy beads along a path, pop-in, counter, time of day.
import * as THREE from "three";
import { PRESETS, canvasTexture } from "./look.js";
import { clamp01, lerp, pop, progress, viNumber, frames } from "./motion.js";
import { H } from "./frame.js";

// World units per screen pixel for a point distance units from a camera of vertical fov degrees, at the frame height H.
export const pxToWorld = (px, distance = 8, fov = 40) => px * 2 * distance * Math.tan(fov * Math.PI / 360) / H;

let haloTexture = null;
function haloMap() {
  haloTexture ||= canvasTexture(128, 128, (g, w, h) => {
    const grad = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    grad.addColorStop(0, "rgba(255,255,255,0.9)");
    grad.addColorStop(0.4, "rgba(255,255,255,0.35)");
    grad.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = grad;
    g.fillRect(0, 0, w, h);
  });
  return haloTexture;
}

// Energy beads running along points (world [x, y, z] list). Measured: white cores 25-29 x 14-15 px, 75 px apart,
// 7.8 px per frame (235 px/s), easing in from rest over about 3 frames, no tail, a halo of about 18 px.
// Sizes are set for a camera `distance` units away (fov 40); pass the shot's distance so the pixels match.
// Beads run inside their pipe; pass onTop: true to draw them over the pipe where nothing else stands in front of the path.
// Returns { group, update(t) }; beads show from start until end (seconds, local time).
export function beads(points, { distance = 8, fov = 40, color = "#FFFFFF", glow = "#FFF6C8", start = 0, end = Infinity,
  closed = false, speed, spacing, reverse = false, onTop = false } = {}) {
  const px = n => pxToWorld(n, distance, fov);
  const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)), closed, "catmullrom", 0.2);
  const length = curve.getLength();
  const step = spacing ?? px(75);
  const rate = speed ?? px(235);
  const count = Math.max(1, Math.floor(length / step));
  const radius = px(7.25);
  const core = new THREE.CapsuleGeometry(radius, Math.max(1e-4, px(27) - 2 * radius), 4, 8);
  const coreMaterial = new THREE.MeshBasicMaterial({ color, transparent: true, depthTest: !onTop });
  const haloMaterial = new THREE.SpriteMaterial({ map: haloMap(), color: glow, transparent: true, depthWrite: false, depthTest: !onTop, blending: THREE.AdditiveBlending });
  const group = new THREE.Group();
  const items = [];
  for (let i = 0; i < count; i++) {
    const mesh = new THREE.Mesh(core, coreMaterial);
    mesh.userData.noInk = true;
    const halo = new THREE.Sprite(haloMaterial);
    halo.scale.setScalar(px(27 + 36));
    if (onTop) mesh.renderOrder = halo.renderOrder = 2;
    group.add(mesh, halo);
    items.push({ mesh, halo });
  }
  const ramp = frames(3);
  const up = new THREE.Vector3(0, 1, 0);
  const tangent = new THREE.Vector3();
  function update(t) {
    const on = t >= start && t < end;
    group.visible = on;
    if (!on) return;
    const tau = t - start;
    const run = tau < ramp ? rate * tau * tau / (2 * ramp) : rate * (tau - ramp / 2);
    const fade = clamp01(tau / ramp);
    coreMaterial.opacity = fade;
    haloMaterial.opacity = fade;
    items.forEach(({ mesh, halo }, i) => {
      let s = ((run + i * step) % length + length) % length / length;
      if (reverse) s = 1 - s;
      const p = curve.getPointAt(s);
      curve.getTangentAt(s, tangent);
      mesh.position.copy(p);
      mesh.quaternion.setFromUnitVectors(up, tangent.normalize());
      halo.position.copy(p);
    });
  }
  update(start);
  return { group, update, curve };
}

// Pop-in: scales object from 0 to its own scale with a small overshoot (about 4 %) over dur seconds from start.
export function popIn(object, t, start = 0, { dur = 0.3 } = {}) {
  object.userData.baseScale ||= object.scale.clone();
  const s = pop(t, start, dur);
  object.visible = s > 0;
  object.scale.copy(object.userData.baseScale).multiplyScalar(Math.max(s, 1e-4));
}

// Pop a cluster in one after another; the measured cluster takes 62 frames (span) from first to last.
export function popSeq(objects, t, start = 0, { span = frames(62), dur = 0.3 } = {}) {
  const gap = objects.length > 1 ? Math.max(0, span - dur) / (objects.length - 1) : 0;
  objects.forEach((object, i) => popIn(object, t, start + i * gap, { dur }));
}

// A counter that jumps in steps from `from` to `to` between start and start + dur; returns value(t) as text,
// formatted the Vietnamese way (1.480.000; 3,5 with decimals).
export function counter({ from = 0, to = 100, start = 0, dur = 1.5, steps = 12, decimals = 0, prefix = "", suffix = "" } = {}) {
  return t => {
    const x = Math.floor(progress(t, start, dur) * steps) / steps;
    return prefix + viNumber(lerp(from, to, x), decimals) + suffix;
  };
}

// A light state between two presets (day, dusk, night) at x in 0..1, with a brightness factor dim (P7 local
// darkening: about 0.68 of the light, 179 -> 121 luma). The stage applies it with look.js applyLight.
export function timeOfDay(from = "day", to = from, x = 1, { fromDim = 1, toDim = 1 } = {}) {
  const a = PRESETS[from] || PRESETS.day, b = PRESETS[to] || PRESETS.day;
  x = clamp01(x);
  const tint = new THREE.Color(a.tint).lerp(new THREE.Color(b.tint), x);
  const sky = new THREE.Color(a.sky).lerp(new THREE.Color(b.sky), x);
  const window = new THREE.Color(b.window || a.window || "#FFFFFF");
  const windowOn = lerp(a.window ? 1 : 0, b.window ? 1 : 0, x);
  return { tint, sky, window, windowOn, dim: lerp(fromDim, toDim, x) };
}

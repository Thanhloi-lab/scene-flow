// The toon3d setting: the lived-in low-poly neighbourhood the reference sets every subject in (SPEC.md section 1;
// ref t=0.6, 27, 75, 123.5 s): a paper yard behind a low pink parapet, a lawn, a street with pavements and a dashed
// centre line, rows of two-storey houses with framed windows, power poles with sagging wires, round trees, picket
// fences, and a sky that pales towards the horizon. stage() adds it around the subject by default.
// Everything comes from a fixed layout and a seeded rand, so every build places the same pieces.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { PALETTE, toon, ink, paperTexture, windowMaterial, skyMaterial, lightRig } from "./look.js";
import { rand } from "./motion.js";
import { W, H } from "./frame.js";

// Colours sampled from the reference frames (median of a small patch, 1080 x 1920): road and pavement t=27 s and
// t=0.6 s, parapet cap and door t=0.6 s, yellow house wall t=0.6 s, trunk t=0.6 s, sky top t=27 s and t=123.5 s.
export const SETTING = {
  road: "#8B8E95", pavement: "#B9B8B3", line: "#F4F2EA", cap: "#ECE5C8", door: "#A27245", trunk: "#6C514C",
  yellow: "#F4E2A6", pole: "#A3A3AE", wire: "#26262C", fence: "#F2EEE4", tank: "#34353D", skyTop: "#A8D0EC",
};

// Box geometries collected by colour and merged into one inked mesh per colour, so a street costs a few draw calls.
function batch() {
  const parts = new Map();
  const put = (color, geometry) => { if (!parts.has(color)) parts.set(color, []); parts.get(color).push(geometry); };
  return {
    box(color, w, h, d, x, y, z) { put(color, new THREE.BoxGeometry(w, h, d).translate(x, y, z)); },
    add: put,
    build(group, { inked = true } = {}) {
      const paper = paperTexture(1);   // every face carries the soft paper mottling of the reference walls
      for (const [color, list] of parts) {
        const mesh = new THREE.Mesh(mergeGeometries(list), toon(color, { map: paper }));
        mesh.name = "toon3d-setting-" + color;
        if (!inked) mesh.userData.noInk = true;
        group.add(mesh);
      }
    },
  };
}

function flatPlane(w, d, x, z, y, material) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, d), material);
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.set(x, y, z);
  mesh.receiveShadow = true;
  mesh.userData.noInk = true;
  return mesh;
}

// A sky dome: the preset sky colour at the horizon, deepening to the measured blue overhead (ref t=27 s: #EEEAD5
// near the horizon, #AFD3EE at the top). applyLight sets its colour every frame, so dusk and night follow.
function skyDome(radius = 170) {
  const geometry = new THREE.SphereGeometry(radius, 32, 16);
  const top = new THREE.Color(SETTING.skyTop), base = new THREE.Color(PALETTE.sky);
  const ratio = new THREE.Color(top.r / base.r, top.g / base.g, top.b / base.b);
  const colors = [];
  const p = geometry.attributes.position;
  const c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const h = Math.max(0, p.getY(i) / radius);
    c.setRGB(1, 1, 1).lerp(ratio, Math.pow(h, 0.6));
    colors.push(c.r, c.g, c.b);
  }
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  const mesh = new THREE.Mesh(geometry, skyMaterial(paperTexture(4)));
  mesh.name = "toon3d-sky";
  mesh.userData.noInk = true;
  mesh.renderOrder = -1;
  mesh.frustumCulled = false;
  return mesh;
}

// The surroundings of a subject standing at the origin on a paper yard of half-size yard. The street runs behind
// (-z), houses line both sides of it and the far side (+z); trees and fences stand clear of the yard by at least
// clear units, so cameras inside yard + clear never meet them. Returns a Group.
export function surroundings({ yard = 6, clear = 6, seed = 7, sky = true } = {}) {
  const next = rand(seed);
  const group = new THREE.Group();
  group.name = "toon3d-surroundings";
  const solid = batch();
  const glass = [];
  const c = yard;

  // lawn round the yard and the street, paper-mottled like the ground
  group.add(flatPlane(170, 170, 0, 0, -0.03, toon(PALETTE.grass, { map: paperTexture(22) })));

  // the parapet: a low pink wall round the yard with a cream cap, a gate gap in the front side
  const wallH = 0.55, wallT = 0.28, gate = 3;
  const side = (x0, z0, x1, z1) => {
    const len = Math.hypot(x1 - x0, z1 - z0), x = (x0 + x1) / 2, z = (z0 + z1) / 2, alongX = Math.abs(x1 - x0) > Math.abs(z1 - z0);
    solid.box(PALETTE.pink, alongX ? len : wallT, wallH, alongX ? wallT : len, x, wallH / 2, z);
    solid.box(SETTING.cap, alongX ? len + 0.06 : wallT + 0.1, 0.08, alongX ? wallT + 0.1 : len + 0.06, x, wallH + 0.04, z);
  };
  const e = c + wallT / 2;
  side(-e, -e, e, -e);
  side(-e, -e, -e, e);
  side(e, -e, e, e);
  side(-e, e, -gate / 2, e);
  side(gate / 2, e, e, e);

  // the street behind: near pavement, road with a dashed centre line, far pavement
  const zp0 = -(c + 1.6), road0 = zp0 - 1.6, road1 = road0 - 5, zp1 = road1 - 1.6;
  const street = 90;
  solid.box(SETTING.pavement, street, 0.12, 1.6, 0, 0.03, zp0 - 0.8);
  solid.box(SETTING.pavement, street, 0.12, 1.6, 0, 0.03, road1 - 0.8);
  group.add(flatPlane(street, 5, 0, (road0 + road1) / 2, -0.015, toon(SETTING.road, { map: paperTexture(12) })));
  const dashes = [];
  for (let x = -street / 2; x < street / 2; x += 2.2) dashes.push(new THREE.BoxGeometry(1.1, 0.02, 0.14).translate(x, -0.005, (road0 + road1) / 2));
  const dash = new THREE.Mesh(mergeGeometries(dashes), toon(SETTING.line));
  dash.userData.noInk = true;
  dash.receiveShadow = true;
  group.add(dash);

  // houses: two-storey boxes with framed windows, a door, a flat roof with a cream cap and some water tanks
  const colors = [PALETTE.wall, PALETTE.pink, SETTING.yellow, PALETTE.peach];
  const house = (x, w, h, d, zFace, facing) => {
    const z = zFace - facing * d / 2;
    solid.box(colors[Math.floor(next() * colors.length)], w, h, d, x, h / 2, z);
    solid.box(SETTING.cap, w + 0.2, 0.22, d + 0.2, x, h + 0.11, z);
    if (next() < 0.4) {
      const tank = new THREE.CylinderGeometry(0.5, 0.5, 1.1, 14).translate(x + (next() - 0.5) * w * 0.5, h + 0.77, z);
      solid.add(SETTING.tank, tank);
    }
    const floors = h > 5 ? 2 : 1, cols = Math.max(1, Math.floor(w / 2.1));
    const door = Math.floor(next() * cols);
    const fz = zFace + facing * 0.05;
    for (let f = 0; f < floors; f++) {
      for (let k = 0; k < cols; k++) {
        const wx = x - w / 2 + (k + 0.5) * w / cols;
        if (f === 0 && k === door) {
          solid.box(SETTING.door, 0.95, 1.9, 0.1, wx, 0.95, fz);
          solid.box(PALETTE.white, 1.25, 0.1, 0.4, wx, 0.05, zFace + facing * 0.2);
          continue;
        }
        const wy = 1.55 + f * 2.6, ww = 1.15, wh = 1.05, bar = 0.09;
        solid.box(PALETTE.white, ww + bar, bar, 0.12, wx, wy + wh / 2, fz);
        solid.box(PALETTE.white, ww + bar, bar, 0.12, wx, wy - wh / 2, fz);
        solid.box(PALETTE.white, bar, wh, 0.12, wx - ww / 2, wy, fz);
        solid.box(PALETTE.white, bar, wh, 0.12, wx + ww / 2, wy, fz);
        solid.box(PALETTE.white, bar * 0.7, wh, 0.12, wx, wy, fz);
        solid.box(PALETTE.white, ww + 0.3, 0.08, 0.3, wx, wy - wh / 2 - 0.05, zFace + facing * 0.12);
        glass.push(new THREE.PlaneGeometry(ww, wh).rotateY(facing > 0 ? 0 : Math.PI).translate(wx, wy, zFace + facing * 0.02));
      }
    }
  };
  const row = (zFace, facing) => {
    let x = -street / 2 + next() * 3;
    while (x < street / 2) {
      const w = 5.4 + next() * 2.4, h = next() < 0.25 ? 4.4 : 5.9 + next() * 0.8;
      house(x + w / 2, w, h, 6, zFace, facing);
      x += w + 0.7 + next() * 1.2;
    }
  };
  row(zp1 - 1.2, 1);
  row(c + clear + 7, -1);

  // power poles along the near pavement, wires sagging between their crossbars
  const poleZ = zp0 - 1.15, tops = [];
  for (let x = -street / 2 + 4; x < street / 2; x += 13) {
    const px = x + (next() - 0.5) * 2;
    solid.box(SETTING.pole, 0.3, 7.6, 0.3, px, 3.8, poleZ);
    solid.box(SETTING.pole, 2.4, 0.18, 0.18, px, 7.1, poleZ);
    tops.push(px);
  }
  const wires = [];
  for (let i = 0; i + 1 < tops.length; i++) {
    for (const dx of [-1, 1]) {
      const a = new THREE.Vector3(tops[i] + dx, 7.25, poleZ), b = new THREE.Vector3(tops[i + 1] + dx, 7.25, poleZ);
      const pts = [];
      for (let s = 0; s <= 10; s++) pts.push(a.clone().lerp(b, s / 10).add(new THREE.Vector3(0, -0.9 * 4 * (s / 10) * (1 - s / 10), 0)));
      wires.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 20, 0.045, 5, false));
    }
  }
  if (wires.length) {
    const wire = new THREE.Mesh(mergeGeometries(wires), toon(SETTING.wire));
    wire.userData.noInk = true;
    wire.castShadow = true;
    group.add(wire);
  }

  // picket fences on both sides of the yard
  const fenceX = c + clear - 1.5;
  for (const sx of [-1, 1]) {
    const z0 = -(c + 0.6), z1 = c + clear;
    for (let z = z0; z <= z1; z += 0.7) solid.box(SETTING.fence, 0.12, 1, 0.12, sx * fenceX, 0.5, z);
    for (const y of [0.35, 0.75]) solid.box(SETTING.fence, 0.06, 0.1, z1 - z0, sx * fenceX, y, (z0 + z1) / 2);
  }

  // round trees: a trunk and three to four lobes, outside the clear ring
  const canopy = [], trunks = [];
  const tree = (x, z, s) => {
    trunks.push(new THREE.CylinderGeometry(0.16 * s, 0.2 * s, 2.2 * s, 7).translate(x, 1.1 * s, z));
    const lobes = 3 + Math.floor(next() * 2);
    for (let i = 0; i < lobes; i++) {
      const a = (i / lobes) * Math.PI * 2 + next(), r = (0.75 + next() * 0.35) * s;
      canopy.push(new THREE.SphereGeometry(r, 14, 10).translate(x + Math.cos(a) * 0.55 * s, (2.5 + next() * 0.7) * s, z + Math.sin(a) * 0.55 * s));
    }
  };
  const ring = c + clear;
  for (let i = 0; i < 22; i++) {
    const zone = i % 3;
    let x, z;
    if (zone === 0) { x = (next() < 0.5 ? -1 : 1) * (ring + 1 + next() * 10); z = -c + next() * (2 * c + clear); }
    else if (zone === 1) { x = (next() - 0.5) * 2 * (ring + 8); z = ring + 1.5 + next() * 3.5; }
    else { x = (next() - 0.5) * 70; z = zp1 - 9 - next() * 6; }
    if (Math.hypot(x, z) < ring + 0.5) continue;
    tree(x, z, 0.9 + next() * 0.5);
  }
  if (trunks.length) solid.add(SETTING.trunk, mergeGeometries(trunks));
  if (canopy.length) solid.add(PALETTE.tree, mergeGeometries(canopy));

  solid.build(group);
  ink(group);
  if (glass.length) {
    const panes = new THREE.Mesh(mergeGeometries(glass), windowMaterial(PALETTE.glass, PALETTE.window));
    panes.userData.noInk = true;
    group.add(panes);
  }
  if (sky) group.add(skyDome());
  return group;
}

// The near surface of a pass-through (SHOTS.md P3): a wall slab with paper mottling, a white window frame and a
// sill, its lit face and its lilac shaded edge, swept across the lens from right to left. Measured: the surface
// fills the frame for 1-4 frames (wall f2854-2857 with a window frame, pole f3826-3828, plain f3985).
// set(s, color) places it for s in -1..1 of the full cover (the frame is covered for every s in that range); the
// leading edge shows from s = -1 - EDGE, the trailing edge until s = 1 + EDGE. render(renderer) draws it on top.
export const PASS_EDGE = 1.1;
export function passSurface() {
  const scene = new THREE.Scene();
  const rig = lightRig({ shadow: 1.2, direction: [5, 8, 6] });
  scene.add(rig.group);
  scene.userData.toonRig = rig;
  const camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 20);
  camera.position.z = 1;
  const half = Math.tan(20 * Math.PI / 180) * W / H;   // half width of the frame at distance 1
  const speed = 0.26;                                          // slab travel per unit of s, at distance 1
  const width = 2 * half + 2 * speed;
  const depth = 0.35;
  const group = new THREE.Group();
  const slabMaterial = toon(PALETTE.wall, { map: paperTexture(1.4) });
  const slab = new THREE.Mesh(new THREE.BoxGeometry(width, 2.4, depth), slabMaterial);
  slab.position.set(width / 2, 0, -depth / 2);
  slab.receiveShadow = true;
  group.add(slab);
  const frame = new THREE.Group();
  const white = toon(PALETTE.white);
  const bar = (w, h, x, y, d = 0.03, z = d / 2) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), white); m.position.set(x, y, z); frame.add(m); };
  const ww = 0.34, wh = 0.5, b = 0.024;
  bar(ww + b, b, 0, wh / 2);
  bar(ww + b, b, 0, -wh / 2);
  bar(b, wh, -ww / 2, 0);
  bar(b, wh, ww / 2, 0);
  bar(b * 0.7, wh, 0, 0);
  bar(ww + 0.07, 0.022, 0, -wh / 2 - 0.02, 0.07);
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(ww, wh), toon("#D9D3BF", { map: paperTexture(0.8) }));
  pane.position.z = 0.001;
  pane.userData.noInk = true;
  frame.add(pane);
  frame.position.set(width * 0.5 + 0.02, 0.06, 0);
  group.add(frame);
  ink(group, { width: 2.5 });
  pane.receiveShadow = true;
  scene.add(group);
  return {
    scene, camera,
    set(s, color) {
      slabMaterial.color.set(color);
      group.position.set(-half - (s + 1) * speed, 0, 0);
      group.updateMatrixWorld(true);
    },
  };
}

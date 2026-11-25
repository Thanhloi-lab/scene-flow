// The toon3d look: flat toon materials, ink outlines of constant screen width, lilac shadows, a paper ground,
// and the day, dusk and night light presets. Colours come from the project's look.json, which build.py writes to
// window.SF_LOOK before the module script; without it the defaults below apply (they match template/themes/toon3d/look.json).
import * as THREE from "three";
import { mergeVertices } from "three/addons/utils/BufferGeometryUtils.js";
import { rand } from "./motion.js";
import { surroundings } from "./setting.js";
import { W, H } from "./frame.js";

const SAVED = globalThis.SF_LOOK || {};
const DEFAULT_PALETTE = {
  paper: "#D8D8C8", ground: "#D6D2C7", grass: "#9BD06B", wall: "#EFC7AD", shade: "#9F88A5", ink: "#18191E",
  outline: "#1C1C20", accent: "#DD3428", highlight: "#FCD53E", good: "#2D884E", card: "#E6E6E1", pill: "#FAFCFB",
};
const DEFAULT_BACKGROUND = { sky: "#E0E8E2", "sky-dusk": "#D7C4BC", "sky-night": "#33426F", window: "#FBFCB6" };
export const LOOK = {
  palette: { ...DEFAULT_PALETTE, ...SAVED.palette },
  background: { ...DEFAULT_BACKGROUND, ...SAVED.background },
};
// Scene colours from the reference frames (SPEC.md section 1) that are not look.json roles.
export const PALETTE = {
  ...LOOK.palette,
  sky: LOOK.background.sky, window: LOOK.background.window,
  tree: "#98C868", treeDark: "#58A848", stone: "#888898", peach: "#E8C8A8", pink: "#F8C8B8", panel: "#4868C8",
  road: "#40496E", white: "#FFFFFF", glass: "#A9C7DA", dusk: "#FAEDB1",
};

// Light presets. tint multiplies every light in sRGB terms: dusk and night are the measured wall and grass ratios
// (dusk wall #BEA29A over #EFC7AD; night wall #7D7185 and grass #486D4B over their day colours, 55-58 % of day luma).
// window is the flat emissive colour of windows and string lights, null when they are off.
export const PRESETS = {
  day: { tint: "#FFFFFF", sky: LOOK.background.sky, window: null },
  dusk: { tint: "#CACFE3", sky: LOOK.background["sky-dusk"], window: PALETTE.dusk },
  night: { tint: "#7E8DBD", sky: LOOK.background["sky-night"], window: LOOK.background.window },
};

export function canvasTexture(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

// Three flat bands on the sun term: shade, mid, lit. The shade band shows only the lilac ambient.
const BANDS = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255, 140, 140, 140, 255, 255, 255, 255, 255]), 3, 1);
BANDS.minFilter = THREE.NearestFilter;
BANDS.magFilter = THREE.NearestFilter;
BANDS.needsUpdate = true;

// A matte toon material: flat colour, no shine, no metal.
export function toon(color = PALETTE.wall, { map = null, emissive = null } = {}) {
  const material = new THREE.MeshToonMaterial({ color, map, gradientMap: BANDS });
  if (emissive) material.emissive = new THREE.Color(emissive);
  return material;
}

// Windows and string lights: flat colour by day, flat emissive light at dusk and night (no halo). applyLight drives them.
const WINDOWS = new Set();
export function windowMaterial(day = PALETTE.glass, lit = null) {
  const material = new THREE.MeshBasicMaterial({ color: day });
  material.userData.toonWindow = { day: new THREE.Color(day), lit: lit ? new THREE.Color(lit) : null };
  WINDOWS.add(material);
  return material;
}

// Sky domes (setting.js): a vertex-coloured gradient whose colour applyLight sets to the preset sky every frame.
const SKIES = new Set();
export function skyMaterial(map = null) {
  const material = new THREE.MeshBasicMaterial({ vertexColors: true, map, side: THREE.BackSide, depthWrite: false, fog: false });
  SKIES.add(material);
  return material;
}

// Ink: an inverted hull pushed out along smoothed normals in screen space, so the line is the same width in pixels
// at any distance. width is in output pixels (the reference measures 2-3 px).
const INK_GEOMETRY = new WeakMap();
const INK_MATERIALS = new Map();
function inkMaterial(width, color) {
  const key = width + color;
  if (INK_MATERIALS.has(key)) return INK_MATERIALS.get(key);
  const material = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  material.onBeforeCompile = shader => {
    shader.uniforms.inkWidth = { value: width };
    shader.uniforms.inkRes = { value: new THREE.Vector2(W, H) };
    shader.vertexShader = "uniform float inkWidth;\nuniform vec2 inkRes;\nattribute vec3 inkNormal;\n" + shader.vertexShader.replace(
      "#include <project_vertex>",
      `#include <project_vertex>
      vec3 inkN = normalize(normalMatrix * inkNormal);
      vec2 inkDir = (projectionMatrix * vec4(inkN, 0.0)).xy * inkRes;
      float inkLen = length(inkDir);
      if (inkLen > 1e-6) gl_Position.xy += inkDir / inkLen * inkWidth * 2.0 / inkRes * gl_Position.w;`);
  };
  material.customProgramCacheKey = () => "toon3d-ink-" + width;
  INK_MATERIALS.set(key, material);
  return material;
}
function inkGeometry(mesh) {
  const source = mesh.geometry;
  if (INK_GEOMETRY.has(source)) return INK_GEOMETRY.get(source);
  let geometry;
  if (mesh.isSkinnedMesh) {
    geometry = source.clone();
    if (!geometry.attributes.normal) geometry.computeVertexNormals();
    geometry.setAttribute("inkNormal", geometry.attributes.normal);
  } else {
    const bare = new THREE.BufferGeometry();
    bare.setAttribute("position", source.attributes.position);
    if (source.index) bare.setIndex(source.index);
    geometry = mergeVertices(bare, 1e-4);
    geometry.computeVertexNormals();
    geometry.setAttribute("inkNormal", geometry.attributes.normal);
  }
  INK_GEOMETRY.set(source, geometry);
  return geometry;
}

// Outline every mesh under object and let it cast and take shadows. Skips meshes with userData.noInk.
export function ink(object, { width = 2.5, color = PALETTE.outline, shadows = true } = {}) {
  const meshes = [];
  object.traverse(child => { if (child.isMesh && !child.userData.toonInk && !child.userData.noInk) meshes.push(child); });
  for (const mesh of meshes) {
    if (shadows) { mesh.castShadow = true; mesh.receiveShadow = true; }
    const geometry = inkGeometry(mesh);
    const hull = mesh.isSkinnedMesh ? new THREE.SkinnedMesh(geometry, inkMaterial(width, color)) : new THREE.Mesh(geometry, inkMaterial(width, color));
    if (mesh.isSkinnedMesh) hull.bind(mesh.skeleton, mesh.bindMatrix);
    hull.userData.toonInk = true;
    hull.castShadow = false;
    hull.receiveShadow = false;
    hull.raycast = () => {};
    mesh.add(hull);
  }
  return object;
}

// Paper: low-frequency mottling only, no per-pixel grain. Seeded, so every build draws the same pixels.
let PAPER = null;
export function paperTexture(repeat = 10) {
  PAPER ||= canvasTexture(512, 512, (g, w, h) => {
    g.fillStyle = "#FFFFFF";
    g.fillRect(0, 0, w, h);
    const next = rand(23);
    for (let i = 0; i < 90; i++) {
      const x = next() * w, y = next() * h, r = 40 + next() * 90, dark = next() < 0.6;
      for (const [dx, dy] of [[0, 0], [w, 0], [-w, 0], [0, h], [0, -h]]) {
        const grad = g.createRadialGradient(x + dx, y + dy, 0, x + dx, y + dy, r);
        grad.addColorStop(0, dark ? "rgba(150,140,125,0.10)" : "rgba(255,255,255,0.35)");
        grad.addColorStop(1, "rgba(150,140,125,0)");
        g.fillStyle = grad;
        g.fillRect(x + dx - r, y + dy - r, 2 * r, 2 * r);
      }
    }
  });
  const map = PAPER.clone();
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(repeat, repeat);
  map.needsUpdate = true;
  return map;
}

// The light rig: lilac ambient (the shade colour over the ground colour, so shadows read #9F88A5 on the ground) and a
// sun from the upper left whose colour is the rest, so a lit face shows its own colour. Shadows fall down-right.
const toLinear = hex => new THREE.Color(hex);
export function lightRig({ shadow = 12, direction = [-6, 10, 5] } = {}) {
  const shade = toLinear(PALETTE.shade), ground = toLinear(PALETTE.ground);
  const ratio = new THREE.Color(shade.r / ground.r, shade.g / ground.g, shade.b / ground.b);
  const group = new THREE.Group();
  group.name = "toon3d-light";
  const ambient = new THREE.AmbientLight(ratio, Math.PI);
  const sun = new THREE.DirectionalLight(new THREE.Color(1 - ratio.r, 1 - ratio.g, 1 - ratio.b), Math.PI);
  sun.position.set(...direction).normalize().multiplyScalar(30);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.02;
  sun.shadow.radius = 3;
  Object.assign(sun.shadow.camera, { left: -shadow, right: shadow, top: shadow, bottom: -shadow, near: 1, far: 80 });
  group.add(ambient, sun, sun.target);
  group.userData.base = { ambient: ratio.clone(), sun: sun.color.clone() };
  return { group, ambient, sun };
}

// A scene with the paper sky colour, the light rig and, unless ground is false, a paper ground. With surroundings
// (the default) the paper ground is a yard of half-size yard inside the neighbourhood of setting.js: parapet, lawn,
// street, houses, poles, trees, fences and a sky dome; nothing but the parapet stands within yard + clear units of
// the origin. surroundings: false keeps the bare paper ground of size x size.
export function stage({ ground = true, size = 80, shadow = 12, color = PALETTE.ground, repeat = 10, direction,
  surroundings: around = true, yard = 6, clear = 6, seed = 7 } = {}) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(PRESETS.day.sky);
  const rig = lightRig({ shadow, direction });
  scene.add(rig.group);
  scene.userData.toonRig = rig;
  if (ground && around) scene.add(surroundings({ yard, clear, seed }));
  if (ground) {
    const side = around ? 2 * yard : size;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(side, side), toon(color, { map: paperTexture(repeat * side / 80) }));
    mesh.rotation.x = -Math.PI / 2;
    mesh.receiveShadow = true;
    mesh.name = "toon3d-ground";
    scene.add(mesh);
  }
  return scene;
}

// Apply a light state { tint, sky, window, windowOn, dim } (see fx.js timeOfDay) to a scene built by stage().
export function applyLight(scene, state) {
  const rig = scene.userData.toonRig;
  const scale = state.tint.clone().multiplyScalar(state.dim);
  if (rig) {
    const base = rig.group.userData.base;
    rig.ambient.color.copy(base.ambient).multiply(scale);
    rig.sun.color.copy(base.sun).multiply(scale);
  }
  if (scene.background && scene.background.isColor && !scene.userData.fixedSky) scene.background.copy(state.sky).multiplyScalar(state.dim);
  for (const material of SKIES) material.color.copy(state.sky).multiplyScalar(state.dim);
  for (const material of WINDOWS) {
    const w = material.userData.toonWindow;
    const lit = w.lit || state.window;
    material.color.copy(w.day).multiply(scale);
    if (lit) material.color.lerp(lit, state.windowOn);
  }
}

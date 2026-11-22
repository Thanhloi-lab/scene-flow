// The neon look: palette, foggy stage, toon gradient material with rim light, glow and halo.
// Colours come from the project's look.json: build.py writes it to window.SF_LOOK before the module script.
// Without it (Node tests), the defaults below apply; they match template/themes/neon3d/look.json.
import * as THREE from "three";

const SAVED = globalThis.SF_LOOK || {};
const DEFAULT_PALETTE = {
  primary: "#7C4DFF", secondary: "#FF3DCB", accent: "#3DE8FF", highlight: "#FFB23D", good: "#14E3B0", bad: "#FF4D6A",
  ink: "#F4F1FF", muted: "#D8CFF5", soft: "#CFC4F0",
};
const DEFAULT_BACKGROUND = { canvas: "#0B0820", fog: "#120A2A", sky: null, floor: null, grid: true, ground: true };
export const LOOK = {
  palette: { ...DEFAULT_PALETTE, ...SAVED.palette },
  background: { ...DEFAULT_BACKGROUND, ...SAVED.background },
};

// The colours a vignette may use: the palette roles, plus bg (the background canvas) and fog.
export const PALETTE = { ...LOOK.palette, bg: LOOK.background.canvas, fog: LOOK.background.fog };

function canvasTexture(width, height, draw) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  draw(canvas.getContext("2d"), width, height);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

let haloTexture;
function haloMap() {
  haloTexture ||= canvasTexture(256, 256, (g, w, h) => {
    const grad = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    grad.addColorStop(0, "rgba(255,255,255,1)");
    grad.addColorStop(0.35, "rgba(255,255,255,0.45)");
    grad.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = grad;
    g.fillRect(0, 0, w, h);
  });
  return haloTexture;
}

// A scene with a vertical gradient sky, distance fog and a dark ground that takes colored halos instead of shadows.
// Defaults come from the look's background; a vignette passes fog, top or bottom only to set its own mood.
export function stage({ fog = PALETTE.fog, top = LOOK.background.sky, bottom = PALETTE.bg, near = 10, far = 36,
    ground = LOOK.background.ground, grid: showGrid = LOOK.background.grid } = {}) {
  top ||= "#" + new THREE.Color(fog).lerp(new THREE.Color(PALETTE.primary), 0.22).getHexString();
  const scene = new THREE.Scene();
  scene.background = canvasTexture(4, 256, (g, w, h) => {
    const grad = g.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, top);
    grad.addColorStop(0.5, fog);
    grad.addColorStop(1, bottom);
    g.fillStyle = grad;
    g.fillRect(0, 0, w, h);
  });
  scene.fog = new THREE.Fog(fog, near, far);
  if (ground) {
    // the floor fades out with distance, so no hard horizon line shows against the sky
    const fade = canvasTexture(256, 256, (g, w, h) => {
      const grad = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
      grad.addColorStop(0, "#fff");
      grad.addColorStop(0.45, "#fff");
      grad.addColorStop(1, "#000");
      g.fillStyle = grad;
      g.fillRect(0, 0, w, h);
    });
    fade.colorSpace = THREE.NoColorSpace;
    const floorColor = LOOK.background.floor ? new THREE.Color(LOOK.background.floor)
      : new THREE.Color(bottom).lerp(new THREE.Color(fog), 0.35);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(30, 48), new THREE.MeshBasicMaterial({
      color: floorColor, alphaMap: fade, transparent: true, depthWrite: false }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.002;
    scene.add(floor);
  }
  if (showGrid) {
    const grid = new THREE.GridHelper(24, 24, fog, fog);
    grid.material.color.set(top).multiplyScalar(0.55);
    grid.material.transparent = true;
    grid.material.opacity = 0.35;
    scene.add(grid);
  }
  return scene;
}

const VERTEX = /* glsl */`
  #include <common>
  #include <fog_pars_vertex>
  uniform float uBottom;
  uniform float uTop;
  varying vec3 vNormalW;
  varying vec3 vViewW;
  varying float vHeight;
  void main() {
    vec4 localPosition = vec4(position, 1.0);
    vec3 localNormal = normal;
    #ifdef USE_INSTANCING
      localPosition = instanceMatrix * localPosition;
      localNormal = mat3(instanceMatrix) * localNormal;
    #endif
    vec4 worldPosition = modelMatrix * localPosition;
    vHeight = clamp((position.y - uBottom) / max(uTop - uBottom, 1e-3), 0.0, 1.0);
    vNormalW = normalize(mat3(modelMatrix) * localNormal);
    vViewW = cameraPosition - worldPosition.xyz;
    vec4 mvPosition = viewMatrix * worldPosition;
    gl_Position = projectionMatrix * mvPosition;
    #include <fog_vertex>
  }`;

const FRAGMENT = /* glsl */`
  #include <common>
  #include <fog_pars_fragment>
  uniform vec3 uLow;
  uniform vec3 uHigh;
  uniform vec3 uRim;
  uniform vec3 uLight;
  uniform float uRimPower;
  uniform float uRimGain;
  uniform float uGlow;
  varying vec3 vNormalW;
  varying vec3 vViewW;
  varying float vHeight;
  void main() {
    vec3 n = normalize(vNormalW);
    vec3 v = normalize(vViewW);
    vec3 base = mix(uLow, uHigh, smoothstep(0.0, 1.0, vHeight));
    float lit = dot(n, normalize(uLight)) * 0.5 + 0.5;
    float toon = 0.5 + 0.5 * smoothstep(0.38, 0.62, lit);
    float rim = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), uRimPower);
    gl_FragColor = vec4(base * toon * (1.0 + uGlow) + uRim * rim * uRimGain, 1.0);
    #include <fog_fragment>
  }`;

// Toon gradient material: dark low color to bright high color over the geometry's own height range (bottom..top),
// plus a hot rim that blooms. Works on instanced meshes.
export function neon(color = PALETTE.primary, { low, high, rim, bottom = 0, top = 2, rimGain = 1.6, rimPower = 2.4, glow = 0 } = {}) {
  const c = new THREE.Color(color);
  return new THREE.ShaderMaterial({
    fog: true,
    uniforms: THREE.UniformsUtils.merge([THREE.UniformsLib.fog, {
      uLow: { value: low ? new THREE.Color(low) : c.clone().multiplyScalar(0.18) },
      uHigh: { value: high ? new THREE.Color(high) : c.clone() },
      uRim: { value: new THREE.Color(rim || color).lerp(new THREE.Color("#ffffff"), 0.25) },
      uLight: { value: new THREE.Vector3(-0.4, 1, 0.6) },
      uRimPower: { value: rimPower }, uRimGain: { value: rimGain }, uGlow: { value: glow },
      uBottom: { value: bottom }, uTop: { value: top },
    }]),
    vertexShader: VERTEX,
    fragmentShader: FRAGMENT,
  });
}

// Emissive material; intensity above 1 is what the bloom pass picks up.
export function glow(color = PALETTE.accent, intensity = 2.2, { fog = true, opacity = 1 } = {}) {
  return new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(intensity), fog,
    transparent: opacity < 1, opacity });
}

// A soft additive light pool, flat on the ground by default.
export function halo(color = PALETTE.primary, radius = 1.4, intensity = 1.2) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2, radius * 2),
    new THREE.MeshBasicMaterial({ map: haloMap(), color: new THREE.Color(color).multiplyScalar(intensity),
      transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.01;
  return mesh;
}

export { canvasTexture };

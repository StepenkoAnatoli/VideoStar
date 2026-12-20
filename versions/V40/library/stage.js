// A Three.js stage for code-first shots: renderer, scene, camera, bloom and telemetry.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

export function createStage(ctx, opts = {}) {
  const { exposure = 1.0, bloom = { strength: 0.55, radius: 0.4, threshold: 0.82 }, fov = 35, shadows = true } = opts;
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(ctx.width, ctx.height, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposure;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = shadows;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  ctx.stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(fov, ctx.width / ctx.height, 0.1, 4000);
  const target = new THREE.Vector3();

  let composer = null;
  if (bloom) {
    const rt = new THREE.WebGLRenderTarget(ctx.width, ctx.height, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, rt);
    composer.setPixelRatio(1);
    composer.setSize(ctx.width, ctx.height);
    composer.addPass(new RenderPass(scene, camera));
    const bp = new UnrealBloomPass(new THREE.Vector2(ctx.width, ctx.height), bloom.strength, bloom.radius, bloom.threshold);
    // A soft knee: with the default 0.01, a small light whose brightest pixel hovers at the
    // threshold blooms on one frame and not the next as it moves by a fraction of a pixel.
    bp.highPassUniforms.smoothWidth.value = bloom.knee ?? 0.3;
    composer.addPass(bp);
    composer.addPass(new OutputPass());
  }

  return {
    THREE, renderer, scene, camera, composer,
    setCamera({ pos, target: tg, fov: f }) {
      camera.position.set(...pos);
      target.set(...tg);
      camera.lookAt(target);
      if (f && f !== camera.fov) { camera.fov = f; camera.updateProjectionMatrix(); }
    },
    render() {
      if (composer) composer.render(); else renderer.render(scene, camera);
    },
    cameraTelemetry() {
      const p = camera.position;
      // near and far too: a point nearer than the near plane is not drawn (GPT's review R21-F2)
      return { pos: [p.x, p.y, p.z], target: [target.x, target.y, target.z], fov: camera.fov, aspect: camera.aspect,
               near: camera.near, far: camera.far };
    },
  };
}

// Screen position (0..1, y down) of a world point, for connecting shapes across cuts.
export function screenOf(stage, v) {
  const p = v.clone().project(stage.camera);
  return [+(0.5 + 0.5 * p.x).toFixed(4), +(0.5 - 0.5 * p.y).toFixed(4)];
}

// A soft additive glow sprite for small light sources (lamps, beacons, runway lights).
let glowTexture = null;
export function glowSprite(color, size, opacity = 1) {
  if (!glowTexture) {
    const c = document.createElement('canvas');
    c.width = c.height = 128;
    const g = c.getContext('2d');
    const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    grd.addColorStop(0, 'rgba(255,255,255,1)');
    grd.addColorStop(0.15, 'rgba(255,255,255,0.75)');
    grd.addColorStop(0.45, 'rgba(255,255,255,0.18)');
    grd.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = grd;
    g.fillRect(0, 0, 128, 128);
    glowTexture = new THREE.CanvasTexture(c);
    glowTexture.colorSpace = THREE.SRGBColorSpace;
  }
  const m = new THREE.SpriteMaterial({ map: glowTexture, color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false });
  const s = new THREE.Sprite(m);
  s.scale.set(size, size, 1);
  return s;
}

// Keep an object at least `frac` of the frame height on screen. Far lamps otherwise shrink
// below a pixel and sparkle on and off as they cross pixel samples.
const _cam = new THREE.Vector3(), _obj = new THREE.Vector3();
// Keeps an object's on-screen size between min and max, as fractions of the frame height.
// A lens draws a point light's halo at a roughly fixed angular size, so a glow sprite sized
// in metres needs a ceiling near the camera, and a floor far away (where it would vanish).
function screenSize(obj, min, max = Infinity) {
  const base = obj.scale.clone();
  obj.onBeforeRender = (renderer, scene, camera) => {
    if (!camera.isPerspectiveCamera) return;
    _cam.setFromMatrixPosition(camera.matrixWorld);
    obj.scale.copy(base);
    obj.updateMatrixWorld();
    _obj.setFromMatrixPosition(obj.matrixWorld);
    const frame = 2 * _cam.distanceTo(_obj) * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
    const size = base.x * (obj.parent ? obj.parent.matrixWorld.getMaxScaleOnAxis() : 1);
    const want = THREE.MathUtils.clamp(size, frame * min, frame * max);
    if (want !== size) { obj.scale.multiplyScalar(want / size); obj.updateMatrixWorld(); }
  };
}

// A lamp: an emissive bulb plus its glow. set(level) sets brightness 0..1 continuously.
// maxGlow caps the glow's height on screen (fraction of the frame) for lamps that pass close.
export function lamp(color, { bulb = 0.12, glow = 1.2, intensity = 3, opacity = 0.7, maxGlow = Infinity } = {}) {
  const g = new THREE.Group();
  const mat = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: color, emissiveIntensity: intensity });
  const b = new THREE.Mesh(new THREE.SphereGeometry(bulb, 12, 8), mat);
  b.scale.setScalar(1);
  const s = glowSprite(color, glow, opacity);
  screenSize(b, 0.0025);            // about 2.4 px at 960 px tall
  screenSize(s, 0.006, maxGlow);    // the soft glow carries the light when the bulb is tiny
  g.add(b, s);
  g.userData.set = level => {
    mat.emissiveIntensity = intensity * level;
    s.material.opacity = opacity * level;
    s.visible = b.visible = level > 0.002;
  };
  g.userData.set(1);
  return g;
}

// Text drawn to a canvas texture (signs and liveries), in the film's own font.
export function textTexture(lines, { w = 512, h = 256, bg = '#000', fg = '#fff', font = '700 120px "Space Grotesk"', align = 'center' } = {}) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const g = c.getContext('2d');
  g.fillStyle = bg; g.fillRect(0, 0, w, h);
  g.fillStyle = fg; g.font = font; g.textAlign = align; g.textBaseline = 'middle';
  lines.forEach((l, i) => g.fillText(l, align === 'center' ? w / 2 : 24, h * (i + 1) / (lines.length + 1)));
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

// VideoStar 2.5D shot engine (test build). One scene JSON in, any frame out.
// renderFrame(f) depends only on f: no clock, no Math.random, no state carried between frames.
import * as THREE from '../vendor/three.module.js';
import * as S from './shaders.js';
import { track, inWindows, burst, clamp, lerp, smoothstep, hash, noise1, fbm1, hexToLinear, ease } from './math.js';

const DEG = Math.PI / 180;
const PREMULT = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
  blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
const ADDITIVE = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor };

function raw(vertexShader, fragmentShader, uniforms, extra = {}) {
  const u = {};
  for (const k in uniforms) u[k] = { value: uniforms[k] };
  return new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader, fragmentShader, uniforms: u,
    depthTest: false, depthWrite: false, transparent: true, ...extra });
}
const v3 = (a) => new THREE.Vector3(a[0], a[1], a[2]);
const lin = (hex) => v3(hexToLinear(hex));

// 2D affine in frame space: [a,b,c,d,e,f] -> x' = a x + c y + e, y' = b x + d y + f
const mul = (m, n) => [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
  m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
const apply = (m, p) => [m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]];

function animValue(node, prop, t, def) {
  let v = track(node.anim && node.anim[prop], t, def);
  if (node.osc) for (const o of node.osc) if (o.prop === prop) v += o.amp * Math.sin((t / o.period + (o.phase || 0)) * Math.PI * 2);
  return v;
}
function ownAffine(node, t, pivot) {
  const x = animValue(node, 'x', t, 0), y = animValue(node, 'y', t, 0);
  const r = animValue(node, 'rot', t, 0) * DEG, s = animValue(node, 'scale', t, 1);
  const c = Math.cos(r) * s, sn = Math.sin(r) * s;
  return { m: [c, sn, -sn, c, pivot[0] - (c * pivot[0] - sn * pivot[1]) + x, pivot[1] - (sn * pivot[0] + c * pivot[1]) + y], rot: r, scale: s };
}

export async function createEngine(canvas, sceneUrl) {
  const base = new URL(sceneUrl, location.href);
  const scene = await (await fetch(base)).json();
  const W = scene.width, H = scene.height, fps = scene.fps;
  const frames = Math.round(scene.duration * fps);

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.autoClear = true;
  renderer.setClearColor(0x000000, 1);
  const gl = renderer.getContext();
  const hdr = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float');
  const rt = (w, h, type = hdr ? THREE.HalfFloatType : THREE.UnsignedByteType) => new THREE.WebGLRenderTarget(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)),
    { type, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, stencilBuffer: false, colorSpace: THREE.NoColorSpace });

  // ------------------------------------------------------------ camera
  const camCfg = scene.camera || {};
  const fov = camCfg.fov || 30;
  const D = (H / 2) / Math.tan((fov / 2) * DEG);
  const camera = new THREE.PerspectiveCamera(fov, W / H, 20, 60000);
  const world = (x, y, depth = 0) => { const s = (D + depth) / D; return new THREE.Vector3((x - W / 2) * s, (H / 2 - y) * s, -depth); };
  const toUv = (p) => { const q = p.clone().project(camera); return new THREE.Vector2(q.x * 0.5 + 0.5, q.y * 0.5 + 0.5); };

  function updateCamera(t) {
    const k = camCfg.keys || {};
    let x = track(k.x, t, 0), y = track(k.y, t, 0), z = track(k.z, t, 0);
    let roll = track(k.roll, t, 0), pan = 0, tilt = 0;
    const hh = camCfg.handheld;
    if (hh) {
      const f = hh.freq || 0.6, sd = hh.seed || 1, amt = track(hh.amount, t, 1);
      x += hh.pos * fbm1(t * f, sd) * amt; y += hh.pos * fbm1(t * f + 31.7, sd + 5) * amt; z += hh.pos * 1.5 * fbm1(t * f * 0.6 + 77.1, sd + 9) * amt;
      roll += hh.rot * fbm1(t * f * 0.8 + 11.3, sd + 13) * amt;
      pan += hh.rot * 0.5 * fbm1(t * f * 1.1 + 51.9, sd + 17) * amt; tilt += hh.rot * 0.5 * fbm1(t * f * 1.3 + 91.2, sd + 21) * amt;
    }
    for (const sh of camCfg.shakes || []) {
      const e = burst(t, sh.t, sh.decay || 6, 0.02) * sh.amp;
      if (e <= 0) continue;
      const fr = sh.freq || 14;
      x += e * noise1(t * fr, 101); y += e * noise1(t * fr + 40.5, 202);
      roll += e * (sh.roll || 0.02) * noise1(t * fr * 0.8 + 9.9, 303);
    }
    camera.position.set(x, -y, D - z);
    camera.rotation.set(-tilt * DEG, -pan * DEG, -roll * DEG, 'ZYX');
    camera.updateMatrixWorld(true);
    const ox = track(k.ox, t, 0), oy = track(k.oy, t, 0);
    if (k.ox || k.oy) {
      const d = D - z; camera.position.x += ox; camera.position.y -= oy; camera.updateMatrixWorld(true);
      camera.updateProjectionMatrix(); const P = camera.projectionMatrix.elements;
      P[8] = -P[0] * ox / d; P[9] = P[5] * oy / d; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    }
  }

  // ------------------------------------------------------------ wind (shared by all meshes)
  const windCfg = scene.wind || { dir: [1, 0] };
  const gusts = (scene.effects || []).filter((e) => e.type === 'impact' && e.gust).map((e) => ({ t: e.t, amp: e.gust, decay: e.gustDecay || 2.2 }));
  function windAt(t) {
    let g = 1 + (windCfg.gustiness || 0) * fbm1(t * (windCfg.gustFreq || 0.5), windCfg.seed || 3);
    let phaseBoost = 0;
    for (const gu of gusts) {
      g += gu.amp * burst(t, gu.t, gu.decay, 0.06);
      if (t > gu.t) phaseBoost += gu.amp * 0.35 * (1 - Math.exp(-gu.decay * (t - gu.t))) / gu.decay;   // integral of the burst: waves run faster
    }
    g *= track(windCfg.strength, t, 1);
    return { g, phaseBoost };
  }

  // ------------------------------------------------------------ layers
  const loader = new THREE.TextureLoader();
  const root = new THREE.Scene();
  const layers = [];
  const byId = {};
  const groups = scene.groups || {};
  const rimDefault = scene.light && scene.light.rimDir ? scene.light.rimDir : [0.5, -0.85];

  await Promise.all(scene.layers.map(async (L, index) => {
    const tex = await loader.loadAsync(new URL(L.file, base).href);
    tex.premultiplyAlpha = true; tex.colorSpace = THREE.NoColorSpace;
    tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.magFilter = THREE.LinearFilter;
    const iw = tex.image.width, ih = tex.image.height;
    const cols = L.mesh ? L.mesh.cols || 12 : 1, rows = L.mesh ? L.mesh.rows || 12 : 1;
    const n = (cols + 1) * (rows + 1);
    const pos = new Float32Array(n * 3), uv = new Float32Array(n * 2), shade = new Float32Array(n), rest = new Float32Array(n * 2);
    for (let r = 0, i = 0; r <= rows; r++) for (let c = 0; c <= cols; c++, i++) {
      const lx = (c / cols - 0.5) * iw, ly = (r / rows - 0.5) * ih;
      rest[i * 2] = lx; rest[i * 2 + 1] = ly;
      pos[i * 3] = lx; pos[i * 3 + 1] = -ly;
      uv[i * 2] = c / cols; uv[i * 2 + 1] = 1 - r / rows;
    }
    const idx = [];
    for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const a = r * (cols + 1) + c, b = a + 1, d = a + cols + 1, e = d + 1; idx.push(a, d, b, b, d, e); }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setAttribute('aShade', new THREE.BufferAttribute(shade, 1));
    geo.setIndex(idx);
    // free weight per vertex: 0 at a pin, 1 beyond the falloff distance
    let free = null, dist = null;
    if (L.mesh) {
      free = new Float32Array(n); dist = new Float32Array(n);
      const pins = (L.mesh.pins || []).map((p) => [(p[0] - 0.5) * iw, (p[1] - 0.5) * ih]);
      const fall = (L.mesh.falloff || 0.6) * Math.max(iw, ih), hold = (L.mesh.pinRadius || 0.04) * Math.max(iw, ih);
      for (let i = 0; i < n; i++) {
        let dmin = 1e9;
        for (const p of pins) dmin = Math.min(dmin, Math.hypot(rest[i * 2] - p[0], rest[i * 2 + 1] - p[1]));
        dist[i] = dmin;
        free[i] = Math.pow(smoothstep(hold, hold + fall, dmin), L.mesh.curve || 1.25);
      }
    }
    let relief = null;
    if (L.depthFile) {
      const di = await loader.loadAsync(new URL(L.depthFile, base).href), cv = document.createElement('canvas');
      cv.width = cols + 1; cv.height = rows + 1; const g = cv.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(di.image, 0, 0, cols + 1, rows + 1);
      const px = g.getImageData(0, 0, cols + 1, rows + 1).data; relief = new Float32Array(n);
      for (let i = 0; i < n; i++) relief[i] = (px[i * 4] / 255 - 0.5) * (L.relief || 300);
      if (!L.mesh || !L.mesh.soft) for (let i = 0; i < n; i++) pos[i * 3 + 2] = relief[i];
    }
    if (L.mesh && L.mesh.soft) for (let i = 0; i < n; i++) {
      let w = 0, dd = 0; const ux = rest[i * 2] / iw + 0.5, uy = rest[i * 2 + 1] / ih + 0.5;
      for (const b of L.mesh.soft) { const q = Math.hypot((ux - b[0]) / b[2], (uy - b[1]) / b[3]), k = (b[4] ?? 1) * (1 - smoothstep(0.25, 1, q)); if (k > w) { w = k; } }
      free[i] = w; dist[i] = w * 0.35 * Math.max(iw, ih);
    }
    const bones = ((L.mesh && L.mesh.bones) || []).map((b) => {
      const w = new Float32Array(n); const [cx, cy, rx, ry] = b.area, inner = b.inner ?? 0.45;
      for (let i = 0; i < n; i++) { const ux = rest[i * 2] / iw + 0.5, uy = rest[i * 2 + 1] / ih + 0.5; let q = Math.hypot((ux - cx) / rx, (uy - cy) / ry); w[i] = 1 - smoothstep(inner, 1, q); }
      return { b, w, px: (b.pivot[0] - 0.5) * iw, py: (b.pivot[1] - 0.5) * ih };
    });
    const rim = L.rim || {};
    const rdir = rim.dir || rimDefault, rw = rim.width || 7;
    const mat = raw(S.LAYER_VERT, S.LAYER_FRAG, {
      map: tex, uMode: 0, uOpacity: 1, uEmissive: 1, uBlur: 0, uFoldShade: L.mesh ? (L.mesh.shade ?? 0.3) : 0, uRaySource: L.raysSource ? (L.raysSource === true ? 1 : L.raysSource) : 0,
      uAdd: L.blend === 'add' ? 1 : 0, uTint: v3(L.tint ? hexToLinear(L.tint).map((c) => c * (L.tintGain || 1)) : [1, 1, 1]),
      uRimColor: lin(rim.color || '#9fd0ff'), uWrapColor: lin((L.wrap && L.wrap.color) || '#3fa9ff'),
      uRimOff: new THREE.Vector2(rdir[0] * rw / iw, -rdir[1] * rw / ih), uRim: rim.strength || 0, uWrap: 0,
    }, PREMULT);
    const mesh = new THREE.Mesh(geo, mat);
    mesh.frustumCulled = false;
    mesh.renderOrder = index * 10;
    if (L.figure) mesh.layers.enable(1);
    if (L.blend !== 'add' && !L.noOcclude) mesh.layers.enable(2);
    root.add(mesh);
    const entry = { bones, relief, L, mesh, mat, geo, rest, free, dist, iw, ih, cols, rows, n, order: index * 10 };
    layers[index] = entry; byId[L.id] = entry;
  }));

  function nodeAffine(entry, t) {
    const L = entry.L;
    const own = ownAffine(L, t, L.pivot || [L.x, L.y]);
    let m = own.m, rot = own.rot, sc = own.scale;
    if (L.parent && byId[L.parent]) { const p = nodeAffine(byId[L.parent], t); m = mul(p.m, m); rot += p.rot; sc *= p.scale; }
    else if (L.group && groups[L.group]) { const G = groups[L.group]; const g = ownAffine(G, t, G.pivot || [W / 2, H / 2]); m = mul(g.m, m); rot += g.rot; sc *= g.scale; }
    return { m, rot, scale: sc };
  }

  function updateLayers(t, auraLevel) {
    const wind = windAt(t);
    const wd = windCfg.dir || [1, 0], wl = Math.hypot(wd[0], wd[1]) || 1;
    const dx = wd[0] / wl, dy = wd[1] / wl;
    for (const e of layers) {
      const L = e.L, u = e.mat.uniforms;
      const A = nodeAffine(e, t);
      const c = apply(A.m, [L.x, L.y]);
      const depth = L.depth || 0, s = (D + depth) / D;
      e.mesh.position.set((c[0] - W / 2) * s, (H / 2 - c[1]) * s, -depth);
      e.mesh.rotation.z = -A.rot;
      e.mesh.scale.setScalar(A.scale * (L.scale || 1) * s);
      let op = animValue(L, 'opacity', t, L.opacity ?? 1);
      if (L.show && !inWindows(L.show, t)) op = 0;
      if (L.hide && inWindows(L.hide, t)) op = 0;
      e.mesh.visible = op > 0.001;
      u.uOpacity.value = op;
      u.uEmissive.value = animValue(L, 'emissive', t, L.emissive ?? 1) * (1 + (L.auraBoost || 0) * auraLevel);
      u.uBlur.value = animValue(L, 'blur', t, L.blur || 0);
      u.uWrap.value = (L.wrap ? L.wrap.strength : 0) * auraLevel;
      if (!e.free) continue;
      // closed-form cloth: travelling waves from the pins outward, amplitude grows with freedom, gusts push and speed up
      const M = L.mesh, wv = M.wind || {};
      const amp = (wv.amp ?? 30) * wind.g, lam = (wv.wavelength ?? 0.6) * Math.max(e.iw, e.ih), spd = wv.speed ?? 1;
      const turb = wv.turbulence ?? 0.3, lean = wv.lean ?? 0.5, zamp = wv.z ?? 0.4, ph0 = (wv.phase ?? 0) * 6.2832;
      const tt = (t + wind.phaseBoost) * spd * 6.2832;
      const posed = e.bones.length ? e.bones.map((q) => { const A = animValue(q.b, 'rot', t, 0) * DEG, S = animValue(q.b, 'scale', t, 1);
        return { w: q.w, px: q.px, py: q.py, c: Math.cos(A) * S, s: Math.sin(A) * S, x: animValue(q.b, 'x', t, 0), y: animValue(q.b, 'y', t, 0), z: animValue(q.b, 'z', t, 0) }; }) : null;
      const P = e.geo.attributes.position.array, Sh = e.geo.attributes.aShade.array;
      for (let i = 0; i < e.n; i++) {
        const w = e.free[i];
        let rx = e.rest[i * 2], ry = e.rest[i * 2 + 1], bz = 0;
        if (posed) { const x0 = rx, y0 = ry; for (const q of posed) { const k = q.w[i]; if (k <= 0) continue; const dx0 = x0 - q.px, dy0 = y0 - q.py;
          rx += k * (q.px + q.c * dx0 - q.s * dy0 + q.x - x0); ry += k * (q.py + q.s * dx0 + q.c * dy0 + q.y - y0); bz += k * q.z; } }
        const z0 = (e.relief ? e.relief[i] : 0) + bz;
        if (w <= 0) { P[i * 3] = rx; P[i * 3 + 1] = -ry; P[i * 3 + 2] = z0; Sh[i] = 0; continue; }
        // phase runs along the wind and along the distance from the pins, with a slow cross-wind drift
        const along = rx * dx + ry * dy, across = -rx * dy + ry * dx;
        const ph = (e.dist[i] * 0.55 + along * 0.45) / lam * 6.2832 - tt + ph0 + Math.sin(across / lam * 4.1 + t * 0.9) * turb * 2.2;
        const a = amp * w;
        const s1 = Math.sin(ph), s2 = Math.sin(ph * 2.17 + 1.3), s3 = Math.sin(ph * 0.53 + 2.1 + t * 0.7);
        const flap = a * (0.62 * s1 + 0.26 * s2 + 0.3 * s3);                 // across the wind
        const stretch = a * (0.22 * Math.cos(ph) + lean * (wind.g - 1) * 0.9 + 0.12 * s3);   // along the wind
        const ox = dx * stretch - dy * flap, oy = dy * stretch + dx * flap;
        P[i * 3] = rx + ox; P[i * 3 + 1] = -(ry + oy); P[i * 3 + 2] = z0 + a * zamp * (0.7 * Math.cos(ph) + 0.3 * s2);
        Sh[i] = w * (0.75 * Math.cos(ph + 0.6) + 0.25 * Math.cos(ph * 2.17 + 1.9));
      }
      e.geo.attributes.position.needsUpdate = true; e.geo.attributes.aShade.needsUpdate = true;
    }
  }

  // ------------------------------------------------------------ full-screen pass plumbing
  const fsTri = new THREE.BufferGeometry();
  fsTri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
  const fsScene = new THREE.Scene(), fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const fsMesh = new THREE.Mesh(fsTri, null); fsMesh.frustumCulled = false; fsScene.add(fsMesh);
  const pass = (mat, target) => { fsMesh.material = mat; renderer.setRenderTarget(target); renderer.render(fsScene, fsCam); };
  const opaque = { transparent: false, blending: THREE.NoBlending };

  const fx = {};
  for (const e of scene.effects || []) (fx[e.type] = fx[e.type] || []).push(e);
  const one = (type) => (fx[type] ? fx[type][0] : null);

  const sceneRT = rt(W, H);
  const maskRT = rt(W / 4, H / 4, THREE.UnsignedByteType), maskA = rt(W / 8, H / 8, THREE.UnsignedByteType), maskB = rt(W / 8, H / 8, THREE.UnsignedByteType);
  const downMat = raw(S.FS_VERT, S.DOWN_FRAG, { tSrc: null, uTexel: new THREE.Vector2(), uThreshold: 0, uKnee: 0.5, uKaris: 0 }, opaque);
  const blurMat = raw(S.FS_VERT, S.BLUR_FRAG, { tSrc: null, uDir: new THREE.Vector2() }, opaque);
  const down = (src, dst, thr = 0, karis = 0, knee = 0.5) => {
    const u = downMat.uniforms; u.tSrc.value = src.texture; u.uTexel.value.set(1 / src.width, 1 / src.height); u.uThreshold.value = thr; u.uKaris.value = karis; u.uKnee.value = knee;
    pass(downMat, dst);
  };
  const blur = (a, b, radius = 1) => {   // a -> b (horizontal) -> a (vertical)
    blurMat.uniforms.tSrc.value = a.texture; blurMat.uniforms.uDir.value.set(radius / a.width, 0); pass(blurMat, b);
    blurMat.uniforms.tSrc.value = b.texture; blurMat.uniforms.uDir.value.set(0, radius / a.height); pass(blurMat, a);
  };

  // aura
  const auraCfg = one('aura');
  let auraRT = null, auraMat = null, auraBack = null, auraFront = null;
  if (auraCfg) {
    const q = auraCfg.resolution || 0.5;
    auraRT = rt(W * q, H * q);
    const cs = auraCfg.colors || ['#2418c8', '#38b6ff', '#f2fbff'];
    auraMat = raw(S.FS_VERT, S.AURA_FRAG, { tMask: maskA.texture, uTime: 0, uIntensity: 1, uRise: auraCfg.rise ?? 1, uScale: auraCfg.scale ?? 5, uSpread: auraCfg.spread ?? 0.06,
      uAspect: W / H, uPulse: 0, uC0: lin(cs[0]), uC1: lin(cs[1]), uC2: lin(cs[2]) }, opaque);
    const mk = (gain, order) => { const m = new THREE.Mesh(fsTri, raw(S.FS_VERT, S.AURA_DRAW_FRAG, { tAura: auraRT.texture, uGain: gain }, ADDITIVE)); m.frustumCulled = false; m.renderOrder = order; root.add(m); return m; };
    const behind = byId[auraCfg.behind] ? byId[auraCfg.behind].order - 5 : 5;
    auraBack = mk(auraCfg.gain ?? 2.2, behind);
    auraFront = mk(auraCfg.frontGain ?? 0.3, (byId[auraCfg.frontAfter] ? byId[auraCfg.frontAfter].order : layers.length * 10) + 5);
  }

  // sparks
  const sparkQuad = new Float32Array([0, -1, 1, -1, 0, 1, 1, 1]);
  const sparks = (fx.sparks || []).map((cfg, si) => {
    const geo = new THREE.InstancedBufferGeometry();
    geo.setAttribute('corner', new THREE.BufferAttribute(sparkQuad, 2));
    geo.setIndex([0, 1, 2, 2, 1, 3]);
    const seeds = new Float32Array(cfg.count * 4);
    for (let i = 0; i < seeds.length; i++) seeds[i] = hash(i, (cfg.seed || 1) * 7919 + si);
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
    geo.instanceCount = cfg.count;
    const o = world(cfg.at[0], cfg.at[1], cfg.depth || 0);
    const area = cfg.area || [0, 0, 0];
    const mat = raw(S.SPARK_VERT, S.SPARK_FRAG, {
      uTime: 0, uT0: cfg.t ?? 0, uT1: cfg.until ?? 1e9, uStream: cfg.mode === 'stream' ? 1 : 0, uBurstDur: cfg.burst ?? 0.08, uShutter: (cfg.shutter ?? 0.5) / fps,
      uGravity: cfg.gravity ?? 0, uDrag: cfg.drag ?? 1.5, uSize: cfg.size ?? 4, uFocal: D, uTurb: cfg.turbulence ?? 0,
      uLife: new THREE.Vector2(...(cfg.life || [0.5, 1])), uSpeed: new THREE.Vector2(...(cfg.speed || [200, 800])), uRes: new THREE.Vector2(W, H),
      uOrigin: o, uArea: new THREE.Vector3(area[0], area[1], area[2] || 0), uWind: new THREE.Vector3(...(cfg.wind || [0, 0, 0])),
      uAngle: (cfg.angle ?? 90) * DEG, uSpreadAng: (cfg.spread ?? 360) * DEG,
      uColor: lin(cfg.color || '#ff8a3a'), uColorHot: lin(cfg.hot || '#fff3c8'), uGain: cfg.gain ?? 4,
    }, ADDITIVE);
    const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false;
    mesh.renderOrder = byId[cfg.behind] ? byId[cfg.behind].order - 3 + si * 0.1 : layers.length * 10 + 20 + si;
    root.add(mesh);
    return { cfg, mat };
  });

  // kinetic lettering
  const quadGeo = new THREE.BufferGeometry();
  quadGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, -1, 1, 0, 1, 1, 0]), 3));
  quadGeo.setIndex([0, 1, 2, 2, 1, 3]);
  const texts = [];
  for (const cfg of fx.text || []) {
    if (cfg.fontFile) { const ff = new FontFace(cfg.font, `url(${new URL(cfg.fontFile, base).href})`); document.fonts.add(await ff.load()); }
    const font = `${cfg.weight || 900} ${cfg.size}px "${cfg.font}"`;
    await document.fonts.load(font, cfg.text);
    const meas = document.createElement('canvas').getContext('2d'); meas.font = font;
    const chars = [...cfg.text];
    const ls = cfg.letterSpacing || 0;
    const total = meas.measureText(cfg.text).width + ls * (chars.length - 1);
    const pad = Math.ceil(cfg.size * 0.3 + (cfg.strokeWidth || 0));
    const glyphs = [];
    chars.forEach((ch, i) => {
      if (ch === ' ') return;
      const x0 = meas.measureText(chars.slice(0, i).join('')).width + ls * i, adv = meas.measureText(ch).width;
      const cw = Math.ceil(adv + pad * 2), chh = Math.ceil(cfg.size * 1.25 + pad * 2);
      const cv = document.createElement('canvas'); cv.width = cw; cv.height = chh;
      const g = cv.getContext('2d');
      g.fillStyle = '#000'; g.fillRect(0, 0, cw, chh);
      g.font = font; g.textBaseline = 'alphabetic'; g.lineJoin = 'round'; g.globalCompositeOperation = 'lighter';
      const bx = pad, by = pad + cfg.size * 0.98;
      g.filter = `blur(${Math.max(2, cfg.size * 0.03)}px)`; g.fillStyle = '#0000ff'; g.fillText(ch, bx + cfg.size * 0.035, by + cfg.size * 0.06); g.filter = 'none';
      if (cfg.strokeWidth) { g.strokeStyle = '#00ff00'; g.lineWidth = cfg.strokeWidth * 2; g.strokeText(ch, bx, by); }
      g.fillStyle = '#ff0000'; g.fillText(ch, bx, by);
      const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter;
      const subs = [];
      for (let k = 0; k < 3; k++) {   // 3 sub-frame samples = motion blur on the slam
        const mat = raw(S.GLYPH_VERT, S.GLYPH_FRAG, { map: tex, uRes: new THREE.Vector2(W, H), uRect: new THREE.Vector4(), uRot: new THREE.Vector2(1, 0), uSkew: new THREE.Vector2(0, 0),
          uAlpha: 1, uGain: cfg.gain ?? 1.2, uSweepX: -9999, uSweepW: 60, uSweepGain: 0,
          uFillTop: lin((cfg.fill || ['#ffffff', '#cfe8ff'])[0]), uFillBot: lin((cfg.fill || ['#ffffff', '#cfe8ff'])[1]), uStroke: lin(cfg.stroke || '#0a0a20') }, { ...PREMULT, side: THREE.DoubleSide });
        const m = new THREE.Mesh(quadGeo, mat); m.frustumCulled = false; m.renderOrder = 100000 + texts.length * 100 + glyphs.length + (2 - k) * 0.01 + (cfg.order || 0) * 1000; root.add(m);
        subs.push({ m, mat });
      }
      glyphs.push({ i, x: x0 + adv / 2 - total / 2, w: cw, h: chh, subs });
    });
    texts.push({ cfg, glyphs, total });
  }

  function glyphPose(cfg, g, gi, t, f) {
    const a = cfg.anim || {}, st = cfg.t + gi * (cfg.stagger || 0), tau = t - st;
    if (tau < 0) return null;
    const out = cfg.out ? clamp((t - cfg.out.t) / (cfg.out.dur || 0.3)) : 0;
    if (out >= 1) return null;
    const from = a.from || {};
    const w0 = a.omega ?? 26, zeta = a.zeta ?? 0.42;
    const env = Math.exp(-zeta * w0 * tau), osc = Math.cos(w0 * Math.sqrt(1 - zeta * zeta) * tau);
    const k = env * osc;                                        // 1 -> 0 with overshoot
    const drift = 1 + (a.drift ?? 0.03) * (t - cfg.t);
    let sc = (1 + ((from.scale ?? 3) - 1) * k) * drift * (1 + 0.18 * ease('inCubic')(out));
    const spread = 1 + (a.tracking ?? 0.05) * (t - cfg.t);
    let x = cfg.x + g.x * spread * drift, y = cfg.y + (from.y ?? 0) * env;
    let rot = ((from.rot ?? 0) * (hash(gi, 77) * 2 - 1)) * env * DEG + (cfg.rot || 0) * DEG;
    if (a.jitter && tau < (a.jitterDur ?? 0.5)) {              // inked SFX shiver, redrawn on twos
      const jf = Math.floor(f / 2), am = a.jitter * (1 - tau / (a.jitterDur ?? 0.5));
      x += (hash(jf * 31 + gi, 5) - 0.5) * 2 * am; y += (hash(jf * 17 + gi, 9) - 0.5) * 2 * am; rot += (hash(jf * 13 + gi, 3) - 0.5) * 0.06 * am / 6;
    }
    if (cfg.rot) { const cr = Math.cos(cfg.rot * DEG), sr = Math.sin(cfg.rot * DEG); const lx = x - cfg.x, ly = y - cfg.y; x = cfg.x + lx * cr - ly * sr; y = cfg.y + lx * sr + ly * cr; }
    const alpha = smoothstep(0, 0.035, tau) * (1 - out);
    return { x, y, sc, rot, alpha };
  }

  function updateTexts(t, f) {
    for (const T of texts) {
      const cfg = T.cfg, sub = (cfg.shutter ?? 0.6) / fps / 3;
      T.glyphs.forEach((g, gi) => {
        g.subs.forEach((s, k) => {
          const p = glyphPose(cfg, g, gi, t - k * sub, f);
          s.m.visible = !!p;
          if (!p) return;
          const u = s.mat.uniforms;
          u.uRect.value.set(p.x, p.y, g.w * p.sc, g.h * p.sc);
          u.uRot.value.set(Math.cos(p.rot), Math.sin(p.rot));
          u.uSkew.value.set(cfg.skew || 0, 0);
          u.uAlpha.value = p.alpha / (k + 1);                   // newest drawn last: equal thirds, opaque when still
          const sw = cfg.sweep;
          if (sw) { const q = (t - sw.t) / sw.dur; u.uSweepX.value = q >= 0 && q <= 1 ? lerp(cfg.x - T.total * 0.75, cfg.x + T.total * 0.95, ease('inOutCubic')(q)) + cfg.y * 0.35 : -99999; u.uSweepW.value = sw.width ?? 55; u.uSweepGain.value = sw.gain ?? 2.5; }
          u.uGain.value = (cfg.gain ?? 1.2) * (1 + (cfg.flashIn ?? 1.5) * Math.exp(-9 * Math.max(0, t - k * sub - cfg.t - gi * (cfg.stagger || 0))));
        });
      });
    }
  }

  // bloom + rays + composite
  const bloomCfg = one('bloom') || {};
  const b1 = rt(W / 4, H / 4), b1t = rt(W / 4, H / 4), b2 = rt(W / 8, H / 8), b2t = rt(W / 8, H / 8), b3 = rt(W / 16, H / 16), b3t = rt(W / 16, H / 16), b4 = rt(W / 32, H / 32), b4t = rt(W / 32, H / 32);
  const raysCfg = one('rays');
  const occRT = rt(W / 4, H / 4), raysA = rt(W / 4, H / 4), raysB = rt(W / 4, H / 4);
  const raysMat = raw(S.FS_VERT, S.RAYS_FRAG, { tSrc: null, uLight: new THREE.Vector2(), uStep: 0.1, uDecay: 0.95 }, opaque);
  const grade = scene.grade || {};
  const comp = raw(S.FS_VERT, S.COMPOSITE_FRAG, {
    tScene: sceneRT.texture, tB1: b1.texture, tB2: b2.texture, tB3: b3.texture, tB4: b4.texture, tRays: raysA.texture, tMask: maskRT.texture,
    uRes: new THREE.Vector2(W, H), uCenter: new THREE.Vector2(0.5, 0.5), uLight: new THREE.Vector2(0.5, 0.5), uFrame: 0, uTime: 0, uAspect: W / H,
    uBloom: bloomCfg.strength ?? 0.8, uRays: 0, uChroma: grade.chroma ?? 0.002, uChromaImpact: 0, uBarrel: grade.barrel ?? 0.03,
    uShockR: 0, uShockW: 0.05, uShockAmp: 0, uLines: 0, uLineCount: 90, uLineSeed: 0, uFlash: 0, uImpactFrame: 0, uImpactInvert: 0,
    uVignette: grade.vignette ?? 0.4, uGrain: grade.grain ?? 0.03, uExposure: grade.exposure ?? 1, uSaturation: grade.saturation ?? 1.1, uContrast: grade.contrast ?? 1.06,
    uRaysColor: lin((raysCfg && raysCfg.color) || '#9fc8ff'), uFlashColor: lin('#dff0ff'), uShadowTint: v3(grade.shadowTint || [0.94, 0.98, 1.08]), uHighTint: v3(grade.highTint || [1.04, 1.0, 0.96]),
    uLineColor: v3([1, 1, 1]),
  }, opaque);

  const setMode = (mode) => { for (const e of layers) e.mat.uniforms.uMode.value = mode; };
  const black = new THREE.Color(0, 0, 0);

  function renderFrame(f) {
    const t = f / fps;
    updateCamera(t);
    const auraLevel = auraCfg ? track(auraCfg.intensity, t, 1) : 0;
    updateLayers(t, auraLevel);
    updateTexts(t, f);
    for (const s of sparks) s.mat.uniforms.uTime.value = t;
    renderer.setClearColor(black, 0);

    // 1. silhouette of the figure -> wide blur (drives the aura and the impact-frame outline)
    setMode(1); camera.layers.set(1);
    renderer.setRenderTarget(maskRT); renderer.render(root, camera);
    down(maskRT, maskA); blur(maskA, maskB, auraCfg ? auraCfg.blur ?? 1.6 : 1.6); blur(maskA, maskB, auraCfg ? auraCfg.blur ?? 1.6 : 1.6);

    // 2. aura flames at reduced size
    if (auraCfg) {
      const u = auraMat.uniforms; u.uTime.value = t; u.uIntensity.value = auraLevel; u.uPulse.value = Math.sin(t * 6.2832 * (auraCfg.pulseHz ?? 1.2));
      pass(auraMat, auraRT);
      auraBack.visible = auraFront.visible = auraLevel > 0.001;
    }

    // 3. light-ray source: sky light in colour, everything in front as black occluders
    if (raysCfg) {
      setMode(2); camera.layers.set(2);
      renderer.setRenderTarget(occRT); renderer.render(root, camera);
      const lp = toUv(world(raysCfg.light.x, raysCfg.light.y, raysCfg.light.depth || 0));
      raysMat.uniforms.uLight.value.copy(lp); comp.uniforms.uLight.value.copy(lp);
      const len = raysCfg.length ?? 0.85;
      raysMat.uniforms.uDecay.value = raysCfg.decay ?? 0.94;
      raysMat.uniforms.tSrc.value = occRT.texture; raysMat.uniforms.uStep.value = len / 8; pass(raysMat, raysB);
      raysMat.uniforms.tSrc.value = raysB.texture; raysMat.uniforms.uStep.value = len / 64; pass(raysMat, raysA);
      comp.uniforms.uRays.value = track(raysCfg.strength, t, 1);
    }

    // 4. the picture itself, linear HDR
    setMode(0); camera.layers.set(0);
    renderer.setRenderTarget(sceneRT); renderer.render(root, camera);

    // 5. bloom chain
    const thr = bloomCfg.threshold ?? 0.85;
    down(sceneRT, b1, thr, 1, bloomCfg.knee ?? 0.4); blur(b1, b1t);
    down(b1, b2); blur(b2, b2t); down(b2, b3); blur(b3, b3t); down(b3, b4); blur(b4, b4t);

    // 6. composite with the timed screen effects
    const u = comp.uniforms;
    u.uFrame.value = f; u.uTime.value = t; u.uLineSeed.value = Math.floor(f / 2);
    let chroma = 0, flash = 0, lines = 0, impF = 0, shR = 0, shW = 0.05, shA = 0, inv = 0;
    for (const im of fx.impact || []) {
      const f0 = Math.round(im.t * fps), hold = im.hold ?? 2, tEnd = (f0 + hold) / fps;
      if (f >= f0 && f < f0 + hold) { impF = 1; inv = (im.invertSecond && f > f0) ? 1 : (im.invert ? 1 : 0); lines = Math.max(lines, 1); }
      chroma += (im.chroma ?? 0.02) * burst(t, im.t, im.chromaDecay ?? 5, 0.02);
      flash += (im.flash ?? 0.6) * burst(t, tEnd - 0.5 / fps, im.flashDecay ?? 9, 0.01);
      if (im.lines) lines = Math.max(lines, f >= f0 + hold ? (im.lines.amount ?? 0.8) * (1 - smoothstep(0, im.lines.dur ?? 0.8, t - tEnd)) : lines);
      if (im.shock && t >= tEnd) { const x = t - tEnd; shR = (im.shock.speed ?? 1.4) * x; shW = 0.03 + 0.12 * x; shA = (im.shock.amp ?? 0.03) * Math.exp(-(im.shock.decay ?? 4) * x); }
      const c = toUv(world(im.at[0], im.at[1], 0)); u.uCenter.value.copy(c);
      u.uLineCount.value = (im.lines && im.lines.count) || 90;
    }
    for (const sl of fx.speedlines || []) lines = Math.max(lines, track(sl.amount, t, 0));
    u.uChromaImpact.value = chroma; u.uFlash.value = flash; u.uLines.value = lines; u.uImpactFrame.value = impF; u.uImpactInvert.value = inv;
    u.uShockR.value = shR; u.uShockW.value = shW; u.uShockAmp.value = shA;
    u.uExposure.value = (grade.exposure ?? 1) * track(grade.exposureTrack, t, 1);
    pass(comp, null);
  }

  // tiny luminance probe for the flash check
  const probe = document.createElement('canvas'); probe.width = 27; probe.height = 48;
  const pctx = probe.getContext('2d', { willReadFrequently: true });
  function meanLuma() {
    pctx.drawImage(canvas, 0, 0, 27, 48);
    const d = pctx.getImageData(0, 0, 27, 48).data; let s = 0;
    for (let i = 0; i < d.length; i += 4) s += 0.2126 * Math.pow(d[i] / 255, 2.2) + 0.7152 * Math.pow(d[i + 1] / 255, 2.2) + 0.0722 * Math.pow(d[i + 2] / 255, 2.2);
    return s / (d.length / 4);
  }

  return { scene, frames, fps, width: W, height: H, hdr, renderFrame, meanLuma, renderer };
}

// A night airfield: taxiway, holding position, stop bar, lead-on lights and runway.
//
// World frame (metres): the taxiway runs along z toward the runway at z = RUNWAY_Z. The
// runway-holding position marking starts at z = 0 (two solid yellow lines on the taxiway
// side, two dashed lines on the runway side). An aircraft must keep its nose behind
// z = 0 until cleared. The stop bar sits across the taxiway just before the marking; when it
// switches off, the green lead-on lights beyond it switch on (the real interlock).
import * as THREE from 'three';
import { lamp, textTexture } from './stage.js';
import { Path } from './path.js';
import { mulberry32 } from './vs.js';

// Paint sits 2.5 cm over the taxiway surface (y 0) and 1.5 cm over the runway (y 0.01).
const PAINT_Y = 0.025;
export const HOLD_Z = 0, RUNWAY_Z = -85, TAXI_W = 18, RUNWAY_W = 45, TURN_R = 35;

function asphalt(seed, tint = [34, 36, 40]) {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  const r = mulberry32(seed);
  const img = g.createImageData(256, 256);
  for (let i = 0; i < 256 * 256; i++) {
    const n = (r() - 0.5) * 26 + (r() < 0.02 ? 22 : 0);
    img.data[i * 4] = tint[0] + n; img.data[i * 4 + 1] = tint[1] + n; img.data[i * 4 + 2] = tint[2] + n; img.data[i * 4 + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// A flat strip following a path from s0 to s1, optionally dashed.
function ribbon(path, s0, s1, width, y, material, { dash = 0, gap = 0, offset = 0, step = 1 } = {}) {
  const pos = [], idx = [];
  const pieces = [];
  if (dash) for (let s = s0; s < s1; s += dash + gap) pieces.push([s, Math.min(s1, s + dash)]);
  else pieces.push([s0, s1]);
  for (const [a, b] of pieces) {
    const n = Math.max(1, Math.ceil((b - a) / step));
    const base = pos.length / 3;
    for (let i = 0; i <= n; i++) {
      const p = path.at(a + (b - a) * i / n);
      const lx = -Math.cos(p.yaw), lz = Math.sin(p.yaw);
      const cx = p.x + lx * offset, cz = p.z + lz * offset;
      pos.push(cx + lx * width / 2, y, cz + lz * width / 2, cx - lx * width / 2, y, cz - lz * width / 2);
      // wound so the face points up (+y): the material is single-sided
      if (i) { const k = base + 2 * (i - 1); idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, material);
  m.receiveShadow = true;
  return m;
}

export function createAirfield(scene, { seed = 7, wet = 0.6, frameHeight = 960 } = {}) {
  const r = mulberry32(seed);
  const root = new THREE.Group();
  scene.add(root);
  scene.background = new THREE.Color(0x040812);
  scene.fog = new THREE.FogExp2(0x0b1424, 0.0042);

  // Sky dome with a faint warm (sodium) horizon from the city.
  const sky = new THREE.Mesh(new THREE.SphereGeometry(2600, 32, 16), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: {},
    vertexShader: 'varying vec3 vp; void main(){ vp = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: 'varying vec3 vp; void main(){ float h = clamp(vp.y, -0.1, 1.0); vec3 top = vec3(0.010,0.018,0.045); vec3 hor = vec3(0.105,0.072,0.048); vec3 c = mix(hor, top, pow(clamp(h*4.0,0.0,1.0),0.6)); gl_FragColor = vec4(c,1.0); }',
  }));
  root.add(sky);

  const hemi = new THREE.HemisphereLight(0x3a4a70, 0x0a0a0c, 0.9);
  // A high-mast apron flood (warm, sodium-like) gives the aircraft a key light from the right.
  const flood = new THREE.SpotLight(0xffb46b, 3000, 0, THREE.MathUtils.degToRad(40), 0.8, 2);
  flood.position.set(70, 32, 60);
  flood.target.position.set(0, 0, 10);
  root.add(flood, flood.target);
  const mast = lamp(0xffc27a, { bulb: 0.6, glow: 6, intensity: 3, opacity: 0.6 });
  mast.position.copy(flood.position);
  root.add(mast);
  const moon = new THREE.DirectionalLight(0x9fb2d8, 0.55);
  moon.position.set(-120, 160, 60);
  moon.castShadow = true;
  moon.shadow.mapSize.set(2048, 2048);
  Object.assign(moon.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 10, far: 500 });
  moon.shadow.bias = -0.0004;
  root.add(hemi, moon, moon.target);

  // Ground, taxiway and runway surfaces.
  // Ground layers. Each sits a clear step above the one below and the big planes are
  // subdivided: one-quad planes kilometres wide lose depth precision when clipped, and the
  // grass then won the depth test over the taxiway on some camera poses (whole-frame flicker).
  const grass = new THREE.Mesh(new THREE.PlaneGeometry(5000, 5000, 50, 50), new THREE.MeshStandardMaterial({ color: 0x0b100c, roughness: 1 }));
  grass.rotation.x = -Math.PI / 2;
  grass.position.y = -0.08;
  grass.receiveShadow = true;
  root.add(grass);
  const tex = asphalt(seed);
  tex.repeat.set(8, 120);
  // Wet asphalt is a dielectric under a water film: no metalness, low roughness.
  const asph = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.62 - 0.42 * wet, metalness: 0 });
  const taxiway = new THREE.Mesh(new THREE.PlaneGeometry(TAXI_W, 520, 1, 26), asph);
  taxiway.rotation.x = -Math.PI / 2;
  taxiway.position.set(0, 0, (RUNWAY_Z + RUNWAY_W / 2 + 460) / 2 - 2);
  taxiway.receiveShadow = true;
  const rtex = asphalt(seed + 1, [30, 31, 34]);
  rtex.repeat.set(160, 4);
  const runway = new THREE.Mesh(new THREE.PlaneGeometry(4000, RUNWAY_W, 80, 1), new THREE.MeshStandardMaterial({ map: rtex, roughness: 0.6 - 0.38 * wet, metalness: 0 }));
  runway.rotation.x = -Math.PI / 2;
  runway.position.set(0, 0.01, RUNWAY_Z);
  runway.receiveShadow = true;
  root.add(taxiway, runway);
  // Fillet where the turn meets the runway.
  const fillet = new THREE.Mesh(new THREE.CircleGeometry(TURN_R + TAXI_W / 2, 40, 0, Math.PI / 2), asph);
  fillet.rotation.x = -Math.PI / 2;
  fillet.position.set(-TURN_R, -0.02, RUNWAY_Z + TURN_R);
  root.add(fillet);

  // The aircraft's route: straight to the turn, then left onto the runway centreline.
  const taxiPath = new Path(0, 120, 0).line(120 - (RUNWAY_Z + TURN_R)).arc(TURN_R, Math.PI / 2).line(800);
  const sTurn = 120 - (RUNWAY_Z + TURN_R);

  // Glass-bead paint returns light toward the aircraft, so the markings read at night.
  const paint = { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 };
  const yellow = new THREE.MeshStandardMaterial({ color: 0xd9a514, roughness: 0.5, emissive: 0x6a4a08, emissiveIntensity: 1.0, ...paint });
  const white = new THREE.MeshStandardMaterial({ color: 0xd8d8d8, roughness: 0.5, emissive: 0x111111, ...paint });
  root.add(ribbon(taxiPath, 0, sTurn + TURN_R * Math.PI / 2 + 30, 0.18, PAINT_Y, yellow));
  // Runway-holding position: two solid, two dashed, 0.15 m lines 0.15 m apart.
  const hold = [HOLD_Z - 0.075, HOLD_Z - 0.375, HOLD_Z - 0.675, HOLD_Z - 0.975];
  hold.forEach((z, i) => {
    if (i < 2) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(TAXI_W, 0.15), yellow);
      m.rotation.x = -Math.PI / 2; m.position.set(0, PAINT_Y, z); root.add(m);
    } else {
      for (let x = -TAXI_W / 2 + 0.5; x < TAXI_W / 2; x += 1.8) {
        const m = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.15), yellow);
        m.rotation.x = -Math.PI / 2; m.position.set(x + 0.45, PAINT_Y, z); root.add(m);
      }
    }
  });
  // Runway markings: centreline dashes and edge lines.
  for (let x = -1500; x < 1500; x += 50) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(30, 0.9), white);
    m.rotation.x = -Math.PI / 2; m.position.set(x, PAINT_Y, RUNWAY_Z); root.add(m);
  }
  for (const dz of [-1, 1]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(3000, 0.9), white);
    m.rotation.x = -Math.PI / 2; m.position.set(0, PAINT_Y, RUNWAY_Z + dz * (RUNWAY_W / 2 - 1)); root.add(m);
  }

  // Lights.
  const addLamp = (color, x, y, z, o = {}) => {
    const l = lamp(color, o);
    l.position.set(x, y, z);
    root.add(l);
    return l;
  };
  // Taxiway edge lights (blue) and centreline lights (green) behind the holding position.
  for (let z = 4; z < 420; z += 30) for (const sx of [-1, 1]) addLamp(0x2f5bff, sx * (TAXI_W / 2 + 1), 0.35, z, { glow: 1.0, intensity: 2.5 });
  // (from 44 m back: green on the hero's own approach would read as 'cleared' before it is)
  for (let z = 44; z < 420; z += 15) addLamp(0x30ff70, 0, 0.06, z, { bulb: 0.08, glow: 0.7, intensity: 2 });
  // Runway edge (white) and centreline (white) lights.
  for (let x = -1500; x < 1500; x += 60) {
    for (const dz of [-1, 1]) addLamp(0xfff4dc, x, 0.4, RUNWAY_Z + dz * (RUNWAY_W / 2 + 1.5), { glow: 1.2, intensity: 3 });
    addLamp(0xffffff, x + 30, 0.05, RUNWAY_Z, { bulb: 0.1, glow: 0.8, intensity: 2.5 });
  }
  // The stop bar: five in-pavement red lights across the middle of the taxiway, 1.9 m apart
  // (so all five fit the pilot's view), plus elevated pairs at the edges.
  const stopZ = HOLD_Z + 0.7;
  const stop = [-2, -1, 0, 1, 2].map(i => addLamp(0xff1c14, i * 1.9, 0.07, stopZ, { bulb: 0.14, glow: 1.3, intensity: 4 }));
  const stopPosts = [-1, 1].flatMap(sx => [0, 1].map(k => addLamp(0xff1c14, sx * (TAXI_W / 2 + 2.2 + k * 0.7), 0.55, stopZ, { glow: 1.0, intensity: 4 })));
  // one low pool per light, so each light has its own reflection on the wet surface and loses it with its check
  const stopPools = stop.map(l => { const p = new THREE.PointLight(0xff2a1a, 2.6, 10, 1.6); p.position.set(l.position.x, 0.15, stopZ); root.add(p); return p; });
  // Lead-on lights: green, along the route from the stop bar onto the runway centreline.
  const lead = [];
  const sHold = 120 - HOLD_Z;
  for (let s = sHold + 4; s < sTurn + TURN_R * Math.PI / 2 + 60; s += 7.5) {
    const p = taxiPath.at(s);
    lead.push({ s, l: addLamp(0x2bff66, p.x, 0.06, p.z, { bulb: 0.05, glow: 0.9, intensity: 3.5, maxGlow: 0.02 }) });
  }
  const leadPool = new THREE.PointLight(0x30ff70, 0, 22, 1.5);
  leadPool.position.set(0, 0.15, HOLD_Z - 20);
  root.add(leadPool);

  // Signs: runway-holding position sign (white on red) and location sign (yellow on black).
  const sign = (lines, bg, fg, x, z, w = 2.6) => {
    const t = textTexture(lines, { w: 512, h: 200, bg, fg, font: '700 128px "Space Grotesk"' });
    const m = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xffffff, emissiveMap: t, emissiveIntensity: 1.4, map: t });
    const b = new THREE.Mesh(new THREE.BoxGeometry(w, w * 200 / 512, 0.25), [m, m, m, m, m, m].map((mm, i) => (i === 4 ? mm : new THREE.MeshStandardMaterial({ color: 0x15161a }))));
    b.position.set(x, 0.95, z);
    const legs = new THREE.Mesh(new THREE.BoxGeometry(w * 0.8, 0.5, 0.1), new THREE.MeshStandardMaterial({ color: 0x15161a }));
    legs.position.set(x, 0.3, z);
    root.add(b, legs);
    return b;
  };
  sign(['27-09'], '#c4161c', '#ffffff', -TAXI_W / 2 - 5.5, HOLD_Z + 1.5);
  sign(['B1'], '#0a0a0a', '#f2c230', -TAXI_W / 2 - 8.6, HOLD_Z + 1.5, 1.6);

  // Far field: control tower, terminal and city lights on the horizon.
  const tower = new THREE.Group();
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 3.2, 44, 16), new THREE.MeshStandardMaterial({ color: 0x1b1f26, roughness: 0.8 }));
  shaft.position.y = 22;
  const cab = new THREE.Mesh(new THREE.CylinderGeometry(6.2, 5.0, 5, 8), new THREE.MeshStandardMaterial({ color: 0x0b1010, emissive: 0x7fd6ff, emissiveIntensity: 0.55 }));
  cab.position.y = 47;
  const roof = new THREE.Mesh(new THREE.CylinderGeometry(6.8, 6.8, 0.8, 8), new THREE.MeshStandardMaterial({ color: 0x111318 }));
  roof.position.y = 49.9;
  const obst = lamp(0xff2010, { glow: 3, intensity: 4 });
  obst.position.y = 51;
  tower.add(shaft, cab, roof, obst);
  tower.position.set(-170, 0, 140);
  root.add(tower);
  const terminal = new THREE.Mesh(new THREE.BoxGeometry(260, 22, 60), new THREE.MeshStandardMaterial({ color: 0x14171c, roughness: 0.9 }));
  terminal.position.set(330, 11, 200);
  root.add(terminal);
  const winGeo = new THREE.PlaneGeometry(2.2, 1.4);
  const winMat = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xffc97a, emissiveIntensity: 1.3 });
  const tw = new THREE.InstancedMesh(winGeo, winMat, 600);
  const m4 = new THREE.Matrix4();
  let n = 0;
  for (let row = 0; row < 4; row++) for (let i = 0; i < 100; i++) {
    if (r() < 0.45) continue;
    // windows on the terminal's west face (x = 200), facing the airfield
    m4.makeRotationY(-Math.PI / 2).setPosition(199.8, 4 + row * 4.5, 172 + i * 0.56);
    tw.setMatrixAt(n++, m4);
  }
  tw.count = n;
  root.add(tw);
  const city = new THREE.BufferGeometry();
  const cp = [], cc = [];
  for (let i = 0; i < 2600; i++) {
    const a = (r() - 0.5) * Math.PI * 1.6 + Math.PI;
    const d = 1300 + r() * 900;
    cp.push(Math.sin(a) * d, 2 + r() * 28 * r(), Math.cos(a) * d);
    const w = 0.6 + 0.4 * r();
    cc.push(1.0 * w, 0.72 * w, 0.42 * w);
  }
  city.setAttribute('position', new THREE.Float32BufferAttribute(cp, 3));
  city.setAttribute('color', new THREE.Float32BufferAttribute(cc, 3));
  // Soft round dots sized to the frame (2.2 px at 960 px tall): a hard square point snaps
  // from pixel to pixel as the camera moves, which reads as stepping on the horizon.
  const dot = document.createElement('canvas');
  dot.width = dot.height = 32;
  const dg = dot.getContext('2d'), grad = dg.createRadialGradient(16, 16, 0, 16, 16, 16);
  grad.addColorStop(0, 'rgba(255,255,255,1)'); grad.addColorStop(0.45, 'rgba(255,255,255,0.55)'); grad.addColorStop(1, 'rgba(255,255,255,0)');
  dg.fillStyle = grad; dg.fillRect(0, 0, 32, 32);
  root.add(new THREE.Points(city, new THREE.PointsMaterial({
    size: Math.max(2.5, 4.4 * frameHeight / 960), map: new THREE.CanvasTexture(dot), vertexColors: true, sizeAttenuation: false,
    fog: false, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })));

  const field = {
    root, taxiPath, sTurn, sHold, stopZ, holdZ: HOLD_Z, runwayZ: RUNWAY_Z, moon, tower,
    // per-light levels: stop is an array of five levels (one per check)
    setStop(levels) {
      levels.forEach((v, i) => stop[i].userData.set(v));
      const all = Math.max(...levels);
      stopPosts.forEach(p => p.userData.set(all));
      stopPools.forEach((p, i) => { p.intensity = 2.6 * levels[i]; });
    },
    // lead-on lights switch on as a wave travelling from the stop bar at `speed` m/s
    setLeadOn(t0, t, speed = 140, rise = 0.12) {
      for (const { s, l } of lead) {
        const ton = t0 + (s - sHold) / speed;
        l.userData.set(t < ton ? 0 : Math.min(1, (t - ton) / rise));
      }
      leadPool.intensity = t < t0 ? 0 : 1.5 * Math.min(1, (t - t0) / 0.4);
    },
    stopLight(i) { return stop[i]; },
    // Image-based light for reflections: the same sky, small, plus the flood and the city
    // band as bright patches, prefiltered once. Gloss on the fuselage and the wet asphalt.
    useEnvironment(renderer, intensity = 0.8) {
      const env = new THREE.Scene();
      env.add(new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), sky.material));
      const patch = (color, w, h, dir, dist = 40) => {
        const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide }));
        m.position.copy(dir.clone().normalize().multiplyScalar(dist));
        m.lookAt(0, 0, 0);
        env.add(m);
      };
      patch(new THREE.Color(0xffb46b).multiplyScalar(6), 5, 5, flood.position);
      patch(new THREE.Color(0xffc890).multiplyScalar(0.5), 80, 1.6, new THREE.Vector3(0, 0.02, -1));
      patch(new THREE.Color(0xffc890).multiplyScalar(0.5), 80, 1.6, new THREE.Vector3(0, 0.02, 1));
      const pm = new THREE.PMREMGenerator(renderer);
      scene.environment = pm.fromScene(env, 0.02, 0.1, 200).texture;
      scene.environmentIntensity = intensity;
      pm.dispose();
    },
    leadLights: lead,
  };
  field.setStop([1, 1, 1, 1, 1]);
  field.setLeadOn(Infinity, 0);
  return field;
}

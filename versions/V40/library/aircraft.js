// A procedural narrow-body airliner with working gear, lights and physical telemetry.
//
// Local frame: origin on the ground under the nose gear, nose toward -z, right wing +x.
// Dimensions follow a typical 37.6 m narrow-body: wheelbase 12.5 m, main track 7.6 m,
// wheel radii 0.37 m (nose) and 0.57 m (main), fuselage diameter 4 m.
//
// The aircraft follows a Path with its nose gear; the main gear trails along the path
// (follow-the-leader), which sets the heading and the nose-wheel steering angle. Each
// wheel's rotation is the arc length its own contact point has travelled divided by its
// radius, integrated on a fixed time grid, so wheels roll without slipping in straight
// lines and in turns, and any frame can be rendered on its own.
import * as THREE from 'three';
import { glowSprite, lamp, textTexture } from './stage.js';

const NOSE_TIP = -5.0, WHEELBASE = 12.5, AXIS_Y = 3.9, R_NOSE = 0.37, R_MAIN = 0.57, TRACK = 7.6;
const DT = 1 / 480;

function fuselageGeometry() {
  const pts = [];
  const L = 37.6;
  for (let i = 0; i <= 80; i++) {
    const a = (i / 80) * L;
    let r;
    if (a < 6) r = 2.0 * Math.sqrt(1 - ((6 - a) / 6) ** 2) * (0.92 + 0.08 * a / 6);
    else if (a < 26) r = 2.0;
    else r = 2.0 - 1.75 * ((a - 26) / (L - 26)) ** 1.6;
    pts.push(new THREE.Vector2(Math.max(r, 0.001), a));
  }
  const g = new THREE.LatheGeometry(pts, 48);
  g.rotateX(Math.PI / 2); // lathe axis +y -> +z: nose at z = 0, tail at z = 37.6
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const a = p.getZ(i);
    let y = p.getY(i);
    if (a > 27) y += 0.085 * (a - 27) ** 1.35; // tail cone sweeps up
    if (a < 4) y -= 0.25 * (1 - a / 4) ** 2;   // nose droops slightly
    p.setY(i, y + AXIS_Y);
    p.setZ(i, a + NOSE_TIP);
  }
  g.computeVertexNormals();
  return g;
}

function wingGeometry(span, rootChord, tipChord, sweepDeg, thick) {
  const sweep = Math.tan(THREE.MathUtils.degToRad(sweepDeg)) * span;
  const s = new THREE.Shape();
  s.moveTo(0, 0);
  s.lineTo(span, sweep);
  s.lineTo(span, sweep + tipChord);
  s.lineTo(0, rootChord);
  s.closePath();
  const g = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: true, bevelThickness: thick * 0.35, bevelSize: thick * 0.4, bevelSegments: 2 });
  g.rotateX(Math.PI / 2); // shape x -> x (span), shape y -> z (chord), extrude -> -y
  return g;
}

function holdShortLivery() {
  // The fin carries the hold-short marking: two solid and two dashed yellow bars.
  const c = document.createElement('canvas');
  c.width = 512; c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#0d1b3d'; g.fillRect(0, 0, 512, 512);
  g.fillStyle = '#f2c230';
  const y0 = 300, bar = 22, gap = 18;
  g.fillRect(0, y0, 512, bar);
  g.fillRect(0, y0 + bar + gap, 512, bar);
  for (let k = 0; k < 2; k++) for (let x = 0; x < 512; x += 64) g.fillRect(x, y0 + 2 * (bar + gap) + k * (bar + gap), 40, bar);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export function createAircraft({ beaconPhase = 0, livery = true, dynamicLights = true } = {}) {
  const root = new THREE.Group();
  const body = new THREE.Group(); // the airframe: pitches on its gear when braking or accelerating
  const gear = new THREE.Group(); // the legs and wheels: stay on the ground
  root.add(body, gear);
  const white = new THREE.MeshStandardMaterial({ color: 0xe9ecef, roughness: 0.32, metalness: 0.15 });
  const navy = new THREE.MeshStandardMaterial({ color: 0x0d1b3d, roughness: 0.4, metalness: 0.2 });
  const grey = new THREE.MeshStandardMaterial({ color: 0x9aa1a8, roughness: 0.45, metalness: 0.5 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x050607, roughness: 0.2, metalness: 0.6 });
  const tire = new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.9 });

  const fus = new THREE.Mesh(fuselageGeometry(), white);
  fus.castShadow = true;
  body.add(fus);

  // Cockpit windows: a band of dark panes wrapping the nose below the crown, each laid
  // flat on the surface (its thin axis along the local normal), and cabin windows lit inside.
  const up = new THREE.Vector3(0, 1, 0);
  root.userData.panes = [];   // a camera inside the cockpit hides these: seen from inside they are dark slabs
  for (const deg of [-62, -40, -15, 15, 40, 62]) {
    const phi = THREE.MathUtils.degToRad(deg);
    const a = Math.abs(deg) < 20 ? 2.1 : 2.5;               // windscreen ahead, side panes aft
    const u = (6 - a) / 6, r = 2.0 * Math.sqrt(1 - u * u) * (0.92 + 0.08 * a / 6);
    const slope = u / (3 * Math.sqrt(1 - u * u));           // dr/da of the nose profile
    const pane = new THREE.Mesh(new THREE.BoxGeometry(Math.abs(deg) < 20 ? 0.62 : 0.5, 0.04, 0.4), dark);
    const nrm = new THREE.Vector3(Math.sin(phi), Math.cos(phi), -slope).normalize();
    pane.quaternion.setFromUnitVectors(up, nrm);
    pane.position.set(Math.sin(phi) * (r + 0.01), AXIS_Y - 0.25 * (1 - a / 4) ** 2 + Math.cos(phi) * (r + 0.01), NOSE_TIP + a);
    body.add(pane);
    root.userData.panes.push(pane);
  }
  const winMat = new THREE.MeshStandardMaterial({ color: 0x222222, emissive: 0xffd29a, emissiveIntensity: 0.8 });
  const winGeo = new THREE.BoxGeometry(0.06, 0.34, 0.24);
  const wins = new THREE.InstancedMesh(winGeo, winMat, 2 * 44);
  const m4 = new THREE.Matrix4();
  let n = 0;
  for (let i = 0; i < 44; i++) {
    const z = NOSE_TIP + 8.2 + i * 0.53;
    if (i === 20 || i === 21) continue; // over-wing exits
    for (const sx of [-1, 1]) { m4.makeTranslation(sx * 1.985, AXIS_Y + 0.45, z); wins.setMatrixAt(n++, m4); }
  }
  wins.count = n;
  body.add(wins);
  // Wings with sharklets, dihedral 5 degrees.
  const wingY = AXIS_Y - 1.25, wingZ = NOSE_TIP + 13.0;
  for (const sx of [-1, 1]) {
    const w = new THREE.Mesh(wingGeometry(16.0, 6.6, 1.6, 26, 0.32), white);
    w.castShadow = true;
    w.scale.x = sx;
    w.rotation.z = sx * THREE.MathUtils.degToRad(5);
    w.position.set(sx * 1.6, wingY, wingZ);
    body.add(w);
    const tipX = sx * (1.6 + 16.0 * Math.cos(THREE.MathUtils.degToRad(5)));
    const tipY = wingY + 16.0 * Math.sin(THREE.MathUtils.degToRad(5));
    const tipZ = wingZ + Math.tan(THREE.MathUtils.degToRad(26)) * 16.0;
    const shark = new THREE.Mesh(new THREE.BoxGeometry(0.12, 2.2, 1.2), navy);
    shark.position.set(tipX, tipY + 1.0, tipZ + 1.0);
    shark.rotation.x = -0.35;
    body.add(shark);
    root.userData[sx < 0 ? 'tipL' : 'tipR'] = new THREE.Vector3(tipX, tipY, tipZ + 0.8);
  }
  // Engines with spinning fans.
  root.userData.fans = [];
  for (const sx of [-1, 1]) {
    const eng = new THREE.Group();
    eng.position.set(sx * 5.75, AXIS_Y - 2.55, NOSE_TIP + 12.4);
    const nac = new THREE.Mesh(new THREE.CylinderGeometry(1.05, 0.95, 4.2, 32, 1, true), navy);
    nac.rotation.x = Math.PI / 2;
    nac.material.side = THREE.DoubleSide;
    nac.castShadow = true;
    const lip = new THREE.Mesh(new THREE.TorusGeometry(1.02, 0.09, 10, 32), grey);
    lip.position.z = -2.1;
    const fan = new THREE.Group();
    fan.position.z = -1.7;
    const hub = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.7, 20), grey);
    hub.rotation.x = -Math.PI / 2;
    fan.add(hub);
    for (let k = 0; k < 18; k++) {
      const blade = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.9, 0.04), grey);
      blade.position.y = 0.55;
      const holder = new THREE.Group();
      holder.rotation.z = (k / 18) * Math.PI * 2;
      blade.rotation.y = 0.5;
      holder.add(blade);
      fan.add(holder);
    }
    const inner = new THREE.Mesh(new THREE.CircleGeometry(1.0, 32), dark);
    inner.position.z = -1.5;
    const pylon = new THREE.Mesh(new THREE.BoxGeometry(0.35, 1.3, 3.2), white);
    pylon.position.set(0, 1.15, 0.6);
    eng.add(nac, lip, fan, inner, pylon);
    body.add(eng);
    root.userData.fans.push(fan);
  }
  // Fin with the hold-short livery, and tailplanes.
  const finShape = new THREE.Shape();
  finShape.moveTo(0, 0); finShape.lineTo(6.6, 0); finShape.lineTo(7.4, 5.9); finShape.lineTo(5.0, 5.9); finShape.closePath();
  const finGeo = new THREE.ExtrudeGeometry(finShape, { depth: 0.28, bevelEnabled: false });
  finGeo.rotateY(-Math.PI / 2);
  finGeo.translate(0.14, 0, 0);
  const uv = finGeo.attributes.uv;
  const pos = finGeo.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, pos.getZ(i) / 7.4, pos.getY(i) / 5.9);
  const finMat = livery ? new THREE.MeshStandardMaterial({ map: holdShortLivery(), roughness: 0.4, metalness: 0.1 }) : navy;
  const fin = new THREE.Mesh(finGeo, finMat);
  fin.position.set(0, AXIS_Y + 1.55, NOSE_TIP + 29.4);
  fin.castShadow = true;
  body.add(fin);
  for (const sx of [-1, 1]) {
    const tp = new THREE.Mesh(wingGeometry(5.9, 3.6, 1.4, 30, 0.18), white);
    tp.scale.x = sx;
    tp.position.set(sx * 0.6, AXIS_Y + 0.55, NOSE_TIP + 32.6);
    tp.rotation.z = sx * THREE.MathUtils.degToRad(6);
    body.add(tp);
  }

  // Landing gear. Wheels spin about x; the nose leg steers about y.
  // A tyre is a lathed section (rounded shoulders, sidewalls down to the rim) about x.
  const wheelGeo = (r, w) => {
    const prof = [[0.58, -0.5], [0.86, -0.5], [0.95, -0.44], [1.0, -0.3], [1.0, 0.3], [0.95, 0.44], [0.86, 0.5], [0.58, 0.5]];
    const g = new THREE.LatheGeometry(prof.map(([q, y]) => new THREE.Vector2(q * r, y * w)), 48);
    g.rotateZ(Math.PI / 2);
    return g;
  };
  const hubGeo = (r, w) => { const g = new THREE.CylinderGeometry(r * 0.58, r * 0.58, w * 0.9, 24); g.rotateZ(Math.PI / 2); return g; };
  const strut = (h, r = 0.09) => new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 10), grey);
  const wheels = [];
  const nose = new THREE.Group();
  nose.position.set(0, 0, 0);
  // the leg runs 0.5 m up into the fuselage, so it stays attached while the airframe pitches
  const ns = strut(AXIS_Y - 2.0 - R_NOSE + 0.5);
  ns.position.y = R_NOSE + (AXIS_Y - 2.0 - R_NOSE + 0.5) / 2;
  nose.add(ns);
  for (const sx of [-0.28, 0.28]) {
    const w = new THREE.Group();
    w.position.set(sx, R_NOSE, 0);
    w.add(new THREE.Mesh(wheelGeo(R_NOSE, 0.24), tire), new THREE.Mesh(hubGeo(R_NOSE, 0.24), grey));
    // a painted slip mark across tyre and rim (as on real aircraft wheels): rolling reads on camera
    const mark = new THREE.Mesh(new THREE.BoxGeometry(0.25, R_NOSE * 0.36, 0.035), white);
    mark.position.y = R_NOSE * 0.78;
    w.add(mark);
    nose.add(w);
    wheels.push({ id: sx < 0 ? 'nose_l' : 'nose_r', group: w, r: R_NOSE, steer: true });
  }
  gear.add(nose);
  for (const sx of [-1, 1]) {
    const g = new THREE.Group();
    g.position.set(sx * TRACK / 2, 0, WHEELBASE);
    const st = strut(wingY - R_MAIN, 0.14);
    st.position.y = R_MAIN + (wingY - R_MAIN) / 2;
    g.add(st);
    for (const ox of [-0.42, 0.42]) {
      const w = new THREE.Group();
      w.position.set(ox, R_MAIN, 0);
      w.add(new THREE.Mesh(wheelGeo(R_MAIN, 0.42), tire), new THREE.Mesh(hubGeo(R_MAIN, 0.42), grey));
      const mark = new THREE.Mesh(new THREE.BoxGeometry(0.43, R_MAIN * 0.36, 0.05), white);
      mark.position.y = R_MAIN * 0.78;
      w.add(mark);
      g.add(w);
      const inner = (sx < 0) === (ox > 0); // the wheel nearer the centreline
      wheels.push({ id: `main_${sx < 0 ? 'l' : 'r'}${inner ? 'i' : 'o'}`, group: w, r: R_MAIN, steer: false });
    }
    gear.add(g);
  }

  // Lights. Navigation: red left, green right, white tail. Red beacons top and bottom.
  // Wing-tip strobes double-flash once the aircraft enters the runway. Taxi light ahead.
  const navL = lamp(0xff2a2a, { bulb: 0.14, glow: 2.2 });
  navL.position.copy(root.userData.tipL);
  const navR = lamp(0x2aff6a, { bulb: 0.14, glow: 2.2 });
  navR.position.copy(root.userData.tipR);
  const tail = lamp(0xffffff, { bulb: 0.12, glow: 1.6 });
  tail.position.set(0, AXIS_Y + 1.6, NOSE_TIP + 37.6);
  const beaconTop = lamp(0xff1a10, { bulb: 0.16, glow: 3.5, intensity: 10 });
  beaconTop.position.set(0, AXIS_Y + 2.08, NOSE_TIP + 18);
  const beaconBot = lamp(0xff1a10, { bulb: 0.16, glow: 3.5, intensity: 10 });
  beaconBot.position.set(0, AXIS_Y - 2.08, NOSE_TIP + 16);
  const beaconLight = new THREE.PointLight(0xff2010, 0, 12, 2);
  beaconLight.position.copy(beaconTop.position).add(new THREE.Vector3(0, 0.6, 0));
  const strobeL = lamp(0xffffff, { bulb: 0.12, glow: 4, intensity: 14 });
  strobeL.position.copy(root.userData.tipL).add(new THREE.Vector3(0, 0, 0.5));
  const strobeR = lamp(0xffffff, { bulb: 0.12, glow: 4, intensity: 14 });
  strobeR.position.copy(root.userData.tipR).add(new THREE.Vector3(0, 0, 0.5));
  body.add(navL, navR, tail, beaconTop, beaconBot, strobeL, strobeR);
  if (dynamicLights) body.add(beaconLight); // background aircraft skip real lights to keep frames fast
  const taxi = new THREE.SpotLight(0xfff1dc, 0, 90, THREE.MathUtils.degToRad(17), 0.55, 1.6);
  taxi.position.set(0, 2.2, -0.4);
  taxi.target.position.set(0, 0, -40);
  taxi.castShadow = false;
  const taxiBulb = lamp(0xfff1dc, { bulb: 0.08, glow: 0.6, intensity: 4 });
  taxiBulb.position.copy(taxi.position);
  body.add(taxiBulb);
  if (dynamicLights) body.add(taxi, taxi.target);
  const logo = new THREE.SpotLight(0xffffff, 0, 16, THREE.MathUtils.degToRad(28), 0.6, 1.5);
  logo.position.set(2.5, AXIS_Y + 0.8, NOSE_TIP + 33);
  logo.target.position.set(0, AXIS_Y + 4.5, NOSE_TIP + 33);
  const logo2 = logo.clone();
  logo2.position.x = -2.5;
  logo2.target = logo.target;
  if (dynamicLights) body.add(logo, logo2, logo.target);

  // Wheel distance integration (pure function of t on a fixed grid, cached forward).
  const cache = { k: 0, d: null };
  const tmp = new THREE.Vector3();

  function poseAt(path, s) {
    const n = path.at(s), m = path.at(s - WHEELBASE);
    const yaw = Math.atan2(-(n.x - m.x), -(n.z - m.z));
    const steer = THREE.MathUtils.euclideanModulo(n.yaw - yaw + Math.PI, Math.PI * 2) - Math.PI;
    return { x: n.x, z: n.z, yaw, steer };
  }

  function contacts(pose) {
    // contact point of each wheel on the ground, in world space, for a pose
    const c = Math.cos(pose.yaw), sn = Math.sin(pose.yaw);
    return wheels.map(w => {
      const lx = w.group.position.x + (w.group.parent === nose ? 0 : w.group.parent.position.x);
      const lz = w.group.parent === nose ? 0 : WHEELBASE;
      // rotate local (lx, lz) by yaw about y: x' = lx c + lz s ; z' = -lx s + lz c
      return [pose.x + lx * c + lz * sn, pose.z - lx * sn + lz * c];
    });
  }

  function travelled(path, sOf, t) {
    const k = Math.floor(t / DT + 1e-9);
    if (cache.d === null || k < cache.k || cache.path !== path || cache.sOf !== sOf) {
      cache.k = 0; cache.d = wheels.map(() => 0); cache.path = path; cache.sOf = sOf;
    }
    let prev = contacts(poseAt(path, sOf(cache.k * DT)));
    for (let i = cache.k + 1; i <= k; i++) {
      const cur = contacts(poseAt(path, sOf(i * DT)));
      cur.forEach((p, j) => { cache.d[j] += Math.hypot(p[0] - prev[j][0], p[1] - prev[j][1]); });
      prev = cur;
    }
    cache.k = k;
    const last = contacts(poseAt(path, sOf(t)));
    return cache.d.map((d, j) => d + Math.hypot(last[j][0] - prev[j][0], last[j][1] - prev[j][1]));
  }

  const state = { s: 0, speed: 0, yaw: 0, pitch: 0, angles: wheels.map(() => 0) };
  const pivot = new THREE.Vector3(), xAxis = new THREE.Vector3(1, 0, 0);

  return {
    group: root,
    wheels,
    // sOf(t): distance along the path at time t. lights: {taxi, strobes, beaconPhase, logo}
    update(path, sOf, t, { taxiLight = 1, strobes = false, logoLight = 1, n1 = 0.22 } = {}) {
      const s = sOf(t);
      const pose = poseAt(path, s);
      const eps = 1 / 240;
      const v = (sOf(t + eps) - sOf(t - eps)) / (2 * eps);
      const a = (sOf(t + eps) - 2 * s + sOf(t - eps)) / (eps * eps);
      root.position.set(pose.x, 0, pose.z);
      root.rotation.y = pose.yaw;
      nose.rotation.y = pose.steer;
      // Braking pitches the nose down a little (about 0.25 degrees per m/s^2): the airframe
      // turns about the main axles while the gear stays planted.
      state.pitch = THREE.MathUtils.clamp(-a * 0.0045, -0.012, 0.012);
      body.rotation.x = state.pitch;
      pivot.set(0, R_MAIN, WHEELBASE);
      body.position.copy(pivot).sub(pivot.clone().applyAxisAngle(xAxis, state.pitch));
      const dist = travelled(path, sOf, t);
      wheels.forEach((w, j) => { w.group.rotation.x = -dist[j] / w.r; state.angles[j] = dist[j] / w.r; });
      for (const f of root.userData.fans) f.rotation.z = t * (2 * Math.PI) * (6 + 40 * n1);
      // Beacon: about 55 flashes a minute, each a short smooth pulse.
      const ph = ((t + beaconPhase) * 55 / 60) % 1;
      const pulse = Math.exp(-(((ph - 0.08) / 0.035) ** 2));
      beaconTop.userData.set(0.08 + pulse);
      beaconBot.userData.set(0.08 + pulse);
      beaconLight.intensity = 25 * pulse;
      // Strobes: double flash every 1.2 s.
      const sp = (t % 1.2);
      const st = strobes ? Math.exp(-(((sp - 0.05) / 0.018) ** 2)) + Math.exp(-(((sp - 0.2) / 0.018) ** 2)) : 0;
      strobeL.userData.set(st); strobeR.userData.set(st);
      taxi.intensity = 3.5 * taxiLight;
      taxiBulb.userData.set(taxiLight);
      logo.intensity = logo2.intensity = 12 * logoLight;
      // flash: the brightest flashing light this frame (0..1), so the picture checks expect
      // the jump in brightness a beacon or strobe makes instead of reporting it as a pop
      Object.assign(state, { s, speed: v, yaw: pose.yaw, accel: a, flash: Math.max(pulse, Math.min(1, st)) });
      return state;
    },
    // Positions, wheel contacts, travel and speed are written to the micrometre: dynamics takes
    // the second difference of a position and multiplies it by the frame rate squared, and at 60
    // fps a tenth of a millimetre of rounding read the hero's 2.27 m/s² stop as 2.88, over its
    // 2.5 limit, and at 120 fps as 4.32 (Codex's review of c77df1b)
    telemetry() {
      root.updateMatrixWorld(true);
      const ws = wheels.map((w, j) => {
        w.group.getWorldPosition(tmp);
        return { id: w.id, contact: [+tmp.x.toFixed(6), +(tmp.y - w.r).toFixed(6), +tmp.z.toFixed(6)], radius: w.r, angle: +state.angles[j].toFixed(7) };
      });
      const wp = (x, y, z) => { tmp.set(x, y, z); body.localToWorld(tmp); return [+tmp.x.toFixed(3), +tmp.y.toFixed(3), +tmp.z.toFixed(3)]; };
      const spheres = [];
      for (let z = NOSE_TIP + 2; z <= NOSE_TIP + 35; z += 3.3) spheres.push([...wp(0, AXIS_Y, z), 2.1]);
      for (const sx of [-1, 1]) for (let k = 1; k <= 4; k++) spheres.push([...wp(sx * 4 * k, AXIS_Y - 1.0, NOSE_TIP + 14 + k * 1.9), 1.6]);
      root.getWorldPosition(tmp);
      return {
        pos: [+tmp.x.toFixed(6), 0, +tmp.z.toFixed(6)], yaw: +state.yaw.toFixed(5), s: +state.s.toFixed(6),
        speed: +state.speed.toFixed(6), mass: 'heavy', limits: { accel: 2.5 }, grounded: true,
        wheels: ws, spheres, flash: +(state.flash ?? 0).toFixed(3),
        points: { nose: wp(0, AXIS_Y, NOSE_TIP), tail: wp(0, AXIS_Y + 1, NOSE_TIP + 37.6), fin: wp(0, AXIS_Y + 7.45, NOSE_TIP + 35.6),
                  tipL: wp(root.userData.tipL.x, root.userData.tipL.y, root.userData.tipL.z), tipR: wp(root.userData.tipR.x, root.userData.tipR.y, root.userData.tipR.z) },
      };
    },
    // a point on the airframe (pitches) or on the gear (does not), in world space
    worldPoint(x, y, z) { root.updateMatrixWorld(true); return body.localToWorld(new THREE.Vector3(x, y, z)); },
    gearPoint(x, y, z) { root.updateMatrixWorld(true); return gear.localToWorld(new THREE.Vector3(x, y, z)); },
    dims: { NOSE_TIP, WHEELBASE, AXIS_Y, R_NOSE, R_MAIN, TRACK },
  };
}

// Out through the cloud: chips to the horizon, and the machine they feed.
import { THREE, filmStage, storm, colossus, chipfield, wisps, title, handheld, evs, WHITE, lerp, smoothstep, minJerk, progress } from '/library/cinema.js';
export default { async setup(ctx) {
  const hor = [.036, .030, .032], S = filmStage(ctx, { exposure: 1.15, bloom: .7, streak: .4, near: 1, far: 9000 }); S.grade.streakC.value.set(1.1, .8, .55);
  const sky = storm(S, { horizon: hor, lift: .9 }), f = chipfield(S, { horizon: hor, cell: 2.4, fog: 3000 });
  const g = colossus(S, 'grok', { color: WHITE, h: 330, horizon: hor, fog: 3300 }); g.G.rotation.y = -.22;
  // halls between the roads, each roofed with chips
  const cells = []; for (let i = -26; i <= 26; i++) for (let j = -34; j <= 16; j++) { const x = i * 51.2, z = j * 51.2; if (Math.hypot(x, z) < 120 || ctx.rng() < .30) continue; cells.push([x + 25.6, z + 25.6, 5 + 26 * ctx.rng() ** 3]); }
  const hm = new THREE.InstancedMesh(new THREE.BoxGeometry(33, 1, 33), g.shell && g.G.children[0].material, cells.length), M = new THREE.Matrix4(); cells.forEach(([x, z, h], i) => hm.setMatrixAt(i, M.makeScale(1, h, 1).setPosition(x, h / 2, z))); hm.frustumCulled = false; S.scene.add(hm);
  const w = wisps(S, ctx.rng, 26, [1500, 1500, 90], 250, 230, [.050, .050, .058]), hh = handheld(ctx.rng, .8);
  const cap = title(ctx, 'millions', 'MILLIONS OF CHIPS.');
  return { render(t) {
    const camT = S.frame(t, 2, T => { const k = 1 - Math.exp(-T * .85), q = T / 4.5, h = hh(T); f.u.glow.value = 1.7; f.u.R.value = 90 * Math.exp(T * 2.35); g.set(1.1, 1); g.shell.fill.value = .10; g.haze.material.uniforms.k.value = 1.5;
      sky.u.pool.value.setRGB(1.0, .86, .66); sky.u.pdir.value.set(-S.cam.position.x, 520, -S.cam.position.z);
      const a = lerp(.62, .20, minJerk(q)), d = lerp(270, 860, k), y = lerp(60, 330, k); S.shot([Math.sin(a) * d + h[0], y + h[1], Math.cos(a) * d], [0, lerp(130, 150, k), 0], lerp(56, 40, k), lerp(.12, 0, k)); w.u.k.value = smoothstep(.5, 1.4, T); });
    cap(t, .02, 4.3, .04); return { camera: camT, bodies: {}, events: evs([{ id: 'city', t: 0 }], t, ctx.fps) };
  } };
} };

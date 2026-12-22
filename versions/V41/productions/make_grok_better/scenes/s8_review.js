// Quiet. Three people who did not build it stand at the glass and look for its faults.
import { THREE, filmStage, storm, water, colossus, title, handheld, evs, WHITE, lerp, smoothstep, minJerk, progress, clamp } from '/library/cinema.js';
import { person } from '/library/person.js';
export default { async setup(ctx) {
  const S = filmStage(ctx, { exposure: 1.2, bloom: .55, streak: .22 });
  const sky = storm(S, { lift: 1.1 }), sea = water(S, { rough: .32, rain: 0, k: 1.0 });
  const g = colossus(S, 'grok', { color: WHITE, h: 270 }); g.G.position.set(6, 0, -520); g.G.rotation.y = -.10;
  const dark = new THREE.MeshBasicMaterial({ color: new THREE.Color(.0035, .005, .007) }), wall = (w, h, d, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), dark); m.position.set(x, y, z); S.scene.add(m); };
  for (const x of [-9.6, -4.8, 4.8, 9.6]) wall(.16, 7, .4, x, 3.5, -4); wall(60, .5, 1.2, 0, 6.3, -4); wall(60, .30, .5, 0, .14, -4); wall(60, 3, 30, 0, 8, 10); wall(1, 9, 30, -14, 4, 8); wall(1, 9, 30, 14, 4, 8); wall(60, .07, .3, 0, 4.6, -4);
  const ppl = [[-2.15, -.9, 1.0, .10], [-.55, -1.5, .95, 0], [1.75, -.6, 1.04, -.12]].map(([x, z, s, ry], i) => { const p = person(S, { rim: [.60, .56, .49], from: [[.9, .35], [.95, .3], [-.9, .4]][i], scale: s, wind: .06, ph: i * 2, hair: ['short', 'bun', 'short'][i], w: [1, .88, 1.07][i], coat_hem: [.36, .46, .32][i], body: [[.022, .026, .032], [.034, .036, .040], [.018, .022, .028]][i] }); p.G.position.set(x, .0, z); p.G.rotation.y = ry; return p; });
  // each holds a thin lit tablet, and each checks alone
  const tabs = ppl.map((p, i) => { const m = new THREE.Mesh(new THREE.BoxGeometry(.24, .17, .012), new THREE.MeshBasicMaterial({ color: 0 })); m.position.set(p.G.position.x + [.265, -.235, .285][i], 1.10, p.G.position.z - .22); m.rotation.set(-.7, [-.5, .5, -.6][i], 0); S.scene.add(m); return m; });
  const hh = handheld(ctx.rng, .008), c1 = title(ctx, 'review', 'HAVE IT REVIEWED.', { fontSize: '7.6rem', top: '71%' }), c2 = title(ctx, 'indep', 'INDEPENDENTLY.', { top: '71%' });
  return { render(t) {
    const camT = S.frame(t, 1, T => { const k = progress(T, 0, 5), h = hh(T); g.set(.95 + .05 * Math.sin(T * 2.2), 1); sky.u.pool.value.setRGB(.62, .60, .55); sky.u.pdir.value.set(0, .62, -1);
      tabs.forEach((m, i) => { const o = clamp((T - .7 - i * .55) / .08) * (.85 + .15 * Math.sin(T * 13 + i * 2)); m.material.color.setRGB(.55 * o, 1.0 * o, 1.35 * o); });
      S.shot([lerp(1.1, -.3, k) + h[0], 1.28 + h[1], lerp(6.4, 5.0, k)], [lerp(.25, .0, k), 1.75, -2], 40); });
    c1(t, .5, 2.65, .3, .2); c2(t, 2.85, 4.8, .3, .25); return { camera: camT, bodies: {}, events: evs([{ id: 'tab1', t: .7 }, { id: 'tab2', t: 1.25 }, { id: 'tab3', t: 1.8 }], t, ctx.fps) };
  } };
} };

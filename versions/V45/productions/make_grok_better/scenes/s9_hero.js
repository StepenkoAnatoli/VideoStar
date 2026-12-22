// The first frame again, and nothing is dark any more.
import { filmStage, storm, water, rain, colossus, title, handheld, evs, WHITE, lerp, clamp, smoothstep, minJerk, progress } from '/library/cinema.js';
import { person } from '/library/person.js';
export default { async setup(ctx) {
  const S = filmStage(ctx, { exposure: 1.1, bloom: .7, streak: .07 }); S.grade.streakC.value.set(.95, .9, 1.0);
  const hor = [.036, .042, .052], sky = storm(S, { horizon: hor, lift: 1.15 }), sea = water(S, { horizon: hor, rough: .8 }), rn = rain(S, ctx.rng, 900);
  const g = colossus(S, 'grok', { color: WHITE, h: 270, horizon: hor }); g.G.position.set(40, 0, -610); g.G.rotation.y = -.10;
  const l = colossus(S, 'gpt', { color: (await import('/library/cinema.js')).JADE, h: 170, horizon: hor }), r = colossus(S, 'claude', { color: (await import('/library/cinema.js')).AMBER, h: 170, horizon: hor }); l.G.position.set(-255, 0, -900); r.G.position.set(390, 0, -900); l.G.rotation.y = .2; r.G.rotation.y = -.3;
  const p = person(S, { rim: [.75, .69, .58], from: [.95, .4] }); p.G.position.set(-4.3, 0, .2);
  const hh = handheld(ctx.rng, .012), cap = title(ctx, 'better', 'MAKE GROK BETTER.', { fontSize: '10rem', top: '74%' });
  return { render(t) {
    const camT = S.frame(t, 1, T => { const k = minJerk(progress(T, -.8, 5.2)), h = hh(T), b = 1.25 + 1.4 * Math.exp(-T * 2.4); g.set(b, 1); g.haze.material.uniforms.k.value = 2.0; l.set(.8, 1); r.set(.8, 1);
      sky.u.pool.value.setRGB(1.25, 1.08, .86).multiplyScalar(.7 + .4 * Math.exp(-T * 2)); sky.u.pdir.value.set(.065, .44, -1); sky.u.pw.value = 7; rn.u.col.value.setRGB(.30, .29, .27);
      S.shot([.55 + h[0], lerp(1.15, 2.6, k) + h[1], lerp(6.4, 10.5, k)], [lerp(.75, .55, k), lerp(2.3, 3.55, k) + h[1], 0], 34); rn.u.cam.value.copy(S.cam.position); S.grade.flash.value = .30 * Math.exp(-T * 14); });
    cap(t, .9, 4.35, .12, .1); return { camera: camT, bodies: {}, events: evs([{ id: 'hero', t: 0 }], t, ctx.fps) };
  } };
} };

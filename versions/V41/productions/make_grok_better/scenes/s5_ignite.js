// The light goes in, and the dark machine splits open.
import { filmStage, storm, water, rain, colossus, handheld, evs, WHITE, lerp, clamp, smoothstep } from '/library/cinema.js';
import { person } from '/library/person.js';
export default { async setup(ctx) {
  const S = filmStage(ctx, { exposure: 1.15, bloom: .75, streak: .10 }); S.grade.streakC.value.set(.8, .9, 1.15);
  const sky = storm(S), sea = water(S), rn = rain(S, ctx.rng, 1900);
  const g = colossus(S, 'grok', { color: WHITE, h: 270 }); g.G.position.set(0, 0, -170);
  const p = person(S, { rim: [.5, .5, .5], from: [-.95, .3] }); p.G.position.set(1.9, 0, -3.2);
  const hh = handheld(ctx.rng, .05), HIT = .5;
  return { render(t) {
    const camT = S.frame(t, 2, T => {
      const d = T - HIT, r = d < 0 ? .03 : clamp(.03 + 1.1 * (1 - Math.exp(-d * 4.2))), on = d < 0 ? .25 + .2 * Math.sin(T * 40) : 1.25 + 2.2 * Math.exp(-d * 4); g.set(on, r);
      const s = d < 0 ? .02 : .5 * Math.exp(-d * 3.2), h = hh(T); sky.u.pool.value.setRGB(1.1, 1.0, .85).multiplyScalar(d < 0 ? .02 : r * 1.1); sky.u.pdir.value.set(0, 1.5, -1);
      rn.u.col.value.setRGB(.2, .24, .3).multiplyScalar(d < 0 ? .7 : 2.6); p.u.rimK.value = d < 0 ? .2 : 1.6;
      S.shot([.8 + h[0] + s * .25 * Math.sin(T * 71), 1.0 + h[1] + s * .2 * Math.sin(T * 83), lerp(3.5, 5, t / 2)], [0, lerp(40, 62, smoothstep(0, 2, T)) + s * 5 * Math.sin(T * 64), -120], 62, .02); rn.u.cam.value.copy(S.cam.position);
      S.grade.flash.value = d < 0 ? 0 : .5 * Math.exp(-d * 16);
    });
    return { camera: camT, bodies: {}, events: evs([{ id: 'ignite', t: HIT }], t, ctx.fps) };
  } };
} };

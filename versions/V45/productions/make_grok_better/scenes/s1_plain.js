// One person, a storm, and a dark machine the size of a mountain.
import { filmStage, storm, water, rain, colossus, bolt, strike, title, handheld, evs, WHITE, lerp, smoothstep, minJerk, progress } from '/library/cinema.js';
import { person } from '/library/person.js';
export default { async setup(ctx) {
  const S = filmStage(ctx, { exposure: 1.25, bloom: .5, streak: .22 });
  const sky = storm(S), sea = water(S), rn = rain(S, ctx.rng, 1500);
  const g = colossus(S, 'grok', { color: WHITE, h: 270 }); g.G.position.set(40, 0, -610); g.G.rotation.y = -.16;
  const p = person(S, { rim: [.16, .23, .32] }); p.G.position.set(-1.15, 0, 0);
  const b1 = bolt(S, ctx.rng, [-250, 520, -900], [-150, 0, -900], 1.5), b2 = bolt(S, ctx.rng, [330, 560, -800], [215, 0, -800], 1.6);
  const hh = handheld(ctx.rng, .012), cap = title(ctx, 'elon', 'ELON.', { fontSize: '12rem', letterSpacing: '.3em', textIndent: '.3em', top: '66%' });
  const A = .25, B = 2.0;
  return { render(t) {
    const camT = S.frame(t, 1, T => {
      const f1 = strike(T, A), f2 = strike(T, B), f = f1 * .9 + f2 * 1.25 + .5 * strike(T, B + 1.15);
      sky.u.flash.value = f * 2.2; sky.u.fdir.value.set(f2 > f1 ? .32 : -.24, .30, -1); b1.set(f1); b2.set(f2);
      g.set(0, 0, f * 1.5); g.shell.L.value.set(f2 > f1 ? .8 : -.8, .5, -.12); p.u.flash.value = f * .8;
      sea.u.extra.value.setRGB(f * .05, f * .06, f * .09); rn.u.col.value.setRGB(.17 + f * .5, .22 + f * .6, .30 + f * .8);
      const k = minJerk(progress(T, -1.6, 5.0)), h = hh(T);
      S.shot([.55 + h[0], 1.15 + h[1], lerp(8.4, 6.2, k)], [.75 + h[0], lerp(2.15, 2.35, k) + h[1], 0], 34); rn.u.cam.value.copy(S.cam.position);
    });
    S.grade.fade.value = smoothstep(-.05, .3, t);
    cap(t, 2.05, 3.95, .06);
    return { camera: camT, bodies: {}, events: evs([{ id: 'strike1', t: A }, { id: 'elon', t: B }], t, ctx.fps), flash: true };
  } };
} };
